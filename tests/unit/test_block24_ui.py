"""Pinned AppTest integration with existing generated fixtures only."""

from dataclasses import replace
from uuid import uuid4

import pytest
import test_block22 as b22

from sentinelids.app import alerts

engines = b22.engines
profile = b22.profile


@pytest.mark.parametrize("family", ["lr", "dt", "rf"])
def test_current_alerts_rerun_and_reset(profile, engines, family, monkeypatch):
    b22.guard_application_connections(monkeypatch)
    s, events = b22.fixture(engines)
    assert b22.run(s, family=family, raw=b22.csv(n=61)) is None
    snap = s.state.snapshot
    expected = alerts.derive(snap.result)
    assert len(expected) == 30
    at = b22.app(s)
    b22.view(at, "Alerts")
    assert not at.error and at.metric[0].value == "30"
    assert str(snap.result.run_id) in at.text[0].value
    assert str(snap.result.model.version) in at.text[0].value
    assert list(at.table[0].value["Row key"]) == [a.row_key for a in expected[:25]]
    assert list(at.table[0].value.columns) == ["Row key", "Attack score", "Decision"]
    at.number_input[0].set_value(2).run()
    assert list(at.table[0].value["Row key"]) == [a.row_key for a in expected[25:]]
    at.slider[0].set_value(100).run()
    subset = [a.row_key for a in expected if a.score == 1.0]
    assert at.metric[0].value == "30"
    if subset:
        assert list(at.table[0].value["Row key"]) == subset[:25]
    else:
        assert not at.table and "No indications match" in at.info[-1].value
    at.slider[0].set_value(0).run()
    assert s.state.snapshot is snap and len(events) == 2
    assert not at.get("download_button")
    b22.click(at, "Reset session")
    assert not at.table and not at.metric and s.state.snapshot is None


def test_empty_zero_and_new_selection(profile, engines):
    s, _ = b22.fixture(engines)
    at = b22.app(s)
    b22.view(at, "Alerts")
    assert not at.metric and "No completed" in at.info[-1].value
    assert b22.run(s, raw=b22.csv(n=1)) is None
    at.run()
    assert not at.error and at.metric[0].value == "0" and not at.table
    assert "zero attack" in at.info[-1].value
    s.select(replace(s.selection, file_id="new-selection"))
    at.run()
    assert not at.table and not at.metric and "No completed" in at.info[-1].value


@pytest.mark.parametrize("fault", ["count", "run", "selection", "version"])
def test_integrity_failure_no_alert_display(profile, engines, fault):
    s, _ = b22.fixture(engines)
    assert b22.run(s) is None
    at = b22.app(s)
    b22.view(at, "Alerts")
    snap = s.state.snapshot
    if fault == "selection":
        s.selection = replace(s.selection, family="lr")
    else:
        if fault == "count":
            bad = replace(snap.result, attack=99)
        elif fault == "run":
            bad = replace(snap.result, run_id=uuid4())
        else:
            bad = replace(snap.result, model=replace(snap.result.model, version=uuid4()))
        s.state = replace(s.state, snapshot=replace(snap, result=bad))
    at.run()
    assert not at.table and not at.metric and not at.text
    assert "View unavailable" in at.error[-1].value
    assert "_coordinator" not in at.session_state
