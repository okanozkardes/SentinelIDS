# Block 27 | Validation record

**14 December 2026 · Before pinned Windows validation · Release blocked**

## Provenance and preservation

| Item | Observation |
|---|---|
| Input ZIP SHA-256 | `77f84bfd1d57a909e204e34ea0771eeca0b7620e8e2b4c999a59577acea43c2b` |
| Top-level handoff manifest SHA-256 | `d2949bf33af8136f375a061874bd6ae0ecc4fa8ebaf74b16e8b33a37f0220d2d` |
| Tracked snapshot index SHA-256 | `5420e9b64c6edf0d049e0646c3e1f7bcbf72867bbde9867b40bee1d298378b16` |
| Supplied HEAD | `cecc95e67de4e1899d3c71f8fba134d06300afdf` on main after Block 26 |
| Integrity | 173 archive members including the manifest. All 172 entries and all 98 tracked snapshots matched. CRC checks also succeeded for the seven historical overlay ZIPs. |
| Corrected Block 22 test SHA-256 | `d5cdbda438262b5bda917158644ed5e4e6552ef30775f23d00508d4a985b2971` unchanged |
| Package source digest via bundles.source_digest | `4d3814bfe9cf39769cdff07627878a0bf0424e8eec943e45a87391b6edcc2673` unchanged |
| Requirements SHA-256 | `610f23615f216568571cfccb14202f679cbb814625c8e83c199781049f423402` unchanged |

The input is a snapshot. Git synchronization, clean tracked state and previous Windows counts come from the supplied local pack evidence and Block 26 closure. No independent remote check was made. An initial inventory comparison excluded a nested historical manifest by basename. Restricting the exclusion to the one top-level manifest reconciled the entire original set without modifying input files. The current instruction, design review, closure, protocol, Checkpoints 03 revised through 06 and implementation evidence take precedence over historical next steps.

The overlay adds a module and four documents. Package-only files are the verifier, the 98-blob base digest list, the five-row NEW inventory and the delivery manifest covering all other members. Existing implementation, security controls, scientific requirements, regression tests, historical coverage inventories and evidence are unchanged. No code fix was required for the exercised controls. The missing audit coverage and host trust evidence remain substantive blockers. No datasets, original models, private approvals, logs, run ledgers, raw JUnit or private operator records are included.

## Executed in the alternate environment

Linux, CPython 3.12.16, NumPy 2.3.5, pandas 2.2.3, SciPy 1.17.0, scikit-learn 1.8.0, joblib 1.5.3 and threadpoolctl 3.6.0. The interpreter version matches. The environment does not reproduce the pinned Windows dependencies.

| Procedure | Actual result |
|---|---|
| Pin inventory and metadata | 73 exact unique entries. All 12 direct runtime/dev declarations agree. 14 installed versions matched, 20 differed, 39 absent. |
| python -m pip check | Exit 0 on this environment only. Dependency consistency supplies no vulnerability verdict. |
| pytest collection, Ruff and pip-audit availability | Modules absent. Collection could not start. An exact pytest 9.2.0 wheel retrieval attempt found no available version through the accessible index. No packages installed or substituted. |
| python -W error -m compileall -q src tests tools | Exit 0 including the added test. Package helper also compiled. |
| PYTHONPATH=src python -W error -m unittest discover -s tests/security -v | **7 discovered, 6 passed, 1 import error, 0 skipped.** The widget case stopped at import streamlit with ModuleNotFoundError. Full new suite unsuccessful here. |
| PYTHONPATH=src:tests/security python -W error -m unittest -v test_block27_security.TestSecurity | Six non-widget cases passed after extending retention coverage. No warnings in those cases. |
| Matrix consistency | 15 unique criteria match Checkpoint 03 and architecture. Primary SR and threat links derived from all 30 requirement rows. 51 test references including reuse checked against definitions. Review-only IDs identify manual or scripted observations. |
| Snapshot hygiene | 98 tracked paths, selected credential/private-key patterns in text and first-party import review. No literal matches under those rules. Git 2.56.1 synthetic ignore probes in an isolated empty repository. See security_testing.md for exclusions and uncovered names. |
| SEC-09 | pip-audit unavailable. A direct PyPI metadata request timed out. Exact release JSON was also unavailable through the alternate lookup. Three dated, individual public advisory comparisons are documented separately. Complete scan pending. |
| Package helper | Linux simulation with mocked Git replies and actual temporary files checked baseline and CRLF handling, wrong HEAD, changed base, exclusive installation, collisions and changed package members. Fabricated **parser inputs only** checked rejection of missing cases, incorrect skips, incomplete or repeated package entries, wrong versions and inconsistent scanner status. These simulations are excluded from all project test and scan results. |

A preliminary one-off text review script emitted escape-sequence and unclosed-file warnings. The review was corrected using raw patterns and bounded file lifetimes and repeated under strict warnings. Those diagnostics were independent of the delivered tests. No project warning filters, test skips or production gates were changed.

## New evidence and why the cases were added

| Test method | Gap beyond earlier coverage | Result here |
|---|---|---|
| test_rejection_precedes_model_access | Parser variants combined with loader, transformation, prediction and fitted-state checks after a prior success | Passed |
| test_one_unit_boundaries_and_recovery | Valid below, exact and one-over fixtures in sequence on each same coordinator with a successful retry | Passed |
| test_release_identifiers_never_authorize_loading | Nonempty release UUID for each family, no engineering/approval/deserializer call and path-like selection refusal | Passed |
| test_audit_correlation_at_each_failure_stage | Stage-specific terminal fields from pre-admission through bound failure and successful retry, marker exclusion, fresh IDs and stale evaluation removal | Passed |
| test_durable_sink_or_unsupported_host_refusal | Actual coordinator plus isolated journal across five rotations, or no parsing, binding or files on unsupported OS | Linux tmpfs test branch passed. Windows branch pending |
| test_offline_flow_and_research_isolation | Selected network and persistence call traps plus metadata changes and comparison of synthetic research trees | Passed |
| test_widget_import_preserves_benchmark | AppTest imports named like a benchmark file, valid and rejected requests, unchanged sentinels and empty benchmark view | Import error before widget execution |

The fixture fits a small deterministic Decision Tree on eight generated rows. UI and coordinator tests inject trusted synthetic objects only. No actual training, approval creation, untrusted deserialization, partition access, experimental freeze, final refit or authority change. No local native server, Docker run or host traffic observation occurred in this environment.

## Pending gate and inventory reconciliation

The earlier 24-module unit inventory sums to 1,199 cases. The supplied Block 26 closure adds six integration cases, giving **25 modules and 1,205 cases, with 1,204 passed and one skip** on the previous Windows revision. The known skip is tests/unit/test_persistence.py line 257, No symlink privilege. The separate Windows junction case is required. The original Block 22 Windows socketpair correction is preserved.

New discovery yielded seven methods in one module. This gives an **expected** 26 modules and 1,212 cases. This is arithmetic using verified historical counts and new discovery. Actual combined pytest collection is pending. The verifier reconciles both pinned runs against their own JUnit records and the previous per-module inventory. Require 7 focused passes and either 1,211 passes with exactly the known skip or 1,212 passes without it. Never elevate for a test. Keep counts separate from SEC dispositions. No pinned success, Windows closure, release approval, Git operation or later block is claimed.

See [Windows instructions](block27_local_verification_instructions.md), [matrix](security_test_matrix.csv) and [defensive assessment](security_testing.md) for the remaining evidence owners. SEC-13 OPEN. Windows private audit unverified. SEC-09 blocked. Production loading and export disabled.

## W27 | Subsequent pinned Windows validation — 14 December 2026

The earlier alternate-environment results above are historical and unchanged. The following records operator-supplied console summaries and a limited Analysis screenshot, not independent remote or host inspection. The verifier reconciled temporary JUnit reports during execution; these and the temporary scan JSON are deleted by design. No saved XML/JSON recheck is claimed.

- Baseline `cecc95e67de4e1899d3c71f8fba134d06300afdf`, 98 base files, 73 exact pins, pip check, Ruff and compileall passed. Checkout EOL differences were verified content-equivalent; Git index metadata was refreshed for `.dockerignore` without changing staged content.
- Focused: 7 passed in 7.37 s, including the previously unavailable Streamlit widget case. Full strict regression: 1,211 passed, 1 skipped in 156.92 s, 26 modules / 1,212 cases. Sole skip: `tests/unit/test_persistence.py:257`, No symlink privilege. No elevation. Five new files installed, nothing staged.
- SEC-09: `2026-12-14T07:26:48.271551+00:00`, pip-audit 2.10.1, PyPI, 73 exact entries, zero advisories returned. Requirements SHA-256 `610f23615f216568571cfccb14202f679cbb814625c8e83c199781049f423402`; scan report SHA-256 `9733d9019c0bdfa060b1463e8b2fbfec32c901b4db7cf5712bbcb54bf78c2c15`. The `--no-deps`/hash warnings are retained limitations, not failed scan coverage. Review again before release; no general security clearance.
- R27-LISTENER: operator console reports one server TCP listener on IPv4 loopback 8522. An earlier shutdown check passed; the closure helper independently rechecks current absence of a listener on that port. Docker mapping and full host traffic observation remain unverified. Offline connectivity was not independently confirmed.
- Analysis screenshot: production loading disabled, no approved release; private audit permissions unverified, new analyses blocked; Run analysis inactive and no predictions displayed. Export disabled by launch profile and regression evidence, but the cropped screenshot does not independently establish absence across all views. No screenshot or raw private output is published.
- Operator manifest metadata check: five rows, one held-out digest entry in SHA-256 format. Independent historical digest comparison absent; SEC-14 stays PARTIAL. No new official partition access or actual training reported.
- Final matrix: 6 PASS (including scoped SEC-09), 7 PARTIAL, 1 OPEN (SEC-13), 1 CONDITIONAL-NOT-APPLICABLE. Block completion is not production or release approval. FR-09 gap, Windows audit permissions, SEC-13, disabled production loading and export remain unchanged.
