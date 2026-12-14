"""Shared attack score extraction and bounded, in-memory fixture inference."""

import warnings
from dataclasses import dataclass, field
from hashlib import sha256
from struct import Struct
from uuid import UUID, uuid4

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeClassifier
from sklearn.utils.validation import check_is_fitted

from . import metrics
from .contracts import (
    ENGINEERING_MODELS,
    SCHEMA_VERSION,
    ModelReference,
    Prediction,
    PredictionResult,
)
from .preprocessing import SentinelPreprocessor
from .validation import InputError, LimitError, ValidatedBatch

MAX_BATCH_SIZE = 1024
_TYPES = {
    "lr": LogisticRegression,
    "dt": DecisionTreeClassifier,
    "rf": RandomForestClassifier,
}
_ROW = Struct(">IdB")


class CompatibilityError(ValueError):
    """Unsupported or inconsistent fitted state."""


class ComputationError(RuntimeError):
    """No predictions were published."""


class EvaluationError(ValueError):
    """Optional user-input evaluation failed or is unavailable."""


def _safe(error, message, operation, *args):
    # Raise after leaving the handler so even __context__ carries no private text.
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            return operation(*args)
    except Exception:
        pass
    raise error(message)


def _attack_column(classes):
    if (
        not isinstance(classes, np.ndarray)
        or classes.shape != (2,)
        or classes.dtype.kind not in "iu"
        or set(classes.tolist()) != {0, 1}
        or np.ma.isMaskedArray(classes)
    ):
        raise ValueError("Invalid fitted binary classes.")
    return classes.tolist().index(1)


def attack_scores(classes, probabilities, rows: int) -> np.ndarray:
    column = _attack_column(classes)
    p = probabilities
    if (
        type(rows) is not int
        or rows <= 0
        or not isinstance(p, np.ndarray)
        or np.ma.isMaskedArray(p)
        or p.shape != (rows, 2)
        or p.dtype.kind != "f"
        or not np.isfinite(p).all()
        or (p < 0).any()
        or (p > 1).any()
        or not np.allclose(p.sum(axis=1), 1.0, rtol=0, atol=1e-12)
    ):
        raise ValueError("Invalid validation probabilities.")
    return p[:, column]


def _require(condition):
    if not condition:
        raise ValueError("inconsistent-contract")


def _reference(family, version):
    _require(type(family) is str and family in _TYPES)
    _require(type(version) is UUID and version.version == 4)
    spec = ENGINEERING_MODELS[family]
    threshold = metrics.check_probability(spec.threshold)
    return ModelReference(family, "synthetic-" + spec.code, version, threshold)


def _compatible(pipeline, model):
    family = model.family
    _require(
        type(model) is ModelReference
        and type(model.threshold) is float
        and model == _reference(family, model.version)
        and type(pipeline) is Pipeline
        and pipeline.memory is None
        and pipeline.verbose is False
        and [name for name, _ in pipeline.steps] == ["preprocessor", "classifier"]
    )
    pre, clf = pipeline[0], pipeline[1]
    _require(
        type(pre) is SentinelPreprocessor
        and pre.model_family == family
        and type(clf) is _TYPES[family]
    )
    width = len(pre.get_feature_mapping())
    check_is_fitted(clf)
    _require(clf.n_features_in_ == width)
    _attack_column(clf.classes_)
    if family == "lr":
        _require(
            clf.coef_.shape == (1, width)
            and clf.intercept_.shape == (1,)
            and np.isfinite(clf.coef_).all()
            and np.isfinite(clf.intercept_).all()
        )
    else:
        _require(clf.n_outputs_ == 1 and clf.n_classes_ == 2)
        trees = (clf,) if family == "dt" else clf.estimators_
        if family == "rf":
            _require(len(trees) == clf.n_estimators > 0)
        for tree in trees:
            _require(
                type(tree) is DecisionTreeClassifier
                and tree.n_features_in_ == tree.tree_.n_features == width
                and tree.n_outputs_ == tree.tree_.n_outputs == 1
                and tree.n_classes_ == 2
                and tree.tree_.n_classes.tolist() == [2]
            )
    return tuple(clf.classes_.tolist())


def _forest_digest(pipeline):
    """Detect fitted RF drift even when a selected score happens to agree.

    Internal correlation only. Hash column origins and prediction/path state,
    excluding process-specific addresses and padding in native node records.
    """
    pre, clf = pipeline.steps[0][1], pipeline.steps[1][1]
    h = sha256()
    for feature in pre.get_feature_mapping():
        h.update(repr(feature).encode("utf-8"))
    h.update(clf.classes_.tobytes())
    for estimator in clf.estimators_:
        tree = estimator.tree_
        h.update(tree.node_count.to_bytes(8))
        h.update(estimator.classes_.tobytes())
        for values in (
            tree.children_left,
            tree.children_right,
            tree.feature,
            tree.threshold,
            tree.missing_go_to_left,
            tree.weighted_n_node_samples,
            tree.value,
        ):
            h.update(values.tobytes())
    return h.digest()


def _decide(scores, threshold):
    cut = metrics.check_probability(threshold)
    return scores.astype(np.result_type(scores.dtype, np.float64), copy=False) >= cut


def _digest(rows):
    h = sha256()
    for row in rows:
        h.update(_ROW.pack(row.row_key, row.score, row.decision))
    return h.digest()


def _check_result(result, batch, model):
    _require(
        type(result) is PredictionResult
        and result._batch_token is batch._token
        and result.schema_version == batch.schema_version == SCHEMA_VERSION
        and result.input_sha256 == batch.input_sha256
        and result.run_id == batch.run_id
        and type(result.model) is ModelReference
        and result.model == model
        and type(result.model.threshold) is float
        and type(result.rows) is tuple
        and len(result.rows) == len(batch.row_keys)
        and type(result.normal) is int
        and type(result.attack) is int
    )
    threshold = metrics.check_probability(model.threshold)
    attacks = 0
    for key, row in zip(batch.row_keys, result.rows, strict=True):
        _require(
            type(row) is Prediction
            and type(row.row_key) is int
            and row.row_key == key
            and type(row.score) is float
            and type(row.decision) is int
            and row.decision == int(metrics.check_probability(row.score) >= threshold)
        )
        attacks += row.decision
    _require(
        attacks == result.attack
        and result.normal == len(result.rows) - attacks
        and result._row_digest == _digest(result.rows)
    )


def _predict(pipeline, model, classes, batch, frame, size):
    rows = []
    for start in range(0, len(frame), size):
        chunk = frame.iloc[start : start + size]
        keys = batch.row_keys[start : start + size]
        _require(tuple(chunk.index) == keys)
        p = pipeline.predict_proba(chunk)
        labels = pipeline[1].classes_
        scores = attack_scores(labels, p, len(keys))
        _require(
            tuple(labels.tolist()) == classes
            and tuple(chunk.index) == keys
            and scores.ndim == 1
            and scores.dtype.itemsize <= 8
        )
        decisions = _decide(scores, model.threshold)
        rows.extend(
            Prediction(key, float(score), int(decision))
            for key, score, decision in zip(keys, scores, decisions, strict=True)
        )
    attacks = sum(r.decision for r in rows)
    result = PredictionResult(
        SCHEMA_VERSION,
        batch.run_id,
        batch.input_sha256,
        model,
        tuple(rows),
        len(rows) - attacks,
        attacks,
        batch._token,
        _digest(rows),
    )
    _check_result(result, batch, model)
    return result


@dataclass(frozen=True, slots=True, repr=False)
class UserInputEvaluation:
    run_id: UUID
    input_sha256: str
    model: ModelReference
    measurement: metrics.Measurement
    scope: str = field(default="user-input-only", init=False)


def _evaluate(batch, result, model):
    _require(type(batch) is ValidatedBatch and batch.evaluation_eligible)
    _, target = batch.snapshot()
    _require(model == _reference(model.family, model.version))
    _check_result(result, batch, model)
    scores = pd.Series([r.score for r in result.rows], index=pd.Index(batch.row_keys))
    m = metrics.binary_metrics(target, scores, model.threshold)
    counts = m.counts
    _require(
        m.threshold == model.threshold
        and counts.tp + counts.fp == result.attack
        and counts.tn + counts.fn == result.normal
        and counts.tp + counts.fn == int(target.sum())
    )
    return UserInputEvaluation(batch.run_id, batch.input_sha256, model, m)


@dataclass(frozen=True, slots=True, init=False, repr=False)
class DetectionEngine:
    """Trusted caller, synthetic fixtures only. Cannot approve or load a model."""

    _pipeline: Pipeline
    model: ModelReference
    _rf_digest: bytes | None

    def __init__(self, pipeline: Pipeline, *, family: str):
        ref = _safe(CompatibilityError, "model-reference", _reference, family, uuid4())
        _safe(CompatibilityError, "pipeline", _compatible, pipeline, ref)
        digest = (
            _safe(CompatibilityError, "pipeline", _forest_digest, pipeline)
            if family == "rf"
            else None
        )
        object.__setattr__(self, "_rf_digest", digest)
        object.__setattr__(self, "_pipeline", pipeline)
        object.__setattr__(self, "model", ref)

    def predict(
        self, batch: ValidatedBatch, *, batch_size: int = MAX_BATCH_SIZE
    ) -> PredictionResult:
        if type(batch_size) is not int or not 1 <= batch_size <= MAX_BATCH_SIZE:
            raise LimitError("batch-size")
        if type(batch) is not ValidatedBatch:
            raise InputError("batch-contract")
        frame, _ = _safe(InputError, "batch-contract", batch.snapshot)
        classes = _safe(
            CompatibilityError, "pipeline", _compatible, self._pipeline, self.model
        )
        return _safe(
            ComputationError,
            "inference",
            _predict,
            self._pipeline,
            self.model,
            classes,
            batch,
            frame,
            batch_size,
        )

    def evaluate(
        self, batch: ValidatedBatch, result: PredictionResult
    ) -> UserInputEvaluation:
        return _safe(
            EvaluationError, "evaluation", _evaluate, batch, result, self.model
        )
