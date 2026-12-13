"""Read-only synthetic training snapshots with no reliance on a real repository."""

import csv
import hashlib
import io
import re
from pathlib import Path

import pandas as pd
import pytest

from sentinelids.core.contracts import PREDICTOR_COLUMNS, RAW_COLUMNS, SCHEMA_VERSION
from sentinelids.research import dataset as ds

TRAIN = "data/raw/CSV Files/Training and Testing Sets/UNSW_NB15_training-set.csv"
MANIFEST = "data/work/dataset_sha256.csv"
STAMP = "2026-12-13T00:00:00Z"


def csv_bytes(records):
    buf = io.StringIO(newline="")
    csv.writer(buf).writerows(records)
    return buf.getvalue().encode("utf-8-sig")


def write(root, raw, edit=None):
    record = [
        TRAIN,
        len(raw),
        "SHA-256",
        hashlib.sha256(raw).hexdigest().upper(),
        STAMP,
    ]
    rows = [ds._MANIFEST_HEADER, record]
    if edit:
        edit(rows)
    for name, data in ((TRAIN, raw), (MANIFEST, csv_bytes(rows))):
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)


@pytest.fixture
def records(monkeypatch):
    rows = [list(RAW_COLUMNS)]
    for i, dur in enumerate(
        ["-0", "0.000e+2", "1.00", "1e0", "9007199254740992", "9007199254740993", "1"]
    ):
        record = dict.fromkeys(RAW_COLUMNS, "0")
        record.update(
            id=str(i),
            dur=dur,
            proto=" tcp " if i != 6 else "TCP",
            service="-",
            state="NA",
            label=str(i % 2),
            attack_cat="Normal" if i % 2 == 0 else "Synthetic",
        )
        rows.append([record[c] for c in RAW_COLUMNS])
    monkeypatch.setitem(ds._EXPECTED_ROWS, "training", len(rows) - 1)
    return rows


@pytest.fixture
def root(tmp_path, records):
    write(tmp_path, csv_bytes(records))
    return tmp_path


def test_verified_snapshot_fixed_reads_and_identity(root, monkeypatch, records):
    # A decoy entry cannot redirect reads. No file exists at its path.
    def extra(rows):
        rows.append([ds._FILES["testing"], 1, "SHA256", "0" * 64, STAMP])
        rows.append(["../untrusted", 1, "SHA256", "0" * 64, STAMP])

    write(root, csv_bytes(records), extra)
    paths = [root / MANIFEST, root / TRAIN]
    initial = [(p.read_bytes(), p.stat().st_mtime_ns) for p in paths]
    pin = hashlib.sha256(initial[0][0]).hexdigest()
    calls = []
    original = Path.open

    def watched(path, mode="r", *args, **kwargs):
        assert mode == "rb" and path in paths
        calls.append(path)
        return original(path, mode, *args, **kwargs)

    with monkeypatch.context() as m:
        m.setattr(Path, "open", watched)
        d = ds.load_training_data(root, manifest_sha256=pin.upper())
    assert calls == paths
    assert initial == [(p.read_bytes(), p.stat().st_mtime_ns) for p in paths]
    assert d.dataset_sha256 == hashlib.sha256(initial[1][0]).hexdigest()
    assert d.schema_version == SCHEMA_VERSION
    x, y, g = d.predictors, d.target, d.group_ids
    assert tuple(x.columns) == PREDICTOR_COLUMNS
    assert x.index.equals(y.index) and x.index.equals(pd.RangeIndex(7))
    assert y.tolist() == [0, 1, 0, 1, 0, 1, 0] and y.name == "label"
    assert x.proto.tolist() == [" tcp "] * 6 + ["TCP"]
    assert x.service.eq("-").all() and x.state.eq("NA").all()
    assert x.dur.tolist() == [0, 0, 1, 1, 2.0**53, 2.0**53, 1]
    assert all(re.fullmatch("[0-9a-f]{64}", v) for v in g)
    assert g == tuple(
        ds._fingerprint(row[1:-2], "training").hex() for row in records[1:]
    )
    assert g[0] == g[1] and g[2] == g[3] and g[4] != g[5] and g[2] != g[6]
    assert g[0] not in repr(d)


def test_parse_original_snapshot_only(root, monkeypatch):
    original = ds._read_bounded

    def replace_after_read(root, role, path, limit):
        raw = original(root, role, path, limit)
        if role == "training":
            (root / TRAIN).write_bytes(b"synthetic replacement")
        return raw

    monkeypatch.setattr(ds, "_read_bounded", replace_after_read)
    assert len(ds.load_training_data(root).target) == 7


@pytest.mark.parametrize("pin", ["not-a-pin", "0" * 64, False])
def test_pin_before_training(root, monkeypatch, pin):
    (root / TRAIN).unlink()
    with pytest.raises((ds.IntegrityError, ds.ManifestError)):
        ds.load_training_data(root, manifest_sha256=pin)


@pytest.mark.parametrize("kind", ["size", "hash"])
def test_integrity_before_parse(root, kind, monkeypatch):
    path = root / TRAIN
    raw = path.read_bytes()
    path.write_bytes(raw + b"x" if kind == "size" else b"x" + raw[1:])
    monkeypatch.setattr(
        ds, "_parse_training", lambda *a: pytest.fail("parsed unverified bytes")
    )
    with pytest.raises(ds.IntegrityError):
        ds.load_training_data(root)


@pytest.mark.parametrize(
    "edit",
    [
        lambda rows: rows.pop(),
        lambda rows: rows.append(rows[1]),
        lambda rows: rows.append([TRAIN.upper(), *rows[1][1:]]),
        lambda rows: rows.append([TRAIN.replace("/", "\\"), *rows[1][1:]]),
        lambda rows: rows.append(["././" + TRAIN, *rows[1][1:]]),
        lambda rows: rows.append([TRAIN + ". ", *rows[1][1:]]),
        lambda rows: rows.reverse(),
        lambda rows: rows[1].__setitem__(0, "../other"),
        lambda rows: rows[1].__setitem__(1, "-42"),
        lambda rows: rows[1].__setitem__(2, "MD5"),
        lambda rows: rows[1].__setitem__(3, "bad"),
        lambda rows: rows[1].__setitem__(4, "2026-02-31T00:00:00Z"),
        lambda rows: rows[1].__setitem__(4, "2026-12-01T00:00:00"),
    ],
)
def test_invalid_inventory(tmp_path, records, edit):
    write(tmp_path, csv_bytes(records), edit)
    with pytest.raises(ds.ManifestError):
        ds.load_training_data(tmp_path)


@pytest.mark.parametrize(
    "field,value",
    [
        ("label", "01"),
        ("label", "1.0"),
        ("label", " 1"),
        ("label", "+1"),
        ("label", "2"),
        ("dur", "1e400"),
        ("dur", "NaN"),
        ("dur", "SECRET"),
        ("dur", ""),
        ("dur", "1_0"),
        ("proto", "@SECRET"),
        ("service", "  "),
        ("state", "a\nb"),
        ("attack_cat", "=SECRET"),
    ],
)
def test_invalid_field(tmp_path, records, field, value):
    records[1][RAW_COLUMNS.index(field)] = value
    write(tmp_path, csv_bytes(records))
    with pytest.raises(ds.SchemaError) as exc:
        ds.load_training_data(tmp_path)
    assert "SECRET" not in str(exc.value)


@pytest.mark.parametrize(
    "bad",
    [
        lambda rows: csv_bytes(rows[:-1]),
        lambda rows: csv_bytes(rows + [rows[1]]),
        lambda rows: csv_bytes([rows[0][::-1], *rows[1:]]),
        lambda rows: csv_bytes([rows[0], rows[1][:-1], *rows[2:]]),
        lambda rows: csv_bytes([rows[0], *(r[:-1] + ["0"] for r in rows[1:])]),
        lambda rows: csv_bytes(rows).replace(b"tcp", b"tc\x00p", 1),
        lambda rows: csv_bytes(rows).replace(b"tcp", b"tc\xffp", 1),
        lambda rows: csv_bytes(rows).replace(b"tcp", b'tc"p', 1),
        lambda rows: csv_bytes(rows).replace(b"tcp", b"a" * (64 * 1024), 1),
        lambda rows: csv_bytes(rows[:1]) + b'"unclosed',
    ],
)
def test_invalid_csv(tmp_path, records, bad):
    write(tmp_path, bad(records))
    with pytest.raises(ds.SchemaError):
        ds.load_training_data(tmp_path)


@pytest.mark.parametrize("name", [TRAIN, MANIFEST])
@pytest.mark.parametrize(
    "case",
    [
        "missing",
        "directory",
        "hardlink",
        "oversized",
        "symlink",
        "junction",
        "unreadable",
    ],
)
def test_inventory_protections(root, name, case, monkeypatch):
    path = root / name
    if case in ("missing", "directory"):
        path.unlink()
        if case == "directory":
            path.mkdir()
    elif case == "hardlink":
        (root / "alias").hardlink_to(path)
    elif case == "oversized":
        monkeypatch.setattr(
            ds, "_MAX_BYTES" if name == TRAIN else "_MANIFEST_LIMIT", 10
        )
    elif case == "unreadable":
        original = Path.open

        def deny(p, *args, **kwargs):
            if p == path:
                raise PermissionError("SECRET")
            return original(p, *args, **kwargs)

        monkeypatch.setattr(Path, "open", deny)
    else:
        # Simulate an intermediate link without requiring Windows link privileges.
        method = "is_symlink" if case == "symlink" else "is_junction"
        original = getattr(Path, method)
        monkeypatch.setattr(Path, method, lambda p: p == path.parent or original(p))
    with pytest.raises(ds.InventoryError) as exc:
        ds.load_training_data(root)
    assert "SECRET" not in str(exc.value)


def test_bounded_read_even_when_size_underreported(root, monkeypatch):
    original = ds.os.fstat

    class Small:
        st_nlink = 1
        st_size = 1

    with monkeypatch.context() as m:
        m.setattr(ds.os, "fstat", lambda fd: Small())
        with pytest.raises(ds.InventoryError):
            ds._read_bounded(root, "training", TRAIN, 32)
    assert ds.os.fstat is original


def test_end_to_end_synthetic_training_only(tmp_path, records, monkeypatch):
    from sentinelids.research.protocol import build_validation_folds, summarize_folds
    from sentinelids.research.training import build_preprocessor

    rows = [records[0]]
    for i in range(10):
        for label in (0, 1):
            row = records[1].copy()
            row[0] = str(len(rows))
            row[1] = str(i) if label == 0 else f"{i}.000"
            row[2] = f"synthetic_{i}"
            row[-1] = str(label)
            rows.append(row)
    monkeypatch.setitem(ds._EXPECTED_ROWS, "training", 20)
    write(tmp_path, csv_bytes(rows))
    data = ds.load_training_data(tmp_path)
    folds = build_validation_folds(data)
    summaries, _ = summarize_folds(data, folds)
    assert sum(s.validation_rows for s in summaries) == 20
    for f in folds:
        train, valid = f.train_indices, f.validation_indices
        x, y = data.predictors, data.target
        prep = build_preprocessor("lr").fit(x.iloc[train], y.iloc[train])
        transformed = prep.transform(x.iloc[valid])
        assert transformed.shape == (len(valid), 39 + len(train) // 2 + 2)
        assert transformed[:, 39:-2].nnz == 0
