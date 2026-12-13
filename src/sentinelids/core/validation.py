"""Strict internal validation. Bounded UI admission at TB1 remains future work.

Treat incoming bytes as untrusted. Apply separate application and research
limits before allocating feature arrays. Check encoding, record structure,
duplicate headers, allowed columns, types, ranges and finite values. Reject
malformed or oversized inputs without partial output.

Preserve predictor order, generate row keys and retain the input digest.
Exclude id, attack_cat and label from predictors. Isolate the target. An
invalid optional upload label disables evaluation with a warning when the rest
of the batch is valid. Research requires valid targets.

Return safe failure categories without exposing rows. Never execute content,
fit a transform or accept a caller-selected file path.
"""

import numpy as np
import pandas as pd
from pandas.api.types import is_float_dtype, is_integer_dtype

from .contracts import (
    ATTACK_LABEL,
    CATEGORICAL_COLUMNS,
    NORMAL_LABEL,
    NUMERICAL_COLUMNS,
    PREDICTOR_COLUMNS,
)


class ValidationError(ValueError):
    """Invalid internal predictors, target or row correspondence."""


def is_safe_category(value: object) -> bool:
    """Apply the EDA safety rule without modifying the category."""
    return (
        isinstance(value, str)
        and bool(value.strip())
        and value.isprintable()
        and (value == "-" or not value.lstrip().startswith(("=", "+", "-", "@")))
    )


def validate_predictor_frame(frame: pd.DataFrame) -> pd.DataFrame:
    """Return the original frame after checking typed, ordered model inputs."""
    if (
        not isinstance(frame, pd.DataFrame)
        or frame.empty
        or not all(isinstance(c, str) for c in frame.columns)
        or tuple(frame.columns) != PREDICTOR_COLUMNS
    ):
        raise ValidationError("Expected a nonempty frame with ordered predictors.")
    for name in NUMERICAL_COLUMNS:
        column = frame[name]
        if not (is_integer_dtype(column.dtype) or is_float_dtype(column.dtype)):
            raise ValidationError("Expected real numerical predictors.")
        try:
            with np.errstate(over="raise", invalid="raise"):
                values = column.to_numpy(dtype=np.float64, na_value=np.nan)
        except (ArithmeticError, ValueError, TypeError):
            raise ValidationError("Numerical conversion failed.") from None
        if not np.isfinite(values).all():
            raise ValidationError("Expected finite numerical predictors.")
    for name in CATEGORICAL_COLUMNS:
        if not all(map(is_safe_category, frame[name])):
            raise ValidationError("Invalid categorical predictor.")
    return frame


def validate_binary_target(
    target: pd.Series, *, require_both_classes: bool = True
) -> pd.Series:
    """Accept only nonmissing integer Series, including nullable integer dtypes."""
    if (
        not isinstance(require_both_classes, bool)
        or not isinstance(target, pd.Series)
        or target.empty
        or not is_integer_dtype(target.dtype)
        or target.isna().any()
        or not target.isin((NORMAL_LABEL, ATTACK_LABEL)).all()
        or (require_both_classes and target.nunique() != 2)
    ):
        raise ValidationError(
            "Expected valid integer binary targets and class coverage."
        )
    return target


def validate_alignment(predictors: pd.DataFrame, target: pd.Series) -> None:
    """Require the same unambiguous ordered row keys at supervised boundaries."""
    if not isinstance(predictors, pd.DataFrame) or not isinstance(target, pd.Series):
        raise ValidationError("Expected predictors and a target Series.")
    try:
        valid = (
            not predictors.empty
            and len(predictors) == len(target)
            and predictors.index.is_unique
            and target.index.is_unique
            and not predictors.index.to_frame(index=False).isna().any().any()
            and predictors.index.equals(target.index)
            and predictors.index.dtype == target.index.dtype
        )
    except (ValueError, TypeError):
        valid = False
    if not valid:
        raise ValidationError("Missing, ambiguous or misaligned row keys.")
