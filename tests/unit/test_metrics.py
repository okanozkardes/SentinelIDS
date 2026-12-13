"""Independent checks of attack-oriented binary measures and input contracts."""

import numpy as np
import pandas as pd
import pytest

from sentinelids.core.metrics import Counts, binary_metrics, evaluate_thresholds


def test_confusion_and_unrounded_auc():
    # Five of six positive-negative pairs are concordant.
    y = np.array([1, 0, 1, 0, 0])
    s = np.array([0.9, 0.8, 0.5, 0.2, 0.1])
    a, b = evaluate_thresholds(y, s, (0.5, 0.85))
    assert a.counts == Counts(2, 2, 1, 0)
    assert b.counts == Counts(1, 3, 0, 1)
    assert a.values() == pytest.approx(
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
    assert a.roc_auc == b.roc_auc and a.reasons() == {}
    assert b.values()["fnr"] == 0.5


def test_exact_cut_and_extremes():
    s = np.array([0, np.nextafter(0.5, 0), 0.5, 1])
    ms = evaluate_thresholds(np.array([0, 0, 1, 1]), s, (0, 0.5, 1))
    assert [m.counts for m in ms] == [
        Counts(2, 0, 2, 0),
        Counts(2, 2, 0, 0),
        Counts(1, 2, 0, 1),
    ]
    assert (
        binary_metrics(np.array([1]), np.array([0.7], dtype="float32"), 0.7).counts.fn
        == 1
    )


@pytest.mark.parametrize(
    "labels,scores,missing",
    [
        ([0, 0], [0.0, 0.0], {"precision", "recall", "f1", "fnr", "roc_auc"}),
        ([1, 1], [1.0, 1.0], {"fpr", "roc_auc"}),
        ([0, 1], [0.1, 0.1], {"precision"}),
        ([0, 0], [0.8, 0.9], {"recall", "fnr", "roc_auc"}),
    ],
)
def test_undefined(labels, scores, missing):
    m = binary_metrics(np.array(labels), np.array(scores))
    assert (
        set(m.reasons()) == missing == {k for k, v in m.values().items() if v is None}
    )
    if "roc_auc" in missing:
        assert m.reasons()["roc_auc"] == "single_class"
    else:
        assert m.roc_auc == 0.5 and m.values()["f1"] == 0


@pytest.mark.parametrize(
    "bad", [-1, 1.01, np.nan, np.inf, -np.inf, True, "0.5", None, complex(1)]
)
def test_invalid_threshold(bad):
    with pytest.raises(ValueError):
        binary_metrics(np.array([1]), np.array([0.1]), bad)


@pytest.mark.parametrize(
    "y,s",
    [
        ([], []),
        ([0], [0, 1]),
        ([[1]], [0.2]),
        ([1], [[0.2]]),
        (1, [0]),
        ([0], 0),
        ([0.0, 1.0], [0.0, 1.0]),
        ([False], [0.1]),
        (["1"], [0.1]),
        ([2], [0.1]),
        ([-1], [0.1]),
        ([np.nan], [0.1]),
        ([1], [np.nan]),
        ([1], [np.inf]),
        ([1], [-0.01]),
        ([0], [1.01]),
        ([1], ["1"]),
        ([0], [False]),
        ([1], [1j]),
    ],
)
def test_invalid_vectors(y, s):
    with pytest.raises(ValueError):
        binary_metrics(np.asarray(y), np.asarray(s))


def test_series_index_contract():
    y = pd.Series([0, 1], index=[12, 8], dtype="Int64")
    s = pd.Series([0.2, 0.8], index=y.index)
    assert binary_metrics(y, s).values()["accuracy"] == 1
    for invalid in (
        s[::-1],
        s.reset_index(drop=True),
        s.to_numpy(),
        s.set_axis([12.0, 8.0]),
    ):
        with pytest.raises(ValueError):
            binary_metrics(y, invalid)
    for index in ([1, 1], [1, None]):
        with pytest.raises(ValueError):
            binary_metrics(y.set_axis(index), s.set_axis(index))
    for cuts in ((), (0.2, 0.2)):
        with pytest.raises(ValueError):
            evaluate_thresholds(y, s, cuts)
