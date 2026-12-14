"""Block 20 synthetic-only integration, failure and isolation checks."""

import ast
import warnings
from copy import deepcopy
from dataclasses import FrozenInstanceError, replace
from pathlib import Path
from uuid import uuid4

import joblib
import numpy as np
import pandas as pd
import pytest
from scipy.sparse import csr_matrix
from sklearn.base import clone
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeClassifier

from sentinelids.app import artifacts
from sentinelids.core import bundles, metrics
from sentinelids.core import contracts as c
from sentinelids.core import scoring as s
from sentinelids.core import validation as v
from sentinelids.core.integrity import Rejected
from sentinelids.core.preprocessing import SentinelPreprocessor
from sentinelids.research import training

FAMILIES = {
    "lr": LogisticRegression(max_iter=250, random_state=42),
    "dt": DecisionTreeClassifier(max_depth=3, random_state=42),
    "rf": RandomForestClassifier(
        max_depth=4, n_estimators=7, n_jobs=1, random_state=42
    ),
}


@pytest.fixture(scope="module")
def models():
    g = np.arange(24)
    x = pd.DataFrame(
        {
            **{k: (g + i) % 13 for i, k in enumerate(c.NUMERICAL_COLUMNS)},
            "proto": np.where(g % 2, "udp", "tcp"),
            "service": "-",
            "state": "FIN",
        },
        columns=c.PREDICTOR_COLUMNS,
    )
    y = pd.Series((g % 5 < 2).astype(int))
    return {
        k: training.build_model_pipeline(k, clf).fit(x, y)
        for k, clf in FAMILIES.items()
    }


def csv_bytes(labels=("1", "0", "1", "0", "0"), *, meta=True):
    cols = c.RAW_COLUMNS if meta else c.PREDICTOR_COLUMNS
    lines = [",".join(cols)]
    for i, label in enumerate(labels):
        n = i % 4
        row = dict.fromkeys(c.NUMERICAL_COLUMNS, str(n + 0.125)) | dict(
            proto=["tcp", "udp", "unknown", "tcp"][n],
            state="FIN",
            service="-",
            id="repeated-id",
            attack_cat="excluded",
            label=label,
        )
        lines.append(",".join(row[k] for k in cols))
    return "\n".join(lines).encode()


@pytest.fixture
def batch():
    return v.admit_csv(csv_bytes())


@pytest.fixture
def engine(models):
    return s.DetectionEngine(models["dt"], family="dt")


@pytest.mark.parametrize("family", list(FAMILIES))
def test_parity_and_state(models, batch, family, monkeypatch):
    pipe = models[family]
    old = joblib.hash(pipe)
    x, y = batch.snapshot()
    expected = pipe.predict_proba(x)[:, list(pipe.classes_).index(1)]
    binding = s.DetectionEngine(pipe, family=family)
    seen = []
    original = Pipeline.predict_proba

    def spy(self, chunk):
        seen.append(tuple(chunk.index))
        assert tuple(chunk.columns) == c.PREDICTOR_COLUMNS
        return original(self, chunk)

    def forbidden(*a, **kw):
        pytest.fail("forbidden side effect")

    with monkeypatch.context() as mp:
        mp.setattr(Pipeline, "predict_proba", spy)
        for owner in (Pipeline, SentinelPreprocessor, type(pipe[1])):
            mp.setattr(owner, "fit", forbidden)
        mp.setattr(SentinelPreprocessor, "fit_transform", forbidden)
        mp.setattr(Pipeline, "predict", forbidden)
        for owner, name in [
            (joblib, "dump"),
            (joblib, "load"),
            (metrics, "binary_metrics"),
            (artifacts, "load_approved"),
            (artifacts, "engineering_check"),
            (bundles, "fitted"),
        ]:
            mp.setattr(owner, name, forbidden)
        for size in (1, 2, 3, 1024):
            seen.clear()
            r = binding.predict(batch, batch_size=size)
            assert seen == [batch.row_keys[i : i + size] for i in range(0, 5, size)]
            assert (
                r.model.family == family
                and r.model.model_id == "synthetic-" + c.ENGINEERING_MODELS[family].code
            )
            assert r.model.threshold == (0.4 if family == "dt" else 0.5)
            assert r.input_sha256 == batch.input_sha256 and r.run_id == batch.run_id
            assert r.normal + r.attack == 5 and r.attack == sum(
                q.decision for q in r.rows
            )
            assert [q.row_key for q in r.rows] == list(range(5))
            np.testing.assert_allclose(
                [q.score for q in r.rows], expected, rtol=0, atol=1e-14
            )
            assert [q.decision for q in r.rows] == list(expected >= r.model.threshold)
            assert not hasattr(r, "target") and not hasattr(r, "predictors")
        for other in (
            csv_bytes(meta=False),
            csv_bytes(["0"] * 5)
            .replace(b"excluded", b"else")
            .replace(b"repeated-id", b"42"),
            csv_bytes(["bad"] * 5),
        ):
            alt = binding.predict(v.admit_csv(other))
            assert alt.rows == r.rows and alt.input_sha256 != r.input_sha256
        one = binding.predict(v.admit_csv(csv_bytes(["0"])))
        assert len(one.rows) == 1 and one.rows[0].score == pytest.approx(expected[0])
    assert old == joblib.hash(pipe)
    pd.testing.assert_frame_equal(x, batch.predictors)
    pd.testing.assert_series_equal(y, batch.target)
    with pytest.raises(FrozenInstanceError):
        r.rows[0].decision = 0


def test_default_bound_and_sparse(engine, monkeypatch):
    observed = []
    original = DecisionTreeClassifier.predict_proba

    def spy(self, x, *a, **kw):
        assert isinstance(x, csr_matrix)
        observed.append(x.shape[0])
        return original(self, x, *a, **kw)

    monkeypatch.setattr(DecisionTreeClassifier, "predict_proba", spy)
    assert s.MAX_BATCH_SIZE == 1024
    with pytest.raises(v.LimitError):
        engine.predict(v.admit_csv(csv_bytes(), limits=v.UploadLimits(rows=4)))
    assert observed == []
    r = engine.predict(v.admit_csv(csv_bytes(["1"] * 1025)))
    assert observed == [1024, 1] and len(r.rows) == 1025


@pytest.mark.parametrize("bad", [0, -1, True, 1.5, "2", None, 1025, np.int64(1)])
def test_invalid_slice(engine, batch, bad):
    with pytest.raises(v.LimitError):
        engine.predict(batch, batch_size=bad)


def test_shared_and_reversed():
    assert training.attack_scores is s.attack_scores
    scores = s.attack_scores(np.array([1, 0]), np.array([[0.1, 0.9], [0.8, 0.2]]), 2)
    np.testing.assert_array_equal(scores, [0.1, 0.8])


@pytest.mark.parametrize(
    "classes",
    [
        None,
        [0, 1],
        np.array([0]),
        np.array([1, 1]),
        np.array([0, 2]),
        np.array([0.0, 1.0]),
        np.array([False, True]),
        np.ma.array([0, 1]),
        np.array([[0, 1]]),
    ],
)
def test_reject_class(classes):
    with pytest.raises(ValueError):
        s.attack_scores(classes, np.array([[0.5, 0.5]]), 1)


@pytest.mark.parametrize(
    "p",
    [
        [[0.0, 1.0]],
        np.array([[1, 0]]),
        np.array([0.5, 0.5]),
        np.array([[0.1, 0.1]]),
        np.array([[0.5, 0.5 + 2e-12]]),
        np.array([[1.1, -0.1]]),
        np.array([[np.inf, 0.0]]),
        np.array([[np.nan, 0.5]]),
        np.ma.array([[0.5, 0.5]]),
        np.zeros((2, 2)),
        np.zeros((1, 3)),
    ],
)
def test_reject_probabilities(p):
    with pytest.raises(ValueError):
        s.attack_scores(np.array([0, 1]), p, 1)


@pytest.mark.parametrize("cut", [0.0, 0.4, 0.5, 1.0])
def test_threshold_precision(cut):
    x = np.array([np.nextafter(cut, -np.inf), cut, np.nextafter(cut, np.inf)])
    assert list(s._decide(x, cut)) == [False, True, True]
    assert not s._decide(np.array([0.7], dtype=np.float32), 0.7)[0]


@pytest.mark.parametrize("bad", [True, np.nan, np.inf, -1, 1.1, None, "0.4"])
def test_invalid_reference(models, monkeypatch, bad):
    spec = c.ENGINEERING_MODELS["dt"]
    monkeypatch.setitem(c.ENGINEERING_MODELS, "dt", replace(spec, threshold=bad))
    with pytest.raises(s.CompatibilityError):
        s.DetectionEngine(models["dt"], family="dt")


def test_invalid_layout_and_type(models):
    pipe = models["dt"]

    class Derived(Pipeline):
        pass

    for invalid in (
        None,
        object(),
        b"no model",
        "private",
        clone(pipe),
        Derived(pipe.steps),
        Pipeline([("other", pipe[0]), pipe.steps[1]]),
        Pipeline([pipe.steps[0], ("classifier", object())]),
        Pipeline([("preprocessor", models["lr"][0]), pipe.steps[1]]),
        Pipeline([pipe.steps[0], ("classifier", clone(pipe[1]))]),
        Pipeline([*pipe.steps, ("extra", pipe[1])]),
        Pipeline(pipe.steps, memory="unused"),
    ):
        with pytest.raises(s.CompatibilityError):
            s.DetectionEngine(invalid, family="dt")
    for key in ("DT", "lr", "other", None):
        with pytest.raises(s.CompatibilityError):
            s.DetectionEngine(pipe, family=key)


@pytest.mark.parametrize(
    "attr,value",
    [
        ("mapping_", ()),
        ("model_family", "lr"),
        ("model_family_", "rf"),
        ("feature_names_in_", np.array(c.PREDICTOR_COLUMNS[::-1])),
        ("classes_", np.array([0, 0])),
        ("n_features_in_", 1),
    ],
)
def test_drift_after_binding(models, batch, attr, value):
    pipe = deepcopy(models["dt"])
    engine = s.DetectionEngine(pipe, family="dt")
    setattr(pipe[1] if attr in ("classes_", "n_features_in_") else pipe[0], attr, value)
    with pytest.raises(s.CompatibilityError):
        engine.predict(batch)


@pytest.mark.parametrize(
    "keys",
    [
        (0, 0, 2, 3, 4),
        (1, 0, 2, 3, 4),
        (0, 1, 2, 3),
        (0, 1, 2, None, 4),
        (False, 1, 2, 3, 4),
    ],
)
def test_bad_keys(engine, batch, keys):
    with pytest.raises(v.InputError):
        engine.predict(replace(batch, row_keys=keys))


@pytest.mark.parametrize(
    "fault", ["exception", "memory", "warning", "shape", "sum", "class", "order"]
)
def test_atomic_recovery(models, batch, monkeypatch, fault):
    pipe = deepcopy(models["dt"])
    engine = s.DetectionEngine(pipe, family="dt")
    original = pipe.predict_proba
    calls = []

    def fail_late(frame):
        calls.append(len(frame))
        if len(calls) == 2:
            if fault == "exception":
                raise ValueError("private")
            if fault == "memory":
                raise MemoryError("private")
            if fault == "warning":
                warnings.warn("private", RuntimeWarning)
            if fault == "shape":
                return np.zeros((1, 2))
            if fault == "sum":
                return np.zeros((2, 2))
            if fault == "class":
                pipe[1].classes_ = np.array([1, 0])
            if fault == "order":
                frame.index = frame.index[::-1]
        return original(frame)

    old_classes = pipe[1].classes_
    result = None
    with monkeypatch.context() as mp:
        mp.setattr(pipe, "predict_proba", fail_late)
        with pytest.raises(s.ComputationError) as err:
            result = engine.predict(batch, batch_size=2)
    assert calls == [2, 2] and result is None and str(err.value) == "inference"
    assert err.value.__context__ is None and err.value.__cause__ is None
    pipe[1].classes_ = old_classes
    assert len(engine.predict(batch).rows) == 5


def fixed_scores(monkeypatch, scores):
    a = np.array(scores, dtype=float)
    monkeypatch.setattr(
        Pipeline, "predict_proba", lambda self, x: np.column_stack([1 - a, a])[x.index]
    )


def test_explicit_hand_counts(engine, batch, monkeypatch):
    fixed_scores(monkeypatch, [0.9, 0.8, 0.4, np.nextafter(0.4, 0), 0.1])
    r = engine.predict(batch, batch_size=2)
    assert [q.decision for q in r.rows] == [1, 1, 1, 0, 0]
    before = joblib.hash(r)
    e = engine.evaluate(batch, r)
    assert (
        e.scope == "user-input-only" and e.model == r.model and e.run_id == batch.run_id
    )
    assert e.measurement.counts == metrics.Counts(tp=2, tn=2, fp=1, fn=0)
    assert e.measurement.values() == pytest.approx(
        dict(
            accuracy=0.8,
            precision=2 / 3,
            recall=1,
            f1=0.8,
            fpr=1 / 3,
            fnr=0,
            roc_auc=5 / 6,
        )
    )
    assert joblib.hash(r) == before


def test_single_class_and_reasons(engine, monkeypatch):
    b = v.admit_csv(csv_bytes(["0"] * 3))
    fixed_scores(monkeypatch, [0, 0.1, 0.2])
    m = engine.evaluate(b, engine.predict(b)).measurement
    assert m.counts == metrics.Counts(0, 3, 0, 0)
    assert m.reasons() == {
        k: "zero_denominator" for k in ("precision", "recall", "f1", "fnr")
    } | {"roc_auc": "single_class"}
    assert all(m.values()[k] is None for k in m.reasons())


def test_optional_only(engine):
    for raw in (csv_bytes(meta=False), csv_bytes(["0", "", "1"])):
        b = v.admit_csv(raw)
        r = engine.predict(b)
        with pytest.raises(s.EvaluationError):
            engine.evaluate(b, r)
        assert r.attack + r.normal == len(b.row_keys)


def test_stale_and_corrupt(engine, batch, models, monkeypatch):
    fixed_scores(monkeypatch, [0.9, 0.8, 0.4, 0.3, 0.1])
    r = engine.predict(batch)
    before = joblib.hash(r)
    for bad in (
        replace(r, run_id=uuid4()),
        replace(r, input_sha256="a" * 64),
        replace(r, schema_version="0"),
        replace(r, normal=0),
        replace(r, attack=True),
        replace(r, rows=r.rows[1:]),
        replace(r, rows=r.rows[::-1]),
        replace(r, rows=(r.rows[1], *r.rows[1:])),
        *(
            replace(r, model=replace(r.model, **kw))
            for kw in [
                dict(threshold=0.5),
                dict(threshold=True),
                dict(model_id="other"),
                dict(version=uuid4()),
                dict(family="rf"),
            ]
        ),
        *(
            replace(r, rows=(replace(r.rows[0], **kw), *r.rows[1:]))
            for kw in [
                dict(row_key=None),
                dict(score=0.95),
                dict(score=np.nan),
                dict(decision=0),
            ]
        ),
    ):
        with pytest.raises(s.EvaluationError):
            engine.evaluate(batch, bad)
    for b in (v.admit_csv(csv_bytes()), replace(batch, _labels=bytes([0] * 5))):
        with pytest.raises(s.EvaluationError):
            engine.evaluate(b, r)
    with pytest.raises(s.EvaluationError):
        s.DetectionEngine(models["dt"], family="dt").evaluate(batch, r)

    def failure(*args):
        raise RuntimeError("private")

    monkeypatch.setattr(metrics, "binary_metrics", failure)
    with pytest.raises(s.EvaluationError) as err:
        engine.evaluate(batch, r)
    assert err.value.__context__ is None and joblib.hash(r) == before


def test_no_new_route():
    with pytest.raises(Rejected, match="release-disabled"):
        artifacts.load_approved(None, None)
    assert len(bundles.source_digest()) == 64
    for module in (s, v, c):
        tree = ast.parse(Path(module.__file__).read_text(encoding="utf-8-sig"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                assert getattr(node.func, "attr", getattr(node.func, "id", "")) not in {
                    "load",
                    "loads",
                    "dump",
                    "dumps",
                    "open",
                    "read_bytes",
                    "write_bytes",
                    "fit",
                    "fit_transform",
                    "import_module",
                    "__import__",
                    "engineering_check",
                    "load_approved",
                }


def test_invalid_batch_before_call(engine, batch, monkeypatch):
    def forbidden(*args):
        pytest.fail("unexpected inference")

    monkeypatch.setattr(Pipeline, "predict_proba", forbidden)
    for bad in (
        batch.predictors,
        replace(batch, schema_version="2"),
        replace(batch, input_sha256="invalid"),
        replace(batch, _labels=bytes([1] * 4)),
        replace(batch, _labels=bytes([2] * 5)),
        replace(batch, _numbers=()),
        replace(batch, _categories=()),
        replace(batch, _labels=None),
        replace(batch, row_keys=tuple(range(v.MAX_ROWS + 1))),
    ):
        with pytest.raises(v.InputError):
            engine.predict(bad)


def test_evaluation_counts_cannot_drift(engine, batch, monkeypatch):
    fixed_scores(monkeypatch, [0.9, 0.8, 0.4, 0.3, 0.1])
    result = engine.predict(batch)
    wrong = metrics.Measurement(0.4, metrics.Counts(1, 3, 0, 1), 0.8)
    monkeypatch.setattr(metrics, "binary_metrics", lambda *args: wrong)
    with pytest.raises(s.EvaluationError):
        engine.evaluate(batch, result)
