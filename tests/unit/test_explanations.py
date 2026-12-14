"""Mandatory real TreeExplainer checks and synthetic failure injection."""

import warnings
from copy import deepcopy
from dataclasses import FrozenInstanceError, asdict, replace
from uuid import uuid4

import joblib
import numpy as np
import pandas as pd
import pytest
import shap
import sklearn
from scipy.sparse import csr_matrix
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeClassifier

from sentinelids.core import contracts as c
from sentinelids.core import explanations as e
from sentinelids.core import scoring
from sentinelids.core.preprocessing import SentinelPreprocessor
from sentinelids.core.validation import admit_csv
from sentinelids.research.training import build_model_pipeline


def flows(n, *, training=False):
    i = np.arange(n)
    g = i if training else i % 11
    high = g % 3 == 1
    x = pd.DataFrame(
        {
            **{
                name: high * (3 if j < 6 else 0)
                + ((g * (j + 1)) % 7)
                + (0 if training else 0.125)
                for j, name in enumerate(c.NUMERICAL_COLUMNS)
            },
            "proto": np.where(high, "udp", "tcp"),
            "service": np.where(g % 2, "name_with_under_scores", "-"),
            "state": np.where(g % 5, "FIN", "CON"),
        },
        columns=c.PREDICTOR_COLUMNS,
    )
    if not training:
        x.loc[g == 2, list(c.CATEGORICAL_COLUMNS)] = "unseen-private"
    return x, pd.Series((high ^ (g % 13 == 5)).astype(int))


def make_batch(n):
    return admit_csv(flows(n)[0].to_csv(index=False).encode())


def bind(family, classifier):
    pipe = build_model_pipeline(family, classifier).fit(*flows(60, training=True))
    return scoring.DetectionEngine(pipe, family=family)


@pytest.fixture(scope="module")
def run():
    engine = bind(
        "rf",
        RandomForestClassifier(n_estimators=11, max_depth=5, n_jobs=1, random_state=42),
    )
    batch = make_batch(127)
    return engine, batch, engine.predict(batch, batch_size=17)


def local(run, key=1):
    return e.explain_local(*run, row_key=key)


def summary(run, count=100):
    return e.explain_global(*run, count=count)


def values(records):
    assert tuple(r.raw_feature for r in records) == c.PREDICTOR_COLUMNS
    return np.array([r.value for r in records])


def direct(run, keys):
    engine, batch, result = run
    pre, clf = engine._pipeline[0], engine._pipeline[1]
    sparse = pre.transform(batch.predictors.iloc[list(keys)])
    x = sparse.toarray()
    explainer = shap.TreeExplainer(
        clf, model_output="raw", feature_perturbation="tree_path_dependent", data=None
    )
    phi = explainer.shap_values(x, check_additivity=True, approximate=False)
    base = explainer.expected_value
    assert clf.classes_.tolist() == [0, 1]
    assert phi.shape == (len(keys), 45, 2) and base.shape == (2,)
    p = clf.predict_proba(x)
    np.testing.assert_allclose(p, clf.predict_proba(sparse), rtol=0, atol=1e-12)
    np.testing.assert_allclose(
        p[:, 1], [result.rows[k].score for k in keys], rtol=0, atol=1e-12
    )
    np.testing.assert_allclose(base + phi.sum(axis=1), p, rtol=0, atol=1e-6)
    mapping = pre.get_feature_mapping()
    grouped = np.column_stack(
        [
            phi[:, [r.raw_feature == name for r in mapping], 1].sum(axis=1)
            for name in c.PREDICTOR_COLUMNS
        ]
    )
    return base[1], grouped


@pytest.mark.parametrize("key", [0, 1, 2, 12, 126])
def test_pinned_local(run, key):
    assert shap.__version__ == "0.54.1" and sklearn.__version__ == "1.10.0"
    assert np.__version__ == "2.5.5" and pd.__version__ == "3.1.2"
    engine, batch, result = run
    assert result.rows[0].score < 0.5 <= result.rows[1].score
    out = local(run, key)
    assert type(out) is e.LocalExplanation, out
    assert out.row_key == key and out.output == result.rows[key].score
    ev = out.evidence
    assert ev.classes == (0, 1) and ev.attack_index == ev.target_class == 1
    assert ev.run_id == batch.run_id and ev.input_sha256 == batch.input_sha256
    assert ev.model == engine.model and ev.schema_version == c.SCHEMA_VERSION
    assert ev.transformed_width == 45 and ev.elapsed_seconds > 0
    baseline, signed = direct(run, (key,))
    assert ev.baseline == baseline
    np.testing.assert_allclose(values(out.contributions), signed[0], atol=1e-14, rtol=0)
    residual = baseline + signed.sum() - out.output
    assert out.residual == pytest.approx(residual, abs=1e-14)
    assert abs(out.residual) == ev.max_grouped_error <= 1e-6


@pytest.mark.parametrize("count", [1, 7, 100])
def test_pinned_global(run, count):
    out = summary(run, count)
    assert type(out) is e.GlobalExplanation, out
    assert out == summary(run, count)
    if count == 100:
        assert out == e.explain_global(*run)
    assert out.requested == out.effective == count
    assert out.population == 127 and out.seed == 42
    keys = tuple(
        sorted(np.random.default_rng(42).choice(127, count, replace=False).tolist())
    )
    assert out.selected_keys == keys and len(set(keys)) == count
    assert all(type(k) is int for k in out.selected_keys)
    baseline, grouped = direct(run, keys)
    assert out.evidence.baseline == baseline
    assert out.evidence.max_transformed_error <= 1e-6
    assert out.evidence.max_grouped_error <= 1e-6
    assert out.evidence.max_score_error <= 1e-12
    np.testing.assert_allclose(
        values(out.importance), np.abs(grouped).mean(axis=0), atol=1e-14, rtol=0
    )
    if count == 1:
        np.testing.assert_array_equal(
            values(out.importance), abs(values(local(run, keys[0]).contributions))
        )


def test_one_row_default_and_duplicate_keys(run):
    engine = run[0]
    batch = make_batch(1)
    one = engine, batch, engine.predict(batch)
    out = summary(one)
    assert out.selected_keys == (0,) and out.population == out.effective == 1
    assert out.requested == 100
    np.testing.assert_array_equal(
        values(out.importance), abs(values(local(one, 0).contributions))
    )
    assert local(run, 1).contributions == local(run, 12).contributions


def test_signed_cancellation(run, monkeypatch):
    # Two actual columns of the same service field. Supplementary algebra probe.
    def fixture(clf, x):
        p = clf.predict_proba(x)
        phi = np.zeros((*x.shape, 2))
        phi[:, 0, :] = p - 0.5
        phi[:, 41:43, 1] = [[5, -4], [-6, 2]]
        phi[:, 1, 1] = [-1, 4]
        phi[:, :, 0] = -phi[:, :, 1]
        return np.array([0.5, 0.5]), phi

    monkeypatch.setattr(e, "_tree_shap", fixture)
    out = summary(run, 2)
    assert dict((r.raw_feature, r.value) for r in out.importance)["service"] == 2.5


def forbidden(*args, **kwargs):
    pytest.fail("unexpected operation")


def rejected(out, reason=None):
    assert type(out) is e.Unavailable
    assert reason is None or out.reason == reason
    assert set(asdict(out)) == {"reason", "elapsed_seconds"}
    assert out.elapsed_seconds >= 0 and "private" not in repr(out)


def test_isolation_and_policy(run, monkeypatch):
    from sentinelids.app import artifacts
    from sentinelids.core import bundles

    engine, batch, result = run
    pipe = engine._pipeline
    before = joblib.hash((pipe, result.rows, batch.predictors))
    filters = list(warnings.filters)
    actual = shap.TreeExplainer
    calls = []

    def check(model, **kwargs):
        assert model is pipe[1]
        assert kwargs == dict(
            data=None, feature_perturbation="tree_path_dependent", model_output="raw"
        )
        explainer = actual(model, **kwargs)
        compute = explainer.shap_values

        def observed(x, **options):
            assert options == dict(check_additivity=True, approximate=False)
            calls.append(x.shape)
            return compute(x, **options)

        explainer.shap_values = observed
        return explainer

    with monkeypatch.context() as mp:
        mp.setattr(shap, "TreeExplainer", check)
        for owner, methods in (
            (Pipeline, ["fit", "predict", "predict_proba"]),
            (SentinelPreprocessor, ["fit", "fit_transform"]),
            (RandomForestClassifier, ["fit", "predict"]),
            (joblib, ["dump", "load"]),
            (artifacts, ["load_approved", "engineering_check"]),
            (bundles, ["fitted"]),
        ):
            for method in methods:
                mp.setattr(owner, method, forbidden)
        a, b = local(run, 2), summary(run)
    assert calls == [(1, 45), (100, 45)]
    assert filters == warnings.filters
    assert before == joblib.hash((pipe, result.rows, batch.predictors))
    assert engine.predict(batch).rows == result.rows
    for obj in (a, b):
        assert batch.input_sha256 not in repr(obj) and "private" not in str(asdict(obj))
        assert "name_with_under_scores" not in str(asdict(obj))
        with pytest.raises(FrozenInstanceError):
            obj.evidence.baseline = 0
    with pytest.raises(FrozenInstanceError):
        a.contributions[0].value = 0
    with pytest.raises(FrozenInstanceError):
        b.selected_keys = ()


@pytest.mark.parametrize(
    "family,clf",
    [
        ("lr", LogisticRegression(max_iter=500, random_state=42)),
        ("dt", DecisionTreeClassifier(random_state=42)),
    ],
)
def test_unsupported(family, clf, monkeypatch):
    engine = bind(family, clf)
    batch = make_batch(2)
    data = engine, batch, engine.predict(batch)
    monkeypatch.setattr(e, "_tree_shap", forbidden)
    monkeypatch.setattr(SentinelPreprocessor, "transform", forbidden)
    for out in (local(data), summary(data)):
        rejected(out, "unsupported-model")


@pytest.mark.parametrize("fn, limit", [(local, 127), (summary, 101)])
@pytest.mark.parametrize(
    "value", [True, False, -1, 1.0, "1", None, np.int64(1), np.nan, 10**40]
)
def test_exact_request_types(fn, limit, value, run, monkeypatch):
    monkeypatch.setattr(e, "_tree_shap", forbidden)
    monkeypatch.setattr(SentinelPreprocessor, "transform", forbidden)
    for number in (value, limit):
        rejected(fn(run, number), "invalid-request")
    rejected(summary(run, 0), "invalid-request")


def test_foreign_contracts(run, monkeypatch):
    engine, batch, result = run
    other = scoring.DetectionEngine(engine._pipeline, family="rf")
    monkeypatch.setattr(e, "_tree_shap", forbidden)
    monkeypatch.setattr(SentinelPreprocessor, "transform", forbidden)
    for invalid in (
        (engine._pipeline, batch, result),
        (None, batch, result),
        (engine, batch.predictors, result),
        (engine, batch, None),
        (other, batch, result),
        (engine, make_batch(127), result),
        (engine, replace(batch, row_keys=batch.row_keys[::-1]), result),
        (engine, replace(batch, _numbers=batch._numbers[::-1]), result),
    ):
        rejected(local(invalid))
        rejected(summary(invalid))


@pytest.mark.parametrize(
    "change",
    [
        "schema",
        "run",
        "input",
        "version",
        "threshold",
        "id",
        "family",
        "token",
        "row-digest",
        "count",
        "order",
        "missing",
        "key",
        "score",
        "decision",
        "nan",
        "mutable-digest",
    ],
)
def test_bad_result(change, run, monkeypatch):
    engine, batch, r = run
    monkeypatch.setattr(e, "_tree_shap", forbidden)
    monkeypatch.setattr(SentinelPreprocessor, "transform", forbidden)
    last = r.rows[-1]
    changes = {
        "schema": dict(schema_version="other"),
        "run": dict(run_id=uuid4()),
        "input": dict(input_sha256="b" * 64),
        "version": dict(model=replace(r.model, version=uuid4())),
        "threshold": dict(model=replace(r.model, threshold=0.4)),
        "id": dict(model=replace(r.model, model_id="other")),
        "family": dict(model=replace(r.model, family="dt")),
        "token": dict(_batch_token=object()),
        "row-digest": dict(_row_digest=b""),
        "mutable-digest": dict(_row_digest=bytearray(r._row_digest)),
        "count": dict(normal=r.normal + 1),
        "order": dict(rows=r.rows[::-1]),
        "missing": dict(rows=r.rows[:-1]),
    }
    for k, kw in [
        ("key", dict(row_key=0)),
        ("score", dict(score=0.1)),
        ("decision", dict(decision=1 - last.decision)),
        ("nan", dict(score=np.nan)),
    ]:
        changes[k] = dict(rows=(*r.rows[:-1], replace(last, **kw)))
    rejected(
        local((engine, batch, replace(r, **changes[change]))), "prediction-contract"
    )


@pytest.mark.parametrize(
    "change",
    [
        "classes",
        "reverse",
        "tree",
        "width",
        "path",
        "index",
        "origin",
        "category",
        "order",
        "empty",
        "bool",
    ],
)
def test_stale_fit_before_shap(change, run, monkeypatch):
    original, batch, _ = run
    pipe = deepcopy(original._pipeline)
    pre, clf = pipe[0], pipe[1]
    engine = scoring.DetectionEngine(pipe, family="rf")
    data = engine, batch, engine.predict(batch)
    m = pre.mapping_
    if change == "classes":
        clf.classes_ = np.array([0, 0])
    elif change == "reverse":
        clf.classes_ = clf.classes_[::-1]
    elif change == "tree":
        clf.estimators_.pop()
    elif change == "width":
        clf.n_features_in_ += 1
    elif change == "path":
        clf.estimators_[0].tree_.weighted_n_node_samples[0] += 1
    elif change == "order":
        pre.mapping_ = m[::-1]
    elif change == "empty":
        pre.mapping_ = ()
    else:
        fields = {
            "index": dict(transformed_index=1),
            "origin": dict(raw_feature="label"),
            "category": dict(category="private"),
            "bool": dict(transformed_index=False),
        }
        pre.mapping_ = (replace(m[0], **fields[change]), *m[1:])
    monkeypatch.setattr(e, "_tree_shap", forbidden)
    monkeypatch.setattr(SentinelPreprocessor, "transform", forbidden)
    rejected(local(data), "model-contract")


def test_class_axis_from_metadata(run):
    # An artificial reversed metadata contract exercises resolution, not refitting.
    original, batch, r = run
    pipe = deepcopy(original._pipeline)
    pipe[1].classes_ = pipe[1].classes_[::-1]
    engine = scoring.DetectionEngine(pipe, family="rf")
    data = engine, batch, engine.predict(batch)
    out = local(data)
    assert out.evidence.attack_index == 0 and out.evidence.classes == (1, 0)
    assert out.output == pytest.approx(1 - r.rows[1].score)
    np.testing.assert_allclose(
        values(out.contributions), -values(local(run).contributions), atol=1e-12, rtol=0
    )


@pytest.mark.parametrize("rows", [1, 100])
def test_only_selected_and_exact_budget(run, rows, monkeypatch):
    transform = SentinelPreprocessor.transform
    toarray = csr_matrix.toarray
    transforms, dense = [], []

    def spy(self, x):
        transforms.append(tuple(x.index))
        return transform(self, x)

    def densify(self, *args, **kwargs):
        dense.append(self.shape)
        return toarray(self, *args, **kwargs)

    monkeypatch.setattr(SentinelPreprocessor, "transform", spy)
    monkeypatch.setattr(csr_matrix, "toarray", densify)
    assert e.DENSE_BUDGET == 8 * 1024**2
    monkeypatch.setattr(e, "DENSE_BUDGET", 24 * 45 * rows - 1)

    def request():
        return local(run, 39) if rows == 1 else summary(run)

    with monkeypatch.context() as mp:
        mp.setattr(e, "_tree_shap", forbidden)
        rejected(request(), "dense-limit")
    assert transforms == dense == []
    monkeypatch.setattr(e, "DENSE_BUDGET", 24 * 45 * rows)
    out = request()
    assert transforms == [(39,) if rows == 1 else out.selected_keys]
    assert dense == [(rows, 45)]


@pytest.mark.parametrize(
    "fault", ["dense", "dtype", "shape", "nan", "indices", "keys", "zero"]
)
def test_broken_transform(run, monkeypatch, fault):
    transform = SentinelPreprocessor.transform

    def invalid(self, x):
        matrix = transform(self, x)
        if fault == "dense":
            return matrix.toarray()
        if fault == "dtype":
            return matrix.astype(np.float32)
        if fault == "shape":
            return matrix[:, :-1]
        if fault == "nan":
            matrix.data[0] = np.nan
        if fault == "indices":
            matrix.indices[0] = 45
        if fault == "keys":
            x.index = x.index[::-1]
        if fault == "zero":
            matrix.data[0] = 0
        return matrix

    monkeypatch.setattr(SentinelPreprocessor, "transform", invalid)
    monkeypatch.setattr(e, "_tree_shap", forbidden)
    rejected(summary(run, 2), "transformation")


@pytest.mark.parametrize("dense", [True, False])
@pytest.mark.parametrize(
    "fault", ["nan", "inf", "masked", "range", "sum", "axis", "reversed", "different"]
)
def test_bad_probabilities(run, monkeypatch, dense, fault):
    original = RandomForestClassifier.predict_proba

    def invalid(self, x):
        p = original(self, x)
        if isinstance(x, np.ndarray) != dense:
            return p
        if fault == "masked":
            return np.ma.array(p)
        if fault == "axis":
            return p[:, 1]
        if fault == "reversed":
            return p[:, ::-1]
        p[-1] = dict(
            nan=[np.nan, np.nan],
            inf=[np.inf, 0],
            range=[-0.2, 1.2],
            sum=[0.2, 0.2],
            different=[0.2, 0.8],
        )[fault]
        return p

    monkeypatch.setattr(RandomForestClassifier, "predict_proba", invalid)
    monkeypatch.setattr(e, "_tree_shap", forbidden)
    rejected(local(run), "score-mismatch")


def test_changed_score_with_consistent_digest(run, monkeypatch):
    engine, batch, r = run
    rows = (r.rows[0], replace(r.rows[1], score=0.8), *r.rows[2:])
    fake = replace(r, rows=rows, _row_digest=scoring._digest(rows))
    monkeypatch.setattr(e, "_tree_shap", forbidden)
    rejected(local((engine, batch, fake)), "score-mismatch")


@pytest.mark.parametrize(
    "fault",
    [
        "base-list",
        "base-scalar",
        "base-axis",
        "base-nan",
        "base-inf",
        "base-masked",
        "base-range",
        "list",
        "mask",
        "squeeze",
        "transpose",
        "short",
        "class",
        "reverse",
        "nonadditive",
        "float32",
        "nan",
        "inf",
        "normal",
        "late",
        "wrong-scale",
    ],
)
def test_reject_incompatible_output(run, monkeypatch, fault):
    original = e._tree_shap

    def broken(clf, x):
        base, phi = original(clf, x)
        if fault == "base-list":
            base = base.tolist()
        if fault == "base-scalar":
            base = base[1]
        if fault == "base-axis":
            base = base[None, :]
        if fault == "base-nan":
            base[1] = np.nan
        if fault == "base-inf":
            base[0] = np.inf
        if fault == "base-masked":
            base = np.ma.array(base)
        if fault == "base-range":
            base = np.array([1.5, -0.5])
        if fault == "list":
            phi = [phi[:, :, 0], phi[:, :, 1]]
        if fault == "mask":
            phi = np.ma.array(phi)
        if fault == "squeeze":
            phi = phi[:, :, 1]
        if fault == "transpose":
            phi = phi.transpose(0, 2, 1)
        if fault == "short":
            phi = phi[:, :-1, :]
        if fault == "class":
            phi = phi[:, :, :1]
        if fault == "reverse":
            phi, base = phi[:, :, ::-1], base[::-1]
        if fault == "float32":
            phi = phi.astype(np.float32)
        if fault == "nan":
            phi[0, 0, 1] = np.nan
        if fault == "inf":
            phi[0, 0, 0] = np.inf
        if fault == "normal":
            phi[0, 0, 0] += 0.1
        if fault == "late":
            phi[-1, -1, 1] += 0.1
        if fault == "nonadditive":
            phi[0, 0, 1] += 1.01e-6
        if fault == "wrong-scale":
            phi *= 100
        return base, phi

    with monkeypatch.context() as mp:
        mp.setattr(e, "_tree_shap", broken)
        rejected(summary(run, 7), "shap-output")
    assert type(local(run)) is e.LocalExplanation


@pytest.mark.parametrize("delta", [1.01e-6, np.nan, np.inf])
def test_recheck_after_grouping(run, monkeypatch, delta):
    original = e._group

    def broken(signed, origins):
        g = original(signed, origins)
        g[-1, -1] += delta
        return g

    monkeypatch.setattr(e, "_group", broken)
    rejected(summary(run, 7), "additivity")


@pytest.mark.parametrize(
    "fault", ["warning", "memory", "exception", "version", "drift"]
)
def test_failure_is_atomic_private_and_recoverable(run, monkeypatch, fault, capsys):
    original, batch, _ = run
    pipe = deepcopy(original._pipeline)
    engine = scoring.DetectionEngine(pipe, family="rf")
    data = engine, batch, engine.predict(batch)
    checksum = joblib.hash(data[2].rows)
    original_call = e._tree_shap

    def broken(*args, **kwargs):
        if fault == "warning":
            warnings.warn("private/file", UserWarning)
        if fault == "memory":
            raise MemoryError("private/file")
        if fault == "drift":
            result = original_call(*args, **kwargs)
            pipe[1].classes_ = pipe[1].classes_[::-1]
            return result
        try:
            raise ValueError("private/file")
        except ValueError as err:
            raise RuntimeError("unseen-private") from err

    with monkeypatch.context() as mp:
        if fault == "version":
            mp.setattr(shap, "__version__", "unknown")
            mp.setattr(shap, "TreeExplainer", forbidden)
        elif fault == "drift":
            mp.setattr(e, "_tree_shap", broken)
        else:
            mp.setattr(shap, "TreeExplainer", broken)
        out = summary(data)
    rejected(
        out,
        dict(warning="warning", memory="resources", drift="state-drift").get(
            fault, "shap-computation"
        ),
    )
    assert capsys.readouterr() == ("", "")
    if fault == "drift":
        pipe[1].classes_ = pipe[1].classes_[::-1]
    assert joblib.hash(data[2].rows) == checksum
    assert type(summary(data)) is e.GlobalExplanation


def test_parity_and_threshold_are_independent(monkeypatch, run):
    engine, batch, r = run
    monkeypatch.setattr(e, "_tree_shap", forbidden)
    rows = (r.rows[0], replace(r.rows[1], score=0.5), *r.rows[2:])
    fake = replace(r, rows=rows, _row_digest=scoring._digest(rows))

    def almost(self, x):
        score = np.nextafter(0.5, 0.0)
        return np.array([[1 - score, score]])

    monkeypatch.setattr(RandomForestClassifier, "predict_proba", almost)
    rejected(local((engine, batch, fake)), "score-mismatch")


def test_fixed_tolerances(run, monkeypatch):
    assert e.PARITY_ATOL == 1e-12 and e.ADDITIVITY_ATOL == 1e-6
    original = e._tree_shap

    def small(clf, x):
        base, phi = original(clf, x)
        phi[0, 0, 1] += 9.9e-7
        return base, phi

    monkeypatch.setattr(e, "_tree_shap", small)
    assert abs(local(run).residual) == pytest.approx(9.9e-7, abs=1e-14)
    engine, batch, r = run
    for delta, ok in [(9e-13, True), (1.1e-12, False)]:
        rows = (
            r.rows[0],
            replace(r.rows[1], score=r.rows[1].score + delta),
            *r.rows[2:],
        )
        fake = replace(r, rows=rows, _row_digest=scoring._digest(rows))
        out = local((engine, batch, fake))
        if ok:
            assert type(out) is e.LocalExplanation
        else:
            rejected(out, "score-mismatch")


def test_full_diagnostic_width_synthetic():
    # Match only the recorded dimensions and RF03 settings. All rows are generated.
    x, y = flows(266, training=True)
    for name, size in zip(c.CATEGORICAL_COLUMNS, (133, 13, 9), strict=True):
        x[name] = [f"category_{j % size}" for j in range(len(x))]
    pipe = build_model_pipeline(
        "rf",
        RandomForestClassifier(
            n_estimators=50,
            max_depth=24,
            n_jobs=1,
            random_state=42,
        ),
    ).fit(x, y)
    engine = scoring.DetectionEngine(pipe, family="rf")
    batch = make_batch(127)
    data = engine, batch, engine.predict(batch)
    out = summary(data)
    assert type(out) is e.GlobalExplanation, out
    assert out.effective == 100 and out.evidence.transformed_width == 194
    assert 0 < out.evidence.compute_seconds <= out.evidence.elapsed_seconds
    assert out.evidence.max_grouped_error <= 1e-6
    assert out.evidence.max_transformed_error <= 1e-6
    assert out.evidence.max_score_error <= 1e-12
    assert len(out.importance) == 42
    assert local(data).evidence.transformed_width == 194


@pytest.mark.parametrize("label", ["0", "1", "invalid"])
def test_optional_metadata_isolation(run, label):
    engine, batch, _ = run
    x = batch.predictors.assign(id="private", attack_cat="private", label=label)
    other = admit_csv(x.to_csv(index=False).encode())
    data = engine, other, engine.predict(other)
    assert local(data).contributions == local(run).contributions
    assert summary(data).importance == summary(run).importance
    assert "private" not in str(asdict(local(data)))


def test_dense_corruption_on_unimportant_feature(monkeypatch, run):
    original = csr_matrix.toarray

    def change(self, *args, **kwargs):
        x = original(self, *args, **kwargs)
        x[0, 30] += 0.001
        return x

    monkeypatch.setattr(e, "_tree_shap", forbidden)
    monkeypatch.setattr(csr_matrix, "toarray", change)
    rejected(local(run), "score-mismatch")
