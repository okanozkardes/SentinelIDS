# SentinelIDS — Block 9: System Requirements

**Status:** Proposed requirements baseline, revision 0.1. Draft for X.3.2 (Functional, Non-Functional and Security Requirements) of `Book_Chapter_Template.docx`. No implementation or acceptance test has been completed. Sources: Block 7 `research_gap_and_contributions.md`, Block 8 `threat_model.md`, and the validated literature catalogue. The chapter template supplies the section heading; the requirement IDs, priorities and acceptance criteria below are project design decisions.

## 1. Scope and actors

A single authorized local operator uses a browser to import compatible network-flow CSV files, select an available model, inspect binary predictions and alerts, and request RF explanations. A developer/researcher uses a separate command-line training and benchmark workflow on the prepared UNSW-NB15 partitions. The browser application never trains or updates models, accesses the locked test set for tuning, executes uploaded content or performs network response actions. No live capture, packet decoding, remote model import, multi-user authentication, attack-family prediction, or production deployment is required for v1.0. The local host and operator remain trusted assumptions (Block 8).

**Priority:** Must = release acceptance requirement; Should = implement if practical, document any omission; Could = optional enhancement. All entries are planned. Every Must requires evidence before it can be marked passed.

## 2. Functional requirements (FR)

| ID | Priority | Requirement | Acceptance criterion |
|---|---|---|---|
| FR-01 | Must | Import a compatible CSV using the local UI. Validate header, required features, types, value constraints, resource bounds and parsing errors before inference. | A valid fixture is accepted; missing/duplicate required headers, invalid types, non-finite numeric values and over-limit imports are rejected with understandable messages. No predictions are produced for rejected imports. |
| FR-02 | Must | Transform raw predictors using the corresponding fitted, versioned preprocessing pipeline. Exclude `id`, `attack_cat` and `label` from predictors; optional metadata must never influence inference. | Equivalent feature rows with or without optional metadata produce identical predictions. A supported unknown categorical value is handled according to the frozen encoder policy without refitting. |
| FR-03 | Must | Load locally provisioned LR, DT and RF model pipelines and perform binary classification with a documented decision rule. | Each verified model produces exactly one label (0 normal / 1 attack) and a finite attack-class score in [0,1] per valid row. Class index is resolved from model metadata. The score is not claimed to be calibrated. |
| FR-04 | Must | Generate an alert for each record predicted as attack, linked to its run ID, row identifier and model version. | On a controlled fixture, alert count equals the number of predicted attack rows, with no duplicate alerts for the same run/row/model. Alerts are model indications, not confirmed intrusions. |
| FR-05 | Must | Present the run summary, predictions and alerts in a local dashboard. | Counts of normal and attack predictions sum to accepted rows; displayed run and model identifiers agree with the result object; no stale results are shown as the current run. |
| FR-06 | Must | Provide on-demand local SHAP explanation for a selected RF prediction. | The selected row, positive class, feature mapping and output scale are displayed; baseline plus signed contributions agrees with the corresponding model output within the documented numerical tolerance. Unsupported models show an explicit unavailable state. |
| FR-07 | Must | Produce a sampled global RF SHAP feature summary using a documented sample and aggregation method. | A fixed seed and selected dataset/sample are recorded; sample size is bounded; mean absolute attribution is correctly computed after any documented raw-feature grouping. Training-only background data are used where required by the explainer. |
| FR-08 | Must | Run a separate reproducible benchmark of LR, DT and RF. | All three use the same evaluation records, frozen protocol and recorded configurations. Output includes confusion counts, accuracy, attack precision/recall/F1, FPR/FNR, ROC-AUC and computational measurements; undefined metrics are flagged rather than invented. |
| FR-09 | Must | Record privacy-minimized analysis/audit metadata and benchmark manifests. | Successful and rejected imports have a UTC timestamp, run ID, input digest when available, model version when applicable, outcome and error category. A benchmark run records dataset hashes, versions, seeds and split identifiers. |
| FR-10 | Must | Expose completed benchmark results in a distinct UI view. | The UI loads only documented locally generated result artifacts, distinguishes development/validation/final test and displays a clear empty state if no results exist. An uploaded file never replaces benchmark evidence. |
| FR-11 | Should | Allow explicit local export of selected prediction/alert results. | Exported counts and values match the selected run; no raw predictor columns by default; user is warned that outputs may be sensitive. Spreadsheet formula interpretation is prevented for exported text fields. No automatic export. |
| FR-12 | Must | Evaluate a labeled compatible input only when the operator explicitly requests evaluation and labels are valid. | Unlabeled imports are classified without accuracy or F1 claims. For valid labeled fixtures, metrics match an independent confusion-count calculation. User-uploaded evaluation is labeled separately from the official benchmark and cannot tune the models. |

Proposed UI navigation: Dashboard, Analysis, Alerts, Explain AI, Benchmark, About. FR-05 covers run summaries; FR-01–04 and FR-12 cover analysis; FR-06–07 cover Explain AI; FR-10 covers Benchmark. About documents scope, input contract and limitations.

## 3. Non-functional requirements (NFR)

| ID | Priority | Requirement | Acceptance criterion |
|---|---|---|---|
| NFR-01 | Must | Resource-bounded import and explanation workload. | Configure positive byte, row and explanation-sample limits; test acceptance/rejection at boundaries; reject over-limit data before expensive inference/explanation. Training/benchmark CLI has a separate documented resource profile. |
| NFR-02 | Must | Measure computational performance reproducibly. | Record hardware, OS, software versions, workload sizes, timing boundaries and units. Report training time, inference time, throughput, model size, explanation time and peak memory if reliably measured; disclose unavailable measures. |
| NFR-03 | Must | Reliability and graceful failure. | Missing artefacts, invalid input and expected processing errors show a safe message and do not yield partial results presented as successful. A subsequent valid import succeeds without requiring source-code changes. |
| NFR-04 | Must | Reproducibility and experimental validity. | Preserve prepared train/test files, fit learned transforms on training only, freeze development choices before final test, document seeds/configs and retain raw results. Execute the documented reproduction command in a clean supported environment; compare outputs using predeclared numeric tolerance. |
| NFR-05 | Must | Maintainability and verifiability. | Separate ingestion, preprocessing, inference, explanation, alert, UI and benchmark concerns; documented interfaces; unit and integration tests plus security regression checks run through CI. |
| NFR-06 | Must | Usability. | A local operator can import a documented sample, select a model, read alerts and view an RF explanation through the UI without editing code. Empty/error states and limitations are clear. This is a task-based acceptance check, not a validated usability study. |
| NFR-07 | Must | Portability and installation. | Document a supported Python environment and pinned dependencies; provide a Docker configuration with local-only access. Run the documented installation/startup and smoke test on the declared supported environment(s); do not claim platforms not tested. |
| NFR-08 | Must | Transparency of model outputs and research claims. | Label predictions as model indications, show class/score meaning and explanation scope; distinguish validation/test and measured/planned values; no real-world, causal or zero-day guarantees. |
| NFR-09 | Should | Responsive interaction. | Benchmark an ordinary 1,000-row inference workload and selected-row explanation separately from startup and model fitting; report elapsed time and hardware. Freeze numerical latency targets after baseline measurements in Block 28, before final test evaluation; until then no timing SLA is asserted. |

## 4. Security requirements (SR) and traceability

Threat identifiers and priorities are inherited from Block 8. The test IDs below preserve the initial SEC-01–SEC-10 plan and extend it where required. Tests use controlled local fixtures and do not require attacks against external systems.

| ID | Priority | Threat mapping | Requirement | Acceptance criterion / test |
|---|---|---|---|---|
| SR-01 | Must | T01, T02, T05 | Treat all uploaded CSV content as untrusted data; enforce an explicit schema and reject unsupported formats. | SEC-01, SEC-02, SEC-03: unsupported type, missing/duplicate columns and invalid values fail safely; no inference or model modification. |
| SR-02 | Must | T02, T06 | Load only locally generated/approved artefacts from a fixed trusted directory; verify model, pipeline and configuration compatibility and integrity against a separately trusted manifest before loading. | SEC-05: a benign altered artefact or mismatched manifest fails closed before deserialization; model upload and caller-supplied paths are unavailable. |
| SR-03 | Must | T01, T04 | Bind the local UI to loopback by default, including host-side Docker port publishing; no public or remote mode in v1.0. | SEC-10: inspect configured listener and host port binding; confirm only the declared local interface is used. No claim of application authentication. |
| SR-04 | Must | T01, T03, T04 | Produce traceable run IDs and minimal audit records; never treat an operator-entered source string or digest as proof of identity. | SEC-06: run IDs are unique, required audit fields present where available, raw rows and secrets absent. No claim of tamper-proof logs or non-repudiation. |
| SR-05 | Must | T04 | Keep uploaded records and explanations local; minimize persistence and prevent unwanted external data transfer. Do not include user records, private logs, secrets or restricted data in public release. | SEC-07, SEC-08, SEC-11: safe errors, repository exclusions/review, telemetry disabled and no external data submission during a representative offline run. |
| SR-06 | Must | T05 | Enforce configurable upload bytes/rows, bounded explanation sample and single active expensive UI workload; bound audit storage. | SEC-04, SEC-12: boundary fixtures rejected appropriately; explanation limit enforced; application returns to usable state after rejection; log rotation or bounded retention verified. |
| SR-07 | Must | T02, T06 | Use least OS privilege, restrict writes to artefact/config directories, pin dependencies and scan them before release. | SEC-09, SEC-13: record scan result and dispositions; confirm non-admin/non-root execution and applicable directory permissions; unresolved serious issues documented as release blockers or explicitly accepted residual risks. |
| SR-08 | Must | T02 | Protect experimental partitions and results from changes through the dashboard; prevent label leakage into features. | SEC-14: test data hash recorded, feature exclusions asserted, benchmark output cannot be overwritten by user imports; preprocessing fit checked on train only. |
| SR-09 | Must if FR-11 implemented | T02, T04 | Require explicit export to a controlled local destination; safely serialize untrusted text for spreadsheet consumption. | SEC-15: local export is opt-in, has no implicit raw input dump, and test text is rendered as data rather than formulas. |

## 5. Proposed configuration and data policies

These are provisional design choices, not measured hardware capacities or final dataset facts. Validate them using the actual files and local hardware in Blocks 13–15 and 28; version changes before final benchmark. The app and the training CLI have different resource profiles.

| Setting | Proposed initial value / rule |
|---|---|
| UI upload limit | 64 MiB (67,108,864 bytes); enforce at framework and application levels where supported |
| UI row limit | 100,000 data rows, excluding header; count before expensive inference |
| Local explanation | One selected row per request |
| Global explanation | Up to 100 rows, fixed documented seed; background drawn only from training data when required |
| UI concurrency | One expensive processing job at a time for the local operator |
| Input schema | Expected prepared UNSW-NB15 raw predictors; exact column definitions to be frozen after inspection; allow only documented optional metadata; reject unknown columns rather than silently guess |
| Missing/invalid values | Reject invalid/missing required numeric or categorical fields unless a documented training-derived policy is adopted and tested; no silent coercion of invalid values |
| Decision rule | Initial default threshold 0.5 for positive-class model score; freeze selection using development data; document tie rule (score >= threshold means attack) |
| Persistence | Uploaded raw rows, predictions and explanations session-only by default; reset releases application references, not guaranteed secure erasure; no automatic raw-file persistence |
| Audit metadata | Local private logs, rotated with initial 5 MiB per file and 3 backups; retention by size, not a guaranteed time period; no raw rows or secrets |
| Explicit exports | Optional local user action; no raw predictors by default; operator responsible for exported data |
| Benchmark data | Separate raw immutable-by-policy inputs, model artifacts, manifests and generated results; no writes from dashboard to research input or benchmark output directories |
| SHAP tolerance | Declare actual numerical output scale and tolerance in Block 21; verify additivity against matching model/class output, not automatically against probability |
| Artifact manifest | Trusted reference created during approved local build; restrict write access separately from runtime; digest is integrity evidence relative to that reference, not authenticity proof |

The anticipated prepared test partition has 82,332 rows; the proposed UI row cap accommodates that count, subject to verified size and schema. The training partition need not be imported through the dashboard. This is a local research tool, not an unrestricted file conversion or capture system.

## 6. Benchmark and release acceptance

The primary detection measure is attack-class F1, interpreted with recall and FPR; no minimum accuracy or superiority is promised. Freeze protocol, model configuration selection, thresholds and metrics before final-test evaluation. Target at least ten documented runs where practical; repeated seeds on the same records are not independent network samples. Report mean/dispersion with the appropriate statistical caveats. Runtime targets and precise hardware support remain open until measured. The release is accepted only after Must requirements have recorded passing evidence or a transparently documented approved scope revision; failures are not silently reclassified as passes. C4 additionally requires actual public release and DOI evidence at the publication stage, subject to dataset terms.

## 7. Handoff to Block 10

Map FR-01–12, NFR-01–09 and SR-01–09 to components, interfaces and the three established trust boundaries. Define artifact manifest, result schemas, session lifetime, bounded processing and audit location. Prefer a simple local modular application rather than unnecessary microservices or enterprise authentication. Confirm whether optional export is included; SQLite is not a mandatory dependency. Preserve requirement IDs, link later test evidence, and record changes with reason and date. All thresholds, implementation choices and tests here are proposed; there is no evidence of actual runtime, detection performance or security effectiveness yet.
