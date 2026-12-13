"""Shared, fold-local transformations for SentinelIDS model pipelines."""

import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix
from sklearn import config_context
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler
from sklearn.utils.validation import check_is_fitted

from .contracts import (
    CATEGORICAL_COLUMNS,
    NUMERICAL_COLUMNS,
    PREDICTOR_COLUMNS,
    SUPPORTED_MODEL_FAMILIES,
    FeatureMapping,
)
from .validation import (
    is_safe_category,
    validate_alignment,
    validate_binary_target,
    validate_predictor_frame,
)


class PreprocessingError(ValueError):
    """Unsupported profile, inconsistent fitted metadata or unsafe output."""


def validate_model_family(model_family: str) -> None:
    if (
        not isinstance(model_family, str)
        or model_family not in SUPPORTED_MODEL_FAMILIES
    ):
        raise PreprocessingError("Unsupported model family.")


def _encoder() -> OneHotEncoder:
    return OneHotEncoder(
        categories="auto",
        drop=None,
        handle_unknown="ignore",
        sparse_output=True,
        dtype=np.float64,
        min_frequency=None,
        max_categories=None,
    )


def _build(family: str) -> ColumnTransformer:
    numerical = (
        StandardScaler(copy=True, with_mean=True, with_std=True)
        if family == "lr"
        else "passthrough"
    )
    return ColumnTransformer(
        [
            ("numerical", numerical, list(NUMERICAL_COLUMNS)),
            ("categorical", _encoder(), list(CATEGORICAL_COLUMNS)),
        ],
        remainder="drop",
        sparse_threshold=1.0,
        n_jobs=1,
        verbose_feature_names_out=True,
    )


def _check(condition: bool) -> None:
    if not condition:
        raise PreprocessingError("Inconsistent preprocessing state or output.")


def _mapping(ct: ColumnTransformer, family: str) -> tuple[FeatureMapping, ...]:
    """Reconcile the fitted selectors, category order, slices and output names."""
    _check(tuple(ct.feature_names_in_) == PREDICTOR_COLUMNS)
    _check(ct.remainder == "drop" and ct.verbose_feature_names_out is True)
    _check(ct.transformer_weights is None)
    for key, span in ct.output_indices_.items():
        if key not in {"numerical", "categorical"}:
            _check(key == "remainder" and span.start == span.stop)
    _check(ct.sparse_threshold == 1.0 and ct.n_jobs == 1)
    selectors = [(key, tuple(cols)) for key, _, cols in ct.transformers_]
    _check(
        selectors
        == [("numerical", NUMERICAL_COLUMNS), ("categorical", CATEGORICAL_COLUMNS)]
    )
    numeric = ct.named_transformers_["numerical"]
    encoder = ct.named_transformers_["categorical"]
    if family == "lr":
        _check(isinstance(numeric, StandardScaler))
        _check(numeric.copy and numeric.with_mean and numeric.with_std)
        _check(tuple(numeric.feature_names_in_) == NUMERICAL_COLUMNS)
        for param in (numeric.mean_, numeric.var_, numeric.scale_):
            _check(
                param.shape == (len(NUMERICAL_COLUMNS),) and np.isfinite(param).all()
            )
        _check((numeric.var_ >= 0).all() and (numeric.scale_ > 0).all())
    else:
        # sklearn replaces "passthrough" with a fitted identity transformer.
        _check(isinstance(numeric, FunctionTransformer) and numeric.func is None)
    _check(isinstance(encoder, OneHotEncoder))
    _check(encoder.get_params(deep=False) == _encoder().get_params(deep=False))
    _check(
        encoder.drop_idx_ is None
        and tuple(encoder.feature_names_in_) == CATEGORICAL_COLUMNS
    )

    names = ct.get_feature_names_out()
    _check(names.ndim == 1 and len(names) == len(set(names)))
    records = []
    for key, fields in selectors:
        start = len(records)
        if key == "numerical":
            origins = [(field, None) for field in fields]
        else:
            origins = []
            for field, values in zip(fields, encoder.categories_, strict=True):
                _check(values.ndim == 1 and len(values) > 0)
                _check(all(map(is_safe_category, values)))
                _check(list(values) == sorted(set(values)))
                origins.extend((field, str(value)) for value in values)
        stop = start + len(origins)
        _check(ct.output_indices_[key] == slice(start, stop))
        for i, (field, category) in enumerate(origins, start):
            _check(isinstance(names[i], str) and bool(names[i]))
            records.append(FeatureMapping(i, str(names[i]), field, key, category))
    _check(len(records) == len(names))
    _check({r.raw_feature for r in records} == set(PREDICTOR_COLUMNS))
    return tuple(records)


def _canonical_csr(values, rows: int, width: int, family: str) -> csr_matrix:
    """Normalize fresh transformer output, including a dense fallback."""
    _check(values.shape == (rows, width) and values.dtype.kind in "iuf")
    result = csr_matrix(values, dtype=np.float64)
    result.check_format(full_check=True)
    result.sum_duplicates()
    result.eliminate_zeros()
    result.sort_indices()
    _check(result.has_canonical_format and np.isfinite(result.data).all())
    if family != "lr" and result.nnz:
        # Tree estimators may use float32 internally. Do not clip the inputs.
        extremes = np.array([result.data.min(), result.data.max()])
        _check(np.isfinite(extremes.astype(np.float32)).all())
    return result


def _inputs(frame: pd.DataFrame) -> pd.DataFrame:
    validate_predictor_frame(frame)
    # Avoid lower-precision scaling and object arrays from mixed extension dtypes.
    casts = {c: np.float64 for c in NUMERICAL_COLUMNS if frame[c].dtype != np.float64}
    return frame.astype(casts) if casts else frame


_STATE_ERRORS = (ValueError, TypeError, ArithmeticError, AttributeError, LookupError)


class SentinelPreprocessor(TransformerMixin, BaseEstimator, auto_wrap_output_keys=None):
    """Fit only on a caller-selected training fold.

    Each fit invalidates prior state first. Failure leaves this instance unfitted.
    The estimator cannot determine data provenance from a frame.
    """

    def __init__(self, model_family: str):
        self.model_family = model_family

    def fit(self, X, y=None):
        """Validate supervision if supplied. Learn transformations from X only."""
        self.fit_transform(X, y)
        return self

    def fit_transform(self, X, y=None) -> csr_matrix:
        """Reuse the checked training matrix instead of transforming X twice."""
        for key in (
            "transformer_",
            "mapping_",
            "model_family_",
            "n_features_in_",
            "feature_names_in_",
        ):
            self.__dict__.pop(key, None)
        validate_model_family(self.model_family)
        frame = _inputs(X)
        if y is not None:
            validate_binary_target(y)
            validate_alignment(frame, y)
        transformer = _build(self.model_family)
        try:
            with (
                config_context(transform_output="default"),
                np.errstate(over="raise", invalid="raise"),
            ):
                output = transformer.fit_transform(frame)
                mapping = _mapping(transformer, self.model_family)
                result = _canonical_csr(
                    output, len(frame), len(mapping), self.model_family
                )
        except _STATE_ERRORS:
            raise PreprocessingError("Preprocessing fit failed.") from None
        self.feature_names_in_ = transformer.feature_names_in_.copy()
        self.n_features_in_ = len(self.feature_names_in_)
        self.model_family_ = self.model_family
        self.mapping_ = mapping
        self.transformer_ = transformer
        return result

    def get_feature_mapping(self) -> tuple[FeatureMapping, ...]:
        """Return immutable origins only if current metadata still agree."""
        check_is_fitted(self, "transformer_")
        try:
            validate_model_family(self.model_family)
            _check(self.model_family == self.model_family_)
            _check(tuple(self.feature_names_in_) == PREDICTOR_COLUMNS)
            _check(self.n_features_in_ == len(PREDICTOR_COLUMNS))
            _check(self.mapping_ == _mapping(self.transformer_, self.model_family))
        except _STATE_ERRORS:
            raise PreprocessingError("Invalid fitted preprocessing state.") from None
        return self.mapping_

    def get_feature_names_out(self, input_features=None):
        mapping = self.get_feature_mapping()
        if input_features is not None:
            try:
                features = tuple(input_features)
                _check(
                    all(isinstance(c, str) for c in features)
                    and features == PREDICTOR_COLUMNS
                )
            except (ValueError, TypeError):
                raise PreprocessingError("Incompatible input feature names.") from None
        return np.array([record.transformed_name for record in mapping], dtype=object)

    def transform(self, X) -> csr_matrix:
        """Apply frozen transformations without learning from the input batch."""
        mapping = self.get_feature_mapping()
        frame = _inputs(X)
        try:
            with (
                config_context(transform_output="default"),
                np.errstate(over="raise", invalid="raise"),
            ):
                output = self.transformer_.transform(frame)
                return _canonical_csr(
                    output, len(frame), len(mapping), self.model_family
                )
        except _STATE_ERRORS:
            raise PreprocessingError("Preprocessing transformation failed.") from None
