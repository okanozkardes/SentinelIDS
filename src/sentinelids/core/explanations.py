"""On-demand, synthetic-only RF explanations for a checked detection run."""

import warnings
from dataclasses import dataclass, field
from time import perf_counter
from uuid import UUID

import numpy as np
from scipy.sparse import csr_matrix

from . import scoring
from .contracts import (
    ATTACK_LABEL,
    PREDICTOR_COLUMNS,
    FeatureMapping,
    ModelReference,
    PredictionResult,
)
from .validation import ValidatedBatch

MAX_SAMPLE = 100
SEED = 42
DENSE_BUDGET = 8 * 1024 * 1024
_BYTES_PER_CELL = 3 * np.dtype(np.float64).itemsize  # Input and two outputs.
ADDITIVITY_ATOL = 1e-6
PARITY_ATOL = 1e-12
_POLICY = "current-batch/PCG64/uniform-without-replacement/ascending"


@dataclass(frozen=True, slots=True)
class Unavailable:
    """Only a code-owned failure category crosses the boundary."""

    reason: str
    elapsed_seconds: float = field(compare=False)


@dataclass(frozen=True, slots=True, repr=False)
class FeatureValue:
    raw_feature: str
    value: float


@dataclass(frozen=True, slots=True, repr=False)
class Evidence:
    run_id: UUID
    input_sha256: str
    schema_version: str
    model: ModelReference
    classes: tuple[int, int]
    attack_index: int
    transformed_width: int
    baseline: float
    max_transformed_error: float
    max_grouped_error: float
    max_score_error: float
    compute_seconds: float = field(compare=False)
    elapsed_seconds: float = field(compare=False)
    target_class: int = field(default=ATTACK_LABEL, init=False)
    scale: str = field(default="raw RF class-1 predict_proba", init=False)
    background: str = field(default="tree_path_dependent/no-explicit-data", init=False)
    policy_version: str = field(default="rf-shap-v1", init=False)


@dataclass(frozen=True, slots=True, repr=False)
class LocalExplanation:
    evidence: Evidence
    row_key: int
    output: float
    residual: float
    contributions: tuple[FeatureValue, ...]


@dataclass(frozen=True, slots=True, repr=False)
class GlobalExplanation:
    evidence: Evidence
    selected_keys: tuple[int, ...]
    population: int
    requested: int
    effective: int
    importance: tuple[FeatureValue, ...]
    seed: int = field(default=SEED, init=False)
    sampling_policy: str = field(default=_POLICY, init=False)


def _selection(keys, local, number):
    if local:
        return (number,)
    rng = np.random.Generator(np.random.PCG64(SEED))
    positions = rng.choice(len(keys), size=min(number, len(keys)), replace=False)
    return tuple(keys[i] for i in np.sort(positions))


def _array(x, shape):
    if (
        type(x) is not np.ndarray
        or x.shape != shape
        or x.dtype != np.float64
        or not np.isfinite(x).all()
    ):
        raise ValueError


def _origins(pre, width):
    # The preprocessor rebuilds and verifies its mapping against fitted selectors,
    # vocabulary, output slices and names. Never parse encoded feature names.
    mapping = pre.get_feature_mapping()
    if type(mapping) is not tuple or len(mapping) != width:
        raise ValueError
    index = {name: i for i, name in enumerate(PREDICTOR_COLUMNS)}
    origins = []
    for i, record in enumerate(mapping):
        if (
            type(record) is not FeatureMapping
            or type(record.transformed_index) is not int
            or record.transformed_index != i
        ):
            raise ValueError
        origins.append(index[record.raw_feature])
    if set(origins) != set(index.values()):
        raise ValueError
    return tuple(origins)


def _group(signed, origins):
    grouped = np.zeros((len(signed), len(PREDICTOR_COLUMNS)), dtype=np.float64)
    for column, raw in enumerate(origins):
        grouped[:, raw] += signed[:, column]
    return grouped


def _matrix(pre, selected, keys, width):
    if tuple(selected.index) != keys:
        raise ValueError
    x = pre.transform(selected)
    if (
        tuple(selected.index) != keys
        or type(x) is not csr_matrix
        or x.shape != (len(keys), width)
        or x.dtype != np.float64
    ):
        raise ValueError
    x.check_format(full_check=True)
    if (
        not x.has_canonical_format
        or (x.data == 0).any()
        or not np.isfinite(x.data.astype(np.float32)).all()
    ):
        raise ValueError
    return x


def _scores(clf, x, classes, stored, decisions, threshold):
    probabilities = clf.predict_proba(x)
    _array(probabilities, (len(stored), 2))
    scores = scoring.attack_scores(clf.classes_, probabilities, len(stored))
    error = float(np.max(np.abs(scores - stored)))
    if (
        tuple(clf.classes_.tolist()) != classes
        or error > PARITY_ATOL
        or not np.array_equal(scores >= threshold, decisions)
    ):
        raise ValueError
    return probabilities, error


def _tree_shap(clf, dense):
    # Keep scoring and unsupported requests independent of SHAP startup.
    import shap

    if shap.__version__ != "0.54.1":
        raise ValueError
    explainer = shap.TreeExplainer(
        clf, data=None, model_output="raw", feature_perturbation="tree_path_dependent"
    )
    values = explainer.shap_values(dense, approximate=False, check_additivity=True)
    return explainer.expected_value, values


def _validate_output(base, values, probabilities, width):
    _array(base, (2,))
    _array(values, (len(probabilities), width, 2))
    if (
        (base < -PARITY_ATOL).any()
        or (base > 1 + PARITY_ATOL).any()
        or abs(base.sum() - 1) > PARITY_ATOL
    ):
        raise ValueError
    # Verify both outputs before extracting the fitted class-1 axis.
    errors = base + values.sum(axis=1) - probabilities
    _array(errors, probabilities.shape)
    if np.max(np.abs(errors)) > ADDITIVITY_ATOL:
        raise ValueError


def _features(values):
    _array(values, (len(PREDICTOR_COLUMNS),))
    return tuple(
        FeatureValue(name, float(value))
        for name, value in zip(PREDICTOR_COLUMNS, values, strict=True)
    )


def _reconstruct(signed, origins, baseline, stored, dense_scores, sparse_scores, local):
    n = len(stored)
    transformed = baseline + signed.sum(axis=1)
    grouped = _group(signed, origins)
    _array(grouped, (n, len(PREDICTOR_COLUMNS)))
    reconstructed = baseline + grouped.sum(axis=1)
    residuals = reconstructed - stored
    for vector in (transformed, reconstructed):
        _array(vector, (n,))
        for reference in (stored, dense_scores, sparse_scores):
            if np.max(np.abs(vector - reference)) > ADDITIVITY_ATOL:
                raise ValueError
    if np.max(np.abs(transformed - reconstructed)) > ADDITIVITY_ATOL:
        raise ValueError
    features = _features(grouped[0] if local else np.abs(grouped).mean(axis=0))
    return features, transformed, residuals


def _run(engine, batch, result, local, number):
    start = perf_counter()
    reason = "invalid-request"
    try:
        with warnings.catch_warnings(), np.errstate(over="raise", invalid="raise"):
            warnings.simplefilter("error")
            if (
                type(engine) is not scoring.DetectionEngine
                or type(batch) is not ValidatedBatch
                or type(number) is not int
                or (local and not 0 <= number < len(batch.row_keys))
                or (not local and not 1 <= number <= MAX_SAMPLE)
            ):
                raise ValueError
            reason = "prediction-contract"
            frame, _ = batch.snapshot()
            if (
                type(result) is not PredictionResult
                or type(result._row_digest) is not bytes
            ):
                raise ValueError
            model = engine.model
            scoring._check_result(result, batch, model)
            pipe = engine._pipeline
            reason = "model-contract"
            classes = scoring._compatible(pipe, model)
            if model.family != "rf":
                return Unavailable("unsupported-model", perf_counter() - start)
            pre, clf = pipe[0], pipe[1]
            column = scoring._attack_column(clf.classes_)
            keys = _selection(batch.row_keys, local, number)
            n, width = len(keys), int(clf.n_features_in_)
            if not 1 <= n <= MAX_SAMPLE or not 1 <= width <= DENSE_BUDGET // (
                _BYTES_PER_CELL * n
            ):
                return Unavailable("dense-limit", perf_counter() - start)
            origins = _origins(pre, width)
            if scoring._forest_digest(pipe) != engine._rf_digest or any(
                tree.classes_.tolist() != [0, 1] for tree in clf.estimators_
            ):
                raise ValueError
            stored = np.array([result.rows[k].score for k in keys])
            decisions = np.array([result.rows[k].decision for k in keys])
            reason = "transformation"
            compute_start = perf_counter()
            sparse = _matrix(pre, frame.iloc[list(keys)], keys, width)
            reason = "score-mismatch"
            args = classes, stored, decisions, model.threshold
            expected, sparse_error = _scores(clf, sparse, *args)
            dense = sparse.toarray(order="C")
            _array(dense, (n, width))
            if np.count_nonzero(dense) != sparse.nnz or not np.array_equal(
                dense[sparse.nonzero()], sparse.data
            ):
                raise ValueError
            actual, dense_error = _scores(clf, dense, *args)
            parity = max(
                sparse_error, dense_error, float(np.max(np.abs(expected - actual)))
            )
            if parity > PARITY_ATOL:
                raise ValueError

            reason = "shap-computation"
            base, values = _tree_shap(clf, dense)
            reason = "shap-output"
            _validate_output(base, values, actual, width)
            baseline = float(base[column])
            reason = "additivity"
            features, transformed, residuals = _reconstruct(
                values[:, :, column],
                origins,
                baseline,
                stored,
                actual[:, column],
                expected[:, column],
                local,
            )
            compute_seconds = perf_counter() - compute_start

            reason = "state-drift"
            if (
                engine.model != model
                or engine._pipeline is not pipe
                or pipe[0] is not pre
                or pipe[1] is not clf
                or scoring._compatible(pipe, model) != classes
                or scoring._forest_digest(pipe) != engine._rf_digest
            ):
                raise ValueError
            scoring._check_result(result, batch, model)
            evidence = Evidence(
                batch.run_id,
                batch.input_sha256,
                batch.schema_version,
                model,
                classes,
                column,
                width,
                baseline,
                float(np.max(np.abs(transformed - stored))),
                float(np.max(np.abs(residuals))),
                parity,
                compute_seconds,
                perf_counter() - start,
            )
            if local:
                return LocalExplanation(
                    evidence, keys[0], float(stored[0]), float(residuals[0]), features
                )
            return GlobalExplanation(
                evidence, keys, len(batch.row_keys), number, n, features
            )
    except MemoryError:
        reason = "resources"
    except Warning:
        reason = "warning"
    except Exception:
        # No library string, exception, traceback or partial explanation escapes.
        pass
    return Unavailable(reason, perf_counter() - start)


def explain_local(
    engine: scoring.DetectionEngine,
    batch: ValidatedBatch,
    result: PredictionResult,
    *,
    row_key: int,
) -> LocalExplanation | Unavailable:
    """Explain one exact zero-based key of the current run."""
    return _run(engine, batch, result, True, row_key)


def explain_global(
    engine: scoring.DetectionEngine,
    batch: ValidatedBatch,
    result: PredictionResult,
    *,
    count: int = MAX_SAMPLE,
) -> GlobalExplanation | Unavailable:
    """Summarize a deterministic sample of the admitted batch only."""
    return _run(engine, batch, result, False, count)
