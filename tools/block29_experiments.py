"""Block 29 academic-only runner, outside the immutable Block 28 source binding."""

import importlib.util
import io
import os
import subprocess
import sys
import warnings
from dataclasses import asdict
from pathlib import Path
from time import perf_counter_ns
from uuid import uuid4

import numpy as np
import pandas as pd
from sklearn.exceptions import ConvergenceWarning
from threadpoolctl import threadpool_limits

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).absolute().parents[1] / "src"))

from sentinelids.core import bundles, metrics, scoring, validation  # noqa: E402
from sentinelids.core import integrity as fs  # noqa: E402
from sentinelids.research import benchmark as b  # noqa: E402
from sentinelids.research import benchmark_ledger as ledger  # noqa: E402
from sentinelids.research import benchmark_plan as p  # noqa: E402
from sentinelids.research import dataset  # noqa: E402

HEAD = "4c95b3f4e291c5afe1dd048c8249e74989cb3829"
OBS = "942cfd9ae10706a459298c425b0c73d7757cccdb35780d2b930a1bae25e81f89"
FREEZE = "c390a7e0b2e781c9111a06104eaf8d9c4218284f5d7ba7fa1274630e251ea5cf"
TOOL = "tools/block29_experiments.py"
CONFIRM = "RUN FROZEN ACADEMIC EXPERIMENTS ONLY"
FINAL_DIR = "block29-final-v1-2"


def git(*args):
    return subprocess.check_output(["git", "--no-optional-locks", *args])


def gate(root, tool_pin):
    if os.name == "nt":
        import ctypes

        fs.require(not ctypes.windll.shell32.IsUserAnAdmin(), "normal-account")
    fs.require(root == p.ROOT and Path(__file__).absolute() == root / TOOL, "checkout")
    fs.require(git("rev-parse", "HEAD").strip().decode() == HEAD, "head")
    fs.require(git("branch", "--show-current").strip() == b"main", "branch")
    fs.require(not git("status", "--porcelain=v1", "--untracked-files=no"), "tracked-tree")
    raw = fs.snapshot(root / TOOL, fs.JSON_LIMIT)
    fs.require(fs.digest(raw) == fs.token(tool_pin), "evaluator-pin")
    spec = importlib.util.spec_from_file_location("b29_v12", root / "tools/block28_protocol_v12.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    fs.require(module.gate(root, "check", OBS) == FREEZE, "academic-freeze")
    store = ledger.store(root)
    record = fs.parse(fs.snapshot(store / "freeze-v1-2.json", fs.JSON_LIMIT, sha=FREEZE))
    fs.require(record["state"] == "frozen-academic-only"
               and record["independent_approval"] is False
               and record["release_authorized"] is False, "academic-only")
    proposal = p.checked_proposal()
    fs.require(fs.digest(fs.canonical(proposal)) == record["review"]["original_protocol"], "proposal")
    fs.require(p.schedule(p.FINAL) == tuple((s, f) for s in range(42, 52) for f in ("lr", "dt", "rf")), "schedule")
    return store, record["review"], proposal


def parse_testing(raw, ref, expected):
    """Same strict CSV iterator/feature allowlist, with no fit or filtering."""
    fs.require(len(raw) == ref.size and fs.digest(raw) == ref.digest, "testing-digest")
    columns = {name: np.empty(expected, dtype=np.float64) for name in p.c.NUMERICAL_COLUMNS}
    columns.update({name: np.empty(expected, dtype=object) for name in p.c.CATEGORICAL_COLUMNS})
    labels = np.empty(expected, dtype=np.int8)
    numbers = [(dataset._COLUMNS.index(k), columns[k]) for k in p.c.NUMERICAL_COLUMNS]
    categories = [(dataset._COLUMNS.index(k), columns[k]) for k in p.c.CATEGORICAL_COLUMNS]
    n = 0
    for row in dataset._csv_rows(io.BytesIO(raw), "testing", dataset._COLUMNS, ref):
        fs.require(n < expected and row[-1] in ("0", "1")
                   and validation.is_safe_category(row[-2]), "testing-schema")
        labels[n] = int(row[-1])
        for pos, values in numbers:
            fs.require(dataset._NUMBER.fullmatch(row[pos]) is not None, "testing-number")
            values[n] = float(row[pos])
        for pos, values in categories:
            values[n] = row[pos]
        n += 1
    fs.require(n == expected, "testing-rows")
    frame = pd.DataFrame(columns, columns=p.c.PREDICTOR_COLUMNS, copy=False)
    truth = pd.Series(labels, name=p.c.TARGET_COLUMN, copy=False)
    validation.validate_predictor_frame(frame)
    validation.validate_binary_target(truth, require_both_classes=False)
    validation.validate_alignment(frame, truth)
    return frame, truth


def cohort(root, review):
    """Only called after authorization; snapshot both exact publisher-matched bytes."""
    raw = fs.snapshot(root / dataset._MANIFEST, dataset._MANIFEST_LIMIT,
                      sha=review["observed_manifest_sha256"])
    refs = dataset._read_manifest(io.BytesIO(raw), review["observed_manifest_sha256"])
    for name in ("training", "testing"):
        fs.require(review["observed_split_files"][name] == dict(size=refs[name].size, sha256=refs[name].digest), "split-reference")
    fs.require(refs["training"].digest == p.c.TRAINING_DIGEST, "training-pin")
    train = dataset._parse_training(fs.snapshot(root / dataset._FILES["training"], dataset._MAX_BYTES,
                                                 size=refs["training"].size, sha=refs["training"].digest), refs["training"].digest)
    fs.require(train.predictors.shape == (p.FIT[p.FINAL], 42) and int(train.target.sum()) == 119341, "training-shape")
    test, truth = parse_testing(fs.snapshot(root / dataset._FILES["testing"], dataset._MAX_BYTES,
                                           size=refs["testing"].size, sha=refs["testing"].digest), refs["testing"], p.ROWS[p.FINAL])
    return b.Cohort(p.FINAL, train.predictors, train.target, test, truth,
                    dict(manifest=fs.digest(raw), training=refs["training"].digest,
                         testing=refs["testing"].digest, membership=p.c.FOLD_DIGEST))


def identity(data):
    if data.role == p.FIXTURE:
        return b.identity(data)
    fs.require(data.role == p.FINAL and data.truth is not None, "role")
    for frame, target, n in ((data.fit, data.labels, p.FIT[p.FINAL]),
                             (data.query, data.truth, p.ROWS[p.FINAL])):
        fs.require(len(frame) == n and frame.index.equals(pd.RangeIndex(n)), "rows-order")
        validation.validate_predictor_frame(frame)
        validation.validate_binary_target(target, require_both_classes=frame is data.fit)
        validation.validate_alignment(frame, target)
    return dict(role=data.role, split=data.split.copy(), fit_rows=len(data.fit), rows=len(data.query),
                fit_sha256=b._frame_id(data.fit), labels_sha256=b._frame_id(data.labels),
                query_sha256=b._frame_id(data.query), truth_sha256=b._frame_id(data.truth),
                fit_positions=fs.digest(data.fit.index.to_numpy(dtype=">u8").tobytes()),
                query_positions=fs.digest(data.query.index.to_numpy(dtype=">u8").tobytes()))


def measure(data, spec, progress):
    """Compose the frozen numerical kernels, without changing their source tree."""
    fs.require(data.role in (p.FIXTURE, p.FINAL) and (spec["seed"], spec["family"]) in p.schedule(data.role), "schedule")
    progress["stage"] = "construction"
    pipe = b.pipeline(spec)
    clf, cut = pipe[1], spec["threshold"]
    progress["stage"] = "fit"
    start = perf_counter_ns()
    pipe.fit(data.fit, data.labels)
    progress["fit_s"] = b._seconds(perf_counter_ns() - start)
    family = spec["family"]
    if family == "lr":
        fs.require(0 <= int(clf.n_iter_[0]) < clf.max_iter, "convergence")
    width = len(pipe[0].get_feature_mapping())
    fs.require(width == clf.n_features_in_ and 42 <= width <= 194, "width")
    progress["width"] = width
    forest = scoring._forest_digest(pipe) if family == "rf" else None
    progress["stage"] = "first-inference"
    scores, progress["first"] = b.request(pipe, data.query, cut)
    progress["stage"] = "warm-inference"
    warm = progress["warm"] = []
    for _ in range(p.REPEATS):
        repeat, timing = b.request(pipe, data.query, cut)
        fs.require(np.array_equal(scores, repeat), "score-drift")
        warm.append(timing)
    progress["decisions_sha256"] = fs.digest(scoring._decide(scores, cut).astype("uint8").tobytes())
    progress["stage"] = "metrics"
    result = metrics.binary_metrics(data.truth, pd.Series(scores, index=data.query.index), cut)
    progress["metrics"] = dict(counts=asdict(result.counts), values=result.values(), undefined=result.reasons())
    progress["stage"] = "size"
    progress["model_bytes"] = b.serialized_size(pipe)
    if family == "rf":
        progress["stage"] = "local-shap"
        calls = progress["local"] = []
        for _ in range(1 + p.REPEATS):
            calls.append(b.explain(pipe, data.query, scores, cut, local=True, count=1))
        progress["stage"] = "global-shap"
        progress["global"] = b.explain(pipe, data.query, scores, cut, local=False, count=100)
        fs.require(scoring._forest_digest(pipe) == forest, "forest-drift")
    fs.require(fs.canonical(clf.get_params(deep=False)) == fs.canonical(spec["parameters"]), "parameters")
    progress["rss"] = b.rss()
    progress["stage"] = "measured"


def readback(folder, design, proposal, manifest_sha, *, sealed):
    """Strict inventory, hashes, ordered attempt validation and CSV reconstruction."""
    role = design["role"]
    schedule = p.schedule(role)
    names = ["design.json", "measurements.csv"] + [f"a{i:03d}.json" for i in range(1, len(schedule) + 1)]
    fs.inventory(folder, names + ["manifest.json"] + (["COMPLETE"] if sealed else []))
    if sealed:
        fs.require(fs.snapshot(folder / "COMPLETE", 65) == (fs.token(manifest_sha) + "\n").encode(), "seal")
    manifest = fs.parse(fs.snapshot(folder / "manifest.json", fs.JSON_LIMIT, sha=manifest_sha))
    files = manifest["files"]
    fs.require(set(files) == set(names), "manifest-files")
    payload = {k: fs.snapshot(folder / k, fs.JSON_LIMIT, sha=files[k]) for k in names}
    fs.require(payload["design.json"] == fs.canonical(design), "design")
    fs.require(manifest == dict(format="sentinel-block29-run-v1", design_sha256=fs.digest(payload["design.json"]),
                                role=role, run=design["run"], status="complete", attempts=len(schedule), failed=0, files=files), "manifest")
    records = []
    for i, (seed, family) in enumerate(schedule, 1):
        record = fs.parse(payload[f"a{i:03d}.json"])
        ledger._validate(record, role, p.model_spec(family, seed, proposal["models"]), ledger._common(design, i))
        records.append(record)
    fs.require(payload["measurements.csv"] == ledger.csv_bytes(records), "csv")
    return records


def execute(folder, role, proposal, load, tool_pin, postflight):
    """Caller creates an exclusive folder; never retry or delete a failed attempt."""
    files = {}
    records = []
    state = dict(role=role, stage="startup", completed=0, planned=len(p.schedule(role)))

    def save(name, raw):
        fs.write_new(folder / name, raw)
        files[name] = fs.digest(raw)

    try:
        env = p.hardware()
        startup = b.startup()
        state["stage"] = "cohort"
        data = load()
        ident = identity(data)
        fs.require(ident["role"] == role, "cohort-role")
        design = dict(format="sentinel-block29-design-v1", run=folder.name, role=role,
                      protocol=fs.digest(fs.canonical(proposal)), cohort=fs.digest(fs.canonical(ident)),
                      identity=ident, environment=env, created=bundles.now(), startup_s=startup,
                      academic_freeze=FREEZE if role == p.FINAL else None,
                      source_observation=OBS if role == p.FINAL else None,
                      evaluator_sha256=tool_pin, planned=len(p.schedule(role)))
        save("design.json", fs.canonical(design))
        for i, (seed, family) in enumerate(p.schedule(role), 1):
            spec = p.model_spec(family, seed, proposal["models"])
            common = ledger._common(design, i)
            progress = {}
            state = dict(role=role, stage="attempt", completed=len(records), planned=len(p.schedule(role)),
                         attempt=common["attempt"], spec=spec, measurement=progress)
            fs.require(identity(data) == ident, "cohort-drift")
            measure(data, spec, progress)
            fs.require(identity(data) == ident and p.pools() == env["pools"], "postflight")
            record = common | dict(spec=spec, measurement=progress, status="success")
            ledger._validate(record, role, spec, common)
            save(common["attempt"] + ".json", fs.canonical(record))
            records.append(record)
            print("B29 ATTEMPT COMPLETE", i, family, seed, flush=True)
        state = dict(role=role, stage="seal", completed=len(records), planned=len(p.schedule(role)))
        postflight()
        save("measurements.csv", ledger.csv_bytes(records))
        raw = fs.canonical(dict(format="sentinel-block29-run-v1", design_sha256=files["design.json"], role=role,
                                run=folder.name, status="complete", attempts=len(records), failed=0, files=files.copy()))
        fs.write_new(folder / "manifest.json", raw)
        sha = fs.digest(raw)
        readback(folder, design, proposal, sha, sealed=False)
        fs.complete(folder, sha)
        return sha
    except BaseException as exc:
        reason = ("interrupted" if isinstance(exc, KeyboardInterrupt) else
                  "convergence" if isinstance(exc, ConvergenceWarning) else
                  "warning" if isinstance(exc, Warning) else "resource" if isinstance(exc, MemoryError) else "failure")
        print("B29 INCOMPLETE", state["stage"], reason, "completed", state["completed"], flush=True)
        try:
            fs.write_new(folder / "INCOMPLETE.json", fs.canonical(state | dict(status="incomplete", reason=reason, utc=bundles.now())))
        except Exception:
            print("Failure record unavailable. Retain directory.")
        raise


def main(argv):
    root = Path.cwd().absolute()
    try:
        fs.require(len(argv) == 2 and argv[0] in ("preflight", "run"), "usage")
        command, pin = argv
        with warnings.catch_warnings(), threadpool_limits(limits=1):
            warnings.simplefilter("error")
            store, review, proposal = gate(root, pin)
            fs.require(not os.path.lexists(store / FINAL_DIR), "final-run-already-exists")
            if command == "preflight":
                print("B29 PREFLIGHT PASS; 30 planned; no final partition bytes read; SEC-13 OPEN")
                return 0
            fs.require(input(CONFIRM + "\n") == CONFIRM, "explicit-authorization")
            reservation = fs.child(store, FINAL_DIR, create=True, exclusive=True)
            folder = fs.child(reservation, uuid4().hex, create=True, exclusive=True)
            print("B29 RUN", folder.name, "academic-only", flush=True)
            sha = execute(folder, p.FINAL, proposal, lambda: cohort(root, review), pin,
                          lambda: gate(root, pin))
            print("B29 COMPLETE", folder.name, sha, flush=True)
            print("No production approval, no release, no export. Retain local evidence.")
        return 0
    except fs.Rejected as exc:
        print("B29 STOP", str(exc), "; retain evidence; do not automatically retry")
        return 1
    except (Exception, KeyboardInterrupt):
        print("B29 STOP; retain evidence; do not automatically retry")
        return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
