# Block 26 — Integration testing

Baseline: `5befa90d329b3933c080b6834f52740ee5894fc0` (Block 25 closed; operator-reported remote main and local tracked tree matched). The previous run collected 1199 cases in 24 modules: 1198 passed, one Windows symlink privilege skip. The Block 25 inventory is historical and remains unchanged.

## Scope and approach

The existing Block 22–24 AppTest and coordinator cases already cover individual views, input rejection, per-operation failure, resource bounds, concurrency, expiry, privacy and rendering integrity. Preserve them rather than duplicate their individual parameter matrices. Block 26 adds six cross-component workflows in `tests/integration/test_block26_workflows.py`. Real CSV admission, fitted preprocessing, inference, run coordination, optional evaluation, dashboard/alert projections, SHAP and event encoding are exercised together. Each workflow uses deterministic generated rows and fitted synthetic classifiers (24 training rows; seed 42; seven RF trees). No official dataset, actual model training, model release, or benchmark artifact is involved.

The injected loader supplies a fitted in-memory engine only within tests; the injected audit sink uses the actual typed encoder but stores bytes only in memory. No filesystem trust is assumed. AppTest invokes Streamlit's application script and widget callbacks, not a real browser or native transport. A production load is still impossible. This distinction is essential when interpreting acceptance.

| Integration case | Count | Interfaces and independent oracles | Related requirements (not acceptance) |
|---|---:|---|---|
| CSV → inference → evaluation → projections, LR/DT/RF | 3 | Known decisions, TP=TN=2 and FP=FN=1, F1=2/3, exact prediction parity when metadata removed, digest and run identity, alert keys, histogram total, encoded audit correlation, no inference refit, rejected evaluation without labels | FR-01–05, FR-09, FR-12; NFR-03, NFR-08 |
| RF explanations + independent sessions + invalid-input recovery | 1 | Real local/global SHAP, positive-class run and digest identity, additivity, independent second run, invalid replacement clears derived results, successful recovery and reset | FR-01, FR-05–07, FR-09, FR-12; NFR-03, NFR-08 |
| Terminal audit failure → recovery | 1 | Real coordinator/validation/inference, sink failure at successful terminal record, no publication, subsequent successful request | FR-09; NFR-03 |
| One upload through six Streamlit views | 1 | Actual widgets, run identity across Dashboard, Alerts and Explain AI, explicit evaluation, real local SHAP, Benchmark remains empty, no export, reset clears views | FR-01–06, FR-09–10, FR-12; NFR-03, NFR-06, NFR-08 |

## Gate

Run all six in the pinned Windows venv with strict warnings. Then run the full suite and reconcile private JUnit XML with the historical unit inventory plus the six integration cases: 25 modules and 1205 collected cases. Expected outcome is 1204 passed and the one previously documented symlink skip, or 1205 passed if the standard account supports symlinks. No other skip, failure, warning or error is accepted. Do not elevate privileges. Run pinned Ruff, compileall and pip check. Commit only the new test and Block 26 docs after acceptance. Do not publish private XML, input data or local path evidence.

## Limitations and outstanding gates

SEC-13 remains OPEN, production loading disabled, native Windows audit storage unverified. In-memory encoded events are not durable journal or permission evidence. SEC-01–15 dispositions belong to Block 27; FR-09 pre-callback rejection coverage remains open. The Benchmark view is a placeholder; full benchmark integration and final test access are deferred to their authorized blocks. Export is disabled. This block does not claim CI, native browser usability, listener security, Docker, official experimental results or release acceptance. Existing source, scientific thresholds, PP contracts and dependency pins are unchanged. No coverage percentage is asserted.
