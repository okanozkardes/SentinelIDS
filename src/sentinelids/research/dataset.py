"""Read-only verification of the two prepared UNSW-NB15 partitions.

Call verify_dataset from trusted research code with an approved local inventory.
The manifest detects drift relative to that baseline. Establish its provenance
separately. The verifier returns aggregates only.
load_training_data separately returns private training records for development.
Feature equality does not establish network-event identity.
"""

import csv
import hashlib
import io
import json
import ntpath
import os
import re
from collections import Counter
from collections.abc import Iterator
from contextlib import ExitStack
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import BinaryIO

import numpy as np
import pandas as pd

from sentinelids.core.contracts import (
    CATEGORICAL_COLUMNS,
    EXCLUDED_COLUMNS,
    NUMERICAL_COLUMNS,
    PREDICTOR_COLUMNS,
    RAW_COLUMNS,
    SCHEMA_VERSION,
    TARGET_COLUMN,
)
from sentinelids.core.validation import (
    is_safe_category,
    validate_alignment,
    validate_binary_target,
    validate_predictor_frame,
)

_MANIFEST = "data/work/dataset_sha256.csv"
_SPLIT = "data/raw/CSV Files/Training and Testing Sets"
_FILES = {
    "training": f"{_SPLIT}/UNSW_NB15_training-set.csv",
    "testing": f"{_SPLIT}/UNSW_NB15_testing-set.csv",
    "features": "data/raw/CSV Files/NUSW-NB15_features.csv",
    "readme": "data/raw/ReadMe.pdf",
    "description": "data/raw/CSV Files/The UNSW-NB15 description.pdf",
}
_EXPECTED_ROWS = {"training": 175_341, "testing": 82_332}
_MANIFEST_HEADER = ("RelativePath", "SizeBytes", "Algorithm", "SHA256", "RecordedAtUTC")
_PREDICTORS = PREDICTOR_COLUMNS
_COLUMNS = RAW_COLUMNS
_CATEGORICAL = frozenset(CATEGORICAL_COLUMNS)
_EXCLUDED = EXCLUDED_COLUMNS
_MAX_BYTES = 128 * 1024**2
_RECORD_LIMIT = 64 * 1024
_MANIFEST_LIMIT = 64 * 1024
_SHA256 = re.compile(r"[0-9A-Fa-f]{64}")
_UTC = re.compile(
    r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}"
    r"(?:\.[0-9]{1,9})?(?:Z|\+00:00)"
)
_NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")
# csv.reader(strict=True) still accepts bare quotes inside unquoted fields.
_FIELD = r'(?:"(?:[^"]++|"")*+"|[^",\r\n]*+)'
_QUOTED_RECORD = re.compile(rf"{_FIELD}(?:,{_FIELD})*+(?:\r?\n|\r)?")


class VerificationError(Exception):
    """Safe failure of a verification run. No partial result is valid."""


class InventoryError(VerificationError):
    """A required regular file is missing, unsafe or unreadable."""


class ManifestError(VerificationError):
    """The reference inventory is malformed, incomplete or ambiguous."""


class IntegrityError(VerificationError):
    """A file disagrees with its approved reference."""


class SchemaError(VerificationError):
    """A partition violates the prepared CSV, predictor or target contract."""


@dataclass(frozen=True, slots=True)
class PartitionSummary:
    """Counts of predictor vectors within one original partition."""

    rows: int
    unique_feature_vectors: int
    duplicate_rows_beyond_first: int
    duplicate_groups: int
    duplicate_percentage: float


@dataclass(frozen=True, slots=True)
class OverlapSummary:
    """Count each shared vector once and all its rows on each side."""

    shared_unique_feature_vectors: int
    overlapping_training_rows: int
    overlapping_testing_rows: int
    training_overlap_percentage: float
    testing_overlap_percentage: float


@dataclass(frozen=True, slots=True)
class VerificationResult:
    """Returned only after every check succeeds. Findings are descriptive."""

    files_verified: int
    training: PartitionSummary
    testing: PartitionSummary
    conflicting_training_label_vectors: int
    overlap: OverlapSummary


@dataclass(frozen=True, slots=True)
class _Reference:
    size: int
    digest: str


def _check_policy() -> None:
    """Fail closed if the fixed positive allowlist loses its invariants."""
    names = set(_PREDICTORS)
    if (
        len(_COLUMNS) != 45
        or len(names) != 42
        or names & _EXCLUDED
        or not _CATEGORICAL <= names
        or len(names - _CATEGORICAL) != 39
        or _COLUMNS != ("id", *_PREDICTORS, "attack_cat", "label")
    ):
        raise SchemaError("Inconsistent predictor allowlist or excluded fields.")


def _open_file(root: Path, role: str, relative: str) -> BinaryIO:
    """Open only fixed project paths. Never resolve a path from CSV input."""
    path = root
    try:
        for component in relative.split("/"):
            path = path / component
            if path.is_symlink() or path.is_junction():
                raise InventoryError(f"{role}: linked paths are not allowed.")
        if not path.is_file():
            raise InventoryError(f"{role}: required regular file missing.")
        return path.open("rb")
    except OSError:
        raise InventoryError(f"{role}: cannot open required file.") from None


def _csv_rows(
    stream: BinaryIO,
    role: str,
    header: tuple[str, ...],
    reference: _Reference | None = None,
) -> Iterator[list[str]]:
    """Bound logical records, check raw headers and hash the bytes parsed."""
    error = ManifestError if role == "manifest" else SchemaError
    digest = hashlib.sha256()
    pieces: list[str] = []
    total = 0
    record_size = 0

    def lines() -> Iterator[str]:
        nonlocal total, record_size
        while raw := stream.readline(_RECORD_LIMIT - record_size + 1):
            record_size += len(raw)
            if record_size > _RECORD_LIMIT:
                raise error(f"{role}: CSV record exceeds the byte limit.")
            if reference is not None:
                digest.update(raw)
            encoding = "utf-8-sig" if total == 0 else "utf-8"
            total += len(raw)
            text = raw.decode(encoding)
            if "\x00" in text:
                raise error(f"{role}: NUL in CSV input.")
            pieces.append(text)
            yield text

    reader = csv.reader(lines(), strict=True)
    try:
        for index, row in enumerate(reader):
            record = "".join(pieces)
            pieces.clear()
            record_size = 0
            if '"' in record and not _QUOTED_RECORD.fullmatch(record):
                raise error(f"{role}: invalid CSV quoting.")
            if index == 0:
                if len(set(row)) != len(row):
                    raise error(f"{role}: duplicate column names.")
                if tuple(row) != header:
                    raise error(f"{role}: unexpected header names, count or order.")
                continue
            if len(row) != len(header):
                raise error(f"{role}: malformed record, expected {len(header)} fields.")
            yield row
    except (UnicodeDecodeError, csv.Error):
        raise error(f"{role}: invalid UTF-8 or malformed CSV.") from None

    if reader.line_num == 0:
        raise error(f"{role}: missing CSV header.")
    if reference is not None and (
        total != reference.size or digest.hexdigest() != reference.digest
    ):
        raise IntegrityError(f"{role}: parsed bytes differ from the manifest.")


def _read_manifest(
    stream: BinaryIO, approved_digest: str | None
) -> dict[str, _Reference]:
    """Require a one-to-one mapping from the five fixed paths to references."""
    data = stream.read(_MANIFEST_LIMIT + 1)
    if len(data) > _MANIFEST_LIMIT:
        raise ManifestError("Manifest exceeds the byte limit.")
    if approved_digest is not None:
        if not isinstance(approved_digest, str) or not _SHA256.fullmatch(
            approved_digest
        ):
            raise ManifestError("Invalid independent manifest SHA-256.")
        if hashlib.sha256(data).hexdigest() != approved_digest.lower():
            raise IntegrityError("Manifest differs from its independent SHA-256.")

    roles = {path: role for role, path in _FILES.items()}
    refs: dict[str, _Reference] = {}
    rows = _csv_rows(io.BytesIO(data), "manifest", _MANIFEST_HEADER)
    for relative, size, algorithm, digest, recorded in rows:
        key = relative.replace("\\", "/").removeprefix("./")
        role = roles.get(key)
        if role is None:
            raise ManifestError("Manifest contains an unexpected relative path.")
        if role in refs:
            raise ManifestError(f"{role}: duplicate manifest entry.")
        if not re.fullmatch(r"[1-9][0-9]{0,18}", size):
            raise ManifestError(f"{role}: invalid positive byte count.")
        if algorithm.upper() not in ("SHA256", "SHA-256") or not _SHA256.fullmatch(
            digest
        ):
            raise ManifestError(f"{role}: invalid SHA-256 algorithm or digest.")
        try:
            if not _UTC.fullmatch(recorded):
                raise ValueError
            datetime.fromisoformat(recorded)
        except ValueError:
            raise ManifestError(f"{role}: invalid UTC timestamp.") from None
        refs[role] = _Reference(int(size), digest.lower())
    for role in _FILES:
        if role not in refs:
            raise ManifestError(f"{role}: missing manifest entry.")
    return refs


def _verify_file(stream: BinaryIO, role: str, reference: _Reference) -> None:
    """Check byte length and stream SHA-256 before parsing any partition."""
    if stream.seek(0, io.SEEK_END) != reference.size:
        raise IntegrityError(f"{role}: file size mismatch.")
    stream.seek(0)
    if hashlib.file_digest(stream, "sha256").hexdigest() != reference.digest:
        raise IntegrityError(f"{role}: SHA-256 mismatch.")
    stream.seek(0)


def _canonical_number(value: str, role: str, column: str) -> str:
    """Encode sign, exact coefficient and exponent without context rounding."""
    if not _NUMBER.fullmatch(value):
        raise SchemaError(f"{role}: expected a finite decimal in {column}.")
    try:
        number = Decimal(value)
    except InvalidOperation:
        raise SchemaError(f"{role}: invalid decimal in {column}.") from None
    if not number.is_finite():
        raise SchemaError(f"{role}: non-finite number in {column}.")
    if number.is_zero():
        return "0"
    sign, digits, exponent = number.as_tuple()
    coefficient = "".join(map(str, digits))
    trimmed = coefficient.rstrip("0")
    exponent += len(coefficient) - len(trimmed)
    return f"{sign}:{trimmed}:{exponent}"


def _fingerprint(predictors: list[str], role: str) -> bytes:
    """Hash the ordered 42 strings using the Block 13.6 representation."""
    values = []
    for name, value in zip(_PREDICTORS, predictors, strict=True):
        if name in _CATEGORICAL:
            if not value.strip():
                raise SchemaError(f"{role}: empty categorical field {name}.")
            values.append(value)
        else:
            values.append(_canonical_number(value, role, name))
    payload = json.dumps(values, ensure_ascii=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).digest()


def _scan_partition(
    stream: BinaryIO, role: str, reference: _Reference
) -> tuple[Counter[bytes], int]:
    """Retain counts by digest and training-only label presence bits."""
    counts: Counter[bytes] = Counter()
    label_masks: dict[bytes, int] = {}
    expected = _EXPECTED_ROWS[role]
    count = 0
    training_classes: set[str] = set()
    for row in _csv_rows(stream, role, _COLUMNS, reference):
        count += 1
        if count > expected:
            raise SchemaError(f"{role}: more than {expected} data records.")
        if row[-1] not in ("0", "1"):
            raise SchemaError(f"{role}: expected a binary label.")
        key = _fingerprint(row[1:-2], role)
        counts[key] += 1
        if role == "training":
            training_classes.add(row[-1])
            bit = 1 if row[-1] == "0" else 2
            label_masks[key] = label_masks.get(key, 0) | bit
    if count != expected:
        raise SchemaError(f"{role}: expected {expected} data records, found {count}.")
    if role == "training" and training_classes != {"0", "1"}:
        raise SchemaError("training: both binary classes must be present.")
    return counts, sum(mask == 3 for mask in label_masks.values())


def _summarize(counts: Counter[bytes]) -> PartitionSummary:
    rows = counts.total()
    duplicates = rows - len(counts)
    return PartitionSummary(
        rows=rows,
        unique_feature_vectors=len(counts),
        duplicate_rows_beyond_first=duplicates,
        duplicate_groups=sum(n > 1 for n in counts.values()),
        duplicate_percentage=100 * duplicates / rows,
    )


def _overlap(train: Counter[bytes], test: Counter[bytes]) -> OverlapSummary:
    shared = training_rows = testing_rows = 0
    for key, occurrences in test.items():
        if key in train:
            shared += 1
            training_rows += train[key]
            testing_rows += occurrences
    return OverlapSummary(
        shared_unique_feature_vectors=shared,
        overlapping_training_rows=training_rows,
        overlapping_testing_rows=testing_rows,
        training_overlap_percentage=100 * training_rows / train.total(),
        testing_overlap_percentage=100 * testing_rows / test.total(),
    )


def verify_dataset(
    project_root: str | Path, *, approved_manifest_sha256: str | None = None
) -> VerificationResult:
    """Verify the original prepared split and return aggregate diagnostics.

    Use only an authorized project root and an already approved, protected
    data/work/dataset_sha256.csv. If supplied, the independently obtained
    approved_manifest_sha256 also pins the bytes of that manifest.

    Raises VerificationError on inventory, manifest, integrity or data errors.
    Duplicate vectors, conflicting training targets and overlap are findings.
    Both training classes must be present. Test targets undergo binary syntax
    validation only. No files are written.
    """
    _check_policy()
    root = Path(project_root)
    try:
        with ExitStack() as stack:
            manifest = stack.enter_context(_open_file(root, "manifest", _MANIFEST))
            streams = {
                role: stack.enter_context(_open_file(root, role, path))
                for role, path in _FILES.items()
            }
            refs = _read_manifest(manifest, approved_manifest_sha256)
            for role, stream in streams.items():
                _verify_file(stream, role, refs[role])
            train, conflicts = _scan_partition(
                streams["training"], "training", refs["training"]
            )
            test, _ = _scan_partition(streams["testing"], "testing", refs["testing"])
    except OSError:
        raise InventoryError("Cannot read or close a required input.") from None

    return VerificationResult(
        files_verified=len(refs),
        training=_summarize(train),
        testing=_summarize(test),
        conflicting_training_label_vectors=conflicts,
        overlap=_overlap(train, test),
    )


def _read_bounded(root: Path, role: str, path: str, limit: int) -> bytes:
    with _open_file(root, role, path) as stream:
        info = os.fstat(stream.fileno())
        if info.st_nlink > 1:
            raise InventoryError(f"{role}: hard links are not accepted.")
        if info.st_size > limit:
            raise InventoryError(f"{role}: input exceeds its byte limit.")
        data = stream.read(limit + 1)
        if len(data) > limit:
            raise InventoryError(f"{role}: input exceeds its byte limit.")
        return data


def _training_snapshot(
    root: Path,
    pin: str | None,
    *,
    read,
    manifest_path: str,
    training_path: str,
    max_bytes: int,
    strict_aliases: bool = True,
) -> tuple[bytes, str]:
    """Verify just the training entry. No manifest path is opened as input."""
    manifest = read(root, "manifest", manifest_path, _MANIFEST_LIMIT)
    if pin is not None:
        if not isinstance(pin, str) or not _SHA256.fullmatch(pin):
            raise ManifestError("Manifest failed the independent SHA-256 check.")
        if hashlib.sha256(manifest).hexdigest() != pin.lower():
            raise IntegrityError("Manifest failed the independent SHA-256 check.")
    records = _csv_rows(io.BytesIO(manifest), "manifest", _MANIFEST_HEADER)
    match = None
    for name, size, algorithm, digest, stamp in records:
        key = name.replace("\\", "/").removeprefix("./")
        # Reject additional Windows path aliases in the loader without changing EDA.
        if strict_aliases:
            normalized = ntpath.normpath(key).replace("\\", "/")
            normalized = "/".join(part.rstrip(" .") for part in normalized.split("/"))
            if (
                normalized.casefold() == training_path.casefold()
                and key != training_path
            ):
                raise ManifestError(
                    "Ambiguous or noncanonical training manifest entry."
                )
        if key.casefold() != training_path.casefold():
            continue
        if match is not None or key != training_path:
            raise ManifestError("Ambiguous or noncanonical training manifest entry.")
        if (
            not re.fullmatch(r"[1-9][0-9]{0,18}", size)
            or algorithm.upper() not in {"SHA256", "SHA-256"}
            or not _SHA256.fullmatch(digest)
            or not _UTC.fullmatch(stamp)
        ):
            raise ManifestError("Malformed training manifest entry.")
        try:
            datetime.fromisoformat(stamp)
        except ValueError:
            raise ManifestError("Invalid training manifest timestamp.") from None
        match = int(size), digest.lower()
    if match is None:
        raise ManifestError("Training manifest entry missing.")
    raw = read(root, "training", training_path, max_bytes)
    actual = hashlib.sha256(raw).hexdigest()
    if (len(raw), actual) != match:
        raise IntegrityError("Training byte count or SHA-256 mismatch.")
    return raw, actual


@dataclass(frozen=True, slots=True, repr=False)
class TrainingDataset:
    """Private row-aligned development inputs. Treat pandas contents as read-only."""

    predictors: pd.DataFrame
    target: pd.Series
    group_ids: tuple[str, ...]
    dataset_sha256: str
    schema_version: str


def _parse_training(raw: bytes, digest: str) -> TrainingDataset:
    """Use one strict record iterator for lexical identity, X and y."""
    expected = _EXPECTED_ROWS["training"]
    columns = {name: np.empty(expected, dtype=np.float64) for name in NUMERICAL_COLUMNS}
    columns.update(
        {name: np.empty(expected, dtype=object) for name in CATEGORICAL_COLUMNS}
    )
    labels = np.empty(expected, dtype=np.int8)
    groups = []
    numbers = [(_COLUMNS.index(name), columns[name]) for name in NUMERICAL_COLUMNS]
    categories = [(_COLUMNS.index(name), columns[name]) for name in CATEGORICAL_COLUMNS]
    rows = _csv_rows(io.BytesIO(raw), "training", _COLUMNS)
    for i, row in enumerate(rows):
        if i >= expected:
            raise SchemaError("Too many training records.")
        if row[-1] not in ("0", "1"):
            raise SchemaError("Invalid binary training label.")
        if not is_safe_category(row[-2]):
            raise SchemaError("Invalid training category.")
        groups.append(_fingerprint(row[1:-2], "training").hex())
        labels[i] = int(row[-1])
        for pos, values in categories:
            values[i] = row[pos]
        for pos, values in numbers:
            values[i] = float(row[pos])
    if len(groups) != expected:
        raise SchemaError("Unexpected training record count.")
    predictors = pd.DataFrame(columns, columns=PREDICTOR_COLUMNS, copy=False)
    target = pd.Series(labels, name=TARGET_COLUMN, copy=False)
    validate_predictor_frame(predictors)
    validate_binary_target(target)
    validate_alignment(predictors, target)
    return TrainingDataset(predictors, target, tuple(groups), digest, SCHEMA_VERSION)


def load_training_data(
    root: Path, *, manifest_sha256: str | None = None
) -> TrainingDataset:
    """Read the fixed training snapshot under a trusted, stable project root.

    An independent pin optionally authenticates the local inventory bytes.
    Raises VerificationError on unsafe inputs. Never opens other partitions.
    """
    _check_policy()
    if not isinstance(root, Path):
        raise InventoryError("Expected a trusted project root Path.")
    try:
        if root.is_symlink() or root.is_junction() or not root.is_dir():
            raise InventoryError("Invalid project root.")
        raw, digest = _training_snapshot(
            root,
            manifest_sha256,
            read=_read_bounded,
            manifest_path=_MANIFEST,
            training_path=_FILES["training"],
            max_bytes=_MAX_BYTES,
        )
        return _parse_training(raw, digest)
    except OSError:
        raise InventoryError("Unable to read training inputs.") from None
    except (ValueError, ArithmeticError, TypeError):
        raise SchemaError("Invalid training predictors, labels or alignment.") from None
