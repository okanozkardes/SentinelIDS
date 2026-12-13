# SentinelIDS | Architecture decision record

**Checkpoint 02 · Block 10 of 52 · 13 December 2026**  
Every decision below is proposed. This register supplements the Block 9 revision 0.1 baseline. It neither changes priorities nor records an accepted test. Record the date, reason, affected IDs, reviewer and replacement decision for any later revision.

## Design choices

### ADR-01 · Two entry points sharing a Python core

**Drivers** — FR-02, FR-08, FR-10, NFR-05, SR-08.

Use a research CLI and a Streamlit process with the same schema, score, metric and explanation contracts. Give the UI only read access to approved releases. A separate frontend and API would add request schemas, two build systems and another exposed interface for one local operator. Streamlit reruns require explicit state invalidation, idempotent actions and a process-wide workload guard. Revisit only if the deployment scope changes.

### ADR-02 · CSV records and JSON metadata

**Drivers** — FR-09, FR-10, NFR-04, SR-04, SR-06.

Use one new directory per research run, typed CSV summaries, a JSON manifest and private rotating JSON Lines audit files. Stage a complete set before publishing it. A single approved index identifies readable runs. CSV keeps raw per-run measurements inspectable and matches Appendix B. It lacks transactions and schema enforcement, so readers validate types, checksums, uniqueness and completion. SQLite would help with concurrent writers, indexed history or multi-table transactions. None is required. Avoid a second source of truth.

### ADR-03 · Publish a fitted pipeline as one unit

**Drivers** — FR-02, FR-03, FR-06, SR-02, SR-07.

Propose joblib for a locally produced Scikit-learn pipeline per model. Its pickle-based loading can execute code. Trust must be established before loading. Require a separately controlled allowlist of release IDs, exact environment metadata and byte digests. Refuse unapproved files, path overrides or any mismatch. If these conditions cannot be enforced, disable loading pending a revised design.

| Alternative | Advantage | Consequence for this project |
|---|---|---|
| Standard pickle | No new serializer package | Same executable-load risk and version coupling. Little benefit for the fitted array workload. |
| joblib | Convenient persistence of fitted estimators and arrays | Restrict to one self-contained byte stream. No sidecars or memory-mapped reopening. Confirm round trip later. |
| skops.io | Supports inspecting unknown types before trusting them | Adds a dependency and a type-review process. Reconsider if the full pipeline round-trips and the trust policy can be maintained. |
| ONNX | Portable prediction representation | Requires conversion and parity checks. The RF used for TreeExplainer would still need a validated representation. |

A hash from the same writable download directory cannot establish provenance. Store the expected manifest outside both the model directory and the runtime write set. See [technical sources](technology_stack.md#technical-references-for-the-design).

### ADR-04 · Freeze before final scoring

**Drivers** — C3, EQ1, EQ2, FR-08, NFR-04, SR-08.

Use the prepared split. Develop on training folds, freeze the specification, then refit each selected configuration on the prepared training partition. Choose the application release seed in advance. Publish all three model families regardless of rank. A new combined random split would break the intended comparison. A test-selected winner would bias it. Keep failures and reruns visible. Reopening tuning after unblinding invalidates a fresh confirmatory claim on those same records.

### ADR-05 · Separate explanation and prediction requests

**Drivers** — FR-06, FR-07, EQ3, NFR-01, NFR-09.

Explain only RF, using the verified model and its exact transformed columns. Prefer an explicit tree-path-dependent mode if the selected stack supports the declared output and additivity check. Otherwise review an interventional design using a bounded, approved training-only background. Do not switch silently. Eager explanation of every row would consume an unbounded share of interactive time. A sampled summary describes its sample.

### ADR-06 · Session-first handling with conditional export

**Drivers** — FR-04, FR-09, FR-11, SR-04–SR-06, SR-09.

Include explicit, opt-in export in the design as a **Should**. Keep SR-09 **Must if FR-11 implemented**. A fixed private export directory and generated filenames give the application control of the destination. Browser-managed downloads would leave that choice to browser settings. Persistent searchable traffic history has no baseline requirement. If safe export is omitted, document why and leave the conditional test unpassed.

### ADR-07 · Local network and publication boundaries

**Drivers** — NFR-07, T01, T04, T06, C4.

Use native loopback or a single isolated container with explicit host loopback publishing. No reverse proxy, public deployment, external telemetry or user accounts. Separate offline use from connected release work. A reviewed release can contain code, tests and permitted raw run measurements without shipping individual flows, training material, private manifests or logs. If rights block required publication, keep the corresponding release objective open.

## Cross-document review

| Source tension or ambiguity | Disposition for this checkpoint |
|---|---|
| Block 7 says labels are retained for evaluation only, yet supervised LR, DT and RF require targets. | Interpret the restriction as excluding labels from predictors. Use training labels only as supervised targets and for training-side stratification/evaluation. Withhold final-test labels from fitting and selection. Uploaded labels are for explicit evaluation only. Flag this wording for editorial confirmation. |
| Block 8 refers to Blocks 9–10 for persistence decisions. Block 9 proposes limits and conditional export. | Preserve all provisional limits. ADR-06 resolves the design choice without upgrading FR-11 or dropping SR-09. Block 9 extends the first ten SEC identifiers to fifteen. |
| Template X.7.1 reserves Figure X.2 for the results chart. X.4.2 also recommends a flow diagram. | Use Figure X.1(a) and X.1(b) on successive pages, with a continued caption. Preserve Figure X.2. |
| Template Appendix C calls for raw results and a one-command reproduction. SR-05 and dataset rights limit publication. | Publish reviewed raw **run-level** CSV measures. Keep record-level data private. State authorized input acquisition as a prerequisite. Document remaining restrictions instead of claiming full release. |
| Template examples refer to recent studies. The catalogue includes foundational work. | The matrix has 29 keys and 22 publication years in 2023–2026. Table X.1 selects 15 recent works. These are different sets. Recount the final cited bibliography after technical additions. |
| R17 file naming reflects 2023 online publication, the matrix uses 2024. R22 has conflicting footer years. R18 has inconsistent evaluation labels. | Retain R17 = 2024 and R22 = 2025 per the validation report. Keep R18 validation-linked with independent test attribution unverified. No leakage allegation. No local dataset size or performance follows from these citations. |
| Block 9 anticipates a test row count within the UI limit. The benchmark must stay separate. | A size estimate is not authorization to inspect final scores. Do not use the prepared test file in UI demonstrations during development. Unknown copies cannot reliably be recognized from content alone. |

No incompatible FR, NFR, SR, threat or boundary numbering was found. The inputs do not supply actual prepared partition files. No checksum, class distribution, schema or duplicate policy is certified by this review.

## Open decisions and dependencies

| Gate | Evidence needed before closure |
|---|---|
| Block 11 | One supported platform, dependency resolution and hashes, Docker engine/network review, serializer and RF explanation compatibility probes, test and scan tooling. No pins selected here. |
| Blocks 13–15 | Confirm file origin and usage terms, schema, class counts, partition identity, duplicate and overlap assessment, missing/unknown category policy and resource budgets. |
| Before experiments | Register validation folds, grouping, configurations, seeds, tie handling, selection policy, convergence rules, statistical unit, comparisons and reproduction tolerances. |
| Block 21 | Fix explainer semantics, class axis, output scale, feature grouping, sampling/background policy and additivity tolerance. |
| Block 27 | Execute and retain controlled SEC-01–SEC-15 evidence as applicable. Resolve audit coverage for rejections occurring before a Streamlit callback. |
| Block 28 | Measure realistic workloads on stated hardware. Freeze targets before final evaluation, including the ordinary 1,000-row and selected-row checks. |
| Release | Confirm export decision, data and model rights, license, repository history, actual clean rerun, tagged archive and DOI. Preserve limitations, AI-use declaration and human verification in the chapter. |

Only Block 10 design documents are delivered. No later gate is closed.


## Block 15 implementation note (13 December 2026)

No ADR is replaced and no new ADR identifier is assigned. ADR-01 shared-core boundaries are realized for the preprocessing component through `core/preprocessing.py`; research owns factories and the verified training loader. The shared feature schema, fold-local transformations, CSR float64 output and duplicate-aware grouped validation are documented as PP-01–PP-110 in [preprocessing.md](preprocessing.md). ADR-04 freeze-before-final-scoring remains required; five-fold feasibility evidence is not a full freeze. ADR-03 model artifact approval, remaining application controls and full acceptance remain open. SciPy 1.18.1 is now a direct dependency, not a new package version.
