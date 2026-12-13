"""Development membership, aggregate evidence and failure paths."""

import hashlib
import struct
from dataclasses import replace

import numpy as np
import pytest

from sentinelids.research.protocol import (
    ProtocolError,
    StratifiedGroupKFold,
    build_validation_folds,
    summarize_folds,
)


@pytest.mark.parametrize(("n", "seed"), [(5, 42), (3, 0), (2, 97)])
def test_membership_and_summary(development, n, seed):
    d = development
    folds = build_validation_folds(d, n_splits=n, random_state=seed)
    again = build_validation_folds(d, n_splits=n, random_state=seed)
    if (n, seed) == (5, 42):
        again = build_validation_folds(d)
    summaries, digest = summarize_folds(d, folds)
    assert (summaries, digest) == summarize_folds(d, again)
    assert len(summaries) == len(folds) == n
    seen = []
    ids = np.zeros(len(d.target), dtype=int)
    for number, (fold, other, s) in enumerate(
        zip(folds, again, summaries, strict=True), 1
    ):
        a, b = fold.train_indices, fold.validation_indices
        assert number == fold.fold_id == s.fold_id
        np.testing.assert_array_equal(a, other.train_indices)
        np.testing.assert_array_equal(b, other.validation_indices)
        for part in (a, b):
            assert part.dtype.kind in "iu" and part.ndim == 1 and part.size
            assert len(set(part)) == len(part)
            assert set(d.target.iloc[part]) == {0, 1}
            with pytest.raises(ValueError):
                part.setflags(write=True)
        assert not set(a) & set(b)
        assert set(a) | set(b) == set(range(len(d.target)))
        ga, gb = ({d.group_ids[i] for i in part} for part in (a, b))
        assert ga.isdisjoint(gb)
        assert (s.train_groups, s.validation_groups) == (len(ga), len(gb))
        assert (s.train_rows, s.validation_rows) == (len(a), len(b))
        assert (s.train_attacks, s.validation_attacks) == (
            d.target.iloc[a].sum(),
            d.target.iloc[b].sum(),
        )
        seen.extend(b)
        ids[b] = number
    assert sorted(seen) == list(range(len(ids)))
    assert (ids[::2] == ids[1::2]).all()
    expected = b"".join(struct.pack(">Q", int(i)) for i in ids)
    assert digest == hashlib.sha256(expected).hexdigest()
    reversed_order = tuple(
        replace(f, fold_id=i) for i, f in enumerate(reversed(folds), 1)
    )
    assert summarize_folds(d, reversed_order)[1] != digest


@pytest.mark.parametrize(
    "kwargs",
    [{"n_splits": v} for v in (True, 1, -1, 2.5, 13, 25, "5")]
    + [{"random_state": v} for v in (True, None, -1, 2**32, 0.5, "x")],
)
def test_invalid_config(development, kwargs):
    with pytest.raises(ProtocolError):
        build_validation_folds(development, **kwargs)


@pytest.mark.parametrize(
    "change",
    [
        lambda d: None,
        lambda d: replace(d, group_ids=d.group_ids[:-1]),
        lambda d: replace(d, group_ids=("F" * 64, *d.group_ids[1:])),
        lambda d: replace(d, group_ids=("secret",) * len(d.target)),
        lambda d: replace(d, group_ids=("a" * 64,) * len(d.target)),
        lambda d: replace(d, dataset_sha256="0"),
        lambda d: replace(d, schema_version="2"),
        lambda d: replace(d, target=d.target * 0),
        lambda d: replace(d, target=d.target[::-1]),
        lambda d: replace(d, target=(d.target.index.to_series() == 0).astype(int)),
        lambda d: replace(d, predictors=d.predictors.assign(id=1)),
        lambda d: replace(d, predictors=d.predictors[::-1], target=d.target[::-1]),
    ],
)
def test_invalid_dataset(development, change):
    with pytest.raises(ValueError) as exc:
        build_validation_folds(change(development))
    assert "secret" not in str(exc.value)


@pytest.mark.parametrize(
    "kind",
    [
        "float",
        "empty",
        "negative",
        "high",
        "duplicate",
        "row",
        "group",
        "coverage",
        "missing",
        "fold_id",
        "dimension",
    ],
)
def test_audit_rejects_invalid_assignments(development, kind):
    folds = build_validation_folds(development)
    f = folds[0]
    a, b = f.train_indices.copy(), f.validation_indices.copy()
    if kind == "float":
        a = a.astype(float)
    elif kind == "empty":
        b = b[:0]
    elif kind == "negative":
        b[0] = -1
    elif kind == "high":
        b[0] = len(development.target)
    elif kind == "duplicate":
        a[0] = a[1]
    elif kind == "row":
        a[0] = b[0]
    elif kind == "group":
        a[0], b[0] = b[0], a[0]
    elif kind == "coverage":
        a, b = folds[1].train_indices, folds[1].validation_indices
    elif kind == "missing":
        a = a[1:]
    elif kind == "dimension":
        a = a[:, None]
    else:
        f = replace(f, fold_id=0)
    bad = replace(f, train_indices=a, validation_indices=b)
    with pytest.raises(ProtocolError):
        summarize_folds(development, (bad, *folds[1:]))


def test_impossible_split_no_retry(monkeypatch, development):
    calls = []

    def split(self, X, y, groups):
        calls.append(self.random_state)
        for i in range(2):
            yield np.arange(i * 12, (i + 1) * 12), np.arange((1 - i) * 12, (2 - i) * 12)

    monkeypatch.setattr(StratifiedGroupKFold, "split", split)
    d = replace(
        development, target=(development.target.index.to_series() >= 12).astype(int)
    )
    with pytest.raises(ProtocolError, match="both classes"):
        build_validation_folds(d, n_splits=2)
    assert calls == [42]
