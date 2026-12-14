"""Matched research compute. Only internally prepared synthetic and training cohorts."""

import io
import platform
import subprocess
import sys
from dataclasses import asdict, dataclass
from time import perf_counter_ns

import joblib
import numpy as np
import pandas as pd

from sentinelids.core import contracts as c
from sentinelids.core import explanations as x
from sentinelids.core import metrics, scoring, validation
from sentinelids.core.integrity import MODEL_LIMIT, canonical, digest, require

from . import benchmark_plan as plan
from . import dataset, protocol, training


@dataclass(frozen=True, slots=True, repr=False)
class Cohort:
    role: str
    fit: pd.DataFrame
    labels: pd.Series
    query: pd.DataFrame
    truth: pd.Series | None
    split: dict


def fixture():
    rng = np.random.Generator(np.random.PCG64(28))
    n = plan.FIT[plan.FIXTURE]
    m = n + plan.BATCH
    data = {k: rng.normal(size=m) for k in c.NUMERICAL_COLUMNS}
    data.update(
        proto=rng.choice(["tcp", "udp"], m),
        service=rng.choice(["-", "dns"], m),
        state=rng.choice(["FIN", "INT"], m),
    )
    frame = pd.DataFrame(data, columns=c.PREDICTOR_COLUMNS)
    y = (
        ((frame.dur + 0.8 * (frame.proto == "tcp") + rng.normal(size=m)) > 0)
        .astype("int8")
        .rename("label")
    )
    return Cohort(
        plan.FIXTURE,
        frame.iloc[:n],
        y.iloc[:n],
        frame.iloc[n:],
        y.iloc[n:],
        dict(generator="PCG64-28-v1"),
    )


def baseline(root, observed):
    """One small fixed subset per side, no test read and no outcome metrics."""
    require(plan.inventory(root) == observed)
    d = dataset.load_training_data(root, manifest_sha256=observed["manifest"])
    require(
        d.dataset_sha256 == c.TRAINING_DIGEST
        and d.schema_version == c.SCHEMA_VERSION
        and d.predictors.shape == (175341, 42)
        and int(d.target.sum()) == 119341,
        "training",
    )
    folds = protocol.build_validation_folds(d)
    _, sha = protocol.summarize_folds(d, folds)
    require(sha == c.FOLD_DIGEST == protocol.MEMBERSHIP_SHA, "membership")
    rng = np.random.Generator(np.random.PCG64(42))
    train = np.sort(rng.choice(folds[0].train_indices, 4096, replace=False))
    held = np.sort(rng.choice(folds[0].validation_indices, 1000, replace=False))
    require(
        not set(d.group_ids[i] for i in train).intersection(
            d.group_ids[i] for i in held
        )
    )
    return Cohort(
        plan.BASELINE,
        d.predictors.iloc[train],
        d.target.iloc[train],
        d.predictors.iloc[held],
        None,
        observed | dict(fold=1, membership=sha),
    )


def _frame_id(frame):
    return digest(
        pd.util.hash_pandas_object(frame, index=True).to_numpy(dtype=">u8").tobytes()
    )


def identity(data):
    require(type(data) is Cohort and data.role in (plan.FIXTURE, plan.BASELINE), "role")
    require(
        len(data.fit) == plan.FIT[data.role]
        and len(data.query) == plan.ROWS[data.role],
        "workload",
    )
    if data.role == plan.FIXTURE:
        require(data.split == {"generator": "PCG64-28-v1"} and data.truth is not None)
    else:
        require(
            data.truth is None
            and data.split["training"] == c.TRAINING_DIGEST
            and data.split["membership"] == c.FOLD_DIGEST
        )
    for frame, target in ((data.fit, data.labels), (data.query, data.truth)):
        validation.validate_predictor_frame(frame)
        require(
            frame.index.dtype == np.dtype("int64")
            and frame.index.is_monotonic_increasing
            and frame.index.is_unique
            and frame.index[0] >= 0
            and frame.index[-1] < (1512 if data.role == plan.FIXTURE else 175341)
        )
        if target is not None:
            validation.validate_binary_target(
                target, require_both_classes=frame is data.fit
            )
            validation.validate_alignment(frame, target)
    require(
        data.labels is not None and data.fit.index.intersection(data.query.index).empty,
        "overlap",
    )
    return dict(
        role=data.role,
        split=data.split.copy(),
        fit_rows=len(data.fit),
        rows=len(data.query),
        fit_sha256=_frame_id(data.fit),
        labels_sha256=_frame_id(data.labels),
        query_sha256=_frame_id(data.query),
        truth_sha256=None if data.truth is None else _frame_id(data.truth),
        fit_positions=digest(data.fit.index.to_numpy(dtype=">u8").tobytes()),
        query_positions=digest(data.query.index.to_numpy(dtype=">u8").tobytes()),
    )


def pipeline(spec):
    family = spec["family"]
    registered = plan.model_spec(family, spec["seed"], plan.registry())
    require(canonical(spec) == canonical(registered), "parameters")
    reg = plan.REGISTRY[plan.FAMILIES.index(family)]
    candidate = next(k for k in reg.plan.candidates if k.code == spec["code"])
    clf = reg.factory(candidate).set_params(random_state=spec["seed"])
    require(
        canonical(clf.get_params(deep=False)) == canonical(spec["parameters"]),
        "parameters",
    )
    return training.build_model_pipeline(family, clf)


def _seconds(ns):
    require(type(ns) is int and ns > 0, "clock")
    return ns / 1e9


def startup():
    # perf_counter_ns has a common time base across processes on supported hosts.
    code = (
        "import time,sys; sys.path.insert(0,'src'); "
        "from sentinelids.research import cli, benchmark; "
        "print(time.perf_counter_ns())"
    )
    start = perf_counter_ns()
    child = subprocess.run(
        [sys.executable, "-I", "-W", "error", "-c", code],
        cwd=plan.ROOT,
        check=True,
        capture_output=True,
        timeout=120,
    )
    end = int(child.stdout.strip())
    require(not child.stderr and end <= perf_counter_ns(), "startup")
    return _seconds(end - start)


def request(pipe, frame, threshold):
    require(0 < len(frame) <= 82332, "workload")
    transform = predict = 0
    pre, clf = pipe[0], pipe[1]
    start = perf_counter_ns()
    scores = np.empty(len(frame))
    for offset in range(0, len(frame), plan.BATCH):
        part = frame.iloc[offset : offset + plan.BATCH]
        a = perf_counter_ns()
        matrix = pre.transform(part)
        b = perf_counter_ns()
        values = scoring.attack_scores(
            clf.classes_, clf.predict_proba(matrix), len(part)
        )
        scores[offset : offset + len(part)] = values
        scoring._decide(values, threshold)
        end = perf_counter_ns()
        require(a < b < end, "clock")
        transform += b - a
        predict += end - b
    total = _seconds(perf_counter_ns() - start)
    require(_seconds(transform + predict) <= total)
    return scores, dict(
        transform_s=_seconds(transform),
        prediction_s=_seconds(predict),
        total_s=total,
        rows_per_s=len(frame) / total,
    )


class _Count(io.RawIOBase):
    """Count exactly one uncompressed stream, retaining no artifact."""

    size = 0

    def writable(self):
        return True

    def write(self, data):
        count = memoryview(data).nbytes
        require(self.size + count <= MODEL_LIMIT, "model-size")
        self.size += count
        return count

    def tell(self):
        return self.size


def serialized_size(pipe):
    with _Count() as stream:
        joblib.dump(pipe, stream, compress=0, protocol=5)
        require(stream.size > 0)
        return stream.size


def rss():
    if platform.system() == "Linux":
        import resource

        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        if peak > 0:
            return dict(
                peak_bytes=peak * 1024,
                method="Linux ru_maxrss KiB x 1024, process lifetime",
            )
    return dict(
        peak_bytes=None, method="unavailable: no validated process high-water counter"
    )


def explain(pipe, frame, scores, cut, *, local, count):
    """Research adapter using the Block 21 numeric kernels without UI admission."""
    require(
        type(local) is bool
        and type(count) is int
        and 1 <= count <= x.MAX_SAMPLE
        and (not local or count == 1)
        and len(frame) == len(scores)
        and 0 < len(frame) <= 82332
    )
    pre, clf = pipe[0], pipe[1]
    require(
        pre.model_family == "rf"
        and all(t.classes_.tolist() == [0, 1] for t in clf.estimators_)
    )
    col = scoring._attack_column(clf.classes_)
    keys = x._selection(range(len(frame)), local, 0 if local else count)
    n, width = len(keys), int(clf.n_features_in_)
    require(
        n == min(count, len(frame)) and 0 < width <= x.DENSE_BUDGET // (24 * n),
        "dense-budget",
    )
    origins = x._origins(pre, width)
    stored = scores[list(keys)]
    args = tuple(clf.classes_.tolist()), stored, scoring._decide(stored, cut), cut
    start = perf_counter_ns()
    sample = frame.iloc[list(keys)]
    sparse = x._matrix(pre, sample, tuple(frame.index[i] for i in keys), width)
    expected, e1 = x._scores(clf, sparse, *args)
    dense = sparse.toarray(order="C")
    x._array(dense, (n, width))
    require(
        np.count_nonzero(dense) == sparse.nnz
        and np.array_equal(dense[sparse.nonzero()], sparse.data)
    )
    actual, e2 = x._scores(clf, dense, *args)
    parity = max(e1, e2, float(np.max(np.abs(expected - actual))))
    require(parity <= x.PARITY_ATOL)
    base, values = x._tree_shap(clf, dense)
    x._validate_output(base, values, actual, width)
    features, transformed, residual = x._reconstruct(
        values[:, :, col],
        origins,
        float(base[col]),
        stored,
        actual[:, col],
        expected[:, col],
        local,
    )
    elapsed = _seconds(perf_counter_ns() - start)
    return dict(
        seconds=elapsed,
        eligible=len(frame),
        requested=count,
        effective=n,
        positions_sha256=digest(canonical(dict(keys=list(keys)))),
        transformed_error=float(np.max(np.abs(transformed - stored))),
        grouped_error=float(np.max(np.abs(residual))),
        parity_error=parity,
        attack_column=col,
        groups=len(features),
    )


def attempt(data, spec, progress):
    require(
        data.role in (plan.FIXTURE, plan.BASELINE)
        and (spec["seed"], spec["family"]) in plan.schedule(data.role),
        "role",
    )
    progress["stage"] = "construction"
    pipe = pipeline(spec)
    clf = pipe[1]
    cut = spec["threshold"]
    progress["stage"] = "fit"
    start = perf_counter_ns()
    pipe.fit(data.fit, data.labels)
    progress["fit_s"] = _seconds(perf_counter_ns() - start)
    family = spec["family"]
    if family == "lr":
        require(0 <= int(clf.n_iter_[0]) < clf.max_iter, "convergence")
    width = len(pipe[0].get_feature_mapping())
    require(width == clf.n_features_in_ and 42 <= width <= 194)
    progress["width"] = width
    forest = scoring._forest_digest(pipe) if family == "rf" else None
    progress["stage"] = "first-inference"
    scores, progress["first"] = request(pipe, data.query, cut)
    progress["stage"] = "warm-inference"
    warm = progress["warm"] = []
    for _ in range(plan.REPEATS):
        repeat, timing = request(pipe, data.query, cut)
        require(np.array_equal(scores, repeat), "score-drift")
        warm.append(timing)
    progress["decisions_sha256"] = digest(
        scoring._decide(scores, cut).astype("uint8").tobytes()
    )
    progress["stage"] = "metrics"
    if data.truth is not None:
        measure = metrics.binary_metrics(
            data.truth, pd.Series(scores, index=data.query.index), cut
        )
        progress["metrics"] = dict(
            counts=asdict(measure.counts),
            values=measure.values(),
            undefined=measure.reasons(),
        )
    else:
        progress["metrics"] = None
    progress["stage"] = "size"
    progress["model_bytes"] = serialized_size(pipe)
    if family == "rf":
        progress["stage"] = "local-shap"
        calls = progress["local"] = []
        for _ in range(1 + plan.REPEATS):
            calls.append(explain(pipe, data.query, scores, cut, local=True, count=1))
        progress["stage"] = "global-shap"
        progress["global"] = explain(
            pipe, data.query, scores, cut, local=False, count=100
        )
        require(scoring._forest_digest(pipe) == forest, "state")
    require(
        canonical(clf.get_params(deep=False)) == canonical(spec["parameters"]),
        "parameters",
    )
    progress["rss"] = rss()
    progress["stage"] = "measured"
