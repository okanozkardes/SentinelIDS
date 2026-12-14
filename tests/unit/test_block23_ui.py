"""Pinned AppTest coverage using the existing Block 22 synthetic fixtures."""

from dataclasses import replace
from uuid import uuid4

import pytest
import streamlit as st
import test_block22 as b22

from sentinelids.app import dashboard

engines = b22.engines
profile = b22.profile


@pytest.fixture
def charts(monkeypatch):
    calls = []
    original = st.bar_chart

    def capture(data, *args, **kwargs):
        calls.append(data)
        return original(data, *args, **kwargs)

    monkeypatch.setattr(st, "bar_chart", capture)
    return calls


@pytest.mark.parametrize("family", ["lr", "dt", "rf"])
def test_dashboard_current_run(profile, engines, charts, family, monkeypatch):
    b22.guard_application_connections(monkeypatch)
    s, events = b22.fixture(engines)
    assert b22.run(s, family=family) is None
    snap = s.state.snapshot
    at = b22.app(s)
    expected = dashboard.summarize(snap.result)
    assert not at.error and len(charts) == 2
    assert charts[0]["Rows"] == [expected.normal, expected.attack]
    assert charts[1]["Rows"] == list(expected.bins)
    assert str(snap.result.run_id) in at.text[0].value
    assert [x.value for x in at.metric[:4]] == ["27", "14", "13", "48.15%"]
    assert list(at.table[0].value["Row key"]) == list(range(25))
    at.number_input[0].set_value(2).run()
    assert list(at.table[0].value["Row key"]) == [25, 26]
    assert s.state.snapshot is snap and s.state.evaluation is None and len(events) == 2
    b22.view(at, "Analysis")
    b22.click(at, "Evaluate labels")
    assert s.state.evaluation is not None
    b22.view(at, "Dashboard")
    assert len(at.table) == 2
    assert "Current upload only" in str([x.value for x in at.caption])
    assert len(events) == 4
    b22.click(at, "Reset session")
    assert s.state.snapshot is None and not at.table and len(at.metric) == 3
    assert "No completed" in str([x.value for x in at.info])


def test_dashboard_empty_and_cleared_selection(profile, engines, charts):
    s, events = b22.fixture(engines)
    at = b22.app(s)
    assert not charts and not at.table and not events
    assert b22.run(s) is None
    at.run()
    assert len(charts) == 2
    s.reset()
    charts.clear()
    at.run()
    assert not charts and not at.table and not at.error


@pytest.mark.parametrize("fault", ["count", "run", "evaluation", "selection"])
def test_dashboard_rejects_mismatched_state(profile, engines, charts, fault):
    s, _ = b22.fixture(engines)
    assert b22.run(s) is None
    snap = s.state.snapshot
    if fault == "count":
        s.state = replace(s.state, snapshot=replace(snap, result=replace(snap.result, attack=99)))
    elif fault == "run":
        s.state = replace(s.state, snapshot=replace(snap, result=replace(snap.result, run_id=uuid4())))
    elif fault == "evaluation":
        assert s.request(s.ticket, "evaluation") is None
        s.state = replace(s.state, evaluation=replace(s.state.evaluation, run_id=uuid4()))
    else:
        s.selection = replace(s.selection, family="lr")
    at = b22.app(s)
    assert not charts and not at.table and not at.metric
    assert "View unavailable" in at.error[-1].value
    assert "_coordinator" not in at.session_state
