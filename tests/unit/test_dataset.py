"""Synthetic regression tests for the read-only prepared-split verifier."""

import csv
import hashlib
import json
from dataclasses import asdict

import pytest

from sentinelids.research import dataset

# Independent fixture contract; never derive expected headers from the verifier.
HEADER = tuple("""
id dur proto service state spkts dpkts sbytes dbytes rate sttl dttl sload dload
sloss dloss sinpkt dinpkt sjit djit swin stcpb dtcpb dwin tcprtt synack ackdat
smean dmean trans_depth response_body_len ct_srv_src ct_state_ttl ct_dst_ltm
ct_src_dport_ltm ct_dst_sport_ltm ct_dst_src_ltm is_ftp_login ct_ftp_cmd
ct_flw_http_mthd ct_src_ltm ct_srv_dst is_sm_ips_ports attack_cat label
""".split())
SPLIT = "data/raw/CSV Files/Training and Testing Sets"
FILES = (
    f"{SPLIT}/UNSW_NB15_training-set.csv",
    f"{SPLIT}/UNSW_NB15_testing-set.csv",
    "data/raw/CSV Files/NUSW-NB15_features.csv",
    "data/raw/ReadMe.pdf",
    "data/raw/CSV Files/The UNSW-NB15 description.pdf",
)
MANIFEST = "data/work/dataset_sha256.csv"
MANIFEST_HEADER = ("RelativePath", "SizeBytes", "Algorithm", "SHA256", "RecordedAtUTC")


def row(identifier, value, label, category="synthetic"):
    values = dict.fromkeys(HEADER, "0")
    values.update(id=str(identifier), dur=value, proto="tcp", service="-",
                  state="FIN", attack_cat=category, label=label)
    return [values[name] for name in HEADER]


def write_csv(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        csv.writer(stream).writerows(rows)


def refresh_manifest(root):
    records = [MANIFEST_HEADER]
    for name in FILES:
        data = (root / name).read_bytes()
        records.append((name, len(data), "SHA256", hashlib.sha256(data).hexdigest(),
                        "2026-12-13T00:00:00Z"))
    write_csv(root / MANIFEST, records)


@pytest.fixture
def sample(tmp_path, monkeypatch):
    # Only fixture tests override counts, never the production public interface.
    monkeypatch.setattr(dataset, "_EXPECTED_ROWS", {"training": 4, "testing": 3})
    write_csv(tmp_path / FILES[0], [HEADER, row(1, "1", "0"),
              row(2, "1.00", "1"), row(3, "-0", "0"), row(4, "2", "1")])
    write_csv(tmp_path / FILES[1], [HEADER, row(10, "1e0", "0"),
              row(11, "0.000", "1"), row(12, "0", "0")])
    for name in FILES[2:]:
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"synthetic auxiliary input\n")
    refresh_manifest(tmp_path)
    return tmp_path


def snapshot(root):
    return {p.relative_to(root): (p.read_bytes(), p.stat().st_mtime_ns)
            for p in root.rglob("*") if p.is_file()}


def test_aggregates_and_read_only(sample):
    before = snapshot(sample)
    result = dataset.verify_dataset(sample)
    assert result.files_verified == 5
    assert asdict(result.training) == {
        "rows": 4, "unique_feature_vectors": 3,
        "duplicate_rows_beyond_first": 1, "duplicate_groups": 1,
        "duplicate_percentage": 25.0,
    }
    assert asdict(result.testing) == {
        "rows": 3, "unique_feature_vectors": 2,
        "duplicate_rows_beyond_first": 1, "duplicate_groups": 1,
        "duplicate_percentage": pytest.approx(100 / 3),
    }
    assert result.conflicting_training_label_vectors == 1
    assert asdict(result.overlap) == {
        "shared_unique_feature_vectors": 2, "overlapping_training_rows": 3,
        "overlapping_testing_rows": 3, "training_overlap_percentage": 75.0,
        "testing_overlap_percentage": 100.0,
    }
    assert snapshot(sample) == before


def test_valid_test_labels_do_not_affect_aggregates(sample):
    before = dataset.verify_dataset(sample)
    write_csv(sample / FILES[1], [HEADER, row(100, "1", "1", "changed"),
              row(101, "0", "1"), row(102, "-0", "1")])
    refresh_manifest(sample)
    assert dataset.verify_dataset(sample) == before


@pytest.mark.parametrize("name", [MANIFEST, *FILES])
def test_missing_file(sample, name):
    (sample / name).unlink()
    with pytest.raises(dataset.InventoryError):
        dataset.verify_dataset(sample)


@pytest.mark.parametrize("name", FILES)
@pytest.mark.parametrize("same_size", [True, False])
def test_integrity_failure(sample, name, same_size):
    path = sample / name
    data = path.read_bytes()
    path.write_bytes(bytes([data[0] ^ 1]) + data[1:] if same_size else data + b"x")
    with pytest.raises(dataset.IntegrityError):
        dataset.verify_dataset(sample)


def test_manifest_pin(sample):
    digest = hashlib.sha256((sample / MANIFEST).read_bytes()).hexdigest()
    assert dataset.verify_dataset(sample, approved_manifest_sha256=digest).files_verified == 5
    with pytest.raises(dataset.IntegrityError):
        dataset.verify_dataset(sample, approved_manifest_sha256="0" * 64)
    with pytest.raises(dataset.ManifestError):
        dataset.verify_dataset(sample, approved_manifest_sha256="invalid")


@pytest.mark.parametrize("change", ["duplicate", "missing", "extra", "digest", "size",
                                     "algorithm", "time", "path", "header"])
def test_malformed_manifest(sample, change):
    path = sample / MANIFEST
    with path.open(encoding="utf-8", newline="") as stream:
        records = list(csv.reader(stream))
    if change == "duplicate":
        records.append(records[1])
    elif change == "missing":
        records.pop()
    elif change == "extra":
        records.append(["other.csv", *records[1][1:]])
    elif change == "header":
        records[0][0] = "wrong"
    else:
        index, value = {"digest": (3, "x"), "size": (1, "0"),
                        "algorithm": (2, "MD5"), "time": (4, "yesterday"),
                        "path": (0, "../outside.csv")}[change]
        records[1][index] = value
    write_csv(path, records)
    with pytest.raises(dataset.ManifestError):
        dataset.verify_dataset(sample)


@pytest.mark.parametrize("name", FILES[:2])
@pytest.mark.parametrize("change", ["order", "duplicate", "missing", "extra", "rename"])
def test_header_failure(sample, name, change):
    header = list(HEADER)
    if change == "order":
        header[0], header[1] = header[1], header[0]
    elif change == "duplicate":
        header[1] = header[0]
    elif change == "missing":
        header.pop()
    elif change == "extra":
        header.append("extra")
    else:
        header[1] = "wrong"
    write_csv(sample / name, [header])
    refresh_manifest(sample)
    with pytest.raises(dataset.SchemaError):
        dataset.verify_dataset(sample)


@pytest.mark.parametrize("name", FILES[:2])
@pytest.mark.parametrize("column,value", [("dur", "NaN"), ("dur", "Infinity"),
    ("dur", "PRIVATE_SENTINEL"), ("dur", ""), ("proto", ""), ("service", "  "),
    ("state", "\t"), ("label", "2"), ("label", "1.0")])
def test_invalid_field(sample, name, column, value):
    with (sample / name).open(encoding="utf-8", newline="") as stream:
        records = list(csv.reader(stream))
    records[1][HEADER.index(column)] = value
    write_csv(sample / name, records)
    refresh_manifest(sample)
    with pytest.raises(dataset.SchemaError) as caught:
        dataset.verify_dataset(sample)
    assert "PRIVATE_SENTINEL" not in str(caught.value)


@pytest.mark.parametrize("name", FILES[:2])
@pytest.mark.parametrize("change", ["short", "long", "missing_row", "extra_row", "quote"])
def test_malformed_records(sample, name, change):
    path = sample / name
    with path.open(encoding="utf-8", newline="") as stream:
        records = list(csv.reader(stream))
    if change == "short":
        records[1].pop()
    elif change == "long":
        records[1].append("extra")
    elif change == "missing_row":
        records.pop()
    elif change == "extra_row":
        records.append(records[-1])
    write_csv(path, records)
    if change == "quote":
        with path.open("ab") as stream:
            stream.write(b'"unterminated')
    refresh_manifest(sample)
    with pytest.raises(dataset.SchemaError):
        dataset.verify_dataset(sample)


@pytest.mark.parametrize("label", ["0", "1"])
def test_training_requires_both_classes(sample, label):
    write_csv(sample / FILES[0], [HEADER, *[row(i, str(i), label) for i in range(4)]])
    refresh_manifest(sample)
    with pytest.raises(dataset.SchemaError, match="both binary classes"):
        dataset.verify_dataset(sample)


@pytest.mark.parametrize("a,b", [("1", "1.000"), ("-0", "+0.0"),
                                 ("0.001", "1e-3"), ("-100", "-1e2")])
def test_exact_numeric_equivalence(a, b):
    assert dataset._fingerprint(row(1, a, "0")[1:-2], "training") == (
        dataset._fingerprint(row(2, b, "1")[1:-2], "training")
    )


def test_precision_and_category_preserved():
    a = row(1, "1.00000000000000000000000000001", "0")[1:-2]
    b = row(2, "1.00000000000000000000000000002", "1")[1:-2]
    assert dataset._fingerprint(a, "training") != dataset._fingerprint(b, "training")
    b = a.copy()
    b[1] = "TCP"
    assert dataset._fingerprint(a, "training") != dataset._fingerprint(b, "training")


def test_reference_fingerprint():
    values = ["0:1:0", "tcp", "-", "FIN", *(["0"] * 38)]
    expected = hashlib.sha256(json.dumps(values, separators=(",", ":"),
                                        ensure_ascii=True).encode()).digest()
    assert dataset._fingerprint(row(1, "1.0", "0")[1:-2], "training") == expected


def test_production_counts_are_fixed():
    assert dataset._EXPECTED_ROWS == {"training": 175341, "testing": 82332}
