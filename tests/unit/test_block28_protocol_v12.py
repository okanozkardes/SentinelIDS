"""Synthetic v1.2 evidence and academic freeze tests (no actual data)."""

import copy
import importlib.util
import sys
import types
from datetime import datetime, timezone
from pathlib import Path

import pytest

from sentinelids.core import integrity as fs

ROOT = Path(__file__).absolute().parents[2]
spec = importlib.util.spec_from_file_location("b28v12", ROOT / "tools/block28_protocol_v12.py")
g = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)


@pytest.fixture
def case():
    c = dict(format=g.FORMAT, state="awaiting-single-researcher-source-observation",
             source=g.SOURCE, historical=dict(manifest=None, testing=None),
             independent_human_review=False, independent_custody=False,
             latency_targets_ms=g.TARGETS.copy(), observed_split_files=dict(
                 training=dict(sha256="a" * 64, size=40), testing=dict(sha256="b" * 64, size=20)))
    r = dict(format=g.EVIDENCE, candidate_sha256=fs.digest(fs.canonical(c)),
             source=g.SOURCE, retrieved_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
             source_split_files=copy.deepcopy(c["observed_split_files"]), statement=g.STATEMENT,
             independent_human_review=False, independent_custody=False)
    return c, r


def encoded(r):
    raw = fs.canonical(r)
    return raw, fs.digest(raw)


def test_valid_academic_only(case):
    c, r = case
    frozen = fs.parse(g.frozen_bytes(c, *encoded(r)))
    assert frozen["state"] == "frozen-academic-only"
    assert frozen["independent_approval"] is False
    assert frozen["release_authorized"] is False


@pytest.mark.parametrize("key,value", [
    ("format", "sentinel-prospective-approval-v1.1"),
    ("candidate_sha256", "f" * 64), ("source", "mirror"),
    ("statement", "independently approved"), ("independent_human_review", True),
    ("independent_custody", True), ("retrieved_utc", "invalid"),
    ("retrieved_utc", "2026-12-13T23:00:00+00:00"),
    ("retrieved_utc", "2099-01-01T00:00:00+00:00"),
])
def test_bad_observation(case, key, value):
    c, r = case
    r[key] = value
    with pytest.raises(fs.Rejected):
        g.validate_source(c, *encoded(r))


@pytest.mark.parametrize("role,key,value", [("training", "sha256", "e" * 64),
    ("testing", "sha256", "e" * 64), ("training", "size", 41), ("testing", "size", 21)])
def test_split_mismatch(case, role, key, value):
    c, r = case
    r["source_split_files"][role][key] = value
    with pytest.raises(fs.Rejected):
        g.validate_source(c, *encoded(r))


@pytest.mark.parametrize("key", ["manifest", "testing"])
def test_no_historical_relabel(case, key):
    c, r = case
    c["historical"][key] = "f" * 64
    r["candidate_sha256"] = fs.digest(fs.canonical(c))
    with pytest.raises(fs.Rejected):
        g.validate_source(c, *encoded(r))


def test_wrong_pin(case):
    c, r = case
    with pytest.raises(fs.Rejected):
        g.validate_source(c, encoded(r)[0], "f" * 64)


@pytest.fixture
def local(tmp_path, monkeypatch, case):
    c, r = case
    fake = types.ModuleType("sentinelids.research.benchmark_ledger")
    fake.store = lambda root: tmp_path
    import sentinelids.research as research
    monkeypatch.setitem(sys.modules, fake.__name__, fake)
    monkeypatch.setattr(research, "benchmark_ledger", fake, raising=False)
    monkeypatch.setattr(g, "build_candidate", lambda root, store: c)
    return tmp_path, c, r


def test_prepare_and_no_receipt(local):
    root, _, r = local
    g.gate(root, "prepare")
    with pytest.raises(fs.Rejected):
        g.gate(root, "freeze", encoded(r)[1], g.CONFIRM)
    assert not (root / "freeze-v1-2.json").exists()


def test_exclusive_freeze_and_check(local):
    root, _, r = local
    g.gate(root, "prepare")
    raw, pin = encoded(r)
    (root / "source-observation-v1-2.json").write_bytes(raw)
    with pytest.raises(fs.Rejected):
        g.gate(root, "freeze", pin, "not approved")
    result = g.gate(root, "freeze", pin, g.CONFIRM)
    assert result == g.gate(root, "check", pin)
    with pytest.raises(fs.Rejected):
        g.gate(root, "freeze", pin, g.CONFIRM)
    (root / "freeze-v1-2.json").write_bytes(b"changed")
    with pytest.raises(fs.Rejected):
        g.gate(root, "check", pin)


@pytest.mark.parametrize("name", ["freeze-v1.json", "freeze-v1-1.json"])
def test_prior_freeze(local, name):
    root, _, _ = local
    (root / name).write_bytes(b"existing")
    with pytest.raises(fs.Rejected):
        g.gate(root, "prepare")


def test_exact_previous_candidate_required(tmp_path, monkeypatch):
    old = dict(format="old", historical=dict(manifest=None, testing=None))
    raw = fs.canonical(old)
    pin = fs.digest(raw)
    tool = tmp_path / g.V11
    tool.parent.mkdir()
    source = ("def build_candidate(root):\n    return " + repr(old) + "\n").encode("utf-8")
    monkeypatch.setattr(g, "V11_PIN", fs.digest(source))
    monkeypatch.setattr(g, "V11_CANDIDATE", pin)
    (tmp_path / g.TOOL).write_bytes(b"new gate")
    (tmp_path / "docs").mkdir()
    (tmp_path / g.NOTE).write_bytes(b"new note")
    previous = tmp_path / ("review-v1-1-" + pin + ".json")
    previous.write_bytes(raw)
    for checkout in (source, source.replace(b"\n", b"\r\n"),
                     source.replace(b"\n", b"\r\n", 1)):
        tool.write_bytes(checkout)
        candidate = g.build_candidate(tmp_path, tmp_path)
        assert candidate["previous_candidate_sha256"] == pin
        assert candidate["independent_human_review"] is False
        assert previous.read_bytes() == raw
    tool.write_bytes(source + b"# actual change\n")
    with pytest.raises(fs.Rejected, match="v11-gate-drift"):
        g.build_candidate(tmp_path, tmp_path)
    tool.write_bytes(source)
    previous.write_bytes(b"drift")
    with pytest.raises(fs.Rejected):
        g.build_candidate(tmp_path, tmp_path)
