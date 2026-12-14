"""Benign local security regressions. No external services or provisioned models."""

import gzip
import hashlib
import io
import json
import socket
import sys
import tempfile
import unittest
from contextlib import ExitStack, chdir, contextmanager
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import Mock, patch
from uuid import UUID, uuid4

import joblib
import pandas as pd
from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeClassifier

from sentinelids.app import alerts, artifacts, audit, dashboard, session
from sentinelids.core import contracts as c
from sentinelids.core import scoring, validation
from sentinelids.core.preprocessing import SentinelPreprocessor

MARKER = "private-27"


def payload(n=2, *, columns=c.RAW_COLUMNS, pad=0, **edits):
    lines = [",".join(columns)]
    for i in range(n):
        row = dict.fromkeys(c.NUMERICAL_COLUMNS, str(i % 2))
        row.update(
            id=MARKER + ("x" * pad if i == 0 else ""),
            proto=MARKER,
            service="-",
            state="FIN",
            attack_cat=MARKER,
            label=str(i % 2),
        )
        if i == n - 1:
            row.update(edits)
        lines.append(",".join(row.get(k, "0") for k in columns))
    return ("\n".join(lines) + "\n").encode("ascii")


class Upload(io.BytesIO):
    def __init__(self, data):
        super().__init__(data)
        self.file_id = MARKER + uuid4().hex
        self.name = MARKER + ".csv"
        self.size = len(data)


def submit(coordinator, data, family="dt", release=None):
    upload = Upload(data)
    ticket = coordinator.select(session.Selection(upload.file_id, family, release))
    return coordinator.request(ticket, "analysis", upload=upload)


def fixture_engine():
    x = pd.DataFrame(
        dict.fromkeys(c.NUMERICAL_COLUMNS, [0, 1] * 4)
        | dict(proto="tcp", service="-", state="FIN"),
        columns=c.PREDICTOR_COLUMNS,
    )
    pipe = Pipeline([
        ("preprocessor", SentinelPreprocessor("dt")),
        ("classifier", DecisionTreeClassifier(random_state=42)),
    ]).fit(x, pd.Series([0, 1] * 4))
    return scoring.DetectionEngine(pipe, family="dt")


@contextmanager
def research_sandbox():
    """A disposable working directory containing only artificial sentinels."""
    with tempfile.TemporaryDirectory() as tmp, chdir(tmp):
        for name in ("benchmarks/work/metrics.csv", "benchmarks/index.json",
                     "data/work/marker", "models/marker", "configs/marker"):
            p = Path(name)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(b"fixture-only\n")

        def inventory():
            return {
                str(p): None if p.is_dir() else hashlib.sha256(p.read_bytes()).digest()
                for root in ("benchmarks", "data", "models", "configs")
                for p in Path(root).rglob("*")
            }

        yield inventory


class TestSecurity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = fixture_engine()

    def setUp(self):
        self.lines = []
        self.loader = Mock(return_value=self.engine)
        self.s = session.Coordinator(_loader=self.loader, _sink=self.record)

    def record(self, event):
        self.lines.append(audit._encode(event))

    def test_rejection_precedes_model_access(self):
        # Mutate the final row of a complete batch to rule out partial scoring.
        raw = payload()
        cols = c.PREDICTOR_COLUMNS
        cases = [
            gzip.compress(raw),
            payload(columns=cols[1:]),
            payload(columns=cols + ("dur",)),
            payload(columns=cols + ("unexpected",)),
            payload(dur="text"),
            payload(dur=""),
            payload(dur="1e999"),
            payload(state=""),
        ]
        self.assertIsNone(submit(self.s, raw))
        before = joblib.hash(self.engine._pipeline)
        self.loader.reset_mock()
        with patch.object(SentinelPreprocessor, "transform") as transform, \
                patch.object(scoring.DetectionEngine, "predict") as predict:
            for data in cases:
                self.assertEqual(submit(self.s, data), "input")
                self.assertIsNone(self.s.state.snapshot)
                self.assertEqual(json.loads(self.lines[-1])["error"], "input")
            self.loader.assert_not_called()
            transform.assert_not_called()
            predict.assert_not_called()
        self.assertEqual(joblib.hash(self.engine._pipeline), before)
        self.assertIsNone(submit(self.s, raw))

    def test_one_unit_boundaries_and_recovery(self):
        # Vary one dimension at a time. All inputs are otherwise valid.
        size = len(payload(pad=1))
        for limits, series in (
            (validation.UploadLimits(bytes=size), [payload(pad=i) for i in range(3)]),
            (validation.UploadLimits(rows=2), [payload(i) for i in (1, 2, 3)]),
        ):
            s = session.Coordinator(_limits=limits, _loader=self.loader, _sink=self.record)
            self.loader.reset_mock()
            for raw in series[:2]:
                self.assertIsNone(submit(s, raw))
                self.assertEqual(s.state.snapshot.result.input_sha256, hashlib.sha256(raw).hexdigest())
            self.assertEqual(submit(s, series[2]), "limit")
            self.assertIsNone(s.state.snapshot)
            self.assertEqual(self.loader.call_count, 2)
            self.assertIsNone(submit(s, series[0]))
            self.assertEqual(self.loader.call_count, 3)

    def test_release_identifiers_never_authorize_loading(self):
        s = session.Coordinator(_sink=self.record)
        with patch.object(artifacts, "engineering_check") as ceremony, \
                patch.object(joblib, "load") as load, \
                patch.object(artifacts, "_approval") as approval, \
                patch.object(artifacts, "load_approved", wraps=artifacts.load_approved) as gate:
            for family in c.SUPPORTED_MODEL_FAMILIES:
                release = uuid4()
                self.assertEqual(submit(s, payload(), family, release), "blocked")
                gate.assert_called_with(release, family)
                self.assertIsNone(s.state.snapshot)
            self.assertEqual(gate.call_count, 3)
            for bad in (Path("fixture"), "fixture.joblib"):
                with self.assertRaisesRegex(ValueError, "^selection$"):
                    s.select(session.Selection("file", "dt", bad))
            ceremony.assert_not_called()
            approval.assert_not_called()
            load.assert_not_called()

    def test_audit_correlation_at_each_failure_stage(self):
        raw = payload()
        self.assertIsNone(submit(self.s, raw))
        self.assertIsNone(self.s.request(self.s.ticket, "evaluation"))
        self.lines.clear()
        attempts, runs = set(), set()
        for reason in ("input", "blocked", "computation", None):
            data = payload(dur=MARKER) if reason == "input" else raw
            self.loader.side_effect = artifacts.Rejected(MARKER) if reason == "blocked" else None
            with ExitStack() as stack:
                if reason == "computation":
                    stack.enter_context(patch.object(
                        scoring.DetectionEngine, "predict", side_effect=RuntimeError(MARKER)
                    ))
                self.assertEqual(submit(self.s, data), reason)
            self.assertIsNone(self.s.state.evaluation)
            self.assertEqual(self.s.state.snapshot is None, reason is not None)
            self.assertEqual(len(self.lines), 2)
            start, end = map(json.loads, self.lines)
            for line, event in zip(self.lines, (start, end), strict=True):
                self.assertLessEqual(len(line), 512)
                self.assertNotIn(MARKER.encode(), line)
                self.assertEqual(set(event), {"schema", "utc", "attempt", "run", "action",
                                              "outcome", "error", "version", "digest"})
                self.assertEqual(event["schema"], 1)
                self.assertEqual(event["action"], "analysis")
                self.assertEqual(datetime.fromisoformat(event["utc"]).tzinfo, UTC)
                self.assertEqual(UUID(event["run"]).version, 4)
            self.assertEqual(start["outcome"], "start")
            self.assertEqual(start["run"], start["attempt"])
            self.assertEqual(start["attempt"], end["attempt"])
            self.assertEqual(end["outcome"], "failed" if reason else "ok")
            self.assertEqual(end["error"], reason)
            self.assertEqual(end["run"], self.s.state.run_id.hex)
            self.assertEqual(end["run"] == end["attempt"], reason == "input")
            self.assertEqual(end["digest"], None if reason == "input" else hashlib.sha256(raw).hexdigest())
            bound = reason in ("computation", None)
            self.assertEqual(end["version"], self.engine.model.version.hex if bound else None)
            attempts.add(end["attempt"])
            runs.add(end["run"])
            self.lines.clear()
        self.assertEqual((len(attempts), len(runs)), (4, 4))

    def test_durable_sink_or_unsupported_host_refusal(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            s = session.Coordinator(_loader=self.loader, _sink=audit.Journal(_test_root=root))
            if sys.platform != "linux":
                with patch.object(validation, "admit_csv") as parse:
                    self.assertEqual(submit(s, payload()), "audit")
                    parse.assert_not_called()
                self.loader.assert_not_called()
                self.assertIsNone(s.state.snapshot)
                self.assertFalse(list(root.iterdir()))
                return
            self.assertEqual(submit(s, payload(dur=MARKER)), "input")
            folder = root / ".sentinelids" / "audit"
            log = folder / "events.jsonl"
            failed = log.read_bytes()
            self.assertEqual(json.loads(failed.splitlines()[-1])["error"], "input")
            # Force repeated rollovers with inert padding. Verify event order across files.
            self.assertEqual(audit.CAP, 5 * 1024 * 1024)
            retained = []
            for i in range(5):
                prefix = log.read_bytes()
                retained.insert(0, prefix)
                with log.open("ab") as stream:
                    stream.write(b"{}\n" * ((audit.CAP - len(prefix)) // 3))
                self.assertIsNone(submit(s, payload()))
                self.assertEqual(len(list(folder.iterdir())), min(i + 2, 4))
            for i, prefix in enumerate(retained[:3], 1):
                with (folder / f"events.jsonl.{i}").open("rb") as stream:
                    self.assertEqual(stream.read(len(prefix)), prefix)
            for p in folder.iterdir():
                self.assertLessEqual(p.stat().st_size, 5 * 1024 * 1024)
                self.assertNotIn(MARKER.encode(), p.read_bytes())
            start, end = map(json.loads, log.read_bytes().splitlines())
            self.assertEqual(start["attempt"], end["attempt"])
            self.assertEqual(end["run"], s.state.snapshot.result.run_id.hex)
            self.assertEqual(end["outcome"], "ok")

    def test_offline_flow_and_research_isolation(self):
        with research_sandbox() as inventory, ExitStack() as stack:
            before = inventory()
            forbidden = Mock(side_effect=AssertionError("unexpected operation"))
            for obj, names in (
                (socket, ("getaddrinfo", "create_connection", "gethostbyname")),
                (socket.socket, ("connect", "connect_ex", "sendto", "send", "sendall")),
                (Pipeline, ("fit",)),
                (joblib, ("load", "dump")),
            ):
                for name in names:
                    stack.enter_context(patch.object(obj, name, forbidden))
            for label in ("1", "0"):
                self.assertIsNone(submit(self.s, payload(label=label, id=label, attack_cat=label)))
                snap = self.s.state.snapshot
                self.assertEqual(tuple(snap.batch.predictors.columns), c.PREDICTOR_COLUMNS)
                self.assertTrue(c.EXCLUDED_COLUMNS.isdisjoint(snap.batch.predictors.columns))
                self.assertEqual([r.decision for r in snap.result.rows], [0, 1])
                self.assertEqual(dashboard.summarize(snap.result).attack, 1)
                self.assertEqual(len(alerts.derive(snap.result)), 1)
                self.assertIsNone(self.s.request(self.s.ticket, "evaluation"))
                self.assertEqual(self.s.state.evaluation.scope, "user-input-only")
                self.assertEqual(before, inventory())
            self.assertEqual(submit(self.s, b"invalid"), "input")
            self.s.reset()
            forbidden.assert_not_called()
            self.assertEqual(before, inventory())


class TestWidgetIsolation(unittest.TestCase):
    def test_widget_import_preserves_benchmark(self):
        import streamlit as st
        from streamlit import config
        from streamlit.testing.v1 import AppTest

        from sentinelids.app import ui

        self.assertEqual(st.__version__, "1.68.0")
        options = ui.PROFILE | {"server.allowedHosts": ["127.0.0.1"],
                                "server.corsAllowedOrigins": []}
        engine = fixture_engine()
        s = session.Coordinator(_loader=lambda *_: engine, _sink=audit._encode)
        with research_sandbox() as inventory, ExitStack() as stack:
            before = inventory()
            for key, value in options.items():
                stack.callback(config.set_option, key, st.get_option(key))
                config.set_option(key, value)
            at = AppTest.from_file(ui.__file__, default_timeout=20)
            at.session_state["_coordinator"] = s
            at.run()
            at.radio(key="view").set_value("Analysis").run()
            at.selectbox[0].select("dt").run()
            for raw, expected in ((payload(), None), (payload(dur=MARKER), "input")):
                at.file_uploader[0].set_value(("metrics.csv", raw, "text/csv")).run()
                next(b for b in at.button if b.label == "Run analysis").click().run()
                self.assertFalse(at.exception)
                self.assertEqual(s.state.error, expected)
                self.assertEqual(s.state.snapshot is None, expected is not None)
                self.assertEqual(inventory(), before)
                self.assertFalse(at.get("download_button"))
            at.radio(key="view").set_value("Benchmark").run()
            self.assertFalse(at.exception)
            self.assertIn("No approved benchmark", at.info[-1].value)
            self.assertFalse(at.table)
            self.assertEqual(inventory(), before)
