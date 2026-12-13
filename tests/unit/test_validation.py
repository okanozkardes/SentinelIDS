"""Strict typed inputs, no mutation or unsafe error details."""

import numpy as np
import pandas as pd
import pytest

from sentinelids.core.validation import (
    ValidationError,
    validate_alignment,
    validate_binary_target,
    validate_predictor_frame,
)


@pytest.mark.parametrize(
    "change",
    [
        lambda x: x.iloc[0:0],
        lambda x: x.drop(columns="dur"),
        lambda x: x.iloc[:, ::-1],
        lambda x: x.assign(label=0),
        lambda x: x.assign(id=3),
        lambda x: x.assign(attack_cat="Normal"),
        lambda x: x.rename(columns={"dur": "proto"}),
        lambda x: x.to_numpy(),
        lambda x: x.rename(columns={"dur": pd.NA}),
    ],
)
def test_strict_schema(development, change):
    with pytest.raises(ValidationError):
        validate_predictor_frame(change(development.predictors))


@pytest.mark.parametrize(
    "value",
    [
        True,
        1 + 0j,
        "1",
        "SECRET",
        np.nan,
        np.inf,
        -np.inf,
        None,
        pd.NA,
        pd.Timestamp("2026-01-01"),
        pd.Timedelta(1),
        10**100,
    ],
)
def test_invalid_numbers(development, value):
    with pytest.raises(ValidationError) as exc:
        validate_predictor_frame(development.predictors.assign(dur=value))
    assert "SECRET" not in str(exc.value)


@pytest.mark.parametrize(
    "value",
    [
        "",
        "  ",
        "\t",
        "a\nb",
        "hidden\u200b",
        "@SECRET",
        "  =SECRET",
        " +SECRET",
        " -",
        "-SECRET",
        None,
        pd.NA,
        np.nan,
        123,
        False,
    ],
)
def test_invalid_categories(development, value):
    with pytest.raises(ValidationError) as exc:
        validate_predictor_frame(development.predictors.assign(proto=value))
    assert "SECRET" not in str(exc.value)


def test_valid_extremes_and_identity(development):
    x = development.predictors.assign(
        proto=" ü_Unseen_1 ", dur=-1e300, rate=0, state="NA"
    )
    before = x.copy(deep=True)
    assert validate_predictor_frame(x) is x
    assert "-" in x.service.values
    pd.testing.assert_frame_equal(x, before)


@pytest.mark.parametrize(
    "bad",
    [
        [1, 0],
        None,
        pd.Series([], dtype=int),
        pd.Series([True, False]),
        pd.Series([0.0, 1.0]),
        pd.Series([0, 1, 2]),
        pd.Series([0, -1]),
        pd.Series(["0", "1"]),
        pd.Series([0, 1, None], dtype="Int64"),
        pd.Series([0, 1], dtype=object),
    ],
)
def test_strict_targets(bad):
    with pytest.raises(ValidationError):
        validate_binary_target(bad, require_both_classes=False)


def test_single_class_requires_explicit_opt_in():
    y = pd.Series([1, 1], dtype="Int64")
    with pytest.raises(ValidationError):
        validate_binary_target(y)
    assert validate_binary_target(y, require_both_classes=False) is y
    with pytest.raises(ValidationError):
        validate_binary_target(y, require_both_classes=None)


def test_alignment(development):
    x, y = development.predictors, development.target
    validate_alignment(x, y)
    for wrong in (y[::-1], y[1:], y.rename(index={1: 0}), y.to_numpy()):
        with pytest.raises(ValidationError):
            validate_alignment(x, wrong)
    for idx in ([2] * len(x), [None, *range(1, len(x))]):
        with pytest.raises(ValidationError):
            validate_alignment(x.set_axis(idx), y.set_axis(idx))
