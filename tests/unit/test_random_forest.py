"""Block 18. Pinned estimators, synthetic rows and aggregate evidence only."""

import inspect
import warnings
import weakref
from dataclasses import FrozenInstanceError, asdict, replace

import joblib
import numpy as np
import pytest
from scipy.sparse import csr_matrix
from sklearn.ensemble import RandomForestClassifier
from sklearn.exceptions import ConvergenceWarning
from sklearn.pipeline import Pipeline

from sentinelids.core.contracts import CATEGORICAL_COLUMNS, NUMERICAL_COLUMNS
from sentinelids.core.metrics import Counts, Measurement
from sentinelids.research import cli, results
from sentinelids.research import protocol as p
from sentinelids.research import training as t


def test_probe_and_grid():
    with pytest.raises(FrozenInstanceError):
        p.RF.candidates[0].code = "RF99"
    assert p.RF.thresholds == (0.3, 0.4, 0.5, 0.6, 0.7)
    params = t.registered_parameters(t.RF_FAMILY)
    assert list(params) == [f"RF0{i}" for i in range(1, 7)]
    for i, c in enumerate(p.RF.candidates):
        expected = dict(
            n_estimators=(25, 50, 50)[i % 3],
            criterion="gini",
            max_depth=(12, 12, 24)[i % 3],
            min_samples_split=2,
            min_samples_leaf=1,
            min_weight_fraction_leaf=0.0,
            max_features="sqrt",
            max_leaf_nodes=None,
            min_impurity_decrease=0.0,
            bootstrap=True,
            oob_score=False,
            n_jobs=1,
            random_state=42,
            verbose=0,
            warm_start=False,
            class_weight=None if i < 3 else "balanced",
            ccp_alpha=0.0,
            max_samples=None,
            monotonic_cst=None,
            categorical_features=None,
        )
        model = t.RF_FAMILY.factory(c)
        assert type(model) is RandomForestClassifier
        assert model.get_params() == expected
        assert c.settings == params[c.code]
        assert p.exact_settings(c.settings, tuple(sorted(expected.items())))
    assert (
        cli._preflight(t.RF_FAMILY)["baseline"]
        == "0b0ab84a8dde622bad0749c0efc6ee11075e91df"
    )


@pytest.mark.parametrize(
    "change",
    [
        {"n_jobs": True},
        {"n_jobs": -1},
        {"n_estimators": 25.0},
        {"random_state": 43},
        {"max_depth": None},
        {"bootstrap": 1},
        {"class_weight": "balanced_subsample"},
        {"warm_start": True},
        {"extra": None},
        {},
    ],
)
def test_settings_rejected(change):
    c, *rest = p.RF.candidates
    params = dict(c.settings) | change
    if not change:
        del params["categorical_features"]
    altered = replace(c, settings=tuple(sorted(params.items())))
    with pytest.raises(p.ProtocolError):
        t.RF_FAMILY.factory(altered)
    plan = replace(p.RF, candidates=(altered, *rest))
    with pytest.raises(p.ProtocolError):
        t.registered_parameters(replace(t.RF_FAMILY, plan=plan))
    with pytest.raises(p.ProtocolError, match="Unregistered"):
        p.select(plan, (), ())


@pytest.mark.parametrize(
    "case",
    [
        "version",
        "kind",
        "order",
        "default",
        "signature",
        "factory",
        "subclass",
        "extra",
        "missing",
        "type",
        "reduced",
        "thresholds",
    ],
)
def test_strict_registration(case, monkeypatch):
    reg = t.RF_FAMILY
    if case == "version":
        monkeypatch.setattr(t.sklearn, "__version__", "1.9.0")
    elif case in ("kind", "default", "signature", "order"):
        sig = inspect.signature(RandomForestClassifier)
        params = list(sig.parameters.values())
        if case == "kind":
            params[0] = params[0].replace(kind=inspect.Parameter.KEYWORD_ONLY)
        elif case == "order":
            params[-2:] = params[-2:][::-1]
        elif case == "default":
            params[0] = params[0].replace(default=100.0)
        else:
            params.pop()
        monkeypatch.setattr(
            RandomForestClassifier,
            "__signature__",
            sig.replace(parameters=params),
            raising=False,
        )
    elif case == "factory":
        reg = replace(reg, factory=lambda c: pytest.fail("unregistered factory"))
    elif case == "subclass":

        class Wrong(RandomForestClassifier):
            pass

        monkeypatch.setattr(t, "RandomForestClassifier", Wrong)
    elif case == "reduced":
        reg = replace(reg, plan=replace(p.RF, candidates=p.RF.candidates[:-1]))
    elif case == "thresholds":
        reg = replace(reg, plan=replace(p.RF, thresholds=(0.5,)))
    else:
        original = RandomForestClassifier.get_params

        def drift(self, deep=True):
            params = original(self, deep=deep)
            if case == "extra":
                params["extra"] = None
            elif case == "missing":
                del params["monotonic_cst"]
            else:
                params["ccp_alpha"] = 0
            return params

        monkeypatch.setattr(RandomForestClassifier, "get_params", drift)
    with pytest.raises(p.ProtocolError):
        t.registered_parameters(reg)


def test_repeated_sequential_grouped_fits(development, monkeypatch):
    d = development
    d.target.iloc[::6] = 1
    folds = p.build_validation_folds(d)
    summaries, digest = p.summarize_folds(d, folds)
    original = joblib.hash(d)
    live, predicted, diagnostics = [], [], []
    train, score, fit = Pipeline.fit, Pipeline.predict_proba, RandomForestClassifier.fit

    def on_fit(self, x, y):
        assert all(ref() is None for ref in live)
        assert all(pool["num_threads"] == 1 for pool in t.threadpool_info())
        idx = folds[len(predicted) % 5].train_indices
        assert x.equals(d.predictors.iloc[idx]) and y.equals(d.target.iloc[idx])
        assert self[0].model_family == "rf" and not hasattr(self[0], "mapping_")
        assert self[1].n_jobs == 1 and not hasattr(self[1], "estimators_")
        live[:] = [weakref.ref(obj) for obj in (self, self[0], self[1])]
        return train(self, x, y)

    def on_transform(self, x, y, *args, **kw):
        assert isinstance(x, csr_matrix) and x.has_canonical_format
        assert x.dtype == np.float64 and np.isfinite(x.data).all()
        np.testing.assert_array_equal(
            x[:, :39].toarray(),
            d.predictors.loc[y.index, list(NUMERICAL_COLUMNS)].to_numpy(),
        )
        return fit(self, x, y, *args, **kw)

    def on_score(self, x):
        fold = folds[len(predicted) % 5]
        assert live[0]() is self and x.equals(
            d.predictors.iloc[fold.validation_indices]
        )
        training = d.predictors.iloc[fold.train_indices]
        assert set(training.proto).isdisjoint(x.proto)
        assert {d.group_ids[i] for i in x.index}.isdisjoint(
            d.group_ids[i] for i in training.index
        )
        mapping = self[0].get_feature_mapping()
        assert self[1].n_features_in_ == len(mapping)
        for name in CATEGORICAL_COLUMNS:
            assert [f.category for f in mapping if f.raw_feature == name] == sorted(
                training[name].unique()
            )
        trees = self[1].estimators_
        live.extend(weakref.ref(tree) for tree in trees)
        fields = {"n_estimators": len(trees)}
        for key, attr in (
            ("nodes", "node_count"),
            ("depth", "max_depth"),
            ("leaves", "n_leaves"),
        ):
            values = [getattr(tree.tree_, attr) for tree in trees]
            for prefix, fn in (("min", min), ("max", max), ("total", sum)):
                fields[f"{prefix}_{key}"] = fn(values)
        diagnostics.append(fields)
        before = joblib.hash(self)
        probs = score(self, x)
        assert joblib.hash(self) == before
        predicted.append(probs.copy())
        return probs

    monkeypatch.setattr(Pipeline, "fit", on_fit)
    monkeypatch.setattr(Pipeline, "predict_proba", on_score)
    monkeypatch.setattr(RandomForestClassifier, "fit", on_transform)
    runs = []
    for _ in range(2):
        rows = tuple(t.evaluate_folds(d, folds, t.RF_FAMILY, membership_sha256=digest))
        assert all(a.failure is None and a.tree is a.iterations is None for a in rows)
        assert len(rows) == 30 and sum(len(a.measures) for a in rows) == 150
        assert sum(a.forest.n_estimators for a in rows) == 1250
        assert all(ref() is None for ref in live)
        runs.append(rows)
    assert len(predicted) == 60
    for first, second in zip(predicted[:30], predicted[30:], strict=True):
        np.testing.assert_array_equal(first, second)
    assert [asdict(a.forest) for run in runs for a in run] == diagnostics
    assert [(a.forest, a.measures) for a in runs[0]] == [
        (a.forest, a.measures) for a in runs[1]
    ]
    assert p.select(p.RF, summaries, runs[0]) == p.select(p.RF, summaries, runs[1])
    assert joblib.hash(d) == original


@pytest.mark.parametrize("case", ["membership", "order", "threads"])
def test_no_fit_on_plan_failure(case, development, monkeypatch):
    folds = p.build_validation_folds(development)
    digest = p.summarize_folds(development, folds)[1]
    if case == "membership":
        digest = "0" * 64
    elif case == "order":
        folds = (
            replace(folds[0], validation_indices=folds[0].validation_indices[::-1]),
            *folds[1:],
        )
    else:
        monkeypatch.setattr(t, "threadpool_info", lambda: [{"num_threads": 2}])
    monkeypatch.setattr(Pipeline, "fit", lambda *a: pytest.fail("fit"))
    with pytest.raises(p.ProtocolError):
        tuple(
            t.evaluate_folds(development, folds, t.RF_FAMILY, membership_sha256=digest)
        )


@pytest.mark.parametrize(
    "case,stage",
    [
        ("missing", "forest"),
        ("duplicate", "forest"),
        ("foreign", "forest"),
        ("depth", "forest"),
        ("leaves", "forest"),
        ("invalid", "forest"),
        ("params", "parameters"),
        ("width", "state"),
        ("tree_width", "state"),
        ("axis", "inference"),
        ("nan", "inference"),
        ("sum", "inference"),
        ("bounds", "inference"),
        ("state", "state"),
        ("convergence", "convergence"),
        ("reversed", None),
    ],
)
def test_attempt_guards(case, stage, development, monkeypatch):
    train, predict = Pipeline.fit, Pipeline.predict_proba

    def fit(self, x, y):
        train(self, x, y)
        trees = self[1].estimators_
        if case == "missing":
            trees.pop()
        elif case == "duplicate":
            trees[-1] = trees[0]
        elif case == "foreign":
            trees[-1] = object()
        elif case == "depth":
            trees[-1].get_depth = lambda: True
        elif case == "leaves":
            trees[-1].get_n_leaves = lambda: 0
        elif case == "invalid":
            del trees[-1].tree_
        elif case == "params":
            self[1].n_jobs = True
        elif case == "tree_width":
            trees[-1].n_features_in_ += 1
        elif case == "width":
            self[1].n_features_in_ += 1
        elif case == "convergence":
            warnings.warn("PRIVATE", ConvergenceWarning)
        elif case == "reversed":
            self[1].classes_ = np.array([1, 0])
        return self

    def score(self, x):
        if case == "reversed":
            return np.tile([0.7, 0.3], (len(x), 1))
        values = predict(self, x)
        if case == "axis":
            self[1].classes_ = np.array([1, 1])
        elif case == "nan":
            values[0, 0] = np.nan
        elif case == "bounds":
            values[0] = [-0.1, 1.1]
        elif case == "sum":
            values[0] = 0.0
        elif case == "state":
            self[1].estimators_[0].random_state = -1
        return values

    monkeypatch.setattr(Pipeline, "fit", fit)
    monkeypatch.setattr(Pipeline, "predict_proba", score)
    c = p.RF.candidates[0]
    a = t._attempt(
        development,
        p.build_validation_folds(development)[0],
        t.RF_FAMILY,
        c,
        c.settings,
    )
    assert a.failure == stage and a.tree is a.iterations is None
    if stage:
        assert a.forest is None and not a.measures and "PRIVATE" not in repr(a)
    else:
        assert len(a.measures) == 5
        assert all(m.counts.tn == m.counts.fn == 0 for m in a.measures)


@pytest.fixture
def tied(development):
    ss = p.summarize_folds(development, p.build_validation_folds(development))[0]
    rows = []
    for c in p.RF.candidates:
        n = dict(c.settings)["n_estimators"]
        forest = p.ForestDiagnostics(n, 1, 7, 3 * n + 2, 0, 2, n, 1, 4, 2 * n + 1)
        for fold in ss:
            tp = fold.validation_attacks
            counts = Counts(tp, fold.validation_rows - tp, 0, 0)
            ms = tuple(Measurement(cut, counts, 1.0) for cut in p.RF.thresholds)
            rows.append(
                p.Attempt(
                    c.code,
                    fold.fold_id,
                    c.settings,
                    0.1,
                    0.2,
                    None,
                    (),
                    None,
                    ms,
                    forest=forest,
                )
            )
    return ss, tuple(rows)


def test_tied_selection(tied):
    ss, rows = tied
    summaries, choice = p.select(p.RF, ss, rows[::-1])
    assert (
        len(summaries) == 30 and choice["code"] == "RF01" and choice["threshold"] == 0.5
    )
    assert choice["counts"] == dict(tp=12, tn=12, fp=0, fn=0)
    assert choice["fold_statistics"]["roc_auc"] == dict(
        mean=1, sample_sd=0, defined_folds=5
    )
    for invalid in (
        rows[:-1],
        (rows[1], *rows[1:]),
        (replace(rows[0], failure="forest", forest=None, measures=()), *rows[1:]),
    ):
        with pytest.raises(p.ProtocolError):
            p.select(p.RF, ss, invalid)


@pytest.mark.parametrize(
    "changes",
    [
        dict(n_estimators=24),
        dict(n_estimators=25.0),
        dict(min_nodes=True),
        dict(total_depth=25.0),
        dict(min_depth=-1),
        dict(max_depth=13),
        dict(max_nodes=6),
        dict(total_nodes=75),
        dict(min_leaves=0),
        dict(max_leaves=5),
        dict(total_depth=49),
        dict(total_leaves=98, total_nodes=171),
        dict(total_depth=2),
        dict(min_depth=1),
        dict(total_leaves=26, total_nodes=27),
    ],
)
def test_reject_inconsistent_aggregate(changes, tied):
    ss, rows = tied
    bad = replace(rows[0], forest=replace(rows[0].forest, **changes))
    with pytest.raises(p.ProtocolError):
        p.select(p.RF, ss, (bad, *rows[1:]))


@pytest.mark.parametrize(
    "changes",
    [
        dict(tree=p.TreeDiagnostics(1, 0, 1)),
        dict(forest=None),
        dict(forest=(1, 2, 3)),
        dict(iterations=0),
        dict(failure="fit", measures=()),
        dict(failure="tree", forest=None, measures=()),
        dict(failure="iterations", forest=None, measures=()),
        dict(params=()),
    ],
)
def test_invalid_attempt_metadata(changes, tied):
    ss, rows = tied
    with pytest.raises(p.ProtocolError):
        p.validate_attempt(replace(rows[0], **changes), p.RF.candidates[0], ss[0], p.RF)


@pytest.mark.parametrize("plan", [p.LR, p.DT])
def test_legacy_record_and_rejection(plan, tied):
    ss, rows = tied
    c = plan.candidates[0]
    params = t.registered_parameters(
        {"lr": t.LR_FAMILY, "dt": t.DT_FAMILY}[plan.family]
    )[c.code]
    tree = p.TreeDiagnostics(3, 1, 2) if plan == p.DT else None
    a = p.Attempt(
        c.code,
        1,
        params,
        0.1,
        0.2,
        None if tree else 2,
        (),
        None,
        rows[0].measures,
        tree,
    )
    p.validate_attempt(a, c, ss[0], plan)
    record = results._record(a, ss[0])
    assert "forest" not in record and ("tree" in record) == bool(tree)
    for bad in (
        replace(a, forest=rows[0].forest),
        replace(a, failure="forest", measures=(), tree=None),
    ):
        with pytest.raises(p.ProtocolError):
            p.validate_attempt(bad, c, ss[0], plan)


def test_depth_budget_bound_against_enumeration():
    from itertools import product

    for low, high, cap in ((0, 0, 1), (0, 4, 12), (2, 5, 7)):
        best = {}
        for depths in product(range(low, high + 1), repeat=4):
            leaves = sum(min(1 << h, cap) for h in depths)
            total = sum(depths)
            best[total] = max(best.get(total, 0), leaves)
        for budget, optimum in best.items():
            assert p._max_leaves(4, low, high, cap, budget) == optimum


def test_root_only_and_depth_cap():
    c = p.RF.candidates[0]
    p.validate_forest(p.ForestDiagnostics(25, 1, 1, 25, 0, 0, 0, 1, 1, 25), c, 12)
    stats = p.ForestDiagnostics(25, 27, 27, 675, 13, 13, 325, 14, 14, 350)
    with pytest.raises(p.ProtocolError):
        p.validate_forest(stats, c, 100)
