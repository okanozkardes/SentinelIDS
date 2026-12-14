"""Sequential training-fold development. No release fitting or test input."""

import inspect
import warnings
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from numbers import Integral
from time import perf_counter

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.base import clone
from sklearn.ensemble import RandomForestClassifier
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeClassifier
from threadpoolctl import threadpool_info, threadpool_limits

from sentinelids.core.metrics import evaluate_thresholds
from sentinelids.core.preprocessing import SentinelPreprocessor, validate_model_family

from .dataset import TrainingDataset
from .protocol import (
    DT,
    LR,
    N_FOLDS,
    RF,
    Attempt,
    Candidate,
    Development,
    ForestDiagnostics,
    ProtocolError,
    TreeDiagnostics,
    ValidationFold,
    exact_settings,
    summarize_folds,
    validate_dt_candidate,
    validate_forest,
    validate_registration,
    validate_rf_candidate,
    validate_tree,
)

_CLASSIFIERS = {
    "lr": LogisticRegression,
    "dt": DecisionTreeClassifier,
    "rf": RandomForestClassifier,
}


def build_preprocessor(model_family: str) -> SentinelPreprocessor:
    """Return a new, validated, unfitted preprocessing profile."""
    validate_model_family(model_family)
    return SentinelPreprocessor(model_family)


def build_model_pipeline(model_family: str, classifier) -> Pipeline:
    """Preserve constructor settings only. Accept the three declared estimator classes."""
    preprocessor = build_preprocessor(model_family)
    if type(classifier) is not _CLASSIFIERS[model_family]:
        raise ValueError("Classifier does not match the requested model family.")
    return Pipeline([("preprocessor", preprocessor), ("classifier", clone(classifier))])


@dataclass(frozen=True, slots=True)
class Registration:
    """Internal, code-owned family declaration and independent estimator factory."""

    plan: Development
    factory: Callable[[Candidate], object]


def _lr_factory(candidate):
    return LogisticRegression(**dict(candidate.settings))


def _dt_factory(candidate):
    validate_dt_candidate(candidate)
    return DecisionTreeClassifier(**dict(candidate.settings))


def _rf_factory(candidate):
    validate_rf_candidate(candidate)
    return RandomForestClassifier(**dict(candidate.settings))


RF_FAMILY = Registration(RF, _rf_factory)
# Independent constructor contract, in the order of the local API probe.
_RF_DEFAULTS = dict(
    n_estimators=100,
    criterion="gini",
    max_depth=None,
    min_samples_split=2,
    min_samples_leaf=1,
    min_weight_fraction_leaf=0.0,
    max_features="sqrt",
    max_leaf_nodes=None,
    min_impurity_decrease=0.0,
    bootstrap=True,
    oob_score=False,
    n_jobs=None,
    random_state=None,
    verbose=0,
    warm_start=False,
    class_weight=None,
    ccp_alpha=0.0,
    max_samples=None,
    monotonic_cst=None,
    categorical_features=None,
)
DT_FAMILY = Registration(DT, _dt_factory)
# The unweighted unrestricted candidate overrides only the constructor seed.
_DT_DEFAULTS = dict(DT.candidates[0].settings) | {"random_state": None}
LR_FAMILY = Registration(LR, _lr_factory)
_LR_DEFAULTS = dict(
    alpha=1.0,
    C="deprecated",
    l1_ratio=0.0,
    dual="deprecated",
    tol=1e-4,
    fit_intercept=True,
    intercept_scaling="deprecated",
    class_weight=None,
    random_state=None,
    solver="auto",
    max_iter=100,
    verbose=0,
    warm_start=False,
)


def registered_parameters(registration: Registration):
    """Fail before scoring if the supplied probe and installed API diverge."""
    plan = registration.plan
    validate_registration(plan)
    if plan.family == "dt":
        if registration.factory is not _dt_factory:
            raise ProtocolError("Unregistered DT factory.")
        estimator, expected = DecisionTreeClassifier, _DT_DEFAULTS
    elif plan.family == "rf":
        if registration.factory is not _rf_factory:
            raise ProtocolError("Unregistered RF factory.")
        estimator, expected = RandomForestClassifier, _RF_DEFAULTS
    else:
        estimator, expected = LogisticRegression, _LR_DEFAULTS
    signature = inspect.signature(estimator).parameters
    defaults = {k: v.default for k, v in signature.items()}
    if (
        sklearn.__version__ != "1.10.0"
        or defaults != expected
        or (plan.family == "rf" and tuple(signature) != tuple(expected))
        or any(type(v) is not type(expected[k]) for k, v in defaults.items())
        or any(
            p.kind
            != (
                inspect.Parameter.POSITIONAL_OR_KEYWORD
                if plan.family == "rf" and k == "n_estimators"
                else inspect.Parameter.KEYWORD_ONLY
            )
            for k, p in signature.items()
        )
    ):
        raise ProtocolError("Unsupported estimator API.")
    result = {}
    for c in plan.candidates:
        model = registration.factory(c)
        if type(model) is not _CLASSIFIERS[plan.family]:
            raise ProtocolError("Invalid registered estimator.")
        params = model.get_params(deep=False)
        settings = dict(c.settings)
        if (
            not settings.items() <= params.items()
            or any(type(params[k]) is not type(v) for k, v in settings.items())
            or params.get("n_jobs") not in (None, 1)
            or params != (expected | settings)
        ):
            raise ProtocolError("Unsupported estimator parameters.")
        result[c.code] = tuple(sorted(params.items()))
    return result


def attack_scores(classes, probabilities, rows: int) -> np.ndarray:
    if (
        not isinstance(classes, np.ndarray)
        or classes.shape != (2,)
        or classes.dtype.kind not in "iu"
        or set(classes.tolist()) != {0, 1}
        or np.ma.isMaskedArray(classes)
    ):
        raise ValueError("Invalid fitted binary classes.")
    p = probabilities
    if (
        type(rows) is not int
        or rows <= 0
        or not isinstance(p, np.ndarray)
        or np.ma.isMaskedArray(p)
        or p.shape != (rows, 2)
        or p.dtype.kind != "f"
        or not np.isfinite(p).all()
        or (p < 0).any()
        or (p > 1).any()
        or not np.allclose(p.sum(axis=1), 1.0, rtol=0, atol=1e-12)
    ):
        raise ValueError("Invalid validation probabilities.")
    return p[:, classes.tolist().index(1)]


# Never log arbitrary estimator messages, which can interpolate private values.
WARNING_TEXT = {
    "ConvergenceWarning": "Optimizer reported failure to converge.",
    "RuntimeWarning": "Numerical runtime warning.",
    "FutureWarning": "Future API change reported.",
    "DeprecationWarning": "Deprecated behavior reported.",
    "UserWarning": "Estimator or transformer warning.",
    "Warning": "Other warning. Original text withheld.",
}


def _safe_warning(item):
    cls = item.category
    if issubclass(cls, ConvergenceWarning):
        name = "ConvergenceWarning"
    else:
        name = cls.__name__ if cls.__name__ in WARNING_TEXT else "Warning"
    return name, WARNING_TEXT[name]


def _tree_diagnostics(model, limit, train_rows):
    tree = model.tree_
    nodes, depth, leaves = tree.node_count, tree.max_depth, tree.n_leaves
    reported_depth, reported_leaves = model.get_depth(), model.get_n_leaves()
    values = (nodes, depth, leaves, reported_depth, reported_leaves)
    if (
        any(not isinstance(v, Integral) or isinstance(v, bool) for v in values)
        or depth != reported_depth
        or leaves != reported_leaves
    ):
        raise ProtocolError("Invalid fitted tree metadata.")
    stats = TreeDiagnostics(int(nodes), int(depth), int(leaves))
    validate_tree(stats, limit, train_rows)
    return stats


def _forest_diagnostics(model, candidate, train_rows):
    fitted = model.estimators_
    params = dict(candidate.settings)
    if (
        len(fitted) != params["n_estimators"]
        or len({id(tree) for tree in fitted}) != len(fitted)
        or any(type(tree) is not DecisionTreeClassifier for tree in fitted)
    ):
        raise ProtocolError("Invalid fitted forest members.")
    trees = [
        _tree_diagnostics(tree, params["max_depth"], train_rows) for tree in fitted
    ]
    nodes = [tree.node_count for tree in trees]
    depths = [tree.max_depth for tree in trees]
    leaves = [tree.n_leaves for tree in trees]
    stats = ForestDiagnostics(
        len(trees),
        min(nodes),
        max(nodes),
        sum(nodes),
        min(depths),
        max(depths),
        sum(depths),
        min(leaves),
        max(leaves),
        sum(leaves),
    )
    validate_forest(stats, candidate, train_rows)
    return stats


def _attempt(d, fold, registration, c, expected):
    family = registration.plan.family
    fit_time = score_time = iterations = tree = forest = None
    measures = ()
    failure = None
    stage = "construction"
    # Record every occurrence, including repeated warnings. Report only safe text.
    with warnings.catch_warnings(record=True, action="always") as captured:
        try:
            pipe = build_model_pipeline(family, registration.factory(c))
            model = pipe.named_steps["classifier"]
            stage = "parameters"
            if not exact_settings(
                tuple(sorted(model.get_params(deep=False).items())), expected
            ):
                raise ProtocolError("Factory drift.")
            stage = "fit"
            train = fold.train_indices
            valid = fold.validation_indices
            x, y = d.predictors.iloc[train], d.target.iloc[train]
            start = perf_counter()
            try:
                pipe.fit(x, y)
            finally:
                fit_time = perf_counter() - start
            del x, y
            if family == "lr":
                stage = "iterations"
                n = model.n_iter_
                if (
                    not isinstance(n, np.ndarray)
                    or n.shape != (1,)
                    or n.dtype.kind not in "iu"
                    or n[0] < 0
                ):
                    raise ProtocolError("Missing binary iteration evidence.")
                iterations = int(n[0])
                if iterations >= model.max_iter:
                    failure = "budget"
            elif family in ("dt", "rf"):
                stage = "parameters"
                if not exact_settings(
                    tuple(sorted(model.get_params(deep=False).items())), expected
                ):
                    raise ProtocolError("Fitted parameter drift.")
                if family == "dt":
                    stage = "tree"
                    tree = _tree_diagnostics(
                        model, dict(expected)["max_depth"], len(train)
                    )
                else:
                    stage = "forest"
                    forest = _forest_diagnostics(model, c, len(train))
            if not failure and not any(
                issubclass(w.category, ConvergenceWarning) for w in captured
            ):
                stage = "state"
                width = len(pipe[0].get_feature_mapping())
                if width != model.n_features_in_ or (
                    family == "rf"
                    and any(
                        not isinstance(est.n_features_in_, Integral)
                        or isinstance(est.n_features_in_, bool)
                        or est.n_features_in_ != width
                        for est in (model, *model.estimators_)
                    )
                ):
                    raise ProtocolError("Feature mapping mismatch.")
                before = joblib.hash(pipe)
                stage = "inference"
                batch = d.predictors.iloc[valid]
                start = perf_counter()
                try:
                    probabilities = pipe.predict_proba(batch)
                finally:
                    score_time = perf_counter() - start
                scores = attack_scores(model.classes_, probabilities, len(batch))
                stage = "state"
                if joblib.hash(pipe) != before:
                    raise ProtocolError("Validation changed fitted state.")
                stage = "metrics"
                measures = evaluate_thresholds(
                    d.target.iloc[valid],
                    pd.Series(scores, index=batch.index),
                    registration.plan.thresholds,
                )
        except Exception:
            # Each failure has a stage. Do not retain the exception or any private arrays.
            failure = stage
    notices = tuple(map(_safe_warning, captured))
    if any(name == "ConvergenceWarning" for name, _ in notices):
        failure = "convergence"
    return Attempt(
        c.code,
        fold.fold_id,
        expected,
        fit_time,
        score_time,
        iterations,
        notices,
        failure,
        () if failure else measures,
        tree=None if failure else tree,
        forest=None if failure else forest,
    )


def evaluate_folds(
    dataset: TrainingDataset,
    folds: tuple[ValidationFold, ...],
    registration: Registration,
    *,
    membership_sha256: str,
) -> Iterator[Attempt]:
    """Re-audit the supplied plan. Yield one aggregate per independent attempt."""
    if (
        len(folds) != N_FOLDS
        or summarize_folds(dataset, folds)[1] != membership_sha256
        or any(
            np.any(idx[1:] <= idx[:-1])
            for f in folds
            for idx in (f.train_indices, f.validation_indices)
        )
    ):
        raise ProtocolError("Development membership or order mismatch.")
    params = registered_parameters(registration)
    with threadpool_limits(limits=1):
        if any(pool["num_threads"] != 1 for pool in threadpool_info()):
            raise ProtocolError("Thread limit was not applied.")
        for c in registration.plan.candidates:
            for fold in folds:
                yield _attempt(dataset, fold, registration, c, params[c.code])
