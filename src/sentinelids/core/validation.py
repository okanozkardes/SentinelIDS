"""Strict internal validation and bounded TB1 CSV admission."""

import hashlib
import math
import re
import warnings
from array import array
from dataclasses import dataclass, field
from uuid import UUID, uuid4

import numpy as np
import pandas as pd
from pandas.api.types import is_float_dtype, is_integer_dtype

from .contracts import (
    ATTACK_LABEL,
    CATEGORICAL_COLUMNS,
    NORMAL_LABEL,
    NUMERICAL_COLUMNS,
    PREDICTOR_COLUMNS,
    RAW_COLUMNS,
    SCHEMA_VERSION,
    TARGET_COLUMN,
)


class ValidationError(ValueError):
    """Invalid internal predictors, target or row correspondence."""


def is_safe_category(value: object) -> bool:
    """Apply the EDA safety rule without modifying the category."""
    return (
        isinstance(value, str)
        and bool(value.strip())
        and value.isprintable()
        and (value == "-" or not value.lstrip().startswith(("=", "+", "-", "@")))
    )


def validate_predictor_frame(frame: pd.DataFrame) -> pd.DataFrame:
    """Return the original frame after checking typed, ordered model inputs."""
    if (
        not isinstance(frame, pd.DataFrame)
        or frame.empty
        or not all(isinstance(c, str) for c in frame.columns)
        or tuple(frame.columns) != PREDICTOR_COLUMNS
    ):
        raise ValidationError("Expected a nonempty frame with ordered predictors.")
    for name in NUMERICAL_COLUMNS:
        column = frame[name]
        if not (is_integer_dtype(column.dtype) or is_float_dtype(column.dtype)):
            raise ValidationError("Expected real numerical predictors.")
        try:
            with np.errstate(over="raise", invalid="raise"):
                values = column.to_numpy(dtype=np.float64, na_value=np.nan)
        except (ArithmeticError, ValueError, TypeError):
            raise ValidationError("Numerical conversion failed.") from None
        if not np.isfinite(values).all():
            raise ValidationError("Expected finite numerical predictors.")
    for name in CATEGORICAL_COLUMNS:
        if not all(map(is_safe_category, frame[name])):
            raise ValidationError("Invalid categorical predictor.")
    return frame


def validate_binary_target(
    target: pd.Series, *, require_both_classes: bool = True
) -> pd.Series:
    """Accept only nonmissing integer Series, including nullable integer dtypes."""
    if (
        not isinstance(require_both_classes, bool)
        or not isinstance(target, pd.Series)
        or target.empty
        or not is_integer_dtype(target.dtype)
        or target.isna().any()
        or not target.isin((NORMAL_LABEL, ATTACK_LABEL)).all()
        or (require_both_classes and target.nunique() != 2)
    ):
        raise ValidationError(
            "Expected valid integer binary targets and class coverage."
        )
    return target


def validate_alignment(predictors: pd.DataFrame, target: pd.Series) -> None:
    """Require the same unambiguous ordered row keys at supervised boundaries."""
    if not isinstance(predictors, pd.DataFrame) or not isinstance(target, pd.Series):
        raise ValidationError("Expected predictors and a target Series.")
    try:
        valid = (
            not predictors.empty
            and len(predictors) == len(target)
            and predictors.index.is_unique
            and target.index.is_unique
            and not predictors.index.to_frame(index=False).isna().any().any()
            and predictors.index.equals(target.index)
            and predictors.index.dtype == target.index.dtype
        )
    except (ValueError, TypeError):
        valid = False
    if not valid:
        raise ValidationError("Missing, ambiguous or misaligned row keys.")


MAX_BYTES = 67_108_864
MAX_ROWS = 100_000
MAX_RECORD_BYTES = 65_536
MAX_FIELD_BYTES = 4_096
MAX_FIELDS = len(RAW_COLUMNS)
_NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")
_SPECIAL = re.compile(rb'[,"\r\n]')
_BOM = b"\xef\xbb\xbf"


class InputError(ValidationError):
    """Malformed CSV or invalid predictor batch."""


class LimitError(ValidationError):
    """Admission budget exhausted."""


@dataclass(frozen=True, slots=True)
class UploadLimits:
    """Only stricter local budgets may be injected."""

    bytes: int = MAX_BYTES
    rows: int = MAX_ROWS
    record: int = MAX_RECORD_BYTES
    field: int = MAX_FIELD_BYTES

    def check(self):
        for n, cap in (
            (self.bytes, MAX_BYTES),
            (self.rows, MAX_ROWS),
            (self.record, MAX_RECORD_BYTES),
            (self.field, MAX_FIELD_BYTES),
        ):
            if type(n) is not int or not 1 <= n <= cap:
                raise LimitError("invalid-budget")


def _field(data, start, record_end, limit):
    """Scan at most the remaining budget plus one byte. Quotes count on wire."""
    end = min(start + limit, record_end)
    stop = min(end + 1, len(data))
    quoted = data.startswith(b'"', start)
    if quoted:
        pos = start + 1
        while True:
            quote = data.find(b'"', pos, stop)
            if quote < 0:
                if len(data) <= end:
                    raise InputError("quoting")
                pos = end + 1
                break
            pos = quote + 1
            if not data.startswith(b'"', pos):
                break
            pos += 1
    else:
        match = _SPECIAL.search(data, start, stop)
        pos = match.start() if match else stop
    if pos > end:
        raise LimitError("record-limit" if end == record_end else "field-limit")
    raw = data[start:pos]
    if quoted:
        raw = raw[1:-1].replace(b'""', b'"')
    if b"\x00" in raw:
        raise InputError("nul")
    return raw.decode("utf-8"), pos


def _records(data, limits):
    pos = len(_BOM) if data.startswith(_BOM) else 0
    number = 0
    while pos < len(data):
        if number > limits.rows:
            raise LimitError("row-limit")
        end = pos + limits.record
        fields = []
        while True:
            if pos > end:
                raise LimitError("record-limit")
            value, pos = _field(data, pos, end, limits.field)
            fields.append(value)
            if pos == len(data):
                break
            if data.startswith(b"\r\n", pos):
                pos += 2
                break
            if data[pos] == 10:
                pos += 1
                break
            if data[pos] != 44:
                raise InputError("delimiter-or-quote")
            if len(fields) == MAX_FIELDS:
                raise LimitError("column-limit")
            pos += 1
        if len(fields) == 1 and not fields[0]:
            raise InputError("blank-record")
        number += 1
        yield fields


@dataclass(frozen=True, slots=True, repr=False)
class ValidatedBatch:
    """Store immutable columns. Every pandas view is a fresh private copy."""

    schema_version: str
    run_id: UUID
    input_sha256: str
    row_keys: tuple[int, ...]
    evaluation_reason: str | None
    _numbers: tuple[bytes, ...]
    _categories: tuple[tuple[str, ...], ...]
    _labels: bytes | None
    _token: object = field(default_factory=object, init=False, compare=False)

    @property
    def evaluation_eligible(self):
        return self.evaluation_reason is None

    @property
    def warning(self) -> str | None:
        if self.evaluation_reason == "invalid-label":
            return "Invalid or missing labels. Evaluation disabled for this batch."
        return None

    @property
    def predictors(self):
        columns = {
            name: np.frombuffer(buf, dtype=np.float64)
            for name, buf in zip(NUMERICAL_COLUMNS, self._numbers, strict=True)
        }
        columns.update(zip(CATEGORICAL_COLUMNS, self._categories, strict=True))
        return pd.DataFrame(
            columns, columns=PREDICTOR_COLUMNS, index=pd.Index(self.row_keys), copy=True
        )

    @property
    def target(self):
        if self._labels is None:
            return None
        return pd.Series(
            np.frombuffer(self._labels, dtype=np.uint8),
            name=TARGET_COLUMN,
            index=pd.Index(self.row_keys),
            copy=True,
        )

    def snapshot(self):
        """Recheck identity, exact sequential correspondence and isolated target."""
        keys = self.row_keys
        if (
            self.schema_version != SCHEMA_VERSION
            or type(self.run_id) is not UUID
            or self.run_id.version != 4
            or type(self.input_sha256) is not str
            or not re.fullmatch("[0-9a-f]{64}", self.input_sha256)
            or type(keys) is not tuple
            or not 1 <= len(keys) <= MAX_ROWS
            or any(type(k) is not int or k != i for i, k in enumerate(keys))
            or type(self._numbers) is not tuple
            or len(self._numbers) != len(NUMERICAL_COLUMNS)
            or any(
                type(buf) is not bytes or len(buf) != 8 * len(keys)
                for buf in self._numbers
            )
            or type(self._categories) is not tuple
            or len(self._categories) != len(CATEGORICAL_COLUMNS)
            or any(
                type(col) is not tuple or len(col) != len(keys)
                for col in self._categories
            )
            or (
                self._labels is not None
                and (type(self._labels) is not bytes or len(self._labels) != len(keys))
            )
            or self.evaluation_reason not in (None, "label-absent", "invalid-label")
            or self.evaluation_eligible != (self._labels is not None)
        ):
            raise InputError("batch-contract")
        frame = validate_predictor_frame(self.predictors)
        target = self.target
        if target is not None:
            validate_binary_target(target, require_both_classes=False)
            validate_alignment(frame, target)
        return frame, target


def _admit(data, limits):
    if type(limits) is not UploadLimits:
        raise LimitError("invalid-budget")
    limits.check()
    if type(data) is not bytes or not data:
        raise InputError("expected-csv-bytes")
    if len(data) > limits.bytes:
        raise LimitError("byte-limit")
    records = _records(data, limits)
    header = next(records, [])
    names = set(header)
    if len(names) != len(header) or not set(PREDICTOR_COLUMNS) <= names <= set(
        RAW_COLUMNS
    ):
        raise InputError("header")
    numbers = [(header.index(c), array("d")) for c in NUMERICAL_COLUMNS]
    categories = [(header.index(c), []) for c in CATEGORICAL_COLUMNS]
    label = header.index(TARGET_COLUMN) if TARGET_COLUMN in names else None
    reason = "label-absent" if label is None else None
    labels = bytearray()
    count = 0
    for row in records:
        if len(row) != len(header):
            raise InputError("ragged-record")
        for i, column in numbers:
            if not _NUMBER.fullmatch(row[i]) or not math.isfinite(x := float(row[i])):
                raise InputError("numeric")
            column.append(x)
        for i, column in categories:
            if not is_safe_category(row[i]):
                raise InputError("category")
            column.append(row[i])
        if reason is None:
            if row[label] in ("0", "1"):
                labels.append(int(row[label]))
            else:
                reason = "invalid-label"
                labels.clear()
        count += 1
    if not count:
        raise InputError("empty-table")
    batch = ValidatedBatch(
        SCHEMA_VERSION,
        uuid4(),
        hashlib.sha256(data).hexdigest(),
        tuple(range(count)),
        reason,
        tuple(col.tobytes() for _, col in numbers),
        tuple(tuple(col) for _, col in categories),
        bytes(labels) if reason is None else None,
    )
    batch.snapshot()
    return batch


def admit_csv(data: bytes, *, limits: UploadLimits = UploadLimits()) -> ValidatedBatch:
    """Admit exactly one immutable upload. Never propagate decoder payloads."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            return _admit(data, limits)
    except (InputError, LimitError):
        raise
    except UnicodeError:
        error = InputError("encoding")
    except MemoryError:
        error = LimitError("resources")
    except Exception:
        error = InputError("invalid-input")
    raise error
