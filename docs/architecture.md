# SentinelIDS: Explainable Machine Learning for Network Intrusion Detection and Reproducible Benchmarking

**Gazi University · Computer Engineering · Cybersecurity · Prof. Dr. Şeref Sağıroğlu**\
**Checkpoint 02 · Block 10/52 · 13 December 2026 · Proposed design**

This document contains a chapter draft followed by engineering specifications. The baseline is Block 9 revision 0.1. The original Block 10 design described planned controls, measurements, tests and releases. Block 15 component implementation and evidence are recorded below and in [preprocessing](preprocessing.md); unimplemented controls and full acceptance remain planned. The diagrams describe intended behavior. The project title and all requirement IDs follow the supplied baseline. No model has been trained and no acceptance evidence is asserted.

## X.4 System Architecture and Design

### X.4.1 Overall Architecture

SentinelIDS is designed for one operator who reviews previously extracted network flows on a local computer. The operator supplies a compatible CSV file and selects logistic regression (LR), a decision tree (DT) or a random forest (RF). Each flow receives a binary decision and an attack-class score. An alert identifies a flow that warrants review. The system has no mechanism to capture packets, block connections or update a model from uploaded traffic.

Figure X.1(a) separates two activities that depend on the same definition of a flow. The research command line prepares fitted pipelines and produces benchmark evidence. The application consumes approved pipelines and completed result summaries. This division allows both paths to share feature ordering and decision logic while reserving the ability to change models and experimental records for the research workflow.

Three trust boundaries govern the exchange. TB1 separates untrusted CSV bytes from validated predictors. TB2 separates provisioned model files from objects admitted to the detection engine. TB3 governs the limited information that may leave a session through a private audit record or a requested export. These are logical boundaries within a trusted local environment. The application assumes an authorized operator and relies on the host operating system for account isolation.

![Research CLI, approved stores, local operator, verification, inference, RF explanations and controlled persistence](architecture_diagram.svg)

**Figure X.1 Overall architecture of the proposed system. (a) Components and trust boundaries.**

### X.4.2 Components and Data Flow

The proposed study preserves the prepared UNSW-NB15 training and test partitions [R02, R03]. Figure X.1(b) shows how training records enter development while the test records reach only the frozen evaluator. Each validation fold receives transformations learned from its own training subset. After selecting configurations on validation evidence, the researcher freezes the protocol and refits one pipeline per model and prescribed seed on the prepared training partition. All three models then score the same final records. Each result carries its partition identifier. This distinction matters when published validation and test labels are ambiguous, as in the reviewed evidence for R18.

The application validates the upload and separates optional metadata from predictors. It applies the selected pipeline without learning new transformations. An internally generated row key links each decision to its alert and, for RF, to its explanation. A supplied target can support a separately requested evaluation. It never enters the predictor matrix. Session metrics remain separate from the research results shown on the Benchmark page.

For a selected RF prediction, the interface reports the baseline and signed contributions for the attack class on a declared output scale [R23]. A second view summarizes a bounded sample by averaging absolute contributions after grouping transformed columns by source feature. The sample describes the selected population. Neither view establishes why a network event occurred.

![Prepared training and test records, fitted model release, CSV predictions, optional labeled evaluation, alerts, SHAP and audit paths](data_flow_diagram.svg)

**Figure X.1 (continued). (b) Data flow from prepared partitions and uploaded records to distinct outputs.**

### X.4.3 Design Decisions and Alternatives

A shared Python package keeps the experimental and interactive scoring rules aligned. Streamlit provides the six local views without a separate web API, while the command line owns the experimental lifecycle. This choice requires explicit handling of reruns and session loss. A dedicated frontend and backend would be easier to justify if several remote clients needed independent access.

The proposed storage model reflects the number of writers. A research run creates a new set of measurement files. The application reads approved summaries and appends small private audit events. CSV and JSON make these records easy to inspect. SQLite would be useful if indexed histories or concurrent updates became necessary. A separately approved integrity manifest links each fitted pipeline to its schema, decision rule and environment. Loading remains restricted to trusted local builds because the proposed serializer can execute code.

The design evaluates how conventional models compare under one protocol and how RF outputs can be inspected. Earlier studies already combine classical learning and network intrusion detection [R09–R11] or use attribution methods [R08, R19–R22]. The contribution sought here is a documented integration and comparison. The study cannot establish operation on live traffic or transfer to other networks [R25]. Table X.3 identifies the proposed technologies and their roles.

**Table X.3 Technology stack**

| Layer | Technology / Library | Version | Justification |
|---|---|---|---|
| Runtime | Python | TBD | One language for the CLI, core and local UI. |
| Tables | Pandas | TBD | Typed flow tables after strict CSV checks. |
| Arrays | NumPy | TBD | Finite-value checks, class indexing and seeded sampling. |
| Learning | Scikit-learn | TBD | Fitted pipelines for LR, DT and RF with shared metrics. |
| Artifacts | joblib | TBD | Preserve fitted Python pipelines for approved local use. |
| Explanation | SHAP | TBD | Inspect RF outputs by row and by sample. |
| Interface | Streamlit | TBD | Six views in one local process. |
| Figures | Matplotlib | TBD | Grayscale plots with vector output and distinct markers. |
| UI charts | Plotly | TBD | Optional only if interactive filtering requires it. |
| Resources | psutil | TBD | Optional process memory samples with stated limits. |
| Tests | Pytest | TBD | Repeat fixtures across models and failure cases. |
| Lint | Ruff | TBD | Check imports and code style in CI. |
| Audit | pip-audit | TBD | Review known issues in resolved Python packages. |
| History | Git | TBD | Associate results with a commit and tag. |
| CI | GitHub Actions | TBD | Run build, lint, tests and scans on synthetic data. |
| Packaging | Docker | TBD | Define a repeatable runtime and read-only mounts. |
| Archive | Zenodo | N/A | Archive a reviewed release and record its DOI. |

## Engineering specification

The [module catalogue](project_structure.md), [technology rationale and technical sources](technology_stack.md), [decision and conflict register](architecture_decisions.md) and [traceability matrix](traceability_matrix.csv) complement this specification. R01–R29 are working keys from the supplied catalogue. Renumber actual citations in IEEE order during manuscript preparation.

### Reading and reproducing Figure X.1

Double outlines denote retained stores. Solid arrows carry data or approved configuration. Dashed arrows indicate controlled writes across TB3. The two panels emphasize different aspects of the same system. Panel (a) shows the separate manifest authority. In panel (b) the separate hash record is a verification input, never a self-approved checksum inside the bundle. The failure event represents any rejected or failed application attempt. Explanations require both the verified RF and the selected run's transformed rows.

Place panels on successive ISO B5 pages at 136 mm width, preserving aspect ratio. At that width the 385 pt canvas gives approximately 9 pt labels. Use the vector files when possible. The PNG alternatives are 600 dpi. Use 9 pt bold Arial captions below figures and above tables, and 9 pt Arial table text with a #D9D9D9 header. The Markdown draft carries content and caption order. Apply the template styles during chapter assembly.

The editable sources are [architecture_diagram.dot](architecture_diagram.dot) and [data_flow_diagram.dot](data_flow_diagram.dot). From the documentation directory, use the commands in each source header. The fixed routes require Graphviz **neato -n2** with Liberation Sans available. A new automatic layout can change placement. Reinspect both outputs after edits. The [architecture PNG](architecture_diagram.png) and [flow PNG](data_flow_diagram.png) are fallback renditions.

### Research workflow and experimental gates

| Stage | Permitted inputs and operations | Output or stop condition |
|---|---|---|
| 1. Register | Obtain the two original prepared files through an authorized channel. Record origin, retrieval date, terms, byte counts, partition IDs and SHA-256. Check against an independently approved record. | Provenance record. A first local hash establishes a baseline only. Stop on missing approval or drift. |
| 2. Inspect | Check file structure, required target, types and partition identity. A designated integrity check may record class counts and duplicate/overlap diagnostics without exposing test outcomes to the selection process. Restrict exploratory analysis to development training records. | Versioned schema candidate. Record exact-row and predictor-only duplicates separately. Do not merge, reshuffle, repair or delete prepared records silently. |
| 3. Develop | Propose seeded stratified folds within prepared training only. Review grouping for related records after inspection. Use the same membership for all models. Explore ranges, category frequencies, missingness and imbalance on training portions. | Split manifest and training-side diagnostics. Hold development if the duplicate policy or grouping makes validation ambiguous. |
| 4. Fit and select | Fit a fresh preprocessing pipeline in each training fold. Apply it unchanged to that fold's validation rows. Evaluate predeclared configurations and decision thresholds using only validation evidence. | Retain every candidate, fold score, warning and failure. Select within each family by attack F1 with predeclared tie handling. Record recall and FPR alongside F1. |
| 5. Freeze and refit | Seal feature policy, model parameters, split membership, metrics, seeds, thresholds, sample rules, statistical plan and tolerances before final scoring. Refit the selected pipelines on full prepared training for the prescribed seeds. | Versioned protocol digest and candidate bundles. Fix the deployment seed before seeing final scores. Never publish the best test seed by selection. |
| 6. Evaluate | Check the freeze record and input hashes. Give the final evaluator exclusive access to test features and labels for the planned paired runs. Transform and predict only. | Per-run measurements, cohort digest and failure ledger. No feedback to tuning. A correction requires a new protocol revision and disclosure of prior exposure. |
| 7. Report | Validate matched rows and units, aggregate measurements and generate tables, grayscale figures and a read-only extract. | Preserve raw measurements with source hashes. Release reviewed files only. An incomplete run cannot appear as a completed result. |

**Predictor policy (Block 15 implementation).** The shared core defines the ordered 42-predictor allowlist (schema 1.0), excluding `id`, `attack_cat` and `label`. LR standardizes 39 numerical predictors using training-only statistics; DT/RF retain numerical units. All families learn the same one-hot policy on `proto`, `service`, `state`, retain valid categories including `-`, and map valid unknowns to all-zero indicator groups. Reject malformed or missing predictors; do not impute, resample, select features or clip valid extremes. The shared `SentinelPreprocessor` produces canonical CSR float64 with a fitted metadata-derived feature map. Training-only exact predictor fingerprints define five shared StratifiedGroupKFold folds (shuffle, development seed 42). The official test membership is unchanged. See [Block 15 preprocessing evidence](preprocessing.md) for implementation boundaries, measured fold and matrix diagnostics and remaining freeze requirements.

**Configuration scope.** Record LR regularization, solver and convergence limits, DT criterion, depth and leaf controls, and RF tree count, feature sampling, depth, seed and worker count. Record class weights for each. Declare candidate grids, fold count, tie order and any false-alarm constraint before scoring candidates. Do not infer a universal winner from the literature. The CLI needs a separate workload profile for full partitions, parallelism, memory, temporary storage and explanation samples. The UI row cap does not truncate a benchmark.

### Application workflow

| Page | Operator action and output | Empty or blocked state |
|---|---|---|
| Dashboard | Read current run ID, model version, accepted rows, normal and attack totals. | No completed run, or cleared on input change. Never reuse an old summary. |
| Analysis | Select approved LR, DT or RF. Submit CSV, inspect row decisions and optionally request labeled evaluation. | Explain rejection by category. Omit evaluation for absent or invalid labels. |
| Alerts | Review attack indications against run and row keys. Request a selected export if enabled. | Distinguish no analysis from a completed run with zero alerts. |
| Explain AI | Select an RF row or request a bounded sample. Show class, mapping, scale, baseline and contributions. | Explain unavailability for LR/DT, failed checks or excess work. |
| Benchmark | Read approved measurements grouped by development, validation and final test, with protocol and units. | Separate no results, incompatible schema and failed verification. No upload or run action. |
| About | Read expected fields, provisional limits, local storage behavior, score meaning and scope. | Disclose missing releases and unresolved settings. |

**TB1 — admission.** Accept one plain CSV as data. The file extension and MIME filter are advisory. Propose UTF-8 with an optional initial BOM and a comma delimiter, subject to file inspection. Refuse compressed content, invalid encoding, malformed quoting, empty tables, ragged rows and unsupported formats. Test the raw header for duplicates before a table library can rename them. Enforce exact required names and documented optional metadata only. Check types, finite numeric values, domain bounds and bounded field lengths. No execution, interpolation into code, arbitrary file paths or silent type repair.

Enforce the provisional 64 MiB (67,108,864 byte) limit at the framework where supported and exactly at application intake. Count logical CSV records excluding the header, stopping at the first row beyond 100,000. Bound record width, number of fields and parser allocation before building feature arrays. Freeze these supplementary ceilings after inspection. Avoid unbounded dense expansion and use bounded scoring batches. Rejection produces no predictions. Validate optional label completeness and membership in {0,1} independently. Invalid labels disable evaluation with an explicit warning if predictors and CSV structure are otherwise valid. A structural error rejects the import.

**TB2 — admission of models.** The UI offers fixed release and model keys only. A restricted, independently installed manifest maps each key to approved filenames and size ceilings. Check the manifest schema, environment and expected configuration before loading. Reject paths outside the fixed root, symlinks, unexpected files, missing references, digest mismatch or an unapproved version. Hash the exact bounded bytes held for deserialization, including all required sidecars. Never verify one path and then reopen it for loading. Only after verification may the loader deserialize those bytes. Check fitted types, feature order and dimensions, class metadata and version agreement before permitting inference. On failure disable the affected model without an automatic fallback. An untrusted artifact and a matching untrusted digest remain unsafe.

**Decision rule.** Find the unique column for class 1 from the fitted class labels, requiring the binary set {0,1}. Require one finite score in [0,1] per row. Classify as 1 (Attack) for score ≥ the frozen threshold, otherwise 0 (Normal). The provisional threshold is 0.5. Compare full precision before rounding for display. The score is a model output with no calibration claim. A positive decision creates exactly one alert per run, row and model version. Normal plus attack totals must equal the accepted count. These are indications for human review.

**Session lifecycle.** A fresh analysis request clears previous outputs and gets a new internal UUID. Use one non-blocking process-wide guard for expensive work across local tabs. Reject a second request as busy. Validate, verify, score and check the complete batch before committing the run. Associate all actions with the current run ID, model version and input digest. UI reruns must not duplicate events or alerts. Changing file, model or release invalidates dependent views. Reset, disconnect or expiry releases session references. Never store traffic or derived results in a shared cache. This design cannot guarantee secure erasure. Release the guard even on exceptions.

**Failures.** Use stable categories for input, limit, busy, integrity, compatibility, computation, audit and export faults. Return a corrective message and run ID where available. Suppress payloads, stack traces, secrets and local paths. Discard partial output. An optional explanation, evaluation or export failure must have its own failed state and leave a previously committed prediction snapshot unchanged. Permit a fresh request after correction. If audit storage is unavailable, stop accepting analyses and disclose the recording gap. Do not mark an unrecorded run successful.

### Data contracts and persistence

Field names define a proposed interface, independent of the unverified UNSW columns. Use a schema version for every persisted format. Freeze UTF-8, header order, decimal point, units and null encoding in the result schema. Store undefined numeric values as empty CSV fields with machine-readable reasons. Reject incompatible schemas. Use UTC timestamps, explicit units and reasons for missing measures.

| Record | Minimum contents and invariant | Owner and lifetime |
|---|---|---|
| Dataset and split manifest | Source, partition role, file size, SHA-256, schema ID, class counts, split ID, membership digest, duplicate decision and seed. Keep sensitive member indices private. | Research only, versioned with protocol. |
| Release inventory | Release ID, model ID/version, schema and pipeline versions, ordered raw features, transformed feature map, classes, threshold, serializer, environment, protocol digest, approval identity, file sizes and SHA-256 per member. Include explainer policy and background reference if used. | Separate approval authority. UI read-only. |
| Validated batch | Run ID, digest, sequential row keys, ordered predictors, optional isolated target, evaluation eligibility. Row keys do not depend on uploaded IDs. | Private session. Never train from it. |
| Prediction and alert | Run ID, row key, model version, binary decision, attack score and threshold. Alert key is the run/row/model tuple with decision 1. | Session by default. Allowlisted selection only on export. |
| Explanation | Run and RF version, class, raw mapping, output scale, baseline, signed values, additivity residual, sample origin, indices, seed, grouping and background policy. | Session for uploads. Private provenance for research. |
| Audit event | UTC time, internal run ID, event kind, input digest when available, applicable model version, outcome and error category. No raw rows, labels, filenames, free text, secrets or explanations. | Private `<state>/audit/` JSON Lines, proposed 5 MiB per file plus three backups. Size-based retention. |
| Run manifest | Run and protocol ID, code revision, dataset hashes, split, ordered cohort digest, configurations, seeds, dependencies, hardware, OS, workload, timing boundaries, warm-up, repetitions, result hashes and completion state. | Research owns writes. Provide an approved read-only subset to the UI. |
| Raw measurement CSV | One row per run, split, model, seed and repetition. Include N, TP, TN, FP, FN, accuracy, precision, recall, F1, FPR, FNR, ROC-AUC, fit and inference seconds, rows/s, model bytes, explanation seconds, memory measure and availability reasons. | New research directory per run. Publish permitted per-run measures after review. |
| Approved result index | Run ID, stage, manifest digest, allowed relative member names and completion status. Stage must distinguish development, validation and final test. | Trusted read-only release. Verify digests, schema and completeness before display. |

**TB3 — logging and export.** Record accepted and rejected attempts with available fields. Never trust user-entered origin as identity. Distinguish missing digest from a verified value. A framework rejection before application code runs may leave no event. Verify this path explicitly and provide a minimal local rejection hook if required. FR-09 remains open until coverage is demonstrated. Restrict private logs and backups to the local account.

Export is a proposed opt-in action. Ask the operator to confirm the current run, selection and sensitivity warning. Write only generated identifiers, approved model codes, numeric scores and decisions to a new file under a fixed private export root. Use a generated filename, exclusive creation, a proper CSV writer and a checked column allowlist. Disallow free-form input and raw predictors. Permit only canonical safe tokens for text. If untrusted text is ever needed, serialize it as an explicitly prefixed inert encoding such as `txt_` plus hexadecimal UTF-8 bytes, or block the field. Test dangerous prefixes, whitespace, control characters, quotes and delimiters in the supported spreadsheet. Quoting alone is insufficient. Verify counts and values before publishing the file. No automatic write or caller-selected path.

### Explanation and benchmark protocol

**RF attribution.** Apply the same fitted transformation to the exact selected records. Bound densification to the explanation sample. Use one selected row for a local request. For a global request, select up to 100 records without replacement using a documented fixed seed. Reject a requested count above the configured budget before computing contributions. Record the eligible population, effective count, selection indices and background policy. The UI sample comes from the current accepted batch. Research samples come from the declared evaluation split. Neither serves as an explicit background. Use only a bounded training-derived background if required.

Identify the class-1 output axis from matched RF metadata and the verified explainer contract. For row *i* and raw feature *g*, sum signed attributions across its mapped transformed columns to obtain Φᵢg. Check that the baseline plus Σg Φᵢg agrees with the corresponding model output on the **same declared scale** within the Block 21 tolerance. Do not automatically compare with a displayed probability or thresholded label. For sample size *m*, report (1/m) Σᵢ |Φᵢg|. Group before taking absolute values. Suppress unsupported, non-finite or non-additive results with an explicit reason. Never interpret an attribution as causal evidence.

**Metrics.** Attack is positive. Report the complete confusion matrix. Accuracy = (TP + TN)/N, precision = TP/(TP + FP), recall = TP/(TP + FN), F1 = 2TP/(2TP + FP + FN), FPR = FP/(FP + TN) and FNR = FN/(FN + TP). Compute ROC-AUC from unrounded attack scores across thresholds and require both classes. Preserve an explicit undefined reason for any zero denominator or unavailable measure. Do not replace it with zero. Use attack F1 as primary, interpreted with recall and FPR. Retain errors for all three families. No accuracy floor is promised.

**Costs and pairing.** Measure preprocessing fit plus estimator fit separately from warm transformation and inference. Report batch size, elapsed seconds, throughput as rows divided by inference seconds, serialized pipeline bytes, and local and sampled explanation times separately. Distinguish startup, validation, UI rendering and disk I/O from compute. Record warm-up policy, CPU, RAM, OS, libraries, thread settings and supported memory method. Time an ordinary 1,000-row request and one RF explanation separately in Block 28. Set numerical targets only after baseline measurements and before final testing.

Target at least ten documented runs where practical. Match models by split, row order, seed schedule and workload. Preserve successful and failed run counts. Report mean and sample standard deviation where defined, including zero variation for identical deterministic measurements. Summarize paired differences on matched runs. Repeated seeds on one dataset cannot be treated as independent networks. If making an inferential comparison, predeclare the sampling unit, dependence assumptions, confidence level, test and multiplicity handling. A paired cluster bootstrap for F1 differences and a paired permutation test are candidates only if defensible independent groups and exchangeability are established. Otherwise report descriptive differences and limit claims. No selective reruns or comparison based on the best seed.

**Reproduction.** Plan one documented research CLI invocation from an authorized dataset and a frozen protocol to regenerate raw measurements, tables and figures in a fresh directory. Verify checksums, split membership, configuration and counts exactly. Compare numeric outputs using tolerances declared before execution and report hardware-sensitive timing variation separately. Retain the clean environment report and differences. No runnable command or successful reproduction is claimed at this stage.

### Security architecture and residual risks

The adversary may supply misleading CSV data or exploit weak local permissions. Accidental operator errors are in scope. Trusted assumptions are the host OS, authorized local operator and provisioned code. No application authentication, physical protection or defense against an administrator controlling both files and their trust references is claimed.

**Deployment profile.** Bind native Streamlit to `127.0.0.1` only. For Docker propose host publication `127.0.0.1:8501:8501`. An internal container listener may need `0.0.0.0:8501` on an isolated bridge. Do not expose that address on the host. Exclude host networking, direct routing, untrusted sibling containers and additional IPv6 listeners. Review the engine caveat in [technical sources](technology_stack.md#technical-references-for-the-design). Verify actual listeners and routing. Keep CORS and XSRF protection enabled, disable usage statistics and external assets, suppress detailed client errors and check offline egress. Use a non-admin account or non-root container, no privileged mounts, a minimal write set and separately protected trust records. Pin and scan dependencies before release. Resolve serious findings or record explicit residual-risk acceptance.

| STRIDE threat and priority | Assets and planned controls | Residual limitation |
|---|---|---|
| T01 Spoofing · Medium | A02, A05. TB1 treats origin as unverified. TB3 records internal IDs and digests. Local access only. | Source and operator identity remain unproven. |
| T02 Tampering · High | A01, A03, A04, A05. TB1 schema, TB2 independent references, TB3 restricted writes, frozen partitions and results. | Valid misleading data, compromised host or malicious trusted inputs remain possible. |
| T03 Repudiation · Medium | A05. TB3 records successful and rejected attempts with UTC and run identifiers. | Logs are neither tamper-proof nor cryptographic proof of identity. |
| T04 Information disclosure · High | A02, A04, A05. Session isolation, safe messages, loopback, minimal logs, controlled export and reviewed release. | Privileged local users and mishandled exports can expose results. |
| T05 Denial of service · High | A06, A04. TB1 byte/row bounds, one active job, sampled SHAP and audit rotation. | Limits depend on hardware. Hostile load can still impair availability. |
| T06 Elevation of privilege · High | A03, A06. TB2 approved artifacts, least privilege and reviewed dependencies. | Unknown vulnerabilities and host or supply-chain compromise remain possible. |

A01 denotes original files and partition membership, A02 session inputs, A03 models and configuration, A04 outputs, A05 audit and research records, and A06 host resources and dependencies.

No live capture, scanning, attack execution, automated response, internet-facing use, multi-user authentication, attack-family prediction, remote or executable model upload, automatic retraining or production availability guarantee is included. False positives, false negatives, distribution shift, adversarial inputs and data poisoning remain possible. Experimental leakage and disclosure of private information require separate checks.

### Planned verification and scientific traceability

The CSV uses all original acceptance criteria verbatim. For FR and NFR rows, **AC-** followed by the requirement ID identifies a proposed direct acceptance check. Extra SEC links and threat associations on these rows indicate supporting coverage. SR priorities, threat links and SEC identifiers are inherited. The evidence below is a plan. Every requirement is **Planned** and every verification is **Not Run**.

The following records specify what a reviewer should receive. These checks complement the security fixtures and must include expected and actual outcomes when executed.

| Direct checks | Planned evidence |
|---|---|
| AC-FR-01, AC-FR-02 | Admission fixture ledger, metadata-on/off prediction comparison, encoder state comparison and supported unknown-category case. |
| AC-FR-03, AC-FR-04 | LR, DT and RF output cardinality, reversed class-order fixture, threshold equality check and alert key reconciliation across reruns. |
| AC-FR-05 | Session snapshots and independent counts before and after file replacement, failure and reset. |
| AC-FR-06, AC-FR-07 | Class and scale trace, local residuals against the frozen tolerance, LR/DT unavailable views, repeatable sample indices and independently grouped means. |
| AC-FR-08, AC-FR-09 | Matched cohort digests, metric recomputation including single-class cases, resource records, two audit outcomes and complete benchmark manifests. |
| AC-FR-10 | Empty, incomplete and published benchmark views, with split badges and before/after file hashes. |
| AC-FR-11 | If enabled, confirmed selection, independently parsed export, spreadsheet rendering check and evidence that no automatic file is created. |
| AC-FR-12 | Unlabeled, invalid-label, valid-without-consent and valid-opt-in cases. Independently reconcile confusion counts and verify the separate evaluation heading. |
| AC-NFR-01, AC-NFR-02 | Boundary ledger, separate resource profiles, timing log, hardware inventory, units, model file lengths and memory-method caveats. |
| AC-NFR-03, AC-NFR-04 | Failure then recovery transcript and a fresh-environment run compared with frozen hashes, outputs and declared tolerances. |
| AC-NFR-05 | Import-direction review, CI logs and reports for unit, integration and security regressions. |
| AC-NFR-06, AC-NFR-07 | Observed operator walkthrough using a synthetic sample, native installation log and Docker startup, smoke and listener evidence on each claimed platform. |
| AC-NFR-08, AC-NFR-09 | UI and chapter review of score meaning, provenance and limitations. Separate 1,000-row and selected-row timings with hardware and Block 28 decision record. |

| Test | Evidence to retain from benign controlled checks |
|---|---|
| SEC-01 | Unsupported format rejection and absence of prediction or modification. |
| SEC-02 | Missing, duplicate and unexpected header fixtures rejected before transformation. |
| SEC-03 | Invalid types, missing required values and non-finite values rejected safely. |
| SEC-04 | Below, at and above byte and row limits, followed by a valid recovery import. |
| SEC-05 | Altered benign bundle, incompatible release or mismatched manifest stops before deserialization. Verify no model upload or path selection. |
| SEC-06 | Unique IDs, available audit fields for success and rejection, absence of payloads and secrets. |
| SEC-07 | Redacted errors and no stale success after controlled failures. |
| SEC-08 | Review exclusions, tracked history, build contexts, CI artifacts and public archive. |
| SEC-09 | Dependency scan report with dispositions and explicit release blockers or accepted risks. |
| SEC-10 | Native and Docker configuration plus observed listener, mapping and interface checks. |
| SEC-11 | Telemetry disabled and no external transfer during representative offline analysis. |
| SEC-12 | SHAP cap, single active job, recovery and bounded log rotation. |
| SEC-13 | Non-admin runtime identity and write-denial evidence for protected paths. |
| SEC-14 | Partition hashes and training-only fit trace, excluded fields and unchanged benchmark files after UI imports. |
| SEC-15 | If export ships, verify explicit action, selection fidelity, controlled destination, raw-field exclusion and inert text rendering. |

| Contribution | Architectural support | Evidence boundary |
|---|---|---|
| C1 Structured literature synthesis | The reviewed catalogue, selected-study comparison and validation notes motivate fixed splits, named metrics and provenance. | Existing drafts cover 29 keys including 22 recent works. No new systematic search or replication is claimed. |
| C2 Integrated explainable IDS prototype | Shared scoring, six local views, alerts and bounded RF explanations. | Requires running software, integration checks, demonstration and additivity evidence. |
| C3 Controlled empirical benchmark | Frozen configurations, common records, separate costs and paired analysis. | Requires raw measurements, protocol, figures, uncertainty analysis and limitations. |
| C4 Reproducible research artifact | Versioned source, tests, pinned dependencies, Docker, reviewed results, GitHub tag and Zenodo archive. | Requires an actual clean rerun, rights review, publication and verified DOI. |

| Question | Intended observation and scope |
|---|---|
| EQ1 · How do LR, DT and RF compare in binary detection under the same evaluation protocol? | Paired attack metrics, confusion counts and ROC-AUC on identical records. No cross-paper ranking. |
| EQ2 · What computational costs accompany each model? | Fit time, inference time, throughput, bytes and reliable memory measures on the documented host. |
| EQ3 · Can RF predictions be accompanied by consistent, inspectable explanations and what overhead do those explanations introduce? | Local checks, sampled summaries and separate timings. No causal or human-performance claim. |
| EQ4 · Can the documented workflow regenerate the benchmark outputs under controlled conditions? | Clean-run comparison against frozen inputs and tolerances. Independent replication remains unclaimed. |

Before release, every applicable Must needs recorded passing evidence or an approved, documented scope revision. Record omitted Should items. See the [decision register](architecture_decisions.md#open-decisions-and-dependencies) for the Block 11 handoff and later gates. This checkpoint ends at design.


## Block 15 implementation reconciliation (13 December 2026)

The shared preprocessing module and training-only loader, grouped fold audit and factories now exist. Windows component regression (291 passed) and training-only diagnostics (15 fold-local profiles and three full-training transformer profiles) passed. No actual classifier fit, final protocol freeze, test scoring, SHAP or UI acceptance was performed in these diagnostics. The original architectural boundaries and ADRs remain in force. The proposed overall diagrams are not implementation claims. See [preprocessing.md](preprocessing.md) for evidence and limitations.

## Block 16 development boundary (13 December 2026)

The research CLI now implements training-only LR development through the existing grouped split and pipeline factories. Shared metrics live in the core. Private aggregate runs use CSV and JSON with a final completion marker. No result index, release approval, refit, freeze or final scoring path is enabled. See [LR development](logistic_regression.md) for decision order, failure handling and evidence.

## Block 17 development boundary (14 December 2026)

The offline CLI admits [Decision Tree development](decision_tree.md) alongside LR. Both use the same verified training loader, grouped validation, metrics, provisional selection and private run writer. DT adds aggregate tree diagnostics. No research data enter the application and no release, freeze or final scoring interface is enabled.

## Block 18 development boundary (14 December 2026)

The research CLI adds [Random Forest development](random_forest.md). Only the verified training loader feeds the common grouped evaluator. Each fitted forest stays in one attempt. The private ledger receives integer structural summaries and the shared evaluation records. No model crosses the application trust boundary. Actual RF development on Windows awaits verification.

## Block 19 engineering boundary

[Model persistence](model_persistence.md) exercises TB2 offline on fold 1. The research CLI verifies the three development ledgers. The publisher closes a private candidate session. A separate operator provisions a review record outside the checkout. The offline harness checks probability and decision parity only after the application adapter admits the same bounded bytes. Staging is never exposed to a UI. The production key set is empty. ADR-03 and ADR-04 remain binding.

## Block 20 implementation note · 14 December 2026

The [detection engine](intrusion_detection_engine.md) now supplies TB1 byte admission, an isolated in-memory batch, bounded pipeline scoring and separately requested user-input metrics. Research and inference share one class-1 score extractor. The current synthetic bindings follow the later provisional LR02, DT02 and RF03 references (0.5, 0.4 and 0.5 respectively). No threshold is frozen. The historical 0.5 proposal above does not override DT02. The caller must protect the fitted object and control its lifetime. Production TB2 stays disabled, SEC-13 stays open and old engineering candidates fail reconstructed source metadata under changed code. Application coordination, alert creation, explanation, audit, export and release acceptance remain pending.

## Block 21 implementation note · 14 December 2026

[RF explanations](shap_explainability.md) implement ADR-05 for the same synthetic engine and checked run. The engine records a private digest of fitted RF path state and column origins at binding. A separate request verifies that state, recomputes selected scores and checks both class outputs before publishing 42 signed local values or sample mean absolute grouped values. One local row or up to 100 global rows may enter TreeExplainer. The 8 MiB estimate covers the selected dense input and two attribution outputs. Production loading remains disabled and SEC-13 remains open. The application still owns future workload coordination and display. This component supplies no release approval or benchmark result.

## Block 22 implementation note · 14 December 2026

The [Streamlit application](streamlit_application.md) supplies the local six-view shell and explicit analysis, evaluation and RF explanation requests. A per-session coordinator binds the selected file, family and internal release identity to a generation and single-use request ticket. An imported process lock serializes expensive work. TB1 uses the existing bounded parser. TB2 continues to refuse production loads. TB3 gates publication on a minimal private audit record. An optional failure preserves a valid prediction. The supported audit path is deliberately limited to checked Linux storage. Unsupported privacy conditions block analysis.

ADR-01, ADR-02 and ADR-05 guide these components. ADR-03 and ADR-04 remain prerequisites for any real release. ADR-06 export remains deferred. ADR-07 requires the documented loopback invocation. FR-09 remains open for pre-callback coverage and host verification. SEC-13 stays open. Dashboard totals, a pending Alerts page and an empty Benchmark page describe the current boundary. They supply no alert, benchmark or release acceptance.

## Block 23 implementation note · 14 December 2026

The [current-run dashboard](dashboard.md) reads the existing checked session snapshot and adds fixed-size decision and score distributions, attack indication share, previously requested upload evaluation and paginated row decisions. No new inference, evaluation, audit write or persistence path is introduced. Alert and benchmark evidence remain pending; no production or whole-system approval is claimed.

## Block 24 implementation note · 14 December 2026

The [current-run alert projection](alerts.md) derives immutable records from checked binary predictions. Composite run/row/model-version keys, exact cardinality, current selection and row integrity are checked before display. Filtering and pagination are read-only and do not change decisions or the total alert count. No separate alert store or automatic response is introduced. The earlier pending-alert descriptions record prior block status. Conditional export (ADR-06), approved releases, SEC-13 and whole-system acceptance remain open.
