# SentinelIDS | Proposed repository and interfaces

**Block 10 of 52 · Design only · 13 December 2026**\
This began as a Block 10 directory plan. The Block 15 implemented preprocessing subset is identified below; other catalogue entries retain their planned scope. Paths are relative to the repository unless identified as external. A public directory permits only reviewed contents. Empty private directories may be represented by instructions.

## Repository map

| Path | Responsibility | Publication rule |
|---|---|---|
| `src/sentinelids/` | Python package with core, research and application subpackages | Reviewed source only |
| `data/` | Acquisition instructions, provenance format, synthetic example. Preserve authorized originals under `raw/` and private derived files under `work/`. | Only instructions and synthetic sample by default. Never assume redistribution rights. |
| `models/` | Separate `staging/` and `approved/<release>/` bundles and schema sidecars | Instructions and manifest schema public. Ignore binaries, local references and background data. |
| `benchmarks/` | Protocol documentation, public configs, command description, result schemas and reviewed `results/<run>/` raw measurement CSVs | Ignore `work/`, failed drafts, row-level predictions, indices and unreviewed exports. |
| `tests/` | `unit/`, `integration/`, `security/`, `smoke/` and `fixtures/` | Benign generated cases and expected contract outputs only. No real traffic. |
| `configs/` | Schema, resource and release policy templates. Research protocol selections reference a versioned benchmark config. | Exclude machine-specific settings, real secrets and active trust roots. |
| `docs/` | Architecture, decisions, stack, figures, traceability, future operator and API guides | Reviewed documentation. This checkpoint delivers the design subset. |
| `docker/` | Proposed Dockerfile and Compose definition with explicit loopback publishing and minimal mounts | Public recipes. Exclude host paths and private build context. |
| `literature/` | Bibliographic keys, matrix, search and validation notes | Review metadata and copyright before publication. Keep third-party PDFs and archives private. |
| `report/` | Chapter sources, reviewed tables and grayscale figures | Publish only authorized outputs. Exclude private drafts and licensed source files. |
| `presentation/` | Defense slides and synthetic demonstration material | Review screenshots and identities before distribution. |
| `.github/workflows/` | Build, lint, unit, integration, security, scan and smoke jobs | Reviewed action pins and least-privilege permissions. No restricted data or sensitive CI artifacts. |
| `README.md` | Description, features, architecture, install, local use, data prerequisites, reproduction command, results, limitations, citation and license | State actual evidence status. Add measured results only when available. |
| `requirements.txt` | Pinned runtime and research environment. Separate development constraints where useful. | Pending Block 11. Include reproducible resolution details. |
| `LICENSE` and `CITATION.cff` | Approved code license and citation metadata aligned with tag and DOI | License choice and DOI pending. No license grant for third-party inputs. |
| `.gitignore` and `.dockerignore` | Exclude local environment, raw inputs, intermediate files, binaries, private configuration, logs and exports | Also review tracked history, build context, CI caches and release attachments. Ignore rules alone cannot remove old content. |

## Provisioning outside the repository

The developer prepares research inputs and staged releases. A distinct approval step installs a protected trust record in an external `<trust-root>/` location. Keep its write permission separate from the artifact store and the runtime account. Expose only approved bundles, policy files and completed result extracts to the local UI, all read-only. Do not mount research data, staging or benchmark work areas into the UI container.

Use a private OS application-data directory `<state>/audit/` and, if enabled, `<state>/exports/`. Restrict them to the intended local account. Limit the runtime write set to these locations and necessary bounded temporary state. Keep runtime data outside Git, image layers and synchronized public folders. Avoid network storage. The trusted research CLI uses a separate write profile.

## Module catalogue and contracts

All paths below are under `src/sentinelids/`. A package initializer, if used, only marks the package. It performs no loading, network access, fitting or registration. Records below are proposed logical types except for the Block 15 implemented subset documented in [preprocessing.md](preprocessing.md). See [architecture](architecture.md#data-contracts-and-persistence) for fields and invariants. No HTTP service contract is needed.

### Shared core

| Module | Input → output and responsibility | Failure owner |
|---|---|---|
| `core/contracts.py` | Define schema, release, batch, prediction, attribution, event, result and failure records. Check structural invariants. | Reject incompatible versions, missing fields and invalid enums. |
| `core/validation.py` | Bounded stream plus policy → validated ordered predictors, generated row keys, separate optional target and digest. Shared raw schema, distinct UI and research limits. | Stop on parsing, policy, schema or resource violations. Return safe category and optional field code. |
| `core/preprocessing.py` | Implemented in Block 15: typed ordered predictors → family-specific fitted transforms, canonical float64 CSR and validated raw-feature mapping. Shared by research and future application; no research imports. | Reject invalid inputs, unsupported family, invalid fitted state and nonfinite or incompatible outputs. |
| `core/integrity.py` | Protected expected digest plus file or bounded byte buffer → digest match and verified identity. Stream large research inputs and preserve the same approved bytes for model loading. | Reject missing references, unsafe paths and mismatches before use. |
| `core/scoring.py` | Checked fitted pipeline, ordered predictors and threshold → transformed batch and one prediction per input. Resolve class 1 from fitted classes. | Reject shape, class, non-finite or range violations for the entire run. |
| `core/metrics.py` | Aligned binary labels, predictions and scores → counts, metrics and undefined reasons. No fitting or persistence. | Reject row mismatch. Mark zero denominators and unsupported AUC explicitly. |
| `core/explanations.py` | Verified RF, fitted feature map, selected transformed rows and explanation policy → checked local contributions or sampled summary. | Refuse unsupported models, excessive samples, invalid axes and additivity failures. |

### Research only

| Module | Input → output and responsibility | Failure owner |
|---|---|---|
| `research/cli.py` | Approved arguments and profiles → staged run, freeze record, final evaluation or reproduction. Sole research composition entry point. | Stop on invalid stage transitions, missing prerequisites or any failed stage. Preserve failure record. |
| `research/dataset.py` | Authorized partition descriptors → checked file identity and training records. Release test rows only to the frozen evaluator. | Stop on missing provenance, schema drift, target errors or changed digest. |
| `research/eda.py` | Development training records → aggregate class, missingness, range, overlap and duplicate diagnostics. | Flag quality issues and hold policy-dependent analysis. No in-place edits. |
| `research/protocol.py` | Training membership, seed and configuration → fold identifiers, selection rule and frozen specification. | Reject overlapping fold membership, forbidden features or incomplete freeze. |
| `research/training.py` | Training folds and estimator parameters → fresh per-fold preprocessors, LR/DT/RF fits, validation reports and full-training refits. | Record convergence or fit failures. Never silently replace a failed candidate. |
| `research/publish.py` | Fitted pipelines and metadata → versioned candidate bundles, digest inventory and approval request. | Abort incomplete publication. Cannot approve its own trust reference automatically. |
| `research/benchmark.py` | Frozen specification, evaluation rows and fitted models → matched raw metrics, resource samples and separate explanation timings. | Stop on cohort drift or test access before freeze. Record unavailable measurements. |
| `research/results.py` | Validated run records → new CSV/JSON set and reviewed read-only extract. | Refuse collisions, duplicate keys or partial writes. Publish completion only after validation. |
| `research/statistics.py` | Matched run records → descriptive summaries, paired differences and permitted interval/test outputs. | Report insufficient pairs or unjustified inference explicitly. |
| `research/figures.py` | Versioned summaries and raw measurement references → chapter tables, grayscale charts and source links. | Reject mixed partitions, ambiguous units or missing provenance. |

### Application only

| Module | Input → output and responsibility | Failure owner |
|---|---|---|
| `app/ui.py` | Streamlit entry, six page renderers, selected model, upload and explicit actions → local views through the session coordinator. | Render safe errors, empty states, limits and non-claims. Never render input as executable markup. |
| `app/session.py` | Current session, run request and configured adapters → one committed snapshot. Own run IDs, process-wide busy guard, reset, label opt-in and audit lifecycle. | Invalidate stale state, discard incomplete work, translate failures, release busy guard on all exits. |
| `app/artifacts.py` | Allowed model key and protected inventory → compatible verified fitted pipeline plus policy. No path parameter from the UI. | Fail closed before deserialization on provenance or byte mismatch. Check fitted structure before scoring. |
| `app/alerts.py` | Prediction batch → unique attack-only alert records. | Reject duplicate keys or count mismatch. No response action. |
| `app/audit.py` | Allowlisted event → private rotated JSON Lines record. | Raise a safe storage fault to the coordinator. No fallback dump of payload or exception. |
| `app/export.py` | Explicit confirmed selection and run snapshot → controlled local CSV if enabled. | Refuse stale selections, illegal fields, hazardous text and path conflicts. Remove incomplete output. |
| `app/benchmark_view.py` | Approved local run index → typed read-only benchmark view grouped by split. | Distinguish empty, incomplete, unsupported and integrity-failed sets. Never invoke the CLI. |

## Import direction and change control

1. Core contracts have no project dependencies. Core functions depend on contracts and approved libraries. None imports the UI, a research module or a storage adapter.
2. Research and application are sibling packages. Each consumes the core independently. Cross-package exchange uses versioned files only. No runtime import from one sibling into the other.
3. The research CLI composes research functions. The UI delegates actions to the session coordinator. View, artifact, audit, export and alert adapters return records or typed failures and never import the coordinator. Only the UI imports Streamlit.
4. Changes to predictor order, class mapping, preprocessing, serialization, explanation output or result schema require a new version, compatibility review and matching fixtures. No implicit migration of a trusted release.

## Planned checks and evidence locations

Use the [matrix](traceability_matrix.csv) for test IDs. A future evidence index should map each ID to a commit, environment, fixture digest, expected and observed outcome, timestamp, redacted report and review decision. Test directories are responsibilities, not implemented test modules. CI can exercise synthetic end-to-end contracts, failure handling and security regressions. Record host permissions, network behavior, clean reruns and licensed-data evaluation separately where CI cannot reproduce them. Do not publish unredacted audit logs as evidence.


## Block 15 implementation status (13 December 2026)

`contracts.py` now owns the canonical schema and FeatureMapping. `validation.py` validates internal typed frames, binary targets and alignment; bounded UI CSV admission remains planned. `research/dataset.py` provides `load_training_data`, preserving the original verification API; `eda.py` reuses snapshot/category safety helpers. `research/protocol.py` creates audited grouped folds and aggregate membership digests; full protocol freeze remains planned. `research/training.py` creates fresh pipelines and clones classifiers; actual training orchestration remains planned. New unit tests: `conftest.py`, `test_contracts.py`, `test_validation.py`, `test_preprocessing.py`, `test_protocol.py`, `test_training.py`, `test_training_loader.py`. See `docs/preprocessing.md` for API contracts and reproducible component evidence. Do not publish raw groups or fold indices.

## Block 16 implementation status (13 December 2026)

The [development workflow](logistic_regression.md) adds binary evaluation in core metrics, declarations and selection in research protocol, sequential fold evaluation in training and exclusive aggregate storage in results. The research CLI exposes only `develop-lr` for this workflow. Private runs live in ignored `benchmarks/work/development/<run-id>/`. The three new test modules cover metrics, development and CLI composition. The LR fixture uses the pinned alpha API. All later lifecycle actions in the catalogue remain planned.

## Block 17 implementation status (14 December 2026)

The fixed research commands are now `develop-lr` and `develop-dt`. Protocol owns the [DT design](decision_tree.md) and structural checks. Training binds the classifier and inspects fitted metadata. Results adds a DT-only field to successful attempts and checks the marker after writing. See `tests/unit/test_decision_tree.py` and the extended `test_development_cli.py`. The RF pipeline factory remains available for component tests only.

## Block 18 implementation status (14 December 2026)

The CLI adds `develop-rf` to the two earlier development commands. Protocol owns the [RF declaration](random_forest.md) and aggregate constraints. Training checks the pinned constructor and each fitted tree. Results writes the optional RF field only on success. The shared ledger format remains `development-v1`. Synthetic regression adds `test_random_forest.py` and `test_random_forest_cli.py`. The two local Block 18 verification documents and private runs stay outside the publication set.

## Block 19 implementation

See [model persistence](model_persistence.md). Shared records live in core/contracts.py, snapshot checks in core/integrity.py and fitted compatibility in core/bundles.py. Research CLI and publish produce a review request under ignored models/work. Application artifacts reads the external decision. The offline tools/block19_smoke.py harness exercises both sides through versioned files and retains only aggregate results under ignored benchmarks/work/persistence. The regression suite adds tests/unit/test_persistence.py. The transport bootstrap and private verification notes stay outside the tracked source set. Deployment staging and approved releases remain future work.

## Block 20 implementation note · 14 December 2026

The [detection engine](intrusion_detection_engine.md) keeps CSV parsing and immutable column storage in core/validation.py, prediction records in core/contracts.py and the fixture binding, scoring and explicit evaluation in core/scoring.py. Existing core/preprocessing.py and core/metrics.py supply transformation and measurement. Research imports the shared attack_scores function through research/training.py. Neither the application adapter nor research loaders supply models to this component. tests/unit/test_upload_validation.py and tests/unit/test_detection_engine.py use generated samples only. No new storage root, public file format, runtime dependency or executable entry point is introduced.

## Block 21 implementation note · 14 December 2026

The [explanation contract](shap_explainability.md) lives in core/explanations.py. Its explain_local and explain_global functions consume the same DetectionEngine, ValidatedBatch and PredictionResult. Core scoring adds a private RF state digest at binding. Tests in tests/unit/test_explanations.py exercise pinned TreeExplainer on generated data and reject invalid inputs and outputs. There is no new dependency, storage root, model loader, application callback or command. Local verification notes stay outside the proposed tracked set.

## Block 22 implementation note · 14 December 2026

Only app/ui.py imports Streamlit. Launch it as a script through the pinned Streamlit runner with the [verified profile](streamlit_application.md). app/session.py owns the per-session coordinator, typed snapshot and process-wide guard. app/audit.py owns versioned JSON Lines events under the Linux account home at .sentinelids/audit when private local storage passes its checks. The repository contains no journal or release key. app/artifacts.py remains unchanged. The existing alert, benchmark and export placeholders have no active adapter.

tests/unit/test_block22.py covers generated fixtures, pinned AppTest interactions and platform-specific behavior. The two Block 22 verification notes are operator evidence outside the proposed tracked set. Keep transport inventories outside the checkout. No new runtime package, Streamlit configuration file, model or data directory is introduced.

## Block 23 implementation note · 14 December 2026

app/dashboard.py owns pure bounded prediction aggregation. app/ui.py remains the sole Streamlit importer in application source and renders the [dashboard](dashboard.md) with existing session and scoring contracts. tests/unit/test_dashboard.py covers pure aggregate boundaries; tests/unit/test_block23_ui.py exercises the pinned AppTest integration on existing synthetic fixtures. No new storage, dependency, data path or executable is introduced.

## Block 24 implementation note · 14 December 2026

app/alerts.py replaces the alert skeleton with a bounded pure projection, reusing dashboard.summarize for local prediction invariants. app/ui.py checks the existing session snapshot before rendering the Alerts view. tests/unit/test_alerts.py and tests/unit/test_block24_ui.py cover projection, reconciliation and synthetic AppTest review. No new dependency, storage path or application action is introduced. See [alerts.md](alerts.md).
