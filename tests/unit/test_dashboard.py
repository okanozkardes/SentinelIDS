"""Pure aggregate checks; no model fitting, network, or dataset access."""

from dataclasses import replace
from math import nextafter
from uuid import uuid4

import pytest

from sentinelids.app.dashboard import BIN_LABELS, EDGES, MAX_ROWS, summarize
from sentinelids.core.contracts import ModelReference, Prediction, PredictionResult


def result(scores, cut=0.5):
    rows = tuple(Prediction(i, score, int(score >= cut)) for i, score in enumerate(scores))
    attack = sum(r.decision for r in rows)
    return PredictionResult(
        "1.0", uuid4(), "a" * 64, ModelReference("rf", "synthetic-RF03", uuid4(), cut),
        rows, len(rows) - attack, attack, object(), b"fixture-only",
    )


@pytest.mark.parametrize("cut", [0.4, 0.5])
def test_threshold_and_endpoints(cut):
    r = result([0.0, nextafter(cut, 0.0), cut, 1.0], cut)
    s = summarize(r)
    assert (s.rows, s.normal, s.attack, s.attack_share) == (4, 2, 2, 0.5)
    assert sum(s.bins) == 4 and s.bins[0] == s.bins[-1] == 1


@pytest.mark.parametrize("index,edge", list(enumerate(EDGES)))
def test_every_boundary(index, edge):
    s = summarize(result([nextafter(edge, 0.0), edge, nextafter(edge, 1.0)]))
    assert s.bins[index] == 1 and s.bins[index + 1] == 2
    assert sum(s.bins) == 3


@pytest.mark.parametrize("score", [0.0, 1.0])
def test_single_class(score):
    s = summarize(result([score] * 3))
    assert s.attack_share == score
    assert s.bins[0 if score == 0 else 9] == 3


def test_full_bound_and_fixed_labels():
    s = summarize(result([0.0, 1.0] * (MAX_ROWS // 2)))
    assert s.rows == MAX_ROWS and s.attack == s.normal == 50_000
    assert len(BIN_LABELS) == len(s.bins) == 10
    assert BIN_LABELS[0] == "[0.0, 0.1)" and BIN_LABELS[-1] == "[0.9, 1.0]"
    assert sum(s.bins) == MAX_ROWS


@pytest.mark.parametrize("scores", [[], [0.0] * (MAX_ROWS + 1)])
def test_invalid_size(scores):
    with pytest.raises(ValueError, match="dashboard-integrity"):
        summarize(result(scores))


@pytest.mark.parametrize("score", [-0.01, 1.01, float("nan"), float("inf"), True, 1])
def test_invalid_score(score):
    with pytest.raises(ValueError, match="dashboard-integrity"):
        summarize(result([score]))


@pytest.mark.parametrize("field,value", [("row_key", 1), ("row_key", False), ("decision", 1), ("decision", False)])
def test_invalid_row(field, value):
    r = result([0.0])
    with pytest.raises(ValueError, match="dashboard-integrity"):
        summarize(replace(r, rows=(replace(r.rows[0], **{field: value}),)))


@pytest.mark.parametrize("field,value", [("normal", 0), ("attack", 1), ("attack", False), ("rows", [])])
def test_invalid_totals_or_container(field, value):
    with pytest.raises(ValueError, match="dashboard-integrity"):
        summarize(replace(result([0.0]), **{field: value}))


@pytest.mark.parametrize("cut", [float("nan"), -1.0, 1.1, True, 1])
def test_invalid_threshold(cut):
    r = result([0.0])
    with pytest.raises(ValueError, match="dashboard-integrity"):
        summarize(replace(r, model=replace(r.model, threshold=cut)))
