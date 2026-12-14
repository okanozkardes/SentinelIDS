# SentinelIDS | Block 27 defensive security testing

**14 December 2026 · Baseline cecc95e · Single authorized local operator · Release withheld**

## Verification question and decision rule

Can controlled imports reach inference only through the intended validation, model and audit boundaries, and can failures leave a misleading result or a persistent research change? This review follows the Block 8 STRIDE model, the 30 requirements, ADR-01 through ADR-07 and the original Checkpoint 03 verification plan. It uses the later checkpoint and closure evidence for actual implementation status. The [security matrix](security_test_matrix.csv) preserves the fifteen original criteria and joins them to the historical [requirements matrix](traceability_matrix.csv). Threats are inherited from the primary SR row. Additional FR and NFR links identify supporting coverage only.

A **PASS** requires observations of the complete stated test criterion at its defined interface. It applies only to the stated fixtures and revision. **PARTIAL** records a demonstrated subset with a missing observation. **OPEN/BLOCKED** requires evidence or remediation before release. SEC-13 remains **OPEN** by explicit decision. **CONDITIONAL-NOT-APPLICABLE** preserves an inactive requirement without credit. Future Docker, CI and archive observations are deferred within their respective rows. No overall pass rate is meaningful across these different evidence scopes. An applicable Must needs recorded acceptance or an approved, documented revision.

| Disposition | IDs | Interpretation |
|---|---|---|
| PASS | 01, 02, 03, 04, 07, 09 | Controlled format, schema, value, configured boundary, application-error and dated exact-pin advisory criteria |
| PARTIAL | 05, 06, 08, 10, 11, 12, 14 | Component evidence with host, operational or publication gaps |
| OPEN | 13 | Independent authorization and effective denial unverified |
| CONDITIONAL-NOT-APPLICABLE | 15 | FR-11 omitted, no export acceptance |

**Evidence key.** W26 denotes the prior strict Windows regression on the supplied base, reported by the operator and summarized in Block 26 closure. H22 denotes the archived Block 22 validation report and earlier browser observations. CP04–CP06 refer to historical checkpoints. L27 denotes new Linux observations in the [validation report](block27_validation_report.md). R27 identifiers denote review procedures below or in the [operator guide](block27_local_verification_instructions.md). Test selectors ending at a parameterized function cover its variants. W27 denotes the subsequent operator-reported pinned Windows verification; the new widget case passed. No historical result has been backdated to the overlay.

## Method and findings

### TB1 · CSV admission and bounded work

The importer checks identity and reported size against actual stream length before one bounded read. The parser handles UTF-8, an optional initial BOM, quoting and field counts. It demands all 42 predictors, allows only the three named optional fields and refuses invalid required values. Optional labels must be complete binary values for evaluation. An invalid label set disables evaluation for the batch. The CSV extension is a convenience filter. It supplies no provenance or semantic assurance (T01, T02).

The earlier parser tests already cover encoded fields, logical records, invalid configurations and type variants. The new coordinator test starts with a successful run, then supplies compressed bytes, altered headers and final-row faults. Independent call counters check that a rejected batch never reaches binding, transformation or prediction. A before/after hash of a synthetic fitted tree pipeline checks for state drift. This hash is only a test oracle. The recovery case varies valid wire length and row count separately by one unit around stricter injected budgets, then repeats a valid input after refusal. The absolute maxima remain 67,108,864 bytes, 100,000 records excluding the header, 45 columns, 65,536 bytes per record and 4,096 per field. A previous browser case rejected 67,108,865 bytes. No claim is made about throughput at capacity.

Scoring uses slices of at most 1,024 rows. Global RF explanations use at most 100 rows without replacement with PCG64 seed 42. Local explanation selects one row. The 8 MiB bound accounts for selected dense inputs and two output arrays. It excludes framework buffers, sparse transforms, model state and library overhead. The process-wide nonblocking lock covers analysis and optional work. Historical contention tests cross sessions and invalidate stale requests during work. Additional processes have independent locks. T05 remains relevant to transport memory and host capacity.

### TB2 · Model provenance and fail-closed admission

The UI exposes a CSV widget and a family selector. It has no path, model upload or approval selector. The ordinary adapter rejects every release and the production composition also rejects an unexpected return. The new regression sends syntactically valid UUIDs to all three family routes and invalid path-like selections to the coordinator. It observes denial without approval lookup, engineering invocation or joblib loading. Internal synthetic bindings exist only in tests.

The separate offline engineering path checks the session, live digest, external approval, allowed inventory, completion marker and canonical request. It reconstructs candidate metadata including source, environment, cohort, mapping and model parameters, then verifies bounded file snapshots and mapping agreement across families before any deserialization. Prior benign negative tests instrument joblib, including final-family corruption, manifest changes with recomputed references and source drift. The snapshot test replaces files after admission and checks that the loader receives only the already verified in-memory streams. No new model bytes are needed for these conclusions.

These controls depend on the integrity of the trusted program, review process and reference store. Joblib deserialization is executable. A separately launched process under the same account cannot establish independent authority. A read-only attribute, an ACL listing, a mocked denial or an unelevated process alone cannot demonstrate effective denial. A future independent review must establish distinct identities, ownership, protection of configuration, code, model and approval paths, and denial of modification, replacement, deletion and parent-directory writes under the actual runtime token. No such change or trial was authorized here. Old source-bound engineering candidates remain ineligible. The skipped Windows symlink test is separate from the NTFS junction test. **SEC-13 stays OPEN and production loading stays disabled.**

### TB3 · Audit minimization, isolation and failure

The encoder allows exactly schema, UTC, action, attempt, run, outcome, error, digest and version. It enforces UUIDv4 identifiers, bounded code-owned categories and lines of at most 512 bytes. Both IDs and hashes can link events and remain private. The new test checks the full lifecycle, including a controlled exception containing a marker, and correlates start and terminal events by attempt.

| Stage | Terminal run | Digest | Model version | Publication |
|---|---|---|---|---|
| Rejected before parser admission | Attempt UUID | Unavailable | Unavailable | None |
| Admitted, binding refused | Batch UUID | Admitted bytes | Unavailable | None |
| Binding succeeded, prediction failed | Batch UUID | Admitted bytes | Bound version | None |
| Successful analysis and terminal write | Batch UUID | Admitted bytes | Bound version | Current result |

The start event uses the attempt UUID until a batch exists. A busy or stale request can emit one failure record. A failed start prevents processing. A failed terminal write prevents publication and can leave an unmatched start. A new analysis clears prior predictions and derived outputs. Optional failures preserve the valid underlying prediction. Reset and expiry invalidate references and tickets without guaranteeing memory erasure. Application text uses fixed messages. The browser widget may display filenames. Local users with host access remain within the trust assumption (T03, T04).

**FR-09 blocker.** The archived oversized-widget observation stopped before submission. Browser-only refusal cannot generate a server event through a callback that never runs. Server-side framework rejection can also precede coordinator admission. Retain existing caps. The UI/platform owner should distinguish browser-only selection from server receipt, review a supported rejection event source at each layer, and test one minimized, correlated outcome per observable attempt without filenames, payloads or invented digests. If a layer is unobservable, record that gap and seek a formal scope decision before acceptance. No new transport hook or logging of request bodies was added.

Production journal admission requires the supported non-root Linux path, verified directory traversal, suitable ownership, local filesystem and private modes. The writer checks regular single-link files, caps, inventory and append conditions. The isolated temporary-root test permits tmpfs or overlay in addition to ext4, XFS and Btrfs. Five forced rotations tested retention of the latest three backups plus the active file, each at most 5 MiB. Inert line padding triggers rotation economically. This is a storage and ordering test, with no assertion that historical line contents are authenticated. Windows storage privacy remains unverified. The journal refuses it before parsing with no fallback. The in-memory tests establish event behavior only.

### Local runtime and release boundary

R27-LISTENER uses the operator procedure below the automated gate in the Windows guide. The tracked TOML sets 127.0.0.1 on port 8501, CORS and XSRF on, 64 MiB and telemetry off. It lacks the full launch profile. The historical explicit launch uses 8522. The script checks the effective Streamlit version, allowed hosts, origins, export, error, static serving, agent, watcher, TTL and rerun settings. Application-level startup refusal occurs after the framework can bind. H22 observed one IPv4 loopback listener and a healthy endpoint, with no IPv6 listener. CP06 records Windows smoke evidence. Recheck the current process and every host mapping independently.

L27 instrumented Python resolution and connection functions, selected socket send methods, model fitting and joblib persistence during synthetic admission, inference, evaluation, dashboard and alert projection, rejection and reset. The guard records calls even if application code catches exceptions. W26 also exercises a guarded Streamlit workflow with a narrow Windows asyncio self-pipe exception. Neither observes the whole host. The limited H22 browser observation did not include a successful approved production prediction. SEC-11 requires independent host evidence including browser and dependency traffic. No live target, packet payload or user traffic is needed.

R27-SNAPSHOT reviewed the 98 tracked paths, scanned text for selected literal credential assignments and private-key headers, and examined first-party Python imports. No selected literal matched. The inspected subprocess import serves the fixed permission check. These narrow checks cannot detect every secret, dynamic dependency or historical object. R27-EXCLUSIONS applied the supplied ignore rules to synthetic names using Git check-ignore in a disposable empty repository.

| Sample | Result and consequence |
|---|---|
| Environment, key, Streamlit secrets, audit, exports, uploads, trust-root, data, models, benchmarks, configs and ZIP probes | Ignored in the tested locations. Already tracked files still require review. |
| Root junit.xml, events.jsonl and approval.json, arbitrary CSV and JSON under src | Visible to Git. Keep private material outside the tree and use explicit path lists. Review new paths and history before release. |
| Docker context | Deny by default with source and build exceptions. CSV and several sensitive extensions are excluded. Arbitrary JSON under src may still qualify. Project TOML under .streamlit is absent from the allowlist. Verify the eventual image profile and actual build input separately. |

Review the full reachable history, ignored exceptions, archive members, container context and layers, CI logs, caches, artifacts, retention and exact public package at their assigned gates. No CI run, container or release archive exists here to certify. Do not distribute the handoff or private evidence with a public release.

### R27-PINS and R27-ADVISORIES · Dependency assessment

The exact requirements file contains 73 unique normalized names, including all nine runtime and three development pins declared in pyproject. The build-system floor setuptools>=61 and the separate interpreter and pip are outside that exact-file claim. Wheel hashes, platform provenance, build isolation and container system packages require separate review. Keep versions unchanged until a reviewed update.

The 13 December 2026 environment record and CP04 report an installed-environment pip-audit 2.10.1 run with no known findings reported then. A package-by-package report bound to the current file was unavailable. On 14 December 2026 the review compared three specific advisory records from the GitHub Advisory Database to matching pins. Selection covers HTTP framing, upload parsing and template handling. Each disposition applies to that advisory alone.

| Package pin | Advisory | Affected range | Disposition |
|---|---|---|---|
| h11 0.16.0 | [GHSA-vqfr-h8mv-ghfj](https://github.com/advisories/GHSA-vqfr-h8mv-ghfj) · CVE-2025-43859 | < 0.16.0 | Outside range at patched version |
| python-multipart 0.0.34 | [GHSA-pp6c-gr5w-3c5g](https://github.com/advisories/GHSA-pp6c-gr5w-3c5g) · CVE-2026-42561 | < 0.0.27 | Outside range |
| Jinja2 3.1.6 | [GHSA-cpwx-vrp4-4pq7](https://github.com/advisories/GHSA-cpwx-vrp4-4pq7) · CVE-2025-27516 | ≤ 3.1.5 | Outside range at patched version |

**Historical alternate-environment limitation:** no complete fresh scan was possible there. The subsequent W27 strict scan checked all 73 pairs and returned zero advisories; SEC-09 PASS is limited to that dated query. No general vulnerability clearance or residual-risk acceptance follows. Use the [PyPA pip-audit options](https://github.com/pypa/pip-audit#usage) with only exact package metadata and a fresh cache as described in the guide. Require all 73 pairs, no skipped or unavailable entries, a dated source and an explicit disposition for each finding. For every advisory record its ID, package, affected range, severity, applicable deployment or build exposure, mitigation, owner and review date. Block unresolved findings pending a reviewed fix and rerun or a documented risk decision by the authorized owner. Never silently ignore advisories or update pins during this step.

### Experimental integrity and external validity

CP04 records the five-file private SHA-256 inventory including the testing partition. Its held-out digest value is absent from the supplied evidence. Preserve that record in place. The training SHA-256 is `bec7dd5ec88dc2a0ccc7a07879d338395ed7421750f675fd0339e07dfe0648fa` and the fold membership digest is `a9fdd4a21282b839936524f6483a6bcf6fef970e3bb23169c7ed71bd89c5c171`. Neither is the testing digest. No official file was opened.

The training loader reads a checked training snapshot. The fold routine indexes train_indices before fitting a fresh pipeline. Its validation subset is used only for scoring. Previous tests verify fold-specific learned statistics and categories, fixed membership and unchanged transforms. CP05 preserves 90 successful development fits across three model families, one interrupted DT run excluded and three separate engineering fits. The previously reported 1,302 shared predictor vectors across partitions constrain interpretation. No regrouping or test-driven choice was made. LR02, DT02 and RF03 thresholds remain provisional at 0.5, 0.4 and 0.5 with inclusive comparison. PP-01–110 and all scientific rules remain unchanged.

The coordinator test compares file names and content digests under synthetic research roots and checks feature exclusion while changing metadata. The widget test adds same-named uploads against a temporary benchmark sentinel. These oracles detect final tree changes within the fixture, without proving OS write denial or detecting every transient write. The actual Benchmark view still has an empty state; W27 passed the new synthetic widget case. No final refit, freeze, evaluation, new scientific measurement or benchmark publication occurred.

This work supplies limited implementation evidence for C2 and verification procedures for C4 and EQ4. It leaves C1 and C3, EQ1–EQ3, the academic catalogue and the 52-block sequence unchanged. Detection quality, causal explanations, resilience to adversarial ML, hostile-host protection, authenticated identity and general operational security remain outside these results. FR-11 remains disabled pending a controlled destination and explicit scope decision. Any future export requires the full original SEC-15 checks.

## W27 · Subsequent Windows evidence (14 December 2026)

The operator reported 7 focused passes and 1,211 full regression passes, one known symlink skip, 26 modules and 1,212 total cases. The dated PyPI scan completed without advisories for all 73 exact pins. The native listener check passed at IPv4 loopback 8522. The supplied Analysis screenshot shows production loading disabled, private audit permissions unverified, new analyses blocked and no predictions displayed. The selected profile disables export; its absence across all screens was not independently established by this screenshot. Shutdown is checked again at closure. The operator reported a five-file manifest and a held-out digest entry; independent historical comparison remains unavailable. See the appended W27 validation record. SEC-10, SEC-11 and SEC-14 remain PARTIAL. No complete host traffic capture, Docker mapping, audit ACL, independent approval or FR-09 acceptance is claimed. Release remains blocked.
