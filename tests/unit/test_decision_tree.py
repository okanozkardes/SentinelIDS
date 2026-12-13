"""Synthetic DT admission, grouped pipeline behavior and evidence checks."""

import inspect
from dataclasses import FrozenInstanceError, replace

import joblib
import numpy as np
import pytest
from scipy.sparse import csr_matrix
from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeClassifier

from sentinelids.core.contracts import CATEGORICAL_COLUMNS, NUMERICAL_COLUMNS
from sentinelids.core.metrics import Counts, Measurement
from sentinelids.research import protocol as p
from sentinelids.research import training as t


def test_dt_declaration_and_effective_parameters():
    with pytest.raises(FrozenInstanceError):
        p.DT.candidates[0].settings = ()
    assert p.DT.thresholds == (0.3, 0.4, 0.5, 0.6, 0.7)
    registered = t.registered_parameters(t.DT_FAMILY)
    assert list(registered) == [f"DT{i:02d}" for i in range(1, 7)]
    for i, c in enumerate(p.DT.candidates):
        expected = dict(
            criterion="gini",
            splitter="best",
            max_depth=(None, 12, 24)[i % 3],
            min_samples_split=2,
            min_samples_leaf=1,
            min_weight_fraction_leaf=0.0,
            max_features=None,
            random_state=42,
            max_leaf_nodes=None,
            min_impurity_decrease=0.0,
            class_weight=None if i < 3 else "balanced",
            ccp_alpha=0.0,
            monotonic_cst=None,
            categorical_features=None,
        )
        model = t.DT_FAMILY.factory(c)
        assert type(model) is DecisionTreeClassifier
        assert model.get_params() == expected == dict(registered[c.code])
        assert registered[c.code] == c.settings


@pytest.mark.parametrize(
    "case",
    ["reduced", "extra", "cut", "missing_key", "extra_key", "bool", "seed", "order"],
)
def test_dt_drift_blocked_at_all_boundaries(case, development):
    c, *others = p.DT.candidates
    params = dict(c.settings)
    if case == "order":
        with pytest.raises(p.ProtocolError):
            replace(p.DT, candidates=p.DT.candidates[::-1])
        return
    if case == "reduced":
        bad = replace(p.DT, candidates=(c,))
    elif case == "extra":
        extra = replace(c, code="DT07", settings=(*c.settings, ("extra", 1)))
        bad = replace(p.DT, candidates=(*p.DT.candidates, extra))
    elif case == "cut":
        bad = replace(p.DT, thresholds=(0.5,))
    else:
        if case == "missing_key":
            del params["categorical_features"]
        elif case == "extra_key":
            params["extra"] = 0
        elif case == "bool":
            params["min_samples_leaf"] = True
        else:
            params["random_state"] = 4
        changed = replace(c, settings=tuple(sorted(params.items())))
        with pytest.raises(p.ProtocolError):
            t.DT_FAMILY.factory(changed)
        bad = replace(p.DT, candidates=(changed, *others))
    ss = p.summarize_folds(development, p.build_validation_folds(development))[0]
    with pytest.raises(p.ProtocolError):
        t.registered_parameters(replace(t.DT_FAMILY, plan=bad))
    with pytest.raises(p.ProtocolError):
        p.validate_design(bad, ss)
    with pytest.raises(p.ProtocolError, match="Unregistered"):
        p.select(bad, ss, ())


@pytest.mark.parametrize(
    "case",
    ["version", "signature", "factory", "wrong_type", "extra", "missing", "type", "rf"],
)
def test_dt_production_gates(monkeypatch, case):
    reg = t.DT_FAMILY
    if case == "version":
        monkeypatch.setattr(t.sklearn, "__version__", "1.9.0")
    elif case == "signature":
        signature = inspect.signature(DecisionTreeClassifier)
        params = [
            v for k, v in signature.parameters.items() if k != "categorical_features"
        ]
        monkeypatch.setattr(
            DecisionTreeClassifier,
            "__signature__",
            signature.replace(parameters=params),
            raising=False,
        )
    elif case == "factory":
        reg = replace(reg, factory=lambda c: pytest.fail("unauthorized factory"))
    elif case == "wrong_type":

        class Wrong(DecisionTreeClassifier):
            pass

        monkeypatch.setattr(t, "DecisionTreeClassifier", Wrong)
    elif case == "rf":
        plan = p.Development("rf", (p.Candidate("RF01", (("n_jobs", 1),)),), (0.5,))
        reg = t.Registration(plan, lambda c: pytest.fail("RF factory"))
    else:
        original = DecisionTreeClassifier.get_params

        def drift(self, deep=True):
            values = original(self, deep=deep)
            if case == "extra":
                values["extra"] = None
            elif case == "missing":
                del values["monotonic_cst"]
            else:
                values["ccp_alpha"] = 0
            return values

        monkeypatch.setattr(DecisionTreeClassifier, "get_params", drift)
    with pytest.raises(p.ProtocolError):
        t.registered_parameters(reg)


def test_dt_independent_grouped_fits_and_repeatability(development, monkeypatch):
    d = development
    d.target.iloc[::6] = 1
    folds = p.build_validation_folds(d)
    ss, digest = p.summarize_folds(d, folds)
    original = joblib.hash(d)
    pipes, predictions = [], []
    fit, predict = Pipeline.fit, Pipeline.predict_proba
    dt_fit = DecisionTreeClassifier.fit

    def train(self, x, y):
        assert len(pipes) == len(predictions)
        assert all(pool["num_threads"] == 1 for pool in t.threadpool_info())
        fold = folds[len(pipes) % 5]
        assert x.equals(d.predictors.iloc[fold.train_indices])
        assert y.equals(d.target.iloc[fold.train_indices])
        assert not hasattr(self[0], "transformer_") and not hasattr(self[1], "tree_")
        pipes.append(self)
        return fit(self, x, y)

    def check_csr(self, x, y, *args, **kwargs):
        assert isinstance(x, csr_matrix) and x.has_canonical_format
        assert x.dtype == np.float64 and np.isfinite(x.data).all()
        np.testing.assert_array_equal(
            x[:, :39].toarray(),
            d.predictors.loc[y.index, list(NUMERICAL_COLUMNS)].to_numpy(),
        )
        return dt_fit(self, x, y, *args, **kwargs)

    def score(self, x):
        fold = folds[len(predictions) % 5]
        train = d.predictors.iloc[fold.train_indices]
        assert self is pipes[-1] and x.equals(
            d.predictors.iloc[fold.validation_indices]
        )
        assert {d.group_ids[i] for i in x.index}.isdisjoint(
            d.group_ids[i] for i in train.index
        )
        mapping = self[0].get_feature_mapping()
        assert len(mapping) == self[1].n_features_in_
        for name in CATEGORICAL_COLUMNS:
            assert [r.category for r in mapping if r.raw_feature == name] == sorted(
                train[name].unique()
            )
        assert set(train.proto).isdisjoint(x.proto)
        before = joblib.hash(self)
        scores = predict(self, x)
        assert joblib.hash(self) == before
        predictions.append(scores.copy())
        return scores

    monkeypatch.setattr(Pipeline, "fit", train)
    monkeypatch.setattr(Pipeline, "predict_proba", score)
    monkeypatch.setattr(DecisionTreeClassifier, "fit", check_csr)
    runs = []
    for _ in range(2):
        rows = tuple(t.evaluate_folds(d, folds, t.DT_FAMILY, membership_sha256=digest))
        assert len(rows) == 30 and all(
            a.failure is None and a.iterations is None for a in rows
        )
        assert sum(len(a.measures) for a in rows) == 150
        runs.append(rows)
    assert len(predictions) == len(pipes) == 60
    for step in (0, 1):
        assert len({id(pipe[step]) for pipe in pipes}) == 60
    for pipe, a in zip(pipes, runs[0] + runs[1], strict=True):
        model = pipe[1]
        assert a.tree == p.TreeDiagnostics(
            model.tree_.node_count, model.get_depth(), int(model.get_n_leaves())
        )
        assert a.tree.node_count == 2 * a.tree.n_leaves - 1
    for a, b in zip(predictions[:30], predictions[30:], strict=True):
        np.testing.assert_array_equal(a, b)
    assert any(r.tree.max_depth > 0 for r in runs[0])
    assert [(r.tree, r.measures) for r in runs[0]] == [
        (r.tree, r.measures) for r in runs[1]
    ]
    assert p.select(p.DT, ss, runs[0]) == p.select(p.DT, ss, runs[1])
    assert joblib.hash(d) == original


@pytest.mark.parametrize("case", ["membership", "threads", "order"])
def test_dt_no_fit_on_invalid_plan_or_pools(case, development, monkeypatch):
    folds = p.build_validation_folds(development)
    digest = p.summarize_folds(development, folds)[1]
    if case == "membership":
        digest = "0" * 64
    elif case == "order":
        folds = (
            replace(folds[0], train_indices=folds[0].train_indices[::-1]),
            *folds[1:],
        )
    else:
        monkeypatch.setattr(t, "threadpool_info", lambda: [{"num_threads": 2}])
    monkeypatch.setattr(Pipeline, "fit", lambda *a: pytest.fail("unexpected fit"))
    with pytest.raises(p.ProtocolError):
        tuple(
            t.evaluate_folds(development, folds, t.DT_FAMILY, membership_sha256=digest)
        )


@pytest.mark.parametrize(
    "case,stage",
    [
        ("depth", "tree"),
        ("leaves", "tree"),
        ("float", "tree"),
        ("missing", "tree"),
        ("parameters", "parameters"),
        ("axis", "inference"),
        ("infinite", "inference"),
        ("sum", "inference"),
        ("mutation", "state"),
        ("overflow", "fit"),
    ],
)
def test_dt_invalid_fitted_evidence(case, stage, monkeypatch, development):
    fold = p.build_validation_folds(development)[0]
    if case == "overflow":
        development.predictors.loc[fold.train_indices[0], "dur"] = 1e100
    fit, predict = Pipeline.fit, Pipeline.predict_proba

    def train(self, x, y):
        fit(self, x, y)
        if case == "missing":
            del self[1].tree_
        if case == "parameters":
            self[1].min_samples_leaf = True
        return self

    def infer(self, x):
        values = predict(self, x)
        if case == "mutation":
            self[1].random_state = 0
        if case == "axis":
            self[1].classes_ = np.array([0, 0])
        if case == "infinite":
            values[0, 0] = np.inf
        if case == "sum":
            values[0] = 0.0
        return values

    if case == "depth":
        monkeypatch.setattr(
            DecisionTreeClassifier, "get_depth", lambda self: self.tree_.max_depth + 1
        )
    if case in ("leaves", "float"):
        monkeypatch.setattr(
            DecisionTreeClassifier,
            "get_n_leaves",
            lambda self: float(self.tree_.n_leaves) if case == "float" else 0,
        )
    monkeypatch.setattr(Pipeline, "fit", train)
    monkeypatch.setattr(Pipeline, "predict_proba", infer)
    c = p.DT.candidates[0]
    row = t._attempt(development, fold, t.DT_FAMILY, c, c.settings)
    assert row.failure == stage and row.measures == () and row.tree is None


@pytest.fixture
def discrete(development):
    ss = p.summarize_folds(development, p.build_validation_folds(development))[0]
    rows = []
    for c in p.DT.candidates:
        for f in ss:
            tp = f.validation_attacks
            counts = Counts(tp, f.validation_rows - tp, 0, 0)
            measures = tuple(Measurement(t, counts, 1.0) for t in p.DT.thresholds)
            rows.append(
                p.Attempt(
                    c.code,
                    f.fold_id,
                    c.settings,
                    0.1,
                    0.2,
                    None,
                    (),
                    None,
                    measures,
                    p.TreeDiagnostics(3, 1, 2),
                )
            )
    return ss, tuple(rows)


def test_dt_discrete_ties_and_pooled_counts(discrete):
    ss, rows = discrete
    comparisons, choice = p.select(p.DT, ss, rows[::-1])
    assert [(r["code"], r["threshold"]) for r in comparisons] == [
        (c.code, t) for c in p.DT.candidates for t in p.DT.thresholds
    ]
    assert choice["code"] == "DT01" and choice["threshold"] == 0.5
    assert choice["counts"] == dict(tp=12, tn=12, fp=0, fn=0)
    assert choice["pooled"] == dict(
        accuracy=1, precision=1, recall=1, f1=1, fpr=0, fnr=0
    )
    assert choice["fold_statistics"]["roc_auc"] == dict(
        mean=1, sample_sd=0, defined_folds=5
    )


@pytest.mark.parametrize(
    "tree",
    [
        None,
        "untyped",
        (1, 0, 0),
        (2, 1, 2),
        (3, -1, 2),
        (3, 2, 2),
        (7, 1, 4),
        (3, True, 2),
        (3, 1, 2.0),
        (27, 13, 14),
        (63, 5, 32),
    ],
)
def test_dt_malformed_aggregate_never_selected(discrete, tree):
    ss, rows = discrete
    if tree == "untyped":
        tree = (3, 1, 2)
    elif tree is not None:
        tree = p.TreeDiagnostics(*tree)
    # DT02 permits at most depth 12.
    bad = replace(rows[5], tree=tree)
    with pytest.raises(p.ProtocolError):
        p.select(p.DT, ss, (*rows[:5], bad, *rows[6:]))


@pytest.mark.parametrize(
    "case", ["missing", "duplicate", "failed", "iterations", "params", "extra", "cut"]
)
def test_dt_incomplete_evidence_never_selected(discrete, case):
    ss, rows = discrete
    a = rows[0]
    changes = dict(
        failed=dict(failure="tree", measures=(), tree=None),
        iterations=dict(iterations=0),
        params=dict(params=a.params[1:]),
        extra=dict(params=(*a.params, ("other", 1))),
        cut=dict(measures=a.measures[:-1]),
    )
    if case == "missing":
        rows = rows[1:]
    elif case == "duplicate":
        rows = (rows[1], *rows[1:])
    else:
        rows = (replace(a, **changes[case]), *rows[1:])
    with pytest.raises(p.ProtocolError):
        p.select(p.DT, ss, rows)


def test_dt_read_positive_class_from_fitted_order(development, monkeypatch):
    fold = p.build_validation_folds(development)[0]
    c = p.DT.candidates[0]

    def reversed_axis(self, x):
        return np.tile([0.7, 0.3], (len(x), 1))

    original = Pipeline.fit

    def train(self, x, y):
        original(self, x, y)
        self[1].classes_ = np.array([1, 0])
        return self

    monkeypatch.setattr(Pipeline, "fit", train)
    monkeypatch.setattr(Pipeline, "predict_proba", reversed_axis)
    a = t._attempt(development, fold, t.DT_FAMILY, c, c.settings)
    assert a.failure is None and len(a.measures) == 5
    assert all(m.counts.tn == m.counts.fn == 0 for m in a.measures)
