"""Synthetic checks of the prospective receipt and gate; no datasets/models."""

import copy
import importlib.util
import sys
import types
from datetime import datetime, timezone
from pathlib import Path

import pytest

from sentinelids.core import integrity as fs

ROOT = Path(__file__).absolute().parents[2]
spec = importlib.util.spec_from_file_location("b28v11", ROOT / "tools/block28_protocol_v11.py")
g = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)


@pytest.fixture
def case():
    c = dict(
        format=g.CANDIDATE_FORMAT,
        state="awaiting-independent-source-and-approval",
        source=g.SOURCE,
        historical=dict(training="a" * 64, fold="b" * 64, manifest=None, testing=None),
        observed_manifest_sha256="c" * 64,
        observed_split_files=dict(training=dict(sha256="a" * 64, size=42),
                                  testing=dict(sha256="d" * 64, size=24)),
        latency_targets_ms=g.TARGETS.copy(),
        worst_baseline_warm_ms=dict(inference=66.55, local_rf=75.92),
    )
    r = dict(
        format=g.RECEIPT_FORMAT,
        source=g.SOURCE,
        candidate_sha256=fs.digest(fs.canonical(c)),
        retrieved_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        source_split_files=copy.deepcopy(c["observed_split_files"]),
        archived_manifest_sha256=c["observed_manifest_sha256"],
        statement=g.STATEMENT,
    )
    return c, r


def encode(r):
    raw = fs.canonical(r)
    return raw, fs.digest(raw)


def test_valid_receipt_and_freeze(case):
    c, r = case
    raw, pin = encode(r)
    assert g.validate_receipt(c, raw, pin) == r
    record = g.frozen_bytes(c, raw, pin)
    assert fs.parse(record)["format"] == g.FREEZE_FORMAT
    assert g.verify_frozen(record, c, raw, pin) == fs.digest(record)


@pytest.mark.parametrize("key,value", [
    ("format", "sentinel-review-v1"),
    ("candidate_sha256", "1" * 64),
    ("source", "https://mirror.invalid/"),
    ("retrieved_utc", "2026-12-13T00:00:00+00:00"),
    ("retrieved_utc", "2099-01-01T00:00:00+00:00"),
    ("retrieved_utc", "2026-12-14T00:00:00+03:00"),
    ("archived_manifest_sha256", "2" * 64),
    ("statement", "operator approved"),
    ("extra", True),
])
def test_receipt_rejects_bad_fields(case, key, value):
    c, r = case
    r[key] = value
    with pytest.raises(fs.Rejected):
        g.validate_receipt(c, *encode(r))


@pytest.mark.parametrize("role,field,value", [
    ("training", "sha256", "f" * 64),
    ("testing", "sha256", "f" * 64),
    ("training", "size", 43),
    ("testing", "size", 25),
])
def test_publisher_split_mismatch(case, role, field, value):
    c, r = case
    r["source_split_files"][role][field] = value
    with pytest.raises(fs.Rejected):
        g.validate_receipt(c, *encode(r))


def test_external_pin_mismatch(case):
    c, r = case
    raw, _ = encode(r)
    with pytest.raises(fs.Rejected):
        g.validate_receipt(c, raw, "e" * 64)


def test_noncanonical_receipt(case):
    c, r = case
    raw = fs.canonical(r) + b"\n"
    with pytest.raises(fs.Rejected):
        g.validate_receipt(c, raw, fs.digest(raw))


@pytest.mark.parametrize("key", ["manifest", "testing"])
def test_never_relabel_prospective_as_historical(case, key):
    c, r = case
    c["historical"][key] = "e" * 64
    r["candidate_sha256"] = fs.digest(fs.canonical(c))
    with pytest.raises(fs.Rejected):
        g.validate_receipt(c, *encode(r))


def test_target_change_requires_new_approval(case):
    c, r = case
    c["latency_targets_ms"]["inference"] += 1
    with pytest.raises(fs.Rejected):
        g.frozen_bytes(c, *encode(r))


def test_tampered_freeze(case):
    c, r = case
    raw, pin = encode(r)
    record = fs.parse(g.frozen_bytes(c, raw, pin))
    record["state"] = "proposed"
    with pytest.raises(fs.Rejected):
        g.verify_frozen(fs.canonical(record), c, raw, pin)


@pytest.fixture
def local_gate(tmp_path, monkeypatch, case):
    root = tmp_path / "project"
    root.mkdir()
    store = root / "private"
    store.mkdir()
    review = tmp_path / "SentinelIDS-Review"
    review.mkdir()
    fake = types.ModuleType("sentinelids.research.benchmark_ledger")
    fake.store = lambda r: store
    monkeypatch.setitem(sys.modules, fake.__name__, fake)
    import sentinelids.research as research
    monkeypatch.setattr(research, "benchmark_ledger", fake, raising=False)
    c, r = case
    monkeypatch.setattr(g, "build_candidate", lambda root: c)
    return root, store, review, c, r


def test_prepare_does_not_freeze(local_gate):
    root, store, _, c, _ = local_gate
    sha = g.gate(root, "prepare")
    assert sha == fs.digest(fs.canonical(c))
    assert not (store / "freeze-v1-1.json").exists()
    assert g.gate(root, "prepare") == sha


def test_no_independent_receipt_no_freeze(local_gate):
    root, store, _, _, r = local_gate
    g.gate(root, "prepare")
    with pytest.raises(fs.Rejected):
        g.gate(root, "freeze", encode(r)[1])
    assert not (store / "freeze-v1-1.json").exists()


def test_writable_receipt_rejected(local_gate):
    root, store, review, _, r = local_gate
    g.gate(root, "prepare")
    raw, pin = encode(r)
    path = review / g.RECEIPT_NAME
    path.write_bytes(raw)
    path.chmod(0o600)
    with pytest.raises(fs.Rejected):
        g.gate(root, "freeze", pin)
    assert not (store / "freeze-v1-1.json").exists()


def test_valid_freeze_exclusive_and_check(local_gate):
    root, store, review, _, r = local_gate
    g.gate(root, "prepare")
    raw, pin = encode(r)
    path = review / g.RECEIPT_NAME
    path.write_bytes(raw)
    path.chmod(0o444)
    try:
        sha = g.gate(root, "freeze", pin)
        assert sha == g.gate(root, "check", pin)
        with pytest.raises(fs.Rejected):
            g.gate(root, "freeze", pin)
        assert fs.digest((store / "freeze-v1-1.json").read_bytes()) == sha
    finally:
        path.chmod(0o600)


def test_prior_v1_freeze_blocks_revision(local_gate):
    root, store, _, _, _ = local_gate
    (store / "freeze-v1.json").write_bytes(b"existing")
    with pytest.raises(fs.Rejected):
        g.gate(root, "prepare")


def test_candidate_drift_after_prepare(local_gate):
    root, store, review, c, r = local_gate
    sha = g.gate(root, "prepare")
    raw, pin = encode(r)
    path = review / g.RECEIPT_NAME
    path.write_bytes(raw)
    path.chmod(0o444)
    try:
        (store / ("review-v1-1-" + sha + ".json")).write_bytes(b"tampered")
        with pytest.raises(fs.Rejected):
            g.gate(root, "freeze", pin)
        assert not (store / "freeze-v1-1.json").exists()
    finally:
        path.chmod(0o600)


def test_baseline_worst_only_and_limits():
    def record(family, t):
        return dict(spec=dict(family=family), measurement=dict(
            warm=[dict(total_s=t)] * 3,
            local=[dict(seconds=0.5)] + [dict(seconds=0.07)] * 3,
        ))
    records = [record("lr", 0.04), record("dt", 0.03), record("rf", 0.06)]
    assert g._target_evidence(records) == dict(inference=60, local_rf=70)
    records[2]["measurement"]["warm"][0] = dict(total_s=0.151)
    with pytest.raises(fs.Rejected):
        g._target_evidence(records)


@pytest.fixture
def candidate_context(tmp_path, monkeypatch):
    import sentinelids.research as research

    plan = types.ModuleType("sentinelids.research.benchmark_plan")
    ledger = types.ModuleType("sentinelids.research.benchmark_ledger")
    data = types.ModuleType("sentinelids.research.dataset")
    for module in (plan, ledger, data):
        monkeypatch.setitem(sys.modules, module.__name__, module)
        monkeypatch.setattr(research, module.__name__.rsplit(".", 1)[1], module,
                            raising=False)
    proposal = dict(source_sha256="a" * 64)
    proto = fs.digest(fs.canonical(proposal))
    monkeypatch.setattr(g, "PROTOCOL", proto)
    plan.checked_proposal = lambda: proposal
    plan.c = types.SimpleNamespace(FOLD_DIGEST="b" * 64, TRAINING_DIGEST="c" * 64)
    plan.SEEDS = tuple(range(42, 52))
    plan.BASELINE = "training-baseline"
    data._MANIFEST = "inventory.csv"
    data._MANIFEST_LIMIT = 65536
    data._MAX_BYTES = 128 << 20
    raw = b"synthetic manifest, not a dataset"
    (tmp_path / data._MANIFEST).write_bytes(raw)
    refs = dict(training=types.SimpleNamespace(digest="c" * 64, size=40),
                testing=types.SimpleNamespace(digest="d" * 64, size=20))
    data._read_manifest = lambda stream, pin: refs
    observed = dict(manifest=fs.digest(raw), training="c" * 64, testing="d" * 64)
    plan.inventory = lambda root: observed.copy()
    design = dict(identity=dict(split=observed | dict(fold=1, membership="b" * 64)),
                  protocol=proto, source_sha256="a" * 64, environment={}, cohort="e" * 64)
    def record(family):
        return dict(spec=dict(family=family), measurement=dict(
            warm=[dict(total_s=0.05)] * 3, local=[dict(seconds=0.07)] * 4))
    records = [record(f) for f in ("lr", "dt", "rf")]
    ledger.verify = lambda root, run, sha, role: (design, records)
    for name in (g.TOOL, g.NOTE, "tools/block28_v11_reviewer.py"):
        path = tmp_path / name
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(b"synthetic fixture")
    return tmp_path, plan, design


def test_build_candidate_reads_manifest_and_never_dataset(candidate_context, monkeypatch):
    root, _, _ = candidate_context
    orig = fs.snapshot
    paths = []
    def spy(path, *args, **kwargs):
        paths.append(path.relative_to(root).as_posix())
        return orig(path, *args, **kwargs)
    monkeypatch.setattr(fs, "snapshot", spy)
    candidate = g.build_candidate(root)
    assert set(paths) == {"inventory.csv", g.TOOL, g.NOTE, "tools/block28_v11_reviewer.py"}
    assert candidate["historical"]["testing"] is None
    assert candidate["historical"]["manifest"] is None
    assert candidate["seeds"] == list(range(42, 52))
    assert candidate["release_seed"] == 42
    assert candidate["observed_split_files"]["testing"]["sha256"] == "d" * 64


def test_build_candidate_manifest_drift(candidate_context):
    root, plan, _ = candidate_context
    plan.inventory = lambda root: {}
    with pytest.raises(fs.Rejected):
        g.build_candidate(root)


def test_build_candidate_baseline_drift(candidate_context):
    root, _, design = candidate_context
    design["identity"]["split"]["testing"] = "f" * 64
    with pytest.raises(fs.Rejected):
        g.build_candidate(root)


def test_build_candidate_original_proposal_drift(candidate_context):
    root, plan, _ = candidate_context
    plan.checked_proposal = lambda: {}
    with pytest.raises(fs.Rejected):
        g.build_candidate(root)


review_spec = importlib.util.spec_from_file_location("b28review", ROOT / "tools/block28_v11_reviewer.py")
reviewer = importlib.util.module_from_spec(review_spec)
review_spec.loader.exec_module(reviewer)


@pytest.fixture
def reviewer_case(tmp_path, case):
    c, r = case
    paths = [tmp_path / name for name in (
        "dataset_sha256.csv", "UNSW_NB15_training-set.csv", "UNSW_NB15_testing-set.csv")]
    for i, path in enumerate(paths):
        path.write_bytes(f"synthetic bytes {i}".encode())
    c["observed_manifest_sha256"] = fs.digest(paths[0].read_bytes())
    c["observed_split_files"] = {
        role: dict(sha256=fs.digest(path.read_bytes()), size=path.stat().st_size)
        for role, path in zip(("training", "testing"), paths[1:], strict=True)
    }
    candidate = tmp_path / "candidate.json"
    candidate.write_bytes(fs.canonical(c))
    output = tmp_path / g.RECEIPT_NAME
    return c, (candidate, fs.digest(candidate.read_bytes()), *paths,
               r["retrieved_utc"], output)


def test_reviewer_roundtrip(reviewer_case):
    c, args = reviewer_case
    pin = reviewer.review(*args)
    assert g.validate_receipt(c, args[-1].read_bytes(), pin)["statement"] == g.STATEMENT
    with pytest.raises(FileExistsError):
        reviewer.review(*args)


@pytest.mark.parametrize("index", [2, 3, 4])
def test_reviewer_mismatch_no_receipt(reviewer_case, index):
    _, args = reviewer_case
    args[index].write_bytes(b"different synthetic bytes")
    with pytest.raises(ValueError):
        reviewer.review(*args)
    assert not args[-1].exists()
