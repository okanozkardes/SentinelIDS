"""Synthetic Block 22 integration, state, failure and privacy checks."""

import ast
import hashlib
import io
import json
import os
import socket
import sys
from asyncio import proactor_events
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from threading import Event as Signal
from uuid import uuid4

import joblib
import pandas as pd
import pytest
import streamlit as st
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeClassifier
from streamlit import config
from streamlit.testing.v1 import AppTest

from sentinelids.app import artifacts, audit, session, ui
from sentinelids.core import contracts as c
from sentinelids.core import explanations, scoring, validation
from sentinelids.core.preprocessing import SentinelPreprocessor


class File(io.BytesIO):
    def __init__(self, raw):
        super().__init__(raw)
        self.file_id = str(uuid4())
        self.size = len(raw)


def csv(n=27, labels="01"):
    cols = c.PREDICTOR_COLUMNS if labels is None else c.RAW_COLUMNS
    rows = [",".join(cols)]
    for i in range(n):
        row = dict.fromkeys(c.NUMERICAL_COLUMNS, str(i % 2))
        row.update(
            proto="private-field",
            service="-",
            state="FIN",
            label=labels[i % len(labels)] if labels else "",
            attack_cat="<b>SECRET</b>",
            id="private-id",
        )
        rows.append(",".join(row[k] for k in cols))
    return "\n".join(rows).encode()


@pytest.fixture(scope="module")
def engines():
    x = pd.DataFrame(
        {
            **{col: [0, 1] * 12 for col in c.NUMERICAL_COLUMNS},
            "proto": "tcp",
            "service": "-",
            "state": "FIN",
        },
        columns=c.PREDICTOR_COLUMNS,
    )
    y = pd.Series([0, 1] * 12)
    models = {
        "lr": LogisticRegression(random_state=42),
        "dt": DecisionTreeClassifier(random_state=42),
        "rf": RandomForestClassifier(n_estimators=7, random_state=42, n_jobs=1),
    }
    return {
        key: scoring.DetectionEngine(
            Pipeline(
                [("preprocessor", SentinelPreprocessor(key)), ("classifier", model)]
            ).fit(x, y),
            family=key,
        )
        for key, model in models.items()
    }


def fixture(engines, **kw):
    events = []
    session_args = dict(_loader=lambda release, key: engines[key], _sink=events.append)
    return session.Coordinator(**(session_args | kw)), events


def run(s, family="rf", raw=None, release=None):
    file = File(csv() if raw is None else raw)
    ticket = s.select(session.Selection(file.file_id, family, release))
    return s.request(ticket, "analysis", upload=file)


def forbidden(*args, **kwargs):
    pytest.fail("unexpected operation")


def guard_application_connections(monkeypatch):
    """Reject app connects; permit only the Windows asyncio internal socketpair."""
    original_connect = socket.socket.connect

    def checked_connect(sock, address):
        # CPython 3.12 Windows implements socketpair with a TCP self-pipe.
        # AppTest creates this pipe before the application script runs.
        if sys.platform == "win32":
            caller = sys._getframe(1)
            parent = caller.f_back
            if (
                caller.f_code is getattr(socket.socketpair, "__code__", None)
                and parent is not None
                and parent.f_code
                is proactor_events.BaseProactorEventLoop._make_self_pipe.__code__
                and sock.family == socket.AF_INET
                and sock.type == socket.SOCK_STREAM
                and isinstance(address, tuple)
                and len(address) == 2
                and address[0] == "127.0.0.1"
            ):
                return original_connect(sock, address)
        forbidden()

    monkeypatch.setattr(socket.socket, "connect", checked_connect)
    # Direct application connections, including localhost, still fail closed.
    with socket.socket() as probe:
        for address in (("127.0.0.1", 1), ("192.0.2.1", 1)):
            with pytest.raises(pytest.fail.Exception, match="unexpected operation"):
                probe.connect(address)


@pytest.fixture
def profile():
    options = ui.PROFILE | {
        "server.allowedHosts": ["127.0.0.1"],
        "server.corsAllowedOrigins": [],
    }
    old = {k: st.get_option(k) for k in options}
    try:
        for k, v in options.items():
            config.set_option(k, v)
        yield
    finally:
        for k, v in old.items():
            config.set_option(k, v)


def app(s=None):
    assert st.__version__ == "1.68.0"
    at = AppTest.from_file(ui.__file__, default_timeout=20)
    if s is not None:
        at.session_state["_coordinator"] = s
    at.run()
    assert not at.exception
    return at


def view(at, name):
    at.radio(key="view").set_value(name).run()
    assert not at.exception and any(x.value == name for x in at.title)
    return at


def click(at, label):
    next(b for b in at.button if b.label == label).click().run()
    assert not at.exception
    assert not any("View unavailable" in e.value for e in at.error)
    return at


def send(at, family="rf", raw=None):
    view(at, "Analysis")
    at.selectbox[0].select(family).run()
    uploader = at.file_uploader[0]
    assert (
        not uploader.accept_multiple_files and uploader.proto.max_upload_size_mb == 64
    )
    uploader.set_value(
        ("unsafe-name.csv", csv() if raw is None else raw, "text/csv")
    ).run()
    assert not at.exception
    return at


def test_six_views_and_no_side_effects(profile, monkeypatch):
    guard_application_connections(monkeypatch)
    for module, name in [
        (artifacts, "load_approved"),
        (artifacts, "engineering_check"),
        (joblib, "load"),
        (Pipeline, "fit"),
        (audit.Journal, "__call__"),
        (validation, "admit_csv"),
    ]:
        monkeypatch.setattr(module, name, forbidden)
    at = app()
    assert tuple(at.radio[0].options) == ui.VIEWS
    click(at, "Open Analysis")
    assert at.file_uploader and not at.exception
    for name in ui.VIEWS:
        view(at, name)
        assert not at.error and not at.get("download_button")
        assert len(at.file_uploader) == int(name == "Analysis")
        if name == "Alerts":
            assert "pending" in at.info[-1].value
        if name == "Benchmark":
            assert "No approved" in at.info[-1].value
    send(at)
    at.run()
    click(at, "Reset session")
    assert at.file_uploader[0].value is None


@pytest.mark.parametrize(
    "option,value",
    [
        ("server.enableCORS", False),
        ("server.address", "0.0.0.0"),
        ("server.enableXsrfProtection", False),
        ("browser.gatherUsageStats", True),
        ("server.maxUploadSize", 200),
        ("client.showErrorDetails", "full"),
        ("server.corsAllowedOrigins", ["*"]),
        ("server.allowedHosts", ["*"]),
        ("server.enableAgentApi", True),
        ("client.disableDataExport", False),
    ],
)
def test_unsafe_startup(profile, option, value):
    config.set_option(option, value)
    at = app()
    assert "Startup blocked" in at.error[0].value and not at.file_uploader


@pytest.mark.parametrize("family", c.SUPPORTED_MODEL_FAMILIES)
def test_widgets_end_to_end(profile, engines, family, monkeypatch):
    guard_application_connections(monkeypatch)
    s, events = fixture(engines)
    for obj, fn in [
        (artifacts, "load_approved"),
        (joblib, "load"),
        (Pipeline, "fit"),
    ]:
        monkeypatch.setattr(obj, fn, forbidden)
    at = send(app(s), family)
    assert not events and s.state.snapshot is None
    click(at, "Run analysis")
    assert not at.error and len(events) == 2 and s.state.evaluation is None
    snap = s.state.snapshot
    assert snap.result.model is engines[family].model
    assert [x.value for x in at.metric] == ["27", "14", "13"]
    assert len(at.table[0].value) == 25
    at.number_input[0].set_value(2).run()
    assert list(at.table[0].value["Row key"]) == [25, 26]
    at.run()
    assert len(events) == 2
    click(at, "Evaluate labels")
    assert s.state.evaluation.measurement.values()["f1"] == 1
    assert len(at.table) == 2
    for x in [*at.text, *at.markdown, *at.caption, *at.warning, *at.table]:
        assert not any(k in str(x.value) for k in ["private", "SECRET", "unsafe-name"])
    view(at, "Dashboard")
    assert str(snap.batch.run_id) in at.text[0].value
    view(at, "Explain AI")
    if family == "rf":
        at.number_input[0].set_value(3).run()
        click(at, "Explain row")
        assert s.state.local.row_key == 3 and len(at.table[0].value) == 42
        at.number_input[0].set_value(4).run()
        assert not at.table
        next(r for r in at.radio if r.label == "Explanation").set_value("Global").run()
        click(at, "Explain sample")
        assert s.state.global_summary.effective == 27 and len(at.table[0].value) == 42
        assert "Seed 42" in str([x.value for x in at.text])
    else:
        assert "Random Forest" in at.info[-1].value and not at.table
    view(at, "Benchmark")
    assert not at.table
    view(at, "Analysis")
    assert s.state.snapshot is snap and len(at.table) == 2
    at.selectbox[0].select("dt" if family == "lr" else "lr").run()
    assert not at.table and s.state.snapshot is None
    assert len(events) == (8 if family == "rf" else 4)


def test_production_ui(profile, monkeypatch):
    events = []
    s = session.Coordinator(_sink=events.append)
    monkeypatch.setattr(joblib, "load", forbidden)
    monkeypatch.setattr(artifacts, "engineering_check", forbidden)
    monkeypatch.setattr(Pipeline, "fit", forbidden)
    at = send(app(s))
    click(at, "Run analysis")
    assert not at.table and "disabled" in at.error[0].value
    assert s.state.snapshot is None and events[-1].error == "blocked"
    assert events[-1].digest == hashlib.sha256(csv()).hexdigest()
    assert events[-1].version is None


def test_undefined_and_replacement(profile, engines):
    s, events = fixture(engines)
    at = send(app(s), raw=csv(1, "0"))
    click(at, "Run analysis")
    click(at, "Evaluate labels")
    assert "single class" in str(at.table[0].value) and "zero denominator" in str(
        at.table[0].value
    )
    at.file_uploader[0].set_value(("private.csv", b"bad,SECRET", "text/csv")).run()
    assert not at.table and s.state == session.State()
    click(at, "Run analysis")
    assert "CSV rejected" in at.error[0].value and not at.table
    assert "SECRET" not in str(events)
    at.file_uploader[0].clear().run()
    assert not at.error


def test_widget_expiry(profile, engines):
    now = [0]
    s, _ = fixture(engines, _clock=lambda: now[0])
    at = send(app(s))
    click(at, "Run analysis")
    assert at.table
    now[0] = 1800
    at.run()
    assert (
        s.state == session.State()
        and at.file_uploader[0].value is None
        and not at.table
    )


@pytest.mark.parametrize(
    "what", ["file", "model", "release", "reset", "expiry", "invalid"]
)
def test_changes(engines, what):
    now = [0]
    s, events = fixture(engines, _clock=lambda: now[0])
    assert run(s) is None
    assert s.request(s.ticket, "evaluation") is None
    assert s.request(s.ticket, "local", number=2) is None
    ticket = s.ticket
    generation = s.generation
    assert s.select(s.selection) == ticket
    if what == "reset":
        s.reset()
    elif what == "expiry":
        now[0] = 1799
        assert not s.touch()
        now[0] += 1800
        assert s.touch()
    elif what == "invalid":
        with pytest.raises(ValueError):
            s.select(session.Selection(None, "bogus"))
    else:
        s.select(
            replace(
                s.selection,
                **{
                    "file": {"file_id": "other"},
                    "model": {"family": "dt"},
                    "release": {"release": uuid4()},
                }[what],
            )
        )
    assert s.generation > generation and s.state == session.State()
    assert s.request(ticket, "local", number=1) == "stale"
    assert events[-1].error == "stale" and s.state == session.State()


def test_correlation_and_replay(engines):
    s, events = fixture(engines)
    f = File(csv())
    ticket = s.select(session.Selection(f.file_id, "dt"))
    assert s.request(ticket, "analysis", upload=f) is None
    first = s.state
    assert s.request(ticket, "analysis", upload=f) == "stale" and s.state is first
    assert events[0].attempt == events[0].run == events[1].attempt
    assert (
        events[0].digest is None
        and events[1].digest == hashlib.sha256(csv()).hexdigest()
    )
    assert events[1].run == first.snapshot.batch.run_id != events[0].run
    assert events[1].version == first.snapshot.engine.model.version
    assert run(s, "dt") is None and s.state.run_id != first.run_id
    assert s.state.snapshot.batch.input_sha256 == first.snapshot.batch.input_sha256
    assert run(s, raw=b"bad") == "input" and s.state.snapshot is None
    assert events[-1].run == events[-1].attempt and events[-1].digest is None
    for e in events:
        audit._encode(e)


@pytest.mark.parametrize("labels", [None, "0X", "", "01 "])
def test_invalid_labels(engines, labels, monkeypatch):
    s, _ = fixture(engines)
    monkeypatch.setattr(scoring.DetectionEngine, "evaluate", forbidden)
    assert run(s, raw=csv(2 if labels != "01 " else 3, labels)) is None
    original = s.state.snapshot
    assert s.request(s.ticket, "evaluation") == "labels"
    assert s.state.evaluation is None and s.state.snapshot is original


@pytest.mark.parametrize("family", ["lr", "dt"])
@pytest.mark.parametrize("action", ["local", "global"])
def test_non_rf(engines, monkeypatch, family, action):
    s, _ = fixture(engines)
    assert run(s, family) is None
    monkeypatch.setattr(explanations, "_tree_shap", forbidden)
    assert s.request(s.ticket, action, number=1) == "unsupported"


@pytest.mark.parametrize(
    "which", ["bytes", "rows", "size", "actual", "wrong-file", "empty", "malformed"]
)
def test_transport_and_limits(engines, which, monkeypatch):
    s, _ = fixture(
        engines,
        _loader=forbidden,
        _limits=validation.UploadLimits(bytes=len(csv()), rows=26),
    )
    f = File(csv() + (b"\n" if which == "bytes" else b""))
    if which == "size":
        f.size = validation.MAX_BYTES + 1
    if which == "actual":
        f.size = 1
    if which == "empty":
        f = File(b"")
    if which == "malformed":
        f = File(b"<secret>\xff")
    if which not in ("rows", "malformed"):
        monkeypatch.setattr(f, "read", forbidden)
        monkeypatch.setattr(validation, "admit_csv", forbidden)
    ticket = s.select(
        session.Selection("other" if which == "wrong-file" else f.file_id, "dt")
    )
    assert s.request(ticket, "analysis", upload=f) == {
        "wrong-file": "stale",
        "empty": "input",
        "malformed": "input",
    }.get(which, "limit")
    assert s.state.snapshot is None


@pytest.mark.parametrize(
    "action,number",
    [
        ("local", -1),
        ("local", 27),
        ("local", True),
        ("global", 0),
        ("global", 101),
        ("global", 1.5),
    ],
)
def test_budget(engines, action, number, monkeypatch):
    s, _ = fixture(engines)
    assert run(s) is None
    monkeypatch.setattr(explanations, "explain_" + action, forbidden)
    assert s.request(s.ticket, action, number=number) == "limit"


def test_real_local_and_sample(engines):
    s, events = fixture(engines)
    assert run(s, raw=csv(126)) is None
    assert s.request(s.ticket, "local", number=1) is None
    out = s.state.local
    assert (
        abs(
            out.evidence.baseline + sum(f.value for f in out.contributions) - out.output
        )
        <= 1e-6
    )
    assert s.request(s.ticket, "global", number=100) is None
    sample = s.state.global_summary
    assert sample.seed == 42 and len(set(sample.selected_keys)) == 100
    assert s.request(s.ticket, "global", number=100) is None
    assert sample == s.state.global_summary and s.state.local is out
    assert (
        len({x.attempt for x in events}) == 4 and len({x.run for x in events[1:]}) == 1
    )


@pytest.mark.parametrize("action", ["analysis", "evaluation", "local", "global"])
@pytest.mark.parametrize("change", [False, True])
def test_guard_across_sessions_and_invalidation(engines, monkeypatch, action, change):
    s, events = fixture(engines)
    other, other_events = fixture(engines)
    assert run(s) is None
    started, finish = Signal(), Signal()
    obj, attr = {
        "analysis": (validation, "admit_csv"),
        "evaluation": (scoring.DetectionEngine, "evaluate"),
        "local": (explanations, "explain_local"),
        "global": (explanations, "explain_global"),
    }[action]
    orig = getattr(obj, attr)

    def wait(*args, **kw):
        started.set()
        assert finish.wait(timeout=8)
        return orig(*args, **kw)

    with monkeypatch.context() as m, ThreadPoolExecutor(1) as pool:
        m.setattr(obj, attr, wait)
        future = (
            pool.submit(run, s)
            if action == "analysis"
            else pool.submit(s.request, s.ticket, action, number=1)
        )
        try:
            assert started.wait(5)
            assert run(other) == "busy" and other_events[-1].error == "busy"
            if change:
                s.reset()
        finally:
            finish.set()
        assert future.result(timeout=8) == ("stale" if change else None)
    assert events[-1].outcome == ("failed" if change else "ok")
    assert (s.state.snapshot is None) == change and run(other) is None


@pytest.mark.parametrize("stage", ["start", "ok", "failed"])
def test_audit_prerequisite(engines, stage, monkeypatch):
    def broken(event):
        if event.outcome == stage:
            raise OSError("SECRET")

    s, _ = fixture(engines, _sink=broken)
    with monkeypatch.context() as m:
        if stage == "start":
            m.setattr(validation, "admit_csv", forbidden)
        assert run(s, raw=b"bad" if stage == "failed" else csv()) == "audit"
        assert s.state.snapshot is None and "SECRET" not in repr(s.state)
    assert run(fixture(engines)[0]) is None


@pytest.mark.parametrize("action", ["evaluation", "local", "global"])
@pytest.mark.parametrize("kind", ["failure", "wrong-run", "audit", "wrong-model"])
def test_optional_isolation(engines, monkeypatch, action, kind):
    def sink(e):
        if e.action == action and kind == "audit" and e.outcome == "ok":
            raise RuntimeError("SECRET")

    s, _ = fixture(engines, _sink=sink)
    assert run(s) is None
    snap = s.state.snapshot
    obj, attr = (
        (scoring.DetectionEngine, "evaluate")
        if action == "evaluation"
        else (explanations, "explain_" + action)
    )
    orig = getattr(obj, attr)

    def faulty(*args, **kw):
        if kind == "failure":
            raise ValueError("SECRET")
        value = orig(*args, **kw)
        if kind == "audit":
            return value
        change = (
            {"model": engines["dt"].model}
            if kind == "wrong-model"
            else {"run_id": uuid4()}
        )
        if action == "evaluation":
            return replace(value, **change)
        return replace(value, evidence=replace(value.evidence, **change))

    with monkeypatch.context() as m:
        m.setattr(obj, attr, faulty)
        assert s.request(s.ticket, action, number=2) == {
            "failure": "computation",
            "audit": "audit",
        }.get(kind, "integrity")
    assert s.state.snapshot is snap and not any(
        (s.state.local, s.state.global_summary, s.state.evaluation)
    )
    assert run(s) is None


@pytest.mark.parametrize(
    "change", ["digest", "run", "score", "family", "unexpected", "disabled-return"]
)
def test_prediction_rejected(engines, monkeypatch, change):
    s, _ = fixture(engines)
    orig = scoring.DetectionEngine.predict

    def bad(engine, batch):
        if change == "unexpected":
            raise RuntimeError("SECRET")
        r = orig(engine, batch)
        if change == "digest":
            return replace(r, input_sha256="0" * 64)
        if change == "run":
            return replace(r, run_id=uuid4())
        return replace(r, rows=(replace(r.rows[0], score=0.3), *r.rows[1:]))

    with monkeypatch.context() as m:
        if change == "family":
            s, _ = fixture(engines, _loader=lambda *a: engines["dt"])
        elif change == "disabled-return":
            s = session.Coordinator(_sink=lambda e: None)
            m.setattr(artifacts, "load_approved", lambda *a: engines["rf"])
        else:
            m.setattr(scoring.DetectionEngine, "predict", bad)
        assert run(s) == {
            "family": "compatibility",
            "unexpected": "computation",
            "disabled-return": "blocked",
        }.get(change, "integrity")
        assert s.state.snapshot is None
    assert run(fixture(engines)[0]) is None


def test_safe_optional_error(profile, engines, monkeypatch):
    s, _ = fixture(engines)
    at = send(app(s))
    click(at, "Run analysis")
    view(at, "Explain AI")
    monkeypatch.setattr(explanations, "_tree_shap", lambda *args: (None, None))
    click(at, "Explain row")
    assert "Integrity" in at.error[0].value and not at.table
    assert s.state.snapshot is not None and not s.state.local


def event():
    uid = uuid4()
    return audit.Event("analysis", uid, uid, "failed", "input")


@pytest.mark.parametrize(
    "bad",
    [
        {"action": "private"},
        {"outcome": "SECRET"},
        {"error": "name.csv"},
        {"error": True},
        {"attempt": "abcd"},
        {"run": 123},
        {"version": uuid4()},
        {"digest": "a" * 65},
        {"digest": "a" * 63 + "\n"},
        {"digest": "A" * 64},
        {"digest": b"0" * 64},
        {"error": None},
        {"outcome": "ok", "error": None},
        {"outcome": "start"},
    ],
)
def test_schema(bad):
    with pytest.raises(audit.AuditError):
        audit._encode(replace(event(), **bad))


def test_minimal_json(engines):
    s, events = fixture(engines)
    assert run(s) is None
    for action in ["evaluation", "local", "global"]:
        assert s.request(s.ticket, action, number=1) is None
    for e in events:
        raw = audit._encode(e)
        data = json.loads(raw)
        assert set(data) == {
            "schema",
            "utc",
            "action",
            "attempt",
            "run",
            "outcome",
            "error",
            "digest",
            "version",
        }
        assert len(raw) <= 512 and raw.count(b"\n") == 1 and raw.endswith(b"\n")
        assert datetime.fromisoformat(data["utc"]).tzinfo == UTC
        assert not any(
            key in raw for key in (b"label", b"private", b"SECRET", b"proto", b".csv")
        )


def test_unsupported_os_fails_closed(tmp_path, monkeypatch):
    with monkeypatch.context() as m:
        m.setattr(sys, "platform", "win32")
        with pytest.raises(audit.AuditError) as err:
            audit.Journal(_test_root=tmp_path)(event())
    assert str(err.value) == "audit" and err.value.__context__ is None
    assert not list(tmp_path.iterdir())


def test_journal_on_host(tmp_path):
    sink = audit.Journal(_test_root=tmp_path)
    if sys.platform != "linux":
        with pytest.raises(audit.AuditError):
            sink(event())
        assert not list(tmp_path.iterdir())
        return
    sink(event())
    root = tmp_path / ".sentinelids" / "audit"
    path = root / "events.jsonl"
    assert root.stat().st_mode & 0o777 == 0o700
    assert path.stat().st_mode & 0o777 == 0o600
    assert audit.CAP == 5242880
    length = len(audit._encode(event()))
    path.write_bytes(b" " * (audit.CAP - length - 1) + b"\n")
    sink(event())
    assert path.stat().st_size == audit.CAP
    for i in range(5):
        sink(event())
        assert len(list(root.iterdir())) == min(4, i + 2)
        assert path.stat().st_size == length
        if i < 4:
            path.write_bytes(bytes([65 + i]) * (audit.CAP - 1) + b"\n")
    assert {p.name for p in root.iterdir()} == set(audit._NAMES)
    assert [(root / name).read_bytes()[:1] for name in audit._NAMES[1:]] == [
        b"D",
        b"C",
        b"B",
    ]
    events = [event() for _ in range(20)]
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(sink, events))
    records = [json.loads(line) for line in path.read_bytes().splitlines()]
    assert len(records) == 21 and {r["run"] for r in records[1:]} == {
        e.run.hex for e in events
    }


@pytest.mark.parametrize(
    "fault",
    [
        "symlink",
        "hardlink",
        "directory",
        "mode",
        "backup",
        "oversize",
        "unknown",
        "partial",
        "storage",
        "root-link",
        "fifo",
    ],
)
def test_host_rejects_unsafe_storage(tmp_path, monkeypatch, fault):
    sink = audit.Journal(_test_root=tmp_path)
    root = tmp_path / ".sentinelids" / "audit"
    path = root / "events.jsonl"
    if sys.platform == "linux":
        sink(event())
        if fault == "symlink":
            path.unlink()
            path.symlink_to(tmp_path / "external")
        elif fault == "hardlink":
            os.link(path, tmp_path / "external")
        elif fault == "directory":
            root.chmod(0o755)
        elif fault == "mode":
            path.chmod(0o644)
        elif fault == "backup":
            (root / "events.jsonl.3").symlink_to(tmp_path / "external")
        elif fault == "oversize":
            path.write_bytes(b" " * (audit.CAP + 1))
        elif fault == "unknown":
            (root / "unexpected").touch()
        elif fault == "partial":
            path.write_bytes(b"partial")
        elif fault == "storage":

            def fail(*args):
                raise OSError("SECRET")

            monkeypatch.setattr(audit, "_append", fail)
        elif fault == "root-link":
            root.rename(tmp_path / "moved")
            root.symlink_to(tmp_path / "moved")
        elif fault == "fifo":
            path.unlink()
            os.mkfifo(path)
    with pytest.raises(audit.AuditError) as exc:
        sink(event())
    assert str(exc.value) == "audit" and exc.value.__context__ is None


def test_boundaries():
    for module in (ui, session, audit):
        tree = ast.parse(Path(module.__file__).read_text(encoding="utf8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                assert getattr(node.func, "attr", getattr(node.func, "id", "")) not in {
                    "fit",
                    "fit_transform",
                    "engineering_check",
                    "load",
                    "loads",
                    "download_button",
                    "cache_data",
                    "cache_resource",
                    "connect",
                    "urlopen",
                    "html",
                    "eval",
                    "exec",
                }
                assert all(k.arg != "unsafe_allow_html" for k in node.keywords)
            if isinstance(node, ast.ImportFrom):
                assert "research" not in (node.module or "")


def test_pinned_disconnect_cache():
    from types import SimpleNamespace

    from streamlit.runtime.memory_session_storage import MemorySessionStorage
    from streamlit.runtime.session_manager import SessionInfo

    record = SessionInfo(None, SimpleNamespace(id="ephemeral"))
    storage = MemorySessionStorage(ttl_seconds=60)
    storage.save(record)
    assert storage.get("ephemeral") is record
    storage.delete("ephemeral")
    assert storage.get("ephemeral") is None
    expired = MemorySessionStorage(ttl_seconds=0)
    expired.save(record)
    assert expired.get("ephemeral") is None


def test_import_in_fresh_interpreter(tmp_path):
    import subprocess

    code = """
import sys, socket
sys.path.insert(0,sys.argv[1])
def forbidden(*a, **kw):
    raise AssertionError("unexpected operation")
socket.socket.connect = socket.socket.bind = forbidden
import streamlit as st, joblib
from sklearn.pipeline import Pipeline
st.set_page_config = st.title = joblib.load = Pipeline.fit = forbidden
from sentinelids.app import audit, artifacts
audit.Journal.__call__ = artifacts.load_approved = artifacts.engineering_check = forbidden
from sentinelids.app import ui
assert not any(k.startswith('sentinelids.research') for k in sys.modules)
assert 'shap' not in sys.modules
"""
    subprocess.run(
        [
            sys.executable,
            "-I",
            "-W",
            "error",
            "-c",
            code,
            str(Path(ui.__file__).parents[2]),
        ],
        check=True,
        cwd=tmp_path,
        timeout=60,
    )


def test_lost_audit_in_ui(profile, engines, monkeypatch):
    def broken(e):
        raise OSError("SECRET/private/path")

    s, _ = fixture(engines, _sink=broken)
    at = send(app(s))
    monkeypatch.setattr(validation, "admit_csv", forbidden)
    click(at, "Run analysis")
    assert (
        "audit unavailable" in at.error[0].value and "SECRET" not in at.error[0].value
    )
    assert s.state.snapshot is None and not at.table


@pytest.mark.parametrize("labels", [None, "X"])
def test_unavailable_labels_ui(profile, engines, labels):
    s, _ = fixture(engines)
    at = send(app(s), raw=csv(labels=labels))
    click(at, "Run analysis")
    assert len(at.table) == 1 and all(b.label != "Evaluate labels" for b in at.button)
    assert "Evaluation" in at.warning[-1].value


def test_invalidated_profile(profile, engines):
    s, _ = fixture(engines)
    at = send(app(s))
    click(at, "Run analysis")
    config.set_option("browser.gatherUsageStats", True)
    at.run()
    assert not at.table and "_coordinator" not in at.session_state


def test_bad_attribution_suppressed(engines, monkeypatch):
    s, _ = fixture(engines)
    assert run(s) is None
    snap = s.state.snapshot
    original = explanations.explain_local

    def broken(*args, **kw):
        e = original(*args, **kw)
        return replace(e, evidence=replace(e.evidence, max_grouped_error=0.1))

    monkeypatch.setattr(explanations, "explain_local", broken)
    assert s.request(s.ticket, "local", number=1) == "integrity"
    assert s.state.local is None and s.state.snapshot is snap


def test_reset_rotates_browser_widget_ids(profile, engines):
    s, _ = fixture(engines)
    at = send(app(s))
    before = at.file_uploader[0].key, at.selectbox[0].key
    click(at, "Run analysis")
    click(at, "Reset session")
    assert s.state == session.State() and not at.table
    assert at.file_uploader[0].key != before[0] and at.file_uploader[0].value is None
    assert at.selectbox[0].key != before[1] and at.selectbox[0].value == "lr"
