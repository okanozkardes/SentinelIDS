"""Aligned binary evaluation. Attack is positive. All scores remain unrounded."""

from dataclasses import dataclass
from fractions import Fraction
from math import isfinite
from numbers import Real

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score


def check_probability(value):
    if (
        not isinstance(value, Real)
        or isinstance(value, bool)
        or not isfinite(value)
        or not 0 <= value <= 1
    ):
        raise ValueError("Expected a finite probability in [0, 1].")
    return float(value)


@dataclass(frozen=True, slots=True)
class Counts:
    tp: int
    tn: int
    fp: int
    fn: int

    def __post_init__(self):
        values = (self.tp, self.tn, self.fp, self.fn)
        if any(type(n) is not int or n < 0 for n in values) or not sum(values):
            raise ValueError("Invalid binary counts.")

    def ratios(self):
        """Exact fractions for selection. None always means zero denominator."""
        tp, tn, fp, fn = self.tp, self.tn, self.fp, self.fn

        def ratio(a, b):
            return Fraction(a, b) if b else None

        return dict(
            accuracy=ratio(tp + tn, tp + tn + fp + fn),
            precision=ratio(tp, tp + fp),
            recall=ratio(tp, tp + fn),
            f1=ratio(2 * tp, 2 * tp + fp + fn),
            fpr=ratio(fp, fp + tn),
            fnr=ratio(fn, fn + tp),
        )


@dataclass(frozen=True, slots=True)
class Measurement:
    threshold: float
    counts: Counts
    roc_auc: float | None

    def __post_init__(self):
        check_probability(self.threshold)
        c = self.counts
        both = (c.tp + c.fn) > 0 and (c.tn + c.fp) > 0
        if both:
            check_probability(self.roc_auc)
        elif self.roc_auc is not None:
            raise ValueError("Single-class ROC-AUC is undefined.")

    def values(self):
        return {
            k: float(v) if v is not None else None
            for k, v in self.counts.ratios().items()
        } | {"roc_auc": self.roc_auc}

    def reasons(self):
        return {
            k: "single_class" if k == "roc_auc" else "zero_denominator"
            for k, v in self.values().items()
            if v is None
        }


def _vector(values, kinds):
    if isinstance(values, pd.Series):
        if (
            not values.index.is_unique
            or values.index.to_frame(index=False).isna().any().any()
            or values.isna().any()
        ):
            raise ValueError("Missing values or ambiguous keys.")
        values = values.to_numpy()
    if (
        not isinstance(values, np.ndarray)
        or np.ma.isMaskedArray(values)
        or values.ndim != 1
        or not values.size
        or values.dtype.kind not in kinds
    ):
        raise ValueError("Invalid binary evaluation vector.")
    return values


def evaluate_thresholds(target, scores, thresholds) -> tuple[Measurement, ...]:
    """Accept two positional arrays or two identically keyed Series."""
    if isinstance(target, pd.Series) != isinstance(scores, pd.Series):
        raise ValueError("Cannot infer mixed positional and indexed alignment.")
    if isinstance(target, pd.Series) and (
        not target.index.equals(scores.index)
        or target.index.dtype != scores.index.dtype
    ):
        raise ValueError("Mismatched evaluation keys.")
    y = _vector(target, "iu")
    s = _vector(scores, "iuf")
    if (
        len(y) != len(s)
        or not np.isin(y, (0, 1)).all()
        or not np.isfinite(s).all()
        or (s < 0).any()
        or (s > 1).any()
    ):
        raise ValueError("Expected aligned binary labels and finite probabilities.")
    cuts = tuple(map(check_probability, thresholds))
    if not cuts or len(set(cuts)) != len(cuts):
        raise ValueError("Expected distinct thresholds.")
    positive = y == 1
    attacks = int(positive.sum())
    normal = len(y) - attacks
    auc = float(roc_auc_score(y, s)) if attacks and normal else None
    out = []
    # Compare float32 inputs in at least float64 to avoid rounding the cutoff.
    s = s.astype(np.result_type(s.dtype, np.float64), copy=False)
    for threshold in cuts:
        decision = s >= threshold
        tp = int(np.count_nonzero(positive & decision))
        fp = int(np.count_nonzero(decision)) - tp
        out.append(
            Measurement(threshold, Counts(tp, normal - fp, fp, attacks - tp), auc)
        )
    return tuple(out)


def binary_metrics(target, scores, threshold=0.5) -> Measurement:
    return evaluate_thresholds(target, scores, (threshold,))[0]
