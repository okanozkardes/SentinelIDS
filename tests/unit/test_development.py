"""Block 16 synthetic evaluation, estimator capability and exact selection."""

import warnings
from dataclasses import FrozenInstanceError, replace

import joblib
import numpy as np
import pytest
from scipy.sparse import csr_matrix
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from threadpoolctl import threadpool_info

from sentinelids.core.metrics import Counts, Measurement
from sentinelids.research import protocol as p
from sentinelids.research import training as t


def test_declaration_and_api():
    with pytest.raises(FrozenInstanceError):
        p.LR.candidates[0].code = "LR08"
    assert p.LR.thresholds == (0.3, 0.4, 0.5, 0.6, 0.7)
    params = t.registered_parameters(t.LR_FAMILY)
    assert list(params) == [f"LR0{i}" for i in range(1, 7)]
    for i, items in enumerate(params.values()):
        assert dict(items) == dict(
            C="deprecated",
            alpha=(1.0, 0.1, 10.0)[i % 3],
            class_weight=None if i < 3 else "balanced",
            dual="deprecated",
            fit_intercept=True,
            intercept_scaling="deprecated",
            l1_ratio=0.0,
            max_iter=2000,
            random_state=42,
            solver="lbfgs",
            tol=0.0001,
            verbose=0,
            warm_start=False,
        )


def test_migrated_fixture_l2_semantics():
    # At the optimum of this symmetric CSR problem, alpha*w = 2/(1+exp(w)).
    x = csr_matrix([[-1.0], [1.0]])
    model = LogisticRegression(alpha=1 / 0.3, solver="lbfgs", tol=1e-12).fit(
        x, np.array([0, 1])
    )
    w = model.coef_[0, 0]
    assert model.l1_ratio == 0 and model.C == "deprecated"
    assert w > 0 and abs(model.intercept_[0]) < 1e-9
    assert w / 0.3 == pytest.approx(2 / (1 + np.exp(w)), abs=1e-7)


@pytest.mark.parametrize("case", ["old", "signature", "l1", "drift", "wrong_family"])
def test_fail_closed_capability(monkeypatch, case):
    reg = t.LR_FAMILY
    if case == "old":
        monkeypatch.setattr(t.sklearn, "__version__", "1.8.0")
    elif case == "signature":
        monkeypatch.setattr(t, "LogisticRegression", lambda **kw: None)
    elif case == "l1":
        reg = replace(
            reg, factory=lambda c: LogisticRegression(**dict(c.settings), l1_ratio=1.0)
        )
    elif case == "drift":
        reg = replace(reg, plan=replace(p.LR, thresholds=(0.5,)))
    else:
        reg = replace(reg, factory=lambda c: object())
    with pytest.raises(p.ProtocolError):
        t.registered_parameters(reg)


@pytest.mark.parametrize(
    "bad", [(), [0.5], (0.3, 0.3), (0.5, 0.3), (-0.1,), (np.nan,), (True,)]
)
def test_invalid_plan(bad):
    with pytest.raises(ValueError):
        replace(p.LR, thresholds=bad)


@pytest.mark.parametrize(
    "settings",
    [
        [],
        (),
        (("alpha", np.inf),),
        (("alpha", []),),
        (("x", 1), ("x", 2)),
        (("alpha",),),
    ],
)
def test_invalid_settings(settings):
    with pytest.raises(p.ProtocolError):
        p.Candidate("LR01", settings)


def test_invalid_candidate_order():
    for candidates in (p.LR.candidates[::-1], (), (p.LR.candidates[0],) * 2):
        with pytest.raises(p.ProtocolError):
            replace(p.LR, candidates=candidates)


@pytest.mark.parametrize(
    "classes", [[0], [1, 1], [0, 2], ["0", "1"], [False, True], [0.0, 1.0], [[0, 1]]]
)
def test_invalid_axis(classes):
    with pytest.raises(ValueError):
        t.attack_scores(np.asarray(classes), np.array([[0.5, 0.5]]), 1)


@pytest.mark.parametrize(
    "probs",
    [
        [0.5, 0.5],
        [[0.8, 0.4]],
        [[0.3, np.nan]],
        [[np.inf, 0.0]],
        [[-0.1, 1.1]],
        [[0.0, 1.0], [1.0, 0.0]],
        [[1.0, 0.0, 0.0]],
    ],
)
def test_invalid_proba(probs):
    with pytest.raises(ValueError):
        t.attack_scores(np.array([0, 1]), np.array(probs), 1)


def test_reverse_axis():
    scores = t.attack_scores(np.array([1, 0]), np.array([[0.9, 0.1], [0.1, 0.9]]), 2)
    np.testing.assert_array_equal(scores, [0.9, 0.1])


def _run(d, folds):
    h = p.summarize_folds(d, folds)[1]
    return tuple(t.evaluate_folds(d, folds, t.LR_FAMILY, membership_sha256=h))


def test_independent_fits_once_and_frozen_validation(monkeypatch, development):
    d = development
    # Nonconstant signal, rare categories and some conflicting groups.
    d.target.iloc[::6] = 1
    state = joblib.hash(d)
    folds = p.build_validation_folds(d)
    fits = []
    predictions = []
    fit, predict = Pipeline.fit, Pipeline.predict_proba
    original = t.LogisticRegression.fit

    def spy_fit(self, x, y, *args, **kwargs):
        assert (
            isinstance(x, csr_matrix)
            and x.dtype == np.float64
            and x.has_canonical_format
        )
        assert not hasattr(self, "coef_")
        return original(self, x, y, *args, **kwargs)

    def train(self, x, y):
        assert all(info["num_threads"] == 1 for info in threadpool_info())
        indices = folds[len(fits) % 5].train_indices
        assert x.equals(d.predictors.iloc[indices]) and y.equals(d.target.iloc[indices])
        assert not hasattr(self[0], "transformer_")
        fits.append(self)
        return fit(self, x, y)

    def score(self, x):
        assert self is fits[-1]
        assert x.equals(
            d.predictors.iloc[folds[len(predictions) % 5].validation_indices]
        )
        before = joblib.hash(self)
        proba = predict(self, x)
        assert joblib.hash(self) == before
        predictions.append(self)
        return proba

    monkeypatch.setattr(Pipeline, "fit", train)
    monkeypatch.setattr(Pipeline, "predict_proba", score)
    monkeypatch.setattr(t.LogisticRegression, "fit", spy_fit)
    a, b = _run(d, folds), _run(d, folds)
    assert len(fits) == len(predictions) == 60 and all(
        x.failure is None for x in (*a, *b)
    )
    assert (
        len({id(pipe[0]) for pipe in fits}) == len({id(pipe[1]) for pipe in fits}) == 60
    )
    assert [x.measures for x in a] == [x.measures for x in b]
    assert joblib.hash(d) == state and all(len(x.measures) == 5 for x in a)
    assert p.select(p.LR, p.summarize_folds(d, folds)[0], a) == p.select(
        p.LR, p.summarize_folds(d, folds)[0], b
    )


@pytest.mark.parametrize(
    "mode",
    ["fit", "convergence", "budget", "iterations", "state", "inference", "warning"],
)
def test_attempt_failures_and_redaction(monkeypatch, mode, development):
    fit, predict = Pipeline.fit, Pipeline.predict_proba

    def train(self, x, y):
        if mode == "fit":
            raise RuntimeError("SECRET")
        fit(self, x, y)
        if mode in ("warning", "convergence"):
            warnings.warn(
                "SECRET", ConvergenceWarning if mode == "convergence" else UserWarning
            )
        if mode == "budget":
            self[1].n_iter_[0] = 2000
        if mode == "iterations":
            del self[1].n_iter_
        return self

    def score(self, x):
        if mode == "inference":
            raise ValueError("SECRET")
        assert mode not in ("convergence", "budget", "iterations", "fit")
        if mode == "state":
            self[1].coef_[0, 0] = 0.1
        return predict(self, x)

    monkeypatch.setattr(Pipeline, "fit", train)
    monkeypatch.setattr(Pipeline, "predict_proba", score)
    folds = p.build_validation_folds(development)
    it = t.evaluate_folds(
        development,
        folds,
        t.LR_FAMILY,
        membership_sha256=p.summarize_folds(development, folds)[1],
    )
    try:
        a = next(it)
    finally:
        it.close()
    assert "SECRET" not in repr(a)
    if mode == "warning":
        assert (
            a.failure is None
            and a.warnings[0][0] == "UserWarning"
            and len(a.measures) == 5
        )
    else:
        assert a.failure == mode and a.measures == ()


def test_wrong_membership_no_fit(monkeypatch, development):
    folds = p.build_validation_folds(development)
    monkeypatch.setattr(Pipeline, "fit", lambda *args: pytest.fail("fit"))
    with pytest.raises(p.ProtocolError):
        tuple(
            t.evaluate_folds(
                development, folds, t.LR_FAMILY, membership_sha256="0" * 64
            )
        )


@pytest.fixture
def evidence(development):
    folds = p.build_validation_folds(development)
    ss = p.summarize_folds(development, folds)[0]
    params = t.registered_parameters(t.LR_FAMILY)
    attempts = []
    for c in p.LR.candidates:
        for f in ss:
            tp = f.validation_attacks
            counts = Counts(tp, f.validation_rows - tp, 0, 0)
            ms = tuple(Measurement(t, counts, 1.0) for t in p.LR.thresholds)
            attempts.append(
                p.Attempt(c.code, f.fold_id, params[c.code], 0.1, 0.2, 3, (), None, ms)
            )
    return ss, tuple(attempts)


def test_exact_tie_order_and_completeness(evidence):
    ss, rows = evidence
    all_rows, choice = p.select(p.LR, ss, rows[::-1])
    assert len(all_rows) == 30 and (choice["code"], choice["threshold"]) == (
        "LR01",
        0.5,
    )
    assert choice["counts"] == dict(tp=12, tn=12, fp=0, fn=0)
    assert choice["fold_statistics"]["roc_auc"] == dict(
        defined_folds=5, mean=1.0, sample_sd=0.0
    )
    assert "roc_auc" not in choice["pooled"]
    c = Counts(1, 1, 0, 1)
    assert p._rank(c, 0.4, 0) > p._rank(c, 0.6, 0)
    assert p._rank(c, 0.6, 0) > p._rank(c, 0.4, 1)
    assert p._rank(c, 0.5, 1) > p._rank(c, 0.4, 0)
    assert p._rank(c, 0.3, 1) > p._rank(Counts(2, 0, 2, 0), 0.5, 0)
    assert p._rank(Counts(0, 1, 0, 1), 0.3, 1) > p._rank(Counts(0, 0, 1, 1), 0.5, 0)
    n = 10**18
    assert p._rank(Counts(n, 1, 0, 1), 0.3, 1) > p._rank(Counts(n - 1, 1, 0, 2), 0.5, 0)


def test_pooled_vs_mean_sample_sd(evidence):
    ss, rows = evidence
    a = rows[0]
    n = a.measures[0].counts
    ms = tuple(Measurement(t, Counts(0, n.tn, 0, n.tp), 0.5) for t in p.LR.thresholds)
    all_rows, choice = p.select(p.LR, ss, (replace(a, measures=ms), *rows[1:]))
    s = all_rows[0]
    assert s["pooled"]["f1"] == 2 * (12 - n.tp) / (24 - n.tp)
    assert s["fold_statistics"]["f1"] == pytest.approx(
        dict(defined_folds=5, mean=0.8, sample_sd=0.2**0.5)
    )
    assert s["fold_statistics"]["precision"]["defined_folds"] == 4
    assert choice["code"] == "LR02"


@pytest.mark.parametrize(
    "case",
    [
        "missing",
        "duplicate",
        "failure",
        "threshold",
        "repeated_cut",
        "counts",
        "auc",
        "wrong_code",
        "iterations",
        "time",
        "params",
        "convergence",
    ],
)
def test_invalid_evidence(evidence, case):
    ss, rows = evidence
    a = rows[0]
    m = a.measures
    bad = {"missing": rows[1:], "duplicate": (rows[1], *rows[1:])}
    changes = dict(
        failure=dict(failure="fit"),
        threshold=dict(measures=m[:-1]),
        repeated_cut=dict(measures=(m[1], *m[1:])),
        counts=dict(measures=(replace(m[0], counts=Counts(1, 1, 0, 0)), *m[1:])),
        auc=dict(measures=(replace(m[0], roc_auc=0.9), *m[1:])),
        wrong_code=dict(code="LR09"),
        iterations=dict(iterations=2000),
        time=dict(score_seconds=np.nan),
        params=dict(params=()),
        convergence=dict(warnings=(("ConvergenceWarning", "message"),)),
    )
    if case in changes:
        bad[case] = (replace(a, **changes[case]), *rows[1:])
    with pytest.raises(p.ProtocolError):
        p.select(p.LR, ss, bad[case])


@pytest.mark.parametrize("alpha", [True, 0.0, -1.0, np.nan, "1"])
def test_invalid_alpha(alpha):
    with pytest.raises(p.ProtocolError):
        p.Candidate("LR01", (("alpha", alpha),))


def test_reduced_grid_cannot_win(evidence):
    ss, rows = evidence
    with pytest.raises(p.ProtocolError):
        p.select(replace(p.LR, candidates=p.LR.candidates[:1]), ss, rows[:5])
    with pytest.raises(p.ProtocolError):
        p.select(p.LR, (replace(ss[0], train_rows=10), *ss[1:]), rows)


def test_exact_recall_tie_and_undefined_statistics():
    # Same F1 and FPR, different supports to exercise the third comparator alone.
    assert p._rank(Counts(1, 1, 1, 0), 0.4, 1) > p._rank(Counts(2, 1, 1, 1), 0.5, 0)
    assert p._dispersion([None, 1.0, None]) == dict(
        mean=1.0, sample_sd=None, defined_folds=1, reason="one_defined_fold"
    )


def test_thread_gate(monkeypatch, development):
    monkeypatch.setattr(t, "threadpool_info", lambda: [{"num_threads": 2}])
    monkeypatch.setattr(Pipeline, "fit", lambda *a: pytest.fail("unexpected fit"))
    with pytest.raises(p.ProtocolError):
        _run(development, p.build_validation_folds(development))
