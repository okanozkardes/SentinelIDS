"""Duplicate-aware development folds. Experimental design and freeze follow later.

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
from numbers import Integral

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

from sentinelids.core.contracts import SCHEMA_VERSION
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
