"""Regression checks for training-only EDA; all source data are synthetic."""

import csv
import hashlib
import json

import numpy as np
import pandas as pd
import pytest

from sentinelids.research import eda

HEADER = tuple("""
id dur proto service state spkts dpkts sbytes dbytes rate sttl dttl sload dload
sloss dloss sinpkt dinpkt sjit djit swin stcpb dtcpb dwin tcprtt synack ackdat
smean dmean trans_depth response_body_len ct_srv_src ct_state_ttl ct_dst_ltm
ct_src_dport_ltm ct_dst_sport_ltm ct_dst_src_ltm is_ftp_login ct_ftp_cmd
ct_flw_http_mthd ct_src_ltm ct_srv_dst is_sm_ips_ports attack_cat label
""".split())
TRAIN = "data/raw/CSV Files/Training and Testing Sets/UNSW_NB15_training-set.csv"
MANIFEST = "data/work/dataset_sha256.csv"
MANIFEST_HEADER = ("RelativePath", "SizeBytes", "Algorithm", "SHA256", "RecordedAtUTC")


def write_csv(path, records):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        csv.writer(stream).writerows(records)


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.reader(stream))


def refresh(root):
    raw = (root / TRAIN).read_bytes()
    write_csv(root / MANIFEST, [MANIFEST_HEADER, [
        TRAIN, len(raw), "SHA256", hashlib.sha256(raw).hexdigest(),
        "2026-12-13T00:00:00Z",
    ]])


@pytest.fixture
def sample(tmp_path, monkeypatch):
    monkeypatch.setattr(eda, "_ROWS", 8)
    records = [HEADER]
    for i in range(8):
        row = dict.fromkeys(HEADER, "0")
        row.update(id=str(i), dur=str(i), spkts=str(i + 1),
                   dbytes=str(i * 2), sbytes=str(i * 2),
                   rate=str(i if i < 7 else 100),
                   tcprtt=str(i / 10), proto="tcp" if i < 6 else "udp",
                   service="-", state="FIN", label=str(i % 2),
                   attack_cat="Normal" if i % 2 == 0 else "Synthetic")
        records.append([row[c] for c in HEADER])
    write_csv(tmp_path / TRAIN, records)
    refresh(tmp_path)
    return tmp_path


def analyze(root):
    return eda.analyze_training(root, synthetic=True)


def test_training_only_and_aggregates(sample, monkeypatch):
    original = eda._read
    reads = []

    def watch(root, role, path, limit):
        reads.append(path)
        assert path in {TRAIN, MANIFEST}
        return original(root, role, path, limit)

    monkeypatch.setattr(eda, "_read", watch)
    before = {p: p.read_bytes() for p in sample.rglob("*") if p.is_file()}
    result = analyze(sample)
    s = result.summary
    assert reads == [MANIFEST, TRAIN]
    assert s["source"] == "synthetic"
    assert (s["normal"], s["attack"], s["predictors"]) == (4, 4, 42)
    assert s["theoretical_one_hot_width"] == 43
    assert s["service_dash"] == 8
    assert s["pairs"] == 741
    assert s["categories"]["proto"]["cardinality"] == 2
    assert len(result.tables) == 12
    for hist in s["histograms"].values():
        assert sum(hist["counts"]) == 8
        assert len(hist["edges"]) == 33
    assert {p: p.read_bytes() for p in sample.rglob("*") if p.is_file()} == before


def test_statistics_and_undefined(sample):
    result = analyze(sample)
    stats = result.tables["numerical_statistics"].set_index("feature")
    assert stats.at["dur", "mean"] == pytest.approx(3.5)
    assert stats.at["dur", "median"] == pytest.approx(3.5)
    assert stats.at["dur", "iqr"] == pytest.approx(3.5)
    corr = result.tables["pearson_correlation"].set_index("feature")
    assert corr.at["dur", "spkts"] == pytest.approx(1)
    assert np.isnan(corr.at["dur", "is_ftp_login"])
    assert ["sbytes", "dbytes"] in result.summary["identical_pairs"]
    screen = result.tables["iqr_screening"].set_index("feature")
    assert screen.at["rate", "flagged_count"] == 1
    assert screen.at["is_ftp_login", "status"] == "ZERO_IQR"
    assert pd.isna(screen.at["is_ftp_login", "flagged_count"])


@pytest.mark.parametrize("member", [TRAIN, MANIFEST])
def test_missing(sample, member):
    (sample / member).unlink()
    with pytest.raises(eda.EDAError):
        analyze(sample)


def test_modified_input(sample):
    path = sample / TRAIN
    path.write_bytes(path.read_bytes() + b"changed")
    with pytest.raises(eda.EDAError):
        analyze(sample)


def test_manifest_pin(sample):
    pin = hashlib.sha256((sample / MANIFEST).read_bytes()).hexdigest()
    assert eda.analyze_training(sample, approved_manifest_sha256=pin).summary["normal"] == 4
    with pytest.raises(eda.EDAError):
        eda.analyze_training(sample, approved_manifest_sha256="0" * 64)


@pytest.mark.parametrize("field,value", [
    ("dur", "NaN"), ("dur", "Infinity"), ("dur", "PRIVATE_SENTINEL"),
    ("proto", ""), ("service", " "), ("state", "=1"),
    ("label", "2"), ("label", "1.0"),
])
def test_invalid_field(sample, field, value):
    records = read_csv(sample / TRAIN)
    records[1][HEADER.index(field)] = value
    write_csv(sample / TRAIN, records)
    refresh(sample)
    with pytest.raises(eda.EDAError) as exc:
        analyze(sample)
    assert "PRIVATE_SENTINEL" not in str(exc.value)


@pytest.mark.parametrize("change", ["header", "width", "count", "one_class"])
def test_invalid_schema(sample, change):
    records = read_csv(sample / TRAIN)
    if change == "header":
        records[0][1] = "wrong"
    elif change == "width":
        records[1].pop()
    elif change == "count":
        records.pop()
    else:
        for row in records[1:]:
            row[-1] = "0"
    write_csv(sample / TRAIN, records)
    refresh(sample)
    with pytest.raises(eda.EDAError):
        analyze(sample)


@pytest.mark.parametrize("change", ["duplicate", "missing", "digest", "algorithm"])
def test_manifest_entry(sample, change):
    records = read_csv(sample / MANIFEST)
    if change == "duplicate":
        records.append(records[1])
    elif change == "missing":
        records.pop()
    elif change == "digest":
        records[1][3] = "x"
    else:
        records[1][2] = "MD5"
    write_csv(sample / MANIFEST, records)
    with pytest.raises(eda.EDAError):
        analyze(sample)


@pytest.mark.parametrize("value,expected", [(0.5, "approximately_symmetric"),
    (-1, "moderate"), (1.01, "high"), (float("nan"), "undefined")])
def test_skew_threshold(value, expected):
    assert eda._skew_class(value) == expected


def test_outputs_and_existing_run(sample):
    run = eda.run_eda(sample, run_id="synthetic-test", synthetic=True)
    members = [p for p in run.rglob("*") if p.is_file()]
    assert len(members) == 32
    seen = set()
    for line in (run / "SHA256SUMS").read_text("ascii").splitlines():
        digest, name = line.split("  ", 1)
        assert name not in seen
        seen.add(name)
        assert hashlib.sha256((run / name).read_bytes()).hexdigest() == digest
    assert seen == {p.relative_to(run).as_posix() for p in members
                    if p.name != "SHA256SUMS"}
    assert len(list((run / "figures").glob("*.png"))) == 9
    assert len(list((run / "figures").glob("*.svg"))) == 9
    summary = json.loads((run / "tables/eda_summary.json").read_text("utf-8"))
    assert summary["source"] == "synthetic"
    before = (run / "SHA256SUMS").read_bytes()
    with pytest.raises(eda.EDAError):
        eda.run_eda(sample, run_id="synthetic-test", synthetic=True)
    assert (run / "SHA256SUMS").read_bytes() == before
