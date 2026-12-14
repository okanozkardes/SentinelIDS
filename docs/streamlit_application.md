# SentinelIDS | Streamlit application

**Block 22 · 14 December 2026 · Local, single-operator research prototype**

## Method and scope

The application connects a bounded CSV workflow to the existing [detection engine](intrusion_detection_engine.md) and [RF explanation contract](shap_explainability.md). The verification question is whether the UI preserves one checked prediction per record and binds every optional result to the same batch and model through Streamlit reruns. Generated fixtures make the row ordering, labels and expected outputs controllable. They provide no estimate of detection quality on network traffic.

There is **no approved production release**. The normal entry point passes a fixed family and no release to the existing fail-closed adapter. Even an unexpected loader return cannot turn on an analysis. Tests construct a coordinator with an internal callable returning a trusted in-memory engine and an isolated audit sink. No fixture selector, model upload, path, training, engineering harness, approval switch or environment override for model choice exists. The UI never calls research. The existing package source digest changes with application code. Retain old candidates and their evidence under their original identity. They cannot be promoted under this source.

## Native launch

Use the verified 73-pin Python 3.12.16 environment from the project root. For Windows, follow the external verification guide before launch. The following command is the Linux profile used for local verification. All flags are part of the profile. Do not expose the port to other hosts.

```sh
PYTHONPATH="$PWD/src" python -m streamlit run src/sentinelids/app/ui.py --server.address=127.0.0.1 --server.port=8522 --browser.serverAddress=127.0.0.1 --server.allowedHosts=127.0.0.1 --server.headless=true --server.enableCORS=true --server.enableXsrfProtection=true --server.maxUploadSize=64 --browser.gatherUsageStats=false --client.showErrorDetails=none --client.showErrorLinks=false --client.disableDataExport=true --server.disconnectedSessionTTL=60 --server.fileWatcherType=none --server.enableAgentApi=false --server.enableStaticServing=false --runner.fastReruns=false --client.toolbarMode=minimal
```

The script verifies the pinned runner version and effective options before rendering any controls. A listener starts before a Streamlit page runs. The page check cannot secure an incorrectly launched listener. Inspect the actual process and listeners separately. Use one native process with a trusted host and local account. The profile uses a numeric loopback host, CORS and XSRF protection, no extra CORS origins, no usage statistics, no static or agent service, generic browser errors, hidden external error links and disabled built-in data export. It disables file watching and fast reruns. It does not alter any configuration file. An operator with browser or machine access can still copy visible information. This application provides no authentication or secure deletion.

## Operator flow

| View | Behavior in this block |
|---|---|
| Dashboard | Current run, model version, accepted rows and class totals when available. Otherwise an empty state and link to Analysis. Rich charts remain deferred. |
| Analysis | Select one family and one synthetic CSV. Run analysis explicitly. Inspect safe errors or checked results, 25 rows per page. Request label metrics separately. |
| Alerts | Generation and review are pending. There is no alert count to interpret. |
| Explain AI | For a current RF run, request an exact key or a reproducible sample. LR and DT display an unavailable state. |
| Benchmark | Empty, with no approved evidence, measurement substitution or research controls. |
| About | Input rules, label semantics, limitations, retention and current release restrictions. |

A normal launch cannot reach a successful production prediction. The following result descriptions apply to controlled integration tests. No automatic exports or downloads are provided. No software action follows a decision. Human review must account for false positives and missed attacks.

### Input and decision rule

The widget accepts one plain CSV. A type filter offers convenience only. The coordinator checks the selected framework file ID, positive size, configured maximum and actual stream length before one bounded byte read. It passes those bytes directly to `validation.admit_csv`. This is the sole parser. No filename or content is used as a path. Input remains untrusted even after it passes structural checks.

| Constraint | Policy |
|---|---|
| Wire format | UTF-8, optional initial BOM, commas, LF or CRLF, unique names and consistent width |
| Columns | All 42 canonical predictors, in any order. Only id, attack_cat and label may be extra. No field from this optional set enters inference. |
| Categories | proto, service, state. Preserve safe printable values, including the literal dash. No formula-like prefixes. |
| Numbers | 39 finite numerical predictors. Invalid required values reject the batch. |
| Limits | 67,108,864 bytes, 100,000 data records, maximum 45 fields, 65,536 record bytes and 4,096 field bytes under the core scanner |
| Work | Scoring chunks of at most 1,024. One active analysis, evaluation or explanation per process. No guarantee of total process memory or elapsed time. |

The [schema](../src/sentinelids/core/contracts.py) is also shown in About. Generated sequential row keys start at zero. Duplicates keep distinct positions. Identical files admitted again get fresh run IDs. The core supplies a SHA-256 over the admitted bytes, including ignored metadata. It establishes content correlation only. The application never renders raw predictors, uploaded identifiers, labels, filename, digest, arbitrary HTML, internal paths or exception details in its own output. The framework's upload widget can show filenames, sizes and rejection text.

The shared scorer selects class 1 from the fitted binary class order. A row is an Attack indication when the unrounded score meets or exceeds the registered threshold. Otherwise it is Normal. The provisional LR02, DT02 and RF03 thresholds remain 0.5, 0.4 and 0.5 respectively. Each fixture has a synthetic model ID and an opaque version UUID for its engine binding. Display rounding cannot change a decision. Scores have no demonstrated calibration.

### One committed run per session

1. A coordinator lives in Streamlit session state. The selection contains the framework upload ID, family and internal release identity. Selection changes, reset, expiry and fresh analysis advance the generation and discard old results. Navigation can discard the widget without discarding the accepted run. Returning to Analysis identifies a retained run if the uploader is empty. Explicit removal of an attached file clears the run.
2. The current UUID ticket is consumed once. Widgets bind action keys to tickets. A stale ticket cannot execute work. A short session lock protects state changes. The separate process-wide nonblocking lock in the imported coordinator module rejects competing expensive jobs as busy and releases in a finally clause. Rendering, audit storage and transport have separate costs. A second server process would have its own work guard.
3. After a start record, analysis admits the CSV, passes the production gate or injected test binding, scores and reuses the core integrity check. The check reconciles the token, digest, schema, run, exact model reference, threshold decisions, keys, totals and row digest. No second implementation of scoring exists. Published state is a single frozen snapshot. The coordinator checks the ticket again at commit and requires a successful terminal audit write.
4. Each optional request takes the current snapshot, clears its previous output and validates identity and request bounds. The coordinator reconciles the returned record with the existing run before publication. Failures preserve the original prediction and unrelated optional results. A new analysis failure leaves no older run on screen. Input, limit, busy, stale, integrity, compatibility, release, audit and computation messages are code-owned.
5. Reset removes application references and rotates the browser widget keys. The next activity after 1,800 idle seconds expires application state using a monotonic clock. An active request that outlives the limit cannot commit. There is no background timer. A rerun, including a reconnect, checks expiry. The disconnected-session TTL is 60 seconds. The pinned runtime stores resumable sessions and lazily evicts expired entries. A browser reload can create a new session. Framework buffers, in-flight work and browser state may persist. Close the local process after use.

### Explicit measurement and RF attribution

Only a complete column of exact 0 or 1 labels permits evaluation. An absent or invalid label column leaves prediction available for valid predictors. The requested measurement uses the original unrounded scores and fixed threshold, with Attack positive. The view shows TP, TN, FP, FN, accuracy, precision, recall, F1, FPR, FNR and ROC-AUC. A zero denominator is undefined. ROC-AUC requires both classes. No label is used for tuning. All upload measurements stay separate from research.

For an exact row, the explanation reports the class-1 RF output, baseline and signed sums over the transformed columns assigned to each raw feature. The residual is reconstructed minus stored output. For a global request of size m, the engine draws min(m, N) positions from the current N rows without replacement using PCG64 seed 42, for 1 ≤ m ≤ 100. It sorts the keys, groups signed contributions within each row and then averages their absolute values over the sample. This ordering preserves cancellation within one feature. The sample describes its own rows. Neither attribution establishes causation.

Block 21 supplies exact tree-path-dependent TreeExplainer with no uploaded background, raw RF class-1 predict_proba scale, per-request forest and mapping checks, 1e-6 absolute reconstruction tolerance and 1e-12 score parity tolerance. The 8 MiB dense budget covers the selected input and two attribution arrays. Native workspaces, batch revalidation and estimator memory are additional. The verification expander shows class order, attack index, grouping width, scale, policy, errors, times and applicable sample keys. The timing display is diagnostic. No latency target or scientific overhead estimate follows.

## Private audit at TB3

The journal accepts a fixed, typed event. Encoding generates UTC, schema 1, action, attempt and run UUIDs, outcome, a fixed error category or null, and digest and model version when available. Each ASCII JSON line is at most 512 bytes including LF. No free text, source identity, filename, raw value, label, secret, trace or attribution is accepted. Digests and opaque IDs remain sensitive. Do not publish private logs.

An analysis start uses its attempt UUID as the preliminary run ID. A pre-admission rejection retains that ID with no fabricated digest. After admission the same attempt identifies the event with the batch run UUID and digest. A version is available after binding. Optional requests have fresh attempts correlated to the accepted run. Busy and stale requests can produce a single failed record. If audit startup fails, processing cannot start. If the terminal write fails, the candidate cannot be published. A partial or missing journal entry is possible. There is no fallback file.

Linux resolves the non-root account home through the OS password database. The fixed destination is `~/.sentinelids/audit/events.jsonl`, independent of shell HOME and app configuration. The writer walks directory descriptors without following links, checks stable parent ownership and write permissions, rejects checkout overlap and checks Linux mount metadata. The production allowlist is ext4, XFS and Btrfs. The two private directories require current ownership and mode 0700. Files must be owner-only regular single-link files at 0600. Unexpected entries, inaccessible mounts and unsafe backups fail closed. An isolated trusted test home also permits tmpfs or overlay for storage tests. There is no caller-facing path override.

An in-process writer lock and nonblocking directory file lock serialize append and rotation. Before exceeding 5 MiB the active file rotates through three numbered backups. The nominal cap is 20 MiB plus filesystem overhead. File and directory synchronization are requested. This policy offers neither time-based retention nor transactional crash recovery. Permissions and mount type checks assume a trusted, stable, unsynchronized local filesystem. They cannot prove absence of sync software, physical locality, operator identity, absence of host compromise or journal immutability.

Windows ACL privacy and trusted storage are unverified. The production adapter therefore refuses to write on Windows and other unsupported hosts. Native Windows submits stop before parsing. Generated integration tests use a separate in-memory sink. Rejection by the browser or framework before the coordinator runs can leave no event. FR-09, SEC-06, SEC-10 through SEC-13 and overall security acceptance remain open.

## Research and verification references

The [architecture](architecture.md), [ADR register](architecture_decisions.md), [requirements](requirements.md), [traceability matrix](traceability_matrix.csv) and [threat model](threat_model.md) retain their scope. PP-01–PP-110 and the research partitions are unchanged. The application supports C2 and the consistency part of EQ3. C1 retains its literature evidence. C3, EQ1 and EQ2 require the frozen comparison and controlled measurements. C4 and EQ4 require reproduction and actual publication evidence. No official test data, final refit or release decision is part of this implementation.

Supplemental engineering references checked on 14 December 2026 include the Streamlit [configuration reference](https://docs.streamlit.io/develop/api-reference/configuration/config.toml), [file uploader](https://docs.streamlit.io/develop/api-reference/widgets/st.file_uploader), [AppTest](https://docs.streamlit.io/develop/api-reference/app-testing/st.testing.v1.apptest) and [session state](https://docs.streamlit.io/develop/api-reference/caching-and-state/st.session_state). The pinned installation, actual runner and tests provide the version-specific evidence. These references do not change the academic catalogue.
