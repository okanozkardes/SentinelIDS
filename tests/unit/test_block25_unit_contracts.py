"""Additional isolated contract checks. No fitting, dataset or production access."""

import json
from dataclasses import replace
from fractions import Fraction
from itertools import product
from pathlib import Path
from uuid import UUID

import numpy as np
import pytest

from sentinelids.app import audit
from sentinelids.core import integrity, metrics
from sentinelids.research import results


def test_exhaustive_small_confusion_tables():
    # Independent integer arithmetic across every small, nonempty confusion table.
    # Include all zero-denominator patterns and mixed error combinations.
    for tp, tn, fp, fn in product(range(3), repeat=4):
        total = tp + tn + fp + fn
        if total == 0:
            continue
        counts = metrics.Counts(tp, tn, fp, fn)
        expected = {
            "accuracy": Fraction(tp + tn, total),
            "precision": Fraction(tp, tp + fp) if tp + fp else None,
            "recall": Fraction(tp, tp + fn) if tp + fn else None,
            "f1": Fraction(tp, tp + (fp + fn) * Fraction(1, 2))
            if 2 * tp + fp + fn else None,
            "fpr": 1 - Fraction(tn, tn + fp) if tn + fp else None,
            "fnr": 1 - Fraction(tp, tp + fn) if tp + fn else None,
        }
        assert counts.ratios() == expected, (tp, tn, fp, fn)


def test_rank_ties_permutation_and_threshold_invariance():
    labels = np.array([1, 0, 1, 0, 1, 0])
    scores = np.array([0.75, 0.75, 0.25, 0.5, 0.5, 0.25])
    positives, negatives = scores[labels == 1], scores[labels == 0]
    # Mann-Whitney pairwise definition; independent of sklearn's implementation.
    wins = sum(
        2 * int(p > n) + int(p == n) for p in positives for n in negatives
    )
    expected = wins / (2 * len(positives) * len(negatives))
    cuts = (0.0, 0.25, 0.5, 0.75, 1.0)
    permutation = np.array([5, 2, 0, 4, 3, 1])
    original = metrics.evaluate_thresholds(labels, scores, cuts)
    permuted = metrics.evaluate_thresholds(
        labels[permutation], scores[permutation], cuts
    )
    assert original == permuted
    for measure, cut in zip(original, cuts, strict=True):
        assert measure.roc_auc == pytest.approx(expected)
        assert measure.counts.tp == sum(int(p >= cut) for p in positives)
        assert measure.counts.fp == sum(int(n >= cut) for n in negatives)


@pytest.mark.parametrize("field", ["labels", "scores"])
def test_masked_evaluation_vectors_rejected(field):
    labels, scores = np.array([0, 1]), np.array([0.25, 0.75])
    if field == "labels":
        labels = np.ma.array(labels, mask=[False, True])
    else:
        scores = np.ma.array(scores, mask=[False, True])
    with pytest.raises(ValueError):
        metrics.binary_metrics(labels, scores)


@pytest.mark.parametrize(
    "value",
    [
        {str(i): i for i in range(64)},
        {"items": [0] * 1024},
        {"x": {"x": {"x": {"x": {"x": {"x": {"x": {"x": 0}}}}}}}},
        {"s": "x" * 256, "i": 2**63 - 1, "j": -(2**63 - 1)},
    ],
    ids=["dict-limit", "list-limit", "depth-limit", "scalar-limits"],
)
def test_canonical_at_shape_limits(value):
    encoded = integrity.canonical(value)
    assert integrity.parse(encoded) == value
    assert encoded == json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")


@pytest.mark.parametrize(
    "value",
    [
        {str(i): i for i in range(65)},
        {"items": [0] * 1025},
        {"x": {"x": {"x": {"x": {"x": {"x": {"x": {"x": {"x": 0}}}}}}}}},
    ],
    ids=["dict-over", "list-over", "depth-over"],
)
def test_canonical_over_shape_limits(value):
    raw = json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    with pytest.raises(integrity.Rejected, match="^format$|^limit$"):
        integrity.canonical(value)
    with pytest.raises(integrity.Rejected, match="^format$|^limit$"):
        integrity.parse(raw)


_ATTEMPT = UUID("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa")
_RUN = UUID("bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb")
_VERSION = UUID("cccccccc-cccc-4ccc-8ccc-cccccccccccc")
_WRONG_VERSION = UUID("dddddddd-dddd-1ddd-8ddd-dddddddddddd")


@pytest.mark.parametrize("field", ["attempt", "run", "version"])
def test_audit_requires_v4_identity(field):
    event = audit.Event("evaluation", _ATTEMPT, _RUN, "ok", None, "a" * 64, _VERSION)
    with pytest.raises(audit.AuditError, match="^audit$"):
        audit._encode(replace(event, **{field: _WRONG_VERSION}))


def test_audit_correlation_without_digest():
    event = audit.Event("analysis", _ATTEMPT, _ATTEMPT, "failed", "input")
    encoded = json.loads(audit._encode(event))
    assert encoded["attempt"] == encoded["run"] == _ATTEMPT.hex
    assert encoded["digest"] is None and encoded["version"] is None
    with pytest.raises(audit.AuditError, match="^audit$"):
        audit._encode(replace(event, run=_RUN))


def test_ledger_writer_exclusive_and_exact(tmp_path):
    path = tmp_path / "fixture.json"
    payload = b'{"fixture":1}\n'
    results._write(path, payload)
    assert path.read_bytes() == payload and path.stat().st_nlink == 1
    assert set(tmp_path.iterdir()) == {path}
    with pytest.raises(FileExistsError):
        results._write(path, b"different")
    assert path.read_bytes() == payload and set(tmp_path.iterdir()) == {path}


def test_ledger_staging_readback_failure(tmp_path, monkeypatch):
    path = tmp_path / "fixture.json"
    original = Path.read_bytes

    def corrupt_readback(self):
        if self.parent == tmp_path and self.suffix == ".tmp":
            return b"different"
        return original(self)

    monkeypatch.setattr(Path, "read_bytes", corrupt_readback)
    with pytest.raises(OSError, match="Staging verification failed"):
        results._write(path, b"fixture")
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("operation", ["link", "fsync"])
def test_ledger_failed_publication_not_visible(tmp_path, monkeypatch, operation):
    path = tmp_path / "COMPLETE"

    def fail(*args, **kwargs):
        raise OSError("synthetic storage failure")

    with monkeypatch.context() as patch:
        patch.setattr(results.os, operation, fail)
        with pytest.raises(OSError, match="synthetic storage failure"):
            results._write(path, b"fixture-marker\n")
    assert not path.exists()
    if operation == "link":
        assert not list(tmp_path.iterdir())
    # A failed pre-link fsync may leave a private temporary file. The existing
    # protocol retains incomplete runs; absence of COMPLETE is the contract.
