"""Grouped development, predeclared configurations and provisional selection.

Record common training-fold membership, seeds, candidate settings and
validation selection rules. Use attack F1 with predeclared tie handling and
report recall and false positive rate. Reject overlapping fold assignments and
prohibited predictors.

Freeze the chosen configurations, feature policy, thresholds, release seed,
sampling rules, metrics, statistical plan and tolerances before final scoring.
Require a complete versioned freeze record and digest. Never use test outcomes
for selection.
"""

import hashlib
import re
from dataclasses import dataclass
from fractions import Fraction
from functools import lru_cache
from math import isfinite
from numbers import Integral
from statistics import mean, stdev

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

from sentinelids.core.contracts import SCHEMA_VERSION, SUPPORTED_MODEL_FAMILIES
from sentinelids.core.metrics import Counts, Measurement, check_probability
from sentinelids.core.validation import (
    validate_alignment,
    validate_binary_target,
    validate_predictor_frame,
)

from .dataset import TrainingDataset

_DIGEST = re.compile(r"[0-9a-f]{64}")


class ProtocolError(ValueError):
    """Invalid development inputs or infeasible fold assignment."""


@dataclass(frozen=True, slots=True, repr=False, eq=False)
class ValidationFold:
    """One-based fold identifier and private zero-based positional indices."""

    fold_id: int
    train_indices: np.ndarray
    validation_indices: np.ndarray


@dataclass(frozen=True, slots=True)
class FoldSummary:
    """Aggregate counts only. Normal counts are rows minus attacks."""

    fold_id: int
    train_rows: int
    validation_rows: int
    train_attacks: int
    validation_attacks: int
    train_groups: int
    validation_groups: int


def _integer(value) -> bool:
    return isinstance(value, Integral) and not isinstance(value, bool)


def _digest(value) -> bool:
    return isinstance(value, str) and _DIGEST.fullmatch(value) is not None


def _inputs(dataset, count):
    if not isinstance(dataset, TrainingDataset):
        raise ProtocolError("Expected a training dataset.")
    X = validate_predictor_frame(dataset.predictors)
    y = validate_binary_target(dataset.target)
    validate_alignment(X, y)
    groups = dataset.group_ids
    if (
        not isinstance(dataset.schema_version, str)
        or dataset.schema_version != SCHEMA_VERSION
        or not _digest(dataset.dataset_sha256)
        or not isinstance(groups, tuple)
        or len(groups) != len(X)
        or not all(map(_digest, groups))
        or not pd.api.types.is_integer_dtype(X.index.dtype)
        or not X.index.equals(pd.RangeIndex(len(X)))
    ):
        raise ProtocolError("Invalid training identity, groups or row order.")
    if not _integer(count) or not 2 <= count <= len(X):
        raise ProtocolError("Invalid fold count.")
    labels = y.to_numpy(dtype=np.int8)
    unique, codes = np.unique(np.asarray(groups, dtype=object), return_inverse=True)
    if len(unique) < count or any(
        np.unique(codes[labels == c]).size < count for c in (0, 1)
    ):
        raise ProtocolError("Insufficient distinct groups for both classes.")
    return labels, codes


def _validate_indices(values, size):
    if (
        not isinstance(values, np.ndarray)
        or values.ndim != 1
        or not 0 < values.size < size
        or values.dtype.kind not in "iu"
        or values.min() < 0
        or values.max() >= size
        or np.unique(values).size != values.size
    ):
        raise ProtocolError("Invalid fold indices.")


def _indices(values, size):
    _validate_indices(values, size)
    # Immutable bytes protect even against re-enabling the array write flag.
    return np.frombuffer(values.astype(np.int64, copy=False).tobytes(), dtype=np.int64)


def _audit(folds, labels, groups):
    size = len(labels)
    assignment = np.zeros(size, dtype=">u8")
    summaries = []
    for number, fold in enumerate(folds, 1):
        if (
            not isinstance(fold, ValidationFold)
            or not _integer(fold.fold_id)
            or fold.fold_id != number
        ):
            raise ProtocolError("Invalid fold sequence.")
        train, valid = fold.train_indices, fold.validation_indices
        _validate_indices(train, size)
        _validate_indices(valid, size)
        if len(train) + len(valid) != size or np.intersect1d(train, valid).size:
            raise ProtocolError("Invalid row partition.")
        if assignment[valid].any():
            raise ProtocolError("Repeated validation membership.")
        assignment[valid] = number
        train_groups = np.unique(groups[train])
        valid_groups = np.unique(groups[valid])
        if np.intersect1d(train_groups, valid_groups, assume_unique=True).size:
            raise ProtocolError("Group crosses a partition boundary.")
        a, b = int(labels[train].sum()), int(labels[valid].sum())
        if not (0 < a < len(train) and 0 < b < len(valid)):
            raise ProtocolError("Each partition must contain both classes.")
        summaries.append(
            FoldSummary(
                number,
                len(train),
                len(valid),
                a,
                b,
                len(train_groups),
                len(valid_groups),
            )
        )
    if not assignment.all():
        raise ProtocolError("Incomplete validation coverage.")
    return tuple(summaries), hashlib.sha256(assignment.tobytes()).hexdigest()


def build_validation_folds(
    dataset: TrainingDataset, *, n_splits: int = 5, random_state: int = 42
) -> tuple[ValidationFold, ...]:
    """Build one shared plan. Stratification is approximate. Never retry seeds."""
    if not _integer(random_state) or not 0 <= random_state < 2**32:
        raise ProtocolError("Invalid development seed.")
    labels, groups = _inputs(dataset, n_splits)
    splitter = StratifiedGroupKFold(
        n_splits=int(n_splits), shuffle=True, random_state=int(random_state)
    )
    try:
        splits = splitter.split(dataset.predictors, labels, groups)
        folds = tuple(
            ValidationFold(
                i, _indices(train, len(labels)), _indices(valid, len(labels))
            )
            for i, (train, valid) in enumerate(splits, 1)
        )
    except (ValueError, ArithmeticError, TypeError, IndexError):
        raise ProtocolError("Unable to create valid grouped folds.") from None
    if len(folds) != n_splits:
        raise ProtocolError("Unexpected fold count.")
    _audit(folds, labels, groups)
    return folds


def summarize_folds(
    dataset: TrainingDataset, folds: tuple[ValidationFold, ...]
) -> tuple[tuple[FoldSummary, ...], str]:
    """Revalidate and return aggregate counts and a positional membership digest.

    SHA-256 covers one unsigned 64-bit big-endian validation fold ID per row
    in source order, with no header or padding. Record dataset SHA separately.
    """
    if not isinstance(folds, tuple):
        raise ProtocolError("Expected a fold tuple.")
    return _audit(folds, *_inputs(dataset, len(folds)))


TRAINING_SHA = "bec7dd5ec88dc2a0ccc7a07879d338395ed7421750f675fd0339e07dfe0648fa"
MEMBERSHIP_SHA = "a9fdd4a21282b839936524f6483a6bcf6fef970e3bb23169c7ed71bd89c5c171"
N_FOLDS = 5
FOLD_SEED = 42


@dataclass(frozen=True, slots=True)
class Candidate:
    code: str
    settings: tuple[tuple[str, object], ...]

    def __post_init__(self):
        if (
            not isinstance(self.code, str)
            or not re.fullmatch("[A-Z]{2}[0-9]{2}", self.code)
            or type(self.settings) is not tuple
            or not self.settings
        ):
            raise ProtocolError("Invalid candidate.")
        keys = set()
        for pair in self.settings:
            if type(pair) is not tuple or len(pair) != 2:
                raise ProtocolError("Expected immutable parameter pairs.")
            k, v = pair
            if (
                type(k) is not str
                or not k.isidentifier()
                or k in keys
                or type(v) not in (int, float, str, bool, type(None))
                or (type(v) is float and not isfinite(v))
            ):
                raise ProtocolError("Invalid candidate setting.")
            if (
                self.code.startswith("LR")
                and k == "alpha"
                and (type(v) is not float or v <= 0)
            ):
                raise ProtocolError("Expected finite positive LR alpha.")
            keys.add(k)


@dataclass(frozen=True, slots=True)
class Development:
    family: str
    candidates: tuple[Candidate, ...]
    thresholds: tuple[float, ...]

    def __post_init__(self):
        if (
            self.family not in SUPPORTED_MODEL_FAMILIES
            or type(self.candidates) is not tuple
            or not self.candidates
            or type(self.thresholds) is not tuple
            or not self.thresholds
        ):
            raise ProtocolError("Invalid development declaration.")
        for i, candidate in enumerate(self.candidates, 1):
            if (
                not isinstance(candidate, Candidate)
                or candidate.code != f"{self.family.upper()}{i:02d}"
            ):
                raise ProtocolError("Expected ordered family candidates.")
        if len({frozenset(c.settings) for c in self.candidates}) != len(
            self.candidates
        ):
            raise ProtocolError("Repeated configuration.")
        if (
            any(type(t) is not float for t in self.thresholds)
            or tuple(sorted({check_probability(t) for t in self.thresholds}))
            != self.thresholds
        ):
            raise ProtocolError("Expected increasing probability thresholds.")


def _lr_candidates():
    grid = [
        (alpha, weight) for weight in (None, "balanced") for alpha in (1.0, 0.1, 10.0)
    ]
    return tuple(
        Candidate(
            f"LR{i:02d}",
            tuple(
                dict(
                    alpha=alpha,
                    class_weight=weight,
                    solver="lbfgs",
                    fit_intercept=True,
                    max_iter=2000,
                    tol=1e-4,
                    random_state=42,
                    warm_start=False,
                ).items()
            ),
        )
        for i, (alpha, weight) in enumerate(grid, 1)
    )


LR = Development("lr", _lr_candidates(), (0.3, 0.4, 0.5, 0.6, 0.7))


# Include all effective parameters, including the pinned categorical API.
def _dt_candidates():
    grid = [
        (depth, weight) for weight in (None, "balanced") for depth in (None, 12, 24)
    ]
    for i, (depth, weight) in enumerate(grid, 1):
        settings = dict(
            criterion="gini",
            splitter="best",
            max_depth=depth,
            min_samples_split=2,
            min_samples_leaf=1,
            min_weight_fraction_leaf=0.0,
            max_features=None,
            random_state=42,
            max_leaf_nodes=None,
            min_impurity_decrease=0.0,
            class_weight=weight,
            ccp_alpha=0.0,
            monotonic_cst=None,
            categorical_features=None,
        )
        yield Candidate(f"DT{i:02d}", tuple(sorted(settings.items())))


DT = Development("dt", tuple(_dt_candidates()), (0.3, 0.4, 0.5, 0.6, 0.7))


def _rf_candidates():
    # Two planned contrasts, no unbounded or post-hoc candidates.
    capacities = ((25, 12), (50, 12), (50, 24))
    grid = [(n, h, w) for w in (None, "balanced") for n, h in capacities]
    for i, (count, depth, weight) in enumerate(grid, 1):
        settings = dict(
            n_estimators=count,
            criterion="gini",
            max_depth=depth,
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
            class_weight=weight,
            ccp_alpha=0.0,
            max_samples=None,
            monotonic_cst=None,
            categorical_features=None,
        )
        yield Candidate(f"RF{i:02d}", tuple(sorted(settings.items())))


RF = Development("rf", tuple(_rf_candidates()), (0.3, 0.4, 0.5, 0.6, 0.7))


def validate_rf_candidate(candidate: Candidate):
    ref = next((c for c in RF.candidates if c.code == candidate.code), None)
    if ref is None or not exact_settings(candidate.settings, ref.settings):
        raise ProtocolError("Unknown RF configuration.")


def exact_settings(actual, expected):
    """Require the canonical pairs and scalar types (True == 1 == 1.0)."""
    return actual == expected and all(
        type(v) is type(w) for (_, v), (_, w) in zip(actual, expected, strict=True)
    )


def validate_dt_candidate(candidate: Candidate):
    ref = next((c for c in DT.candidates if c.code == candidate.code), None)
    if ref is None or not exact_settings(candidate.settings, ref.settings):
        raise ProtocolError("Unknown DT configuration.")


def validate_registration(plan: Development):
    """Generic declarations do not themselves authorize development."""
    fixed = {"lr": LR, "dt": DT, "rf": RF}.get(plan.family)
    if (
        fixed is None
        or plan != fixed
        or any(
            not exact_settings(c.settings, ref.settings)
            for c, ref in zip(plan.candidates, fixed.candidates, strict=True)
        )
    ):
        raise ProtocolError("Unregistered development design.")


@dataclass(frozen=True, slots=True)
class TreeDiagnostics:
    node_count: int
    max_depth: int
    n_leaves: int


def validate_tree(tree: TreeDiagnostics, limit: int | None, train_rows: int):
    """A full binary tree at depth h has h+1 through 2**h leaves."""
    if type(tree) is not TreeDiagnostics:
        raise ProtocolError("Missing tree diagnostics.")
    nodes, depth, leaves = tree.node_count, tree.max_depth, tree.n_leaves
    if (
        any(type(n) is not int for n in (nodes, depth, leaves))
        or not 1 <= leaves <= train_rows
        or nodes != 2 * leaves - 1
        or not (leaves - 1).bit_length() <= depth < leaves
        or (limit is not None and depth > limit)
    ):
        raise ProtocolError("Inconsistent tree diagnostics.")


@dataclass(frozen=True, slots=True)
class ForestDiagnostics:
    """Extrema and sums over the fitted trees of one successful fold."""

    n_estimators: int
    min_nodes: int
    max_nodes: int
    total_nodes: int
    min_depth: int
    max_depth: int
    total_depth: int
    min_leaves: int
    max_leaves: int
    total_leaves: int


def validate_forest(stats: ForestDiagnostics, candidate: Candidate, train_rows: int):
    """Check aggregate feasibility independently of the per-tree fit checks."""
    validate_rf_candidate(candidate)
    params = dict(candidate.settings)
    if type(stats) is not ForestDiagnostics:
        raise ProtocolError("Missing forest diagnostics.")
    n = stats.n_estimators
    if type(n) is not int or n != params["n_estimators"]:
        raise ProtocolError("Unexpected tree count.")
    for key in ("nodes", "depth", "leaves"):
        low, high, total = (
            getattr(stats, f"{prefix}_{key}") for prefix in ("min", "max", "total")
        )
        # Both reported extrema must actually occur, even when equal.
        if (
            any(type(x) is not int for x in (low, high, total))
            or low > high
            or not (n - 1) * low + high <= total <= low + (n - 1) * high
        ):
            raise ProtocolError("Invalid forest range or sum.")
    # Sorted depth and leaf extrema obey the same monotone bounds as a tree.
    for tree in (
        TreeDiagnostics(stats.min_nodes, stats.min_depth, stats.min_leaves),
        TreeDiagnostics(stats.max_nodes, stats.max_depth, stats.max_leaves),
    ):
        validate_tree(tree, params["max_depth"], train_rows)
    # Pair sorted extrema, then bound the remaining trees using their
    # *actual* depth budget. For each h, max(min_leaves, h+1) <= L <= 2**h.
    remaining = n - 2
    depth = stats.total_depth - stats.min_depth - stats.max_depth
    leaves = stats.total_leaves - stats.min_leaves - stats.max_leaves
    if (
        stats.total_nodes != 2 * stats.total_leaves - n
        or leaves < max(remaining * stats.min_leaves, depth + remaining)
        or leaves
        > _max_leaves(
            remaining, stats.min_depth, stats.max_depth, stats.max_leaves, depth
        )
    ):
        raise ProtocolError("Inconsistent forest totals.")


@lru_cache(maxsize=64)
def _max_leaves(count, low, high, cap, budget):
    """Maximize the leaf sum given a bounded depth sum (at most 48 x 24).

    Each entry holds the best sum for one reachable depth budget. Cache
    only scalar inputs and results across reporting checks, never models.
    """
    if budget == count * high:
        return count * cap
    best = {0: 0}
    for i in range(count):
        left = count - i - 1
        updated = {}
        for used, total in best.items():
            first = max(low, budget - used - left * high)
            last = min(high, budget - used - left * low)
            for h in range(first, last + 1):
                updated[used + h] = max(
                    updated.get(used + h, 0), total + min(cap, 1 << h)
                )
        best = updated
    return best[budget]


@dataclass(frozen=True, slots=True)
class Attempt:
    code: str
    fold_id: int
    params: tuple[tuple[str, object], ...]
    fit_seconds: float | None
    score_seconds: float | None
    iterations: int | None
    warnings: tuple[tuple[str, str], ...]
    failure: str | None
    measures: tuple[Measurement, ...]
    tree: TreeDiagnostics | None = None
    forest: ForestDiagnostics | None = None


def validate_design(plan: Development, folds: tuple[FoldSummary, ...]):
    """Reject a modified grid or inconsistent fold support at reporting boundaries."""
    validate_registration(plan)
    if len(folds) != N_FOLDS:
        raise ProtocolError("Unregistered development design.")
    rows = sum(f.validation_rows for f in folds)
    attacks = sum(f.validation_attacks for f in folds)
    groups = sum(f.validation_groups for f in folds)
    for i, f in enumerate(folds, 1):
        if (
            f.fold_id != i
            or not 0 < f.validation_attacks < f.validation_rows
            or not 0 < f.train_attacks < f.train_rows
            or f.train_rows + f.validation_rows != rows
            or f.train_attacks + f.validation_attacks != attacks
            or not 0 < f.train_groups <= f.train_rows
            or not 0 < f.validation_groups <= f.validation_rows
            or f.train_groups + f.validation_groups != groups
        ):
            raise ProtocolError("Inconsistent grouped validation support.")


def validate_attempt(a: Attempt, c: Candidate, fold: FoldSummary, plan: Development):
    """Bind each aggregate to its configured fit and audited validation support."""
    if plan.family == "rf":
        validate_registration(plan)
        validate_rf_candidate(c)
        if (
            not exact_settings(a.params, c.settings)
            or a.iterations is not None
            or a.tree is not None
            or a.failure in ("tree", "iterations", "budget")
            or (a.failure is not None and a.forest is not None)
        ):
            raise ProtocolError("Invalid RF evidence.")
        if a.failure is None:
            validate_forest(a.forest, c, fold.train_rows)
    elif a.forest is not None or a.failure == "forest":
        raise ProtocolError("Unexpected forest diagnostics.")
    if plan.family == "dt":
        validate_registration(plan)
        validate_dt_candidate(c)
        if (
            not exact_settings(a.params, c.settings)
            or a.iterations is not None
            or a.failure in ("iterations", "budget")
            or (a.failure is not None and a.tree is not None)
        ):
            raise ProtocolError("Invalid DT evidence.")
        if a.failure is None:
            validate_tree(a.tree, dict(c.settings)["max_depth"], fold.train_rows)
    elif a.tree is not None or a.failure == "tree":
        raise ProtocolError("Unexpected tree diagnostics.")
    if (
        a.code != c.code
        or type(a.fold_id) is not int
        or a.fold_id != fold.fold_id
        or a.failure
        not in (
            None,
            "tree",
            "forest",
            "construction",
            "fit",
            "iterations",
            "budget",
            "convergence",
            "inference",
            "state",
            "metrics",
            "parameters",
        )
    ):
        raise ProtocolError("Unexpected attempt key or status.")
    for value in (a.fit_seconds, a.score_seconds):
        if value is not None and (
            type(value) is not float or not isfinite(value) or value < 0
        ):
            raise ProtocolError("Invalid elapsed time.")
    if a.iterations is not None and (type(a.iterations) is not int or a.iterations < 0):
        raise ProtocolError("Invalid iteration metadata.")
    if a.failure:
        if a.measures:
            raise ProtocolError("Failed fit supplied results.")
        return
    params = dict(a.params)
    if (
        len(params) != len(a.params)
        or (
            plan.family == "lr"
            and (params.get("l1_ratio") != 0.0 or params.get("C") != "deprecated")
        )
        or a.fit_seconds is None
        or a.score_seconds is None
        or any(
            k not in params or type(params[k]) is not type(v) or params[k] != v
            for k, v in c.settings
        )
        or any(cat == "ConvergenceWarning" for cat, _ in a.warnings)
        or (
            plan.family == "lr"
            and (a.iterations is None or a.iterations >= params["max_iter"])
        )
        or tuple(m.threshold for m in a.measures) != plan.thresholds
    ):
        raise ProtocolError("Incomplete or failed attempt.")
    prev_tp, prev_fp = (
        fold.validation_attacks,
        fold.validation_rows - fold.validation_attacks,
    )
    for m in a.measures:
        n = m.counts
        if (
            n.tp + n.fn != fold.validation_attacks
            or n.fp + n.tn != fold.validation_rows - fold.validation_attacks
            or n.tp > prev_tp
            or n.fp > prev_fp
            or m.roc_auc is None
            or m.roc_auc != a.measures[0].roc_auc
        ):
            raise ProtocolError("Inconsistent validation evidence.")
        prev_tp, prev_fp = n.tp, n.fp


def _dispersion(values):
    valid = [v for v in values if v is not None]
    result = {
        "defined_folds": len(valid),
        "mean": mean(valid) if valid else None,
        "sample_sd": stdev(valid) if len(valid) > 1 else None,
    }
    if len(valid) < 2:
        result["reason"] = "no_defined_folds" if not valid else "one_defined_fold"
    return result


def _rank(counts: Counts, threshold: float, order: int):
    ratios = counts.ratios()
    cut = Fraction(str(threshold))
    return (
        ratios["f1"],
        -ratios["fpr"],
        ratios["recall"],
        -abs(cut - Fraction(1, 2)),
        -order,
        -cut,
    )


def select(
    plan: Development, folds: tuple[FoldSummary, ...], attempts: tuple[Attempt, ...]
):
    """Select within one family. Never rank partial or failed development runs."""
    validate_design(plan, folds)
    if len(attempts) != len(plan.candidates) * N_FOLDS:
        raise ProtocolError("Incomplete validation design.")
    indexed = {(a.code, a.fold_id): a for a in attempts}
    if len(indexed) != len(attempts):
        raise ProtocolError("Duplicate attempt.")
    for c in plan.candidates:
        for f in folds:
            a = indexed.get((c.code, f.fold_id))
            if a is None or a.failure is not None:
                raise ProtocolError("Missing or failed fit.")
            validate_attempt(a, c, f, plan)
            if a.params != indexed[c.code, 1].params:
                raise ProtocolError("Parameter drift.")
    summaries = []
    ranks = []
    for order, c in enumerate(plan.candidates):
        for i, t in enumerate(plan.thresholds):
            ms = [indexed[c.code, f.fold_id].measures[i] for f in folds]
            totals = {
                key: sum(getattr(m.counts, key) for m in ms)
                for key in ("tp", "tn", "fp", "fn")
            }
            counts = Counts(**totals)
            pooled = {
                k: float(v) if v is not None else None
                for k, v in counts.ratios().items()
            }
            reasons = {k: "zero_denominator" for k, v in pooled.items() if v is None}
            by_fold = [m.values() for m in ms]
            dispersion = {
                k: _dispersion([row[k] for row in by_fold]) for k in by_fold[0]
            }
            summaries.append(
                dict(
                    code=c.code,
                    threshold=t,
                    counts=totals,
                    pooled=pooled,
                    undefined=reasons,
                    fold_statistics=dispersion,
                )
            )
            ranks.append(_rank(counts, t, order))
    return summaries, summaries[max(range(len(ranks)), key=ranks.__getitem__)]
