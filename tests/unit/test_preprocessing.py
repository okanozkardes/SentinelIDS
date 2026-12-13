"""Profile, fitted metadata, sparse output and synthetic aggregation contracts."""

import json
from dataclasses import FrozenInstanceError, asdict, replace

import numpy as np
import pandas as pd
import pytest
from scipy.sparse import csr_matrix
from sklearn.base import clone
from sklearn.exceptions import NotFittedError

from sentinelids.core.contracts import (
    CATEGORICAL_COLUMNS,
    NUMERICAL_COLUMNS,
    PREDICTOR_COLUMNS,
    FeatureMapping,
)
from sentinelids.core.preprocessing import (
    PreprocessingError,
    SentinelPreprocessor,
    _canonical_csr,
)


@pytest.mark.parametrize("family", ["lr", "dt", "rf"])
def test_dense_reference_and_frozen_state(development, family):
    x, y = development.predictors, development.target
    before, labels = x.copy(), y.copy()
    p = SentinelPreprocessor(family)
    assert p.fit(x, y) is p
    z = p.transform(x)
    numeric = x[list(NUMERICAL_COLUMNS)].to_numpy(dtype=float)
    if family == "lr":
        numeric = (numeric - numeric.mean(axis=0)) / np.where(
            numeric.std(axis=0) == 0, 1, numeric.std(axis=0)
        )
    hot = [
        x[c].eq(v).to_numpy(dtype=float)
        for c in CATEGORICAL_COLUMNS
        for v in sorted(x[c].unique())
    ]
    expected = np.column_stack([numeric, *hot])
    assert type(z) is csr_matrix and z.dtype == np.float64
    assert z.has_sorted_indices and z.has_canonical_format
    assert np.isfinite(z.data).all() and (z.data != 0).all()
    assert z.shape == expected.shape == (len(x), 55)
    np.testing.assert_allclose(z.toarray(), expected, atol=1e-13)
    np.testing.assert_allclose(
        p.transform(x.iloc[::-1]).toarray(), expected[::-1], atol=1e-13
    )
    pd.testing.assert_frame_equal(x, before)
    pd.testing.assert_series_equal(y, labels)
    mapping = p.get_feature_mapping()
    for field in CATEGORICAL_COLUMNS:
        new = x.assign(**{field: "never_seen"})
        changed = p.transform(new).toarray()
        mask = np.array([m.raw_feature == field for m in mapping])
        assert not changed[:, mask].any()
        np.testing.assert_array_equal(changed[:, ~mask], z.toarray()[:, ~mask])
        assert p.get_feature_mapping() == mapping
    assert (p.transform(x) != z).nnz == 0


@pytest.mark.parametrize("family", ["lr", "dt", "rf"])
def test_dense_fallback_and_width(development, family):
    x = development.predictors
    p = SentinelPreprocessor(family).fit(x.iloc[:2])
    assert not p.transformer_.sparse_output_
    z = p.transform(x)
    assert type(z) is csr_matrix and z.shape == (len(x), 42)
    np.testing.assert_allclose(z.toarray(), p.transformer_.transform(x))
    old = p.transformer_
    p.fit(x)
    assert p.transformer_ is not old
    assert p.transform(x).shape[1] > 42


def test_sparse_normalization():
    raw = csr_matrix(
        ([0.0, 3.0, 1.0, -1.0, 2.0], [2, 1, 0, 0, 1], [0, 5]), shape=(1, 3)
    )
    z = _canonical_csr(raw, 1, 3, "lr")
    assert z.has_canonical_format and z.nnz == 1 and z[0, 1] == 5


def test_mapping_and_signed_grouping(development):
    p = SentinelPreprocessor("rf").fit(development.predictors)
    m = p.get_feature_mapping()
    assert isinstance(m, tuple)
    names = p.get_feature_names_out(list(PREDICTOR_COLUMNS))
    assert list(names) == [r.transformed_name for r in m]
    assert len(set(names)) == len(m)
    assert [r.transformed_index for r in m] == list(range(len(m)))
    assert [r.raw_feature for r in m[:39]] == list(NUMERICAL_COLUMNS)
    assert all(r.category is None and r.transformer == "numerical" for r in m[:39])
    assert {r.raw_feature for r in m} == set(PREDICTOR_COLUMNS)
    assert [(r.raw_feature, r.category) for r in m[39:]] == [
        (c, v)
        for c in CATEGORICAL_COLUMNS
        for v in sorted(development.predictors[c].unique())
    ]
    payload = json.dumps([asdict(r) for r in m], allow_nan=False)
    assert tuple(FeatureMapping(**r) for r in json.loads(payload)) == m
    with pytest.raises(FrozenInstanceError):
        m[0].category = "changed"
    names[0] = "tampered"
    assert p.get_feature_names_out()[0] == m[0].transformed_name
    for wrong in (PREDICTOR_COLUMNS[::-1], ["a"], 2):
        with pytest.raises(ValueError):
            p.get_feature_names_out(wrong)

    # Synthetic signed contributions only. No SHAP or model involved.
    signed = np.zeros((2, len(m)))
    signed[:, [r.transformed_index for r in m if r.raw_feature == "service"]] = [
        [5, -4],
        [-6, 2],
    ]
    signed[:, 0] = [3, -1]
    grouped = np.zeros((2, 42))
    for r in m:
        grouped[:, PREDICTOR_COLUMNS.index(r.raw_feature)] += signed[
            :, r.transformed_index
        ]
    np.testing.assert_allclose(grouped.sum(axis=1), signed.sum(axis=1))
    assert np.abs(grouped).mean(axis=0)[PREDICTOR_COLUMNS.index("service")] == 2.5


@pytest.mark.parametrize(
    "change",
    [
        "mapping",
        "order",
        "slice",
        "encoder",
        "categories",
        "family",
        "scale",
        "selectors",
    ],
)
def test_corrupt_fitted_metadata(development, change):
    p = SentinelPreprocessor("lr").fit(development.predictors)
    ct = p.transformer_
    enc = ct.named_transformers_.categorical
    if change == "mapping":
        p.mapping_ = (replace(p.mapping_[0], transformed_index=1), *p.mapping_[1:])
    elif change == "order":
        ct.feature_names_in_ = ct.feature_names_in_[::-1]
    elif change == "slice":
        ct.output_indices_["categorical"] = slice(0, 1)
    elif change == "encoder":
        enc.handle_unknown = "error"
    elif change == "categories":
        enc.categories_[0] = enc.categories_[0][::-1]
    elif change == "family":
        p.set_params(model_family="dt")
    elif change == "scale":
        ct.named_transformers_.numerical.mean_[0] = np.inf
    else:
        ct.transformers_[0][2].reverse()
    for method in (
        p.get_feature_names_out,
        p.get_feature_mapping,
        lambda: p.transform(development.predictors),
    ):
        with pytest.raises(PreprocessingError):
            method()


def test_clone_and_failed_refit(development):
    x, y = development.predictors, development.target
    p = SentinelPreprocessor("lr").fit(x, y)
    other = clone(p)
    assert other.get_params() == p.get_params()
    with pytest.raises(ValueError):
        p.fit(x, y[::-1])
    for instance in (p, other):
        for method in (
            instance.get_feature_mapping,
            instance.get_feature_names_out,
            lambda: instance.transform(x),
        ):
            with pytest.raises(NotFittedError):
                method()
    p.fit(x, y)
    with pytest.raises(PreprocessingError):
        p.fit(x.assign(rate=1e308))
    assert not hasattr(p, "transformer_")


@pytest.mark.parametrize("family", ["dt", "rf"])
def test_tree_cast_overflow_and_extreme_values(development, family):
    x = development.predictors
    p = SentinelPreprocessor(family).fit(x)
    assert p.transform(x.assign(dur=-1e30))[0, 0] == -1e30
    with pytest.raises(PreprocessingError):
        p.transform(x.assign(dur=1e300))
    with pytest.raises(PreprocessingError):
        p.fit(x.assign(dur=-1e300))


@pytest.mark.parametrize("kind", ["nan", "width", "rows"])
def test_invalid_output(development, monkeypatch, kind):
    x = development.predictors
    p = SentinelPreprocessor("lr").fit(x)
    z = p.transform(x).toarray()
    if kind == "nan":
        z[0, 0] = np.nan
    elif kind == "width":
        z = z[:, :-1]
    else:
        z = z[1:]
    monkeypatch.setattr(p.transformer_, "transform", lambda frame: z)
    with pytest.raises(PreprocessingError):
        p.transform(x)


def test_strict_boundary_before_transform(development, monkeypatch):
    x = development.predictors
    p = SentinelPreprocessor("lr").fit(x)
    monkeypatch.setattr(
        p.transformer_,
        "transform",
        lambda frame: pytest.fail("invalid input reached transformer"),
    )
    with pytest.raises(ValueError):
        p.transform(x.assign(label=1))
    with pytest.raises(ValueError):
        p.fit(x.iloc[:, ::-1])


def test_real_lr_transform_overflow_and_recovery(development):
    x = development.predictors.copy()
    x["dur"] = np.tile([0.0, 1e-10], len(x) // 2)
    prep = SentinelPreprocessor("lr")
    expected = prep.fit_transform(x)
    with pytest.raises(PreprocessingError):
        prep.transform(x.assign(dur=1e308))
    assert (expected != prep.transform(x)).nnz == 0


def test_fit_transform_and_nondefault_dtypes(development):
    x = development.predictors.astype(
        {"dur": "float32", "spkts": "Int64", "proto": "string"}
    )
    p = SentinelPreprocessor("lr")
    result = p.fit_transform(x)
    assert result.dtype == np.float64
    np.testing.assert_allclose(result.toarray(), p.transform(x).toarray(), atol=1e-14)
