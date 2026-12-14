"""Cross-component synthetic workflows; no production release or disk journal."""

import hashlib
import io
import json
from uuid import uuid4

import pandas as pd
import pytest
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeClassifier

from sentinelids.app import alerts, audit, dashboard, session
from sentinelids.core import contracts as c
from sentinelids.core import explanations, scoring
from sentinelids.core.preprocessing import SentinelPreprocessor


def payload(values, labels=None):
    cols = c.PREDICTOR_COLUMNS if labels is None else c.RAW_COLUMNS
    lines = [','.join(cols)]
    for i, value in enumerate(values):
        row = dict.fromkeys(c.NUMERICAL_COLUMNS, str(value))
        row.update(proto='unknown-fixture', service='-', state='FIN',
                   id='private-fixture-id', attack_cat='private-fixture-category',
                   label='' if labels is None else str(labels[i]))
        lines.append(','.join(row[key] for key in cols))
    return ('\n'.join(lines) + '\n').encode('ascii')


class Upload(io.BytesIO):
    def __init__(self, raw):
        super().__init__(raw)
        self.file_id = str(uuid4())
        self.size = len(raw)


@pytest.fixture(scope='module')
def fitted():
    x = pd.DataFrame({**{k: [0, 1] * 12 for k in c.NUMERICAL_COLUMNS},
                      'proto': 'tcp', 'service': '-', 'state': 'FIN'},
                     columns=c.PREDICTOR_COLUMNS)
    y = pd.Series([0, 1] * 12)
    models = {'lr': LogisticRegression(random_state=42),
              'dt': DecisionTreeClassifier(random_state=42),
              'rf': RandomForestClassifier(n_estimators=7, random_state=42, n_jobs=1)}
    return {family: scoring.DetectionEngine(Pipeline([
        ('preprocessor', SentinelPreprocessor(family)), ('classifier', model)
    ]).fit(x, y), family=family) for family, model in models.items()}


def make_session(fitted):
    records = []
    coordinator = session.Coordinator(_loader=lambda release, family: fitted[family],
                                      _sink=lambda event: records.append(audit._encode(event)))
    return coordinator, records


def submit(coordinator, family, raw):
    upload = Upload(raw)
    ticket = coordinator.select(session.Selection(upload.file_id, family))
    return coordinator.request(ticket, 'analysis', upload=upload)


def check_projections(snap, expected):
    result = snap.result
    assert tuple(row.decision for row in result.rows) == tuple(expected)
    assert result.run_id == snap.batch.run_id
    assert result.input_sha256 == snap.batch.input_sha256
    summary = dashboard.summarize(result)
    assert (summary.rows, summary.normal, summary.attack) == (
        len(expected), expected.count(0), expected.count(1))
    assert sum(summary.bins) == len(expected)
    indications = alerts.derive(result)
    assert [a.key for a in indications] == [
        (result.run_id, i, result.model.version) for i, y in enumerate(expected) if y]
    assert [a.score for a in indications] == [
        row.score for row in result.rows if row.decision == 1]
    return result


def check_journal(records, actions, snap):
    assert len(records) == 2 * len(actions)
    digest = snap.batch.input_sha256
    seen = set()
    for action, start, finish in zip(actions, records[::2], records[1::2], strict=True):
        a, b = json.loads(start), json.loads(finish)
        assert a['action'] == b['action'] == action
        assert a['outcome'] == 'start' and b['outcome'] == 'ok'
        assert a['attempt'] == b['attempt'] and b['attempt'] not in seen
        seen.add(b['attempt'])
        assert b['run'] == snap.batch.run_id.hex and b['digest'] == digest
        assert b['version'] == snap.result.model.version.hex
        assert a['error'] is None and b['error'] is None
        if action != 'analysis':
            assert (a['run'], a['digest'], a['version']) == (b['run'], digest, b['version'])
    assert all(len(r) <= 512 and b'private-fixture' not in r and
               b'unknown-fixture' not in r for r in records)


@pytest.mark.parametrize('family', c.SUPPORTED_MODEL_FAMILIES)
def test_csv_to_result_to_evaluation_to_alerts(fitted, family, monkeypatch):
    """Use independent expected labels, deliberate wrong metadata, and two runs."""
    def no_fit(*args, **kwargs):
        pytest.fail('inference must not refit')

    monkeypatch.setattr(Pipeline, 'fit', no_fit)
    values = [0, 1, 1, 0, 1, 0]
    labels = [0, 1, 0, 1, 1, 0]  # TP=2 TN=2 FP=1 FN=1
    s, records = make_session(fitted)
    raw = payload(values, labels)
    assert submit(s, family, raw) is None
    snap = s.state.snapshot
    result = check_projections(snap, values)
    assert snap.batch.input_sha256 == hashlib.sha256(raw).hexdigest()
    assert s.state.evaluation is None
    assert s.request(s.ticket, 'evaluation') is None
    evaluation = s.state.evaluation
    counts = evaluation.measurement.counts
    assert (counts.tp, counts.tn, counts.fp, counts.fn) == (2, 2, 1, 1)
    assert evaluation.scope == 'user-input-only'
    assert evaluation.run_id == result.run_id
    assert evaluation.measurement.values()['f1'] == pytest.approx(2 / 3)
    check_journal(records, ['analysis', 'evaluation'], snap)
    assert submit(s, family, payload(values)) is None
    second = s.state.snapshot
    repeated = check_projections(second, values)
    assert [r.score for r in repeated.rows] == [r.score for r in result.rows]
    assert repeated.run_id != result.run_id
    assert second.batch.input_sha256 != snap.batch.input_sha256
    assert s.state.evaluation is None
    assert s.request(s.ticket, 'evaluation') == 'labels'
    assert s.state.snapshot is second and s.state.evaluation is None
    assert json.loads(records[-1])['error'] == 'labels'


def test_rf_explanations_and_independent_session_recovery(fitted):
    a, records = make_session(fitted)
    b, other = make_session(fitted)
    assert submit(a, 'rf', payload([0, 1, 1, 0], [0, 1, 1, 0])) is None
    assert submit(b, 'rf', payload([1, 0, 1])) is None
    first, second = a.state.snapshot, b.state.snapshot
    assert first.result.run_id != second.result.run_id
    assert a.request(a.ticket, 'evaluation') is None
    assert a.request(a.ticket, 'local', number=1) is None
    assert a.request(a.ticket, 'global', number=3) is None
    local, global_summary = a.state.local, a.state.global_summary
    assert local.row_key == 1 and local.output == first.result.rows[1].score
    assert local.evidence.baseline + sum(f.value for f in local.contributions) == (
        pytest.approx(local.output, abs=explanations.ADDITIVITY_ATOL, rel=0))
    assert global_summary.effective == 3
    for evidence in (local.evidence, global_summary.evidence):
        assert evidence.run_id == first.result.run_id
        assert evidence.input_sha256 == first.batch.input_sha256
        assert evidence.model == first.result.model and evidence.target_class == 1
    check_journal(records, ['analysis', 'evaluation', 'local', 'global'], first)
    check_journal(other, ['analysis'], second)
    assert a.state.snapshot is first and b.state.snapshot is second
    assert b.state.evaluation is b.state.local is b.state.global_summary is None
    assert submit(a, 'rf', b'bad,private-fixture-category\n') == 'input'
    assert a.state.snapshot is a.state.evaluation is a.state.local is a.state.global_summary is None
    assert json.loads(records[-1])['error'] == 'input'
    assert b.state.snapshot is second and len(other) == 2
    assert submit(a, 'dt', payload([1, 0])) is None
    check_projections(a.state.snapshot, [1, 0])
    a.reset()
    assert a.state == session.State() and b.state.snapshot is second


def test_audit_terminal_failure_never_publishes_and_can_recover(fitted):
    recorded = []
    fail = True

    def sink(event):
        if fail and event.outcome == 'ok':
            raise audit.AuditError('private-fixture')
        recorded.append(audit._encode(event))

    s = session.Coordinator(_loader=lambda release, family: fitted[family], _sink=sink)
    raw = payload([0, 1])
    assert submit(s, 'dt', raw) == 'audit'
    assert s.state.snapshot is None and len(recorded) == 1
    fail = False
    assert submit(s, 'dt', raw) is None
    check_projections(s.state.snapshot, [0, 1])
    check_journal(recorded[1:], ['analysis'], s.state.snapshot)


def test_browser_cross_view_current_run(fitted):
    """One upload through actual widgets, including all result views and reset."""
    import streamlit as st
    from streamlit import config
    from streamlit.testing.v1 import AppTest

    from sentinelids.app import ui

    assert st.__version__ == '1.68.0'
    options = ui.PROFILE | {'server.allowedHosts': ['127.0.0.1'],
                            'server.corsAllowedOrigins': []}
    old = {k: st.get_option(k) for k in options}
    s, records = make_session(fitted)
    try:
        for k, v in options.items():
            config.set_option(k, v)
        at = AppTest.from_file(ui.__file__, default_timeout=20)
        at.session_state['_coordinator'] = s
        at.run()

        def view(name):
            at.radio(key='view').set_value(name).run()
            assert not at.exception and not at.error

        def click(label):
            next(b for b in at.button if b.label == label).click().run()
            assert not at.exception and not at.error

        view('Analysis')
        at.selectbox[0].select('rf').run()
        at.file_uploader[0].set_value(('fixture.csv', payload([0, 1, 1, 0], [0, 1, 0, 1]),
                                       'text/csv')).run()
        assert not records and not at.exception
        click('Run analysis')
        snap = s.state.snapshot
        click('Evaluate labels')
        view('Dashboard')
        assert [m.value for m in at.metric[:3]] == ['4', '2', '2']
        assert str(snap.result.run_id) in at.text[0].value
        view('Alerts')
        assert at.metric[0].value == '2'
        assert list(at.table[0].value['Row key']) == [1, 2]
        assert str(snap.result.run_id) in at.text[0].value
        view('Explain AI')
        click('Explain row')
        assert s.state.local.row_key == 0 and len(at.table[0].value) == 42
        assert str(snap.result.run_id) in at.text[0].value
        view('Benchmark')
        assert not at.table and 'No approved benchmark' in at.info[-1].value
        view('About')
        assert not at.get('download_button')
        check_journal(records, ['analysis', 'evaluation', 'local'], snap)
        click('Reset session')
        for name in ('Alerts', 'Explain AI', 'Dashboard', 'Analysis'):
            view(name)
            assert not at.table and s.state.snapshot is None
        assert len(records) == 6
    finally:
        for k, v in old.items():
            config.set_option(k, v)
