"""Alert projection tests on generated prediction records only."""

from dataclasses import replace
from math import nextafter
from uuid import uuid4

import pytest

from sentinelids.app.alerts import derive
from sentinelids.core.contracts import ModelReference, Prediction, PredictionResult


def result(scores, cut=0.5, family="rf"):
    rows = tuple(Prediction(i, s, int(s >= cut)) for i, s in enumerate(scores))
    count = sum(r.decision for r in rows)
    return PredictionResult(
        "1.0", uuid4(), "a" * 64, ModelReference(family, "fixture", uuid4(), cut),
        rows, len(rows) - count, count, object(), b"fixture-only",
    )


@pytest.mark.parametrize("family,cut", [("lr", 0.5), ("dt", 0.4), ("rf", 0.5)])
def test_threshold_identity_and_idempotence(family, cut):
    r = result([0.0, nextafter(cut, 0.0), cut, 1.0], cut, family)
    records = derive(r)
    assert records == derive(r)
    assert len(records) == r.attack == 2
    assert [a.key for a in records] == [(r.run_id, i, r.model.version) for i in (2, 3)]
    assert [(a.score, a.threshold, a.decision) for a in records] == [
        (cut, cut, 1), (1.0, cut, 1),
    ]
    assert set(a.key for a in records).isdisjoint(a.key for a in derive(
        replace(r, run_id=uuid4())
    ))
    assert set(a.key for a in records).isdisjoint(a.key for a in derive(
        replace(r, model=replace(r.model, version=uuid4()))
    ))


@pytest.mark.parametrize("score,expected", [(0.0, 0), (1.0, 100_000)])
def test_full_bound(score, expected):
    records = derive(result([score] * 100_000))
    assert len(records) == expected == len({a.key for a in records})
    if records:
        assert records[-1].row_key == 99_999


@pytest.mark.parametrize("scores", [[], [0.0] * 100_001])
def test_size(scores):
    with pytest.raises(ValueError, match="alert-integrity"):
        derive(result(scores))


@pytest.mark.parametrize("field,value", [
    ("score", float("nan")), ("score", float("inf")), ("score", -0.1),
    ("score", 1.1), ("score", True), ("score", 1), ("decision", 0),
    ("decision", True), ("row_key", 0), ("row_key", True),
])
def test_invalid_second_row(field, value):
    r = result([1.0, 1.0])
    r = replace(r, rows=(r.rows[0], replace(r.rows[1], **{field: value})))
    with pytest.raises(ValueError, match="alert-integrity"):
        derive(r)


@pytest.mark.parametrize("field,value", [
    ("attack", 0), ("attack", True), ("normal", 1), ("rows", []),
    ("schema_version", "bad"), ("run_id", "bad"), ("model", None),
])
def test_invalid_result(field, value):
    with pytest.raises(ValueError, match="alert-integrity"):
        derive(replace(result([1.0]), **{field: value}))


@pytest.mark.parametrize("field,value", [
    ("threshold", float("nan")), ("threshold", -1.0), ("threshold", 1.1),
    ("threshold", True), ("version", "bad"),
])
def test_invalid_model(field, value):
    r = result([1.0])
    with pytest.raises(ValueError, match="alert-integrity"):
        derive(replace(r, model=replace(r.model, **{field: value})))
