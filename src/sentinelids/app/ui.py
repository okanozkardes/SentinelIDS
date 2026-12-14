"""Local-only Streamlit entry point. Importing this module runs no application."""

import sys
from uuid import uuid4

import streamlit as st

from sentinelids.app import alerts, dashboard
from sentinelids.app.session import Coordinator, Selection, _check, _matches
from sentinelids.core import contracts, explanations, scoring

VIEWS = ("Dashboard", "Analysis", "Alerts", "Explain AI", "Benchmark", "About")
FAMILIES = {"lr": "Logistic Regression", "dt": "Decision Tree", "rf": "Random Forest"}
PAGE = 25
PROFILE = {
    "server.address": "127.0.0.1",
    "browser.serverAddress": "127.0.0.1",
    "server.enableCORS": True,
    "server.enableXsrfProtection": True,
    "server.maxUploadSize": 64,
    "browser.gatherUsageStats": False,
    "client.showErrorDetails": "none",
    "client.disableDataExport": True,
    "client.showErrorLinks": "false",
    "server.enableStaticServing": False,
    "server.enableAgentApi": False,
    "server.disconnectedSessionTTL": 60,
    "server.fileWatcherType": "none",
    "runner.fastReruns": False,
    "server.headless": True,
}
MESSAGES = {
    "input": "CSV rejected. Check UTF-8 encoding, columns, quoting and predictor values.",
    "limit": "Limit exceeded. Reduce the file, field, row count or requested sample.",
    "busy": "Another request is running. Try again after it finishes.",
    "stale": "The selection changed or expired. Submit a new request.",
    "blocked": "No approved model release. Prediction is disabled.",
    "compatibility": "Model incompatible. Ask the operator to review the release.",
    "integrity": "Result unavailable. Integrity checks failed. Review the run before retrying.",
    "computation": "Computation failed. Check the pinned environment before retrying.",
    "audit": "Private audit unavailable. Recording may be incomplete. Request blocked.",
    "labels": "Evaluation unavailable. Supply complete binary labels.",
    "unsupported": "Explanations require a Random Forest run.",
}
REVIEW = (
    "Class 1 means Attack. Class 0 means Normal. Scores are uncalibrated model outputs. "
    "Review each indication before drawing conclusions. False positives and misses are possible."
)


def _configured():
    return (
        st.__version__ == "1.68.0"
        and all(st.get_option(k) == v for k, v in PROFILE.items())
        and not st.get_option("server.corsAllowedOrigins")
        and tuple(st.get_option("server.allowedHosts")) == ("127.0.0.1",)
    )


def _clear_widgets():
    # A browser may retain a file under its old widget ID after Python-side
    # state deletion. Force a new frontend widget on reset and expiry.
    st.session_state["_widget_epoch"] = uuid4().hex
    for key in list(st.session_state):
        if key.startswith("b22_"):
            del st.session_state[key]


def _error(state):
    if state.error:
        st.error(MESSAGES[state.error])
        st.caption(f"Request · {state.action} · Run {state.run_id}")


def _identity(snap):
    r = snap.result
    st.text(
        f"Run  {r.run_id}\nModel  {r.model.model_id}  ·  Version  {r.model.version}"
    )
    st.caption(f"Class 1 when the unrounded attack score ≥ {r.model.threshold:g}.")


def _summary(snap):
    r = snap.result
    a, b, c = st.columns(3)
    a.metric("Accepted rows", f"{len(r.rows):,}", border=True)
    b.metric("Normal", f"{r.normal:,}", border=True)
    c.metric("Attack indications", f"{r.attack:,}", border=True)
    _identity(snap)
    st.caption(REVIEW)


def _dashboard(session):
    state = session.state
    if (snap := state.snapshot) is None:
        st.info("No completed analysis in this session.")
        st.write(
            "Open Analysis to select a synthetic flow CSV and review the input limits."
        )
        st.caption(
            "Prediction requires an independently approved release. None is available."
        )
        if st.button("Open Analysis", type="primary"):
            st.session_state["_open_analysis"] = True
            st.rerun()
    else:
        # Read only the captured current state; verify before rendering any data.
        _check(snap)
        if snap.selection != session.selection:
            raise ValueError("dashboard-integrity")
        summary = dashboard.summarize(snap.result)
        evaluation = state.evaluation
        if evaluation is not None:
            if type(evaluation) is not scoring.UserInputEvaluation:
                raise ValueError("dashboard-integrity")
            _matches(evaluation, snap)
            m = evaluation.measurement
            c = m.counts
            if (
                evaluation.scope != "user-input-only"
                or not snap.batch.evaluation_eligible
                or m.threshold != snap.result.model.threshold
                or c.tp + c.fp != summary.attack
                or c.tn + c.fn != summary.normal
            ):
                raise ValueError("dashboard-integrity")
        _summary(snap)
        st.metric("Attack indication share", f"{summary.attack_share:.2%}")
        st.subheader("Decision distribution")
        st.bar_chart(
            {"Decision": ["Normal", "Attack"], "Rows": [summary.normal, summary.attack]},
            x="Decision",
            y="Rows",
        )
        st.subheader("Attack score distribution")
        st.bar_chart(
            {"Score interval": list(dashboard.BIN_LABELS), "Rows": list(summary.bins)},
            x="Score interval",
            y="Rows",
        )
        st.caption(
            "Ten fixed score intervals; left-inclusive, right-exclusive except the last. "
            "This is a score distribution, not a calibrated risk estimate or accuracy measure."
        )
        st.subheader("Upload evaluation")
        if evaluation is None:
            st.info("No requested evaluation for this run. Use Analysis if labels are valid.")
        else:
            st.caption("Current upload only · Not official benchmark evidence.")
            st.text(f"TP {c.tp}   TN {c.tn}   FP {c.fp}   FN {c.fn}")
            st.table(
                [
                    {
                        "Measure": k.upper().replace("_", "-"),
                        "Value": f"{v:.6f}" if v is not None else "Undefined",
                        "Reason": m.reasons().get(k, "").replace("_", " "),
                    }
                    for k, v in m.values().items()
                ],
                hide_index=True,
            )
        _row_decisions(snap, "dashboard")
    st.divider()
    st.subheader("Session limits")
    a, b, c = st.columns(3)
    a.metric("Single CSV", "64 MiB")
    b.metric("Data rows", "100,000")
    c.metric("RF sample", "≤ 100")
    st.caption("One active computation across all local tabs. Review attack indications in Alerts.")


def _alerts(session):
    snap = session.state.snapshot
    if snap is None:
        st.info("Analysis pending. No completed run or alert count is available.")
        return
    # Reconcile before rendering identities, counts, or individual records.
    _check(snap)
    if snap.selection != session.selection:
        raise ValueError("alert-integrity")
    records = alerts.derive(snap.result)
    _identity(snap)
    st.caption(REVIEW)
    st.metric("Attack indications", f"{len(records):,}")
    st.caption("One indication per predicted attack row. No automatic response or export.")
    if not records:
        st.info("Completed run with zero attack indications. This is not proof of safety.")
        return
    floor = st.slider(
        "Minimum displayed attack score (%)", 0, 100, 0,
        key=f"b22_alert_floor_{snap.result.run_id}",
    )
    st.caption("Display filter only; the model threshold and alert count do not change.")
    visible = tuple(a for a in records if a.score >= floor / 100)
    st.caption(f"Matching indications: {len(visible):,} of {len(records):,}")
    if not visible:
        st.info("No indications match this display filter.")
        return
    pages = (len(visible) + PAGE - 1) // PAGE
    page = st.number_input(
        f"Alert page of {pages}", 1, pages, 1,
        key=f"b22_alert_page_{snap.result.run_id}_{floor}",
    )
    st.table(
        [
            {
                "Row key": a.row_key,
                "Attack score": f"{a.score:.8f}",
                "Decision": "1 · Attack",
            }
            for a in visible[(page - 1) * PAGE : page * PAGE]
        ],
        hide_index=True,
    )


def _button(session, label, action, **kwargs):
    ticket = session.ticket
    if st.button(label, key=f"b22_{action}_{ticket}", type="primary"):
        session.request(ticket, action, **kwargs)
        st.rerun()


def _evaluation(session, snap):
    st.subheader("Upload evaluation")
    st.caption("For this upload only. Benchmark results remain separate.")
    if not snap.batch.evaluation_eligible:
        st.warning(snap.batch.warning or "No labels supplied. Evaluation unavailable.")
        return
    _button(session, "Evaluate labels", "evaluation")
    if session.state.evaluation:
        measurement = session.state.evaluation.measurement
        m = measurement.counts
        st.text(f"TP {m.tp}   TN {m.tn}   FP {m.fp}   FN {m.fn}")
        reasons = measurement.reasons()
        st.table(
            [
                {
                    "Measure": k.upper().replace("_", "-"),
                    "Value": f"{v:.6f}" if v is not None else "Undefined",
                    "Reason": reasons.get(k, "").replace("_", " "),
                }
                for k, v in measurement.values().items()
            ],
            hide_index=True,
        )


def _analysis(session):
    epoch = st.session_state.get("_widget_epoch", "initial")
    st.caption(
        "One synthetic UTF-8 CSV · 64 MiB · 100,000 data rows · See About for all 42 predictors."
    )
    with st.container(border=True):
        family = st.selectbox(
            "Model family",
            tuple(FAMILIES),
            index=tuple(FAMILIES).index(session.selection.family),
            format_func=FAMILIES.get,
            key=f"b22_model_{epoch}",
        )
        upload = st.file_uploader(
            "Flow records",
            type=["csv"],
            accept_multiple_files=False,
            key=f"b22_file_{epoch}",
            max_upload_size=64,
        )
        # Widget cleanup on other views is not a file removal by the operator.
        attached = st.session_state.get("b22_attached", False)
        st.session_state["b22_attached"] = upload is not None
        if upload is not None or attached or family != session.selection.family:
            session.select(
                Selection(upload.file_id if upload is not None else None, family)
            )
        if upload is None:
            st.button("Run analysis", disabled=True)
            if session.state.snapshot:
                st.caption(
                    "Showing the retained run. Selecting another file will clear it."
                )
        else:
            _button(session, "Run analysis", "analysis", upload=upload)
    if session.state.action in ("analysis", "evaluation"):
        _error(session.state)
    if (snap := session.state.snapshot) is None:
        st.info("No predictions to display.")
        return
    _summary(snap)
    _evaluation(session, snap)
    _row_decisions(snap, "analysis")


def _row_decisions(snap, view):
    st.subheader("Row decisions")
    rows = snap.result.rows
    pages = (len(rows) + PAGE - 1) // PAGE
    page = st.number_input(
        f"Page of {pages}", 1, pages, 1, key=f"b22_page_{view}_{snap.result.run_id}"
    )
    st.table(
        [
            {
                "Row key": r.row_key,
                "Attack score": f"{r.score:.8f}",
                "Decision": "1 · Attack" if r.decision else "0 · Normal",
            }
            for r in rows[(page - 1) * PAGE : page * PAGE]
        ],
        hide_index=True,
    )


def _details(value, local):
    e = value.evidence
    st.text(f"Class {e.target_class} · {e.scale} · Baseline {e.baseline:.10g}")
    if local:
        st.text(
            f"Row {value.row_key} · Attack score {value.output:.10g} · Residual {value.residual:.3g}"
        )
        title = "Signed contribution"
        features = value.contributions
    else:
        st.text(
            f"Current upload · {value.effective} of {value.population} rows · "
            f"Requested {value.requested} · Seed {value.seed}"
        )
        st.caption(
            "Mean absolute values after signed grouping. This summary describes only the selected sample."
        )
        title = "Mean absolute contribution"
        features = value.importance
    with st.expander("Verification and sampling"):
        st.text(
            f"{e.policy_version} · {e.background}\n"
            f"Classes {e.classes} · Attack index {e.attack_index} · Schema {e.schema_version}\n"
            f"{e.transformed_width} transformed columns grouped by 42 raw origins\n"
            f"Maximum absolute reconstruction error (limit 1e-6)\n"
            f"Transformed {e.max_transformed_error:.3g} · Grouped {e.max_grouped_error:.3g}\n"
            f"Score discrepancy {e.max_score_error:.3g} (limit 1e-12)\n"
            f"Compute {e.compute_seconds:.4f} s · Total {e.elapsed_seconds:.4f} s"
        )
        if not local:
            st.text(value.sampling_policy)
            st.text("Row keys  " + ", ".join(map(str, value.selected_keys)))
    st.table(
        [
            {
                "Raw feature": f.raw_feature,
                title: f"{f.value:+.8g}" if local else f"{f.value:.8g}",
            }
            for f in sorted(features, key=lambda item: -abs(item.value))
        ],
        hide_index=True,
    )


def _explain(session):
    snap = session.state.snapshot
    if snap is None:
        st.info(
            "No current run. Explanations require a completed Random Forest analysis."
        )
        return
    _identity(snap)
    if snap.result.model.family != "rf":
        st.info(MESSAGES["unsupported"])
        return
    st.caption(
        "SHAP describes the model output. Contributions do not establish causation or calibration."
    )
    if session.state.action in ("local", "global"):
        _error(session.state)
    mode = st.radio(
        "Explanation",
        ("Local", "Global"),
        horizontal=True,
        key=f"b22_mode_{snap.result.run_id}",
    )
    if mode == "Local":
        st.caption(
            "Positive contributions raise the attack score from the baseline. Negative ones lower it."
        )
        key = st.number_input(
            "Row key",
            0,
            len(snap.result.rows) - 1,
            0,
            key=f"b22_row_{snap.result.run_id}",
        )
        _button(session, "Explain row", "local", number=key)
        if session.state.local and session.state.local.row_key == key:
            _details(session.state.local, True)
    else:
        count = st.number_input(
            "Sample size",
            1,
            explanations.MAX_SAMPLE,
            explanations.MAX_SAMPLE,
            key=f"b22_count_{snap.result.run_id}",
        )
        st.caption(
            "Uniform sampling without replacement · PCG64 seed 42 · capped at the row count."
        )
        _button(session, "Explain sample", "global", number=count)
        if (
            session.state.global_summary
            and session.state.global_summary.requested == count
        ):
            _details(session.state.global_summary, False)


def _about():
    st.subheader("CSV schema 1.0")
    st.write(
        "Provide one plain UTF-8 comma-separated file with a unique header. "
        "An initial BOM is allowed. All 42 predictors are required in any order."
    )
    st.text(", ".join(contracts.PREDICTOR_COLUMNS))
    st.write(
        "Use printable, nonblank categories for proto, service and state. "
        "Use finite numbers for the other predictors. Optional id and attack_cat are ignored. "
        "Optional label must contain 0 or 1 in every row for requested evaluation."
    )
    st.caption(
        "64 MiB per upload · 100,000 data rows · 65,536 bytes per record · 4,096 bytes per field."
    )
    st.subheader("Privacy and scope")
    st.write(
        "Single local operator. Use synthetic inputs only. No approved release, live capture, "
        "training, export or automatic response. SEC-13 remains open."
    )
    st.write(REVIEW)
    st.write(
        "Reset clears application references. After 30 minutes idle the next interaction clears "
        "the session. Disconnected sessions may persist. Secure erasure is not guaranteed."
    )
    st.write(
        "The upload widget can show a filename. Private audit events may retain UTC, opaque IDs, "
        "a content digest, action and outcome. No raw rows are logged. "
        "Storage is limited to four files of 5 MiB each. A failed audit blocks publication."
    )


def _render():
    if not _configured():
        st.session_state.pop("_coordinator", None)
        _clear_widgets()
        st.error(
            "Startup blocked. Use the verified local launch options for Streamlit 1.68.0."
        )
        return
    if "_coordinator" not in st.session_state:
        st.session_state["_coordinator"] = Coordinator()
    session = st.session_state["_coordinator"]
    expired = session.touch()
    if expired:
        _clear_widgets()
    with st.sidebar:
        st.title("SentinelIDS")
        st.caption("LOCAL  /  FLOW ANALYSIS")
        if st.session_state.pop("_open_analysis", False):
            st.session_state["view"] = "Analysis"
        view = st.radio("Workspace", VIEWS, key="view", label_visibility="collapsed")
        st.divider()
        st.caption("Private session · 30 min idle limit")
        if st.button("Reset session", width="stretch"):
            session.reset()
            _clear_widgets()
            st.rerun()
    if view != "Analysis":
        st.session_state["b22_attached"] = False
    st.title(view)
    if expired:
        st.info("Session expired. Previous selections and results were cleared.")
    st.warning("Production loading disabled · No approved model release.")
    if sys.platform != "linux":
        st.info(
            "Private audit permissions unverified on this platform. New analyses are blocked."
        )
    if view == "Dashboard":
        _dashboard(session)
    elif view == "Analysis":
        _analysis(session)
    elif view == "Alerts":
        _alerts(session)
    elif view == "Explain AI":
        _explain(session)
    elif view == "Benchmark":
        st.info("No approved benchmark evidence. Upload measurements are excluded.")
    else:
        _about()


def main():
    st.set_page_config(page_title="SentinelIDS", layout="centered")
    try:
        _render()
    except Exception:
        st.session_state.pop("_coordinator", None)
        _clear_widgets()
        st.error(
            "View unavailable. Session cleared. Check local configuration and retry."
        )


if __name__ == "__main__":
    main()
