# SentinelIDS | Technology selection

**Checkpoint 02 · Block 10 of 52 · 13 December 2026**\
Design proposal for Section X.4.3. This is the original Block 10 technology proposal; the verified Block 15 environment and direct SciPy dependency are recorded in the update below. TBD denotes a pending pin or tool revision. Hosted services have no project-controlled package version. Record the service, workflow revision and release date when used.

**Table X.3 Technology stack**

| Layer | Technology / Library | Version | Justification |
|---|---|---|---|
| Runtime | Python | TBD | One language for the CLI, core and local UI. |
| Tables | Pandas | TBD | Typed flow tables after strict CSV checks. |
| Arrays | NumPy | TBD | Finite-value checks, class indexing and seeded sampling. |
| Learning | Scikit-learn | TBD | Fitted pipelines for LR, DT and RF with shared metrics. |
| Sparse matrices | SciPy | 1.18.1 (Block 15) | Explicit canonical CSR preprocessing output and bounded dense samples. |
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

The two optional rows describe candidates. Exclude both from the minimal runtime unless justified. Here TBD for GitHub Actions means the action commit pins and runner selection. Use the template’s 9 pt Arial table text and light gray header (#D9D9D9) when typesetting. Repeat the header if a page break is necessary.

## Dependency profiles

- **Core and application.** Use explicit direct dependencies for imported packages, including joblib if selected. Use standard-library CSV parsing for bounded structural checks before constructing Pandas tables. Keep NumPy arrays in fitted feature order. Scikit-learn owns pipeline transformation and class metadata. Load SHAP only on the RF path. Prefer built-in tables and Matplotlib for the initial UI. No external chart scripts or network calls.
- **Research.** Reuse the core with the same resolved numerical stack. Use a monotonic high-resolution clock for elapsed time and file length for bytes. A sampled process RSS maximum can miss spikes. Document interval, children and baseline, label it as sampled RSS and leave true peak unavailable unless supported. Use a predeclared statistical method, adding a direct dependency only if needed. Graphviz and Inkscape are documentation tools outside the detection runtime.
- **Development and release.** Isolate Pytest, Ruff and pip-audit from the inference image. Linting does not establish application security. Run scans in a controlled build environment with advisory access, retain tool version, date, findings and dispositions. Do not run a network audit inside an offline analysis session. Pin workflow actions by reviewed commit, narrow token permissions and keep private data out of runners, caches and logs. Pin a supported image digest and record architecture. Containers do not guarantee numerical identity across machines.
- **Storage.** The standard library supplies JSON, CSV, SHA-256, UUIDs and rotating log facilities. A directory of immutable-by-policy result sets suits one writer. SQLite is deferred. See [ADR-02 and ADR-03](architecture_decisions.md) for the persistence trade-offs.

## Compatibility work reserved for Block 11

Choose one supported interpreter, OS and CPU architecture. Resolve direct and transitive dependencies with reproducible pins and hashes. Check available wheels, numerical backends, SHAP and its compiled dependencies, Scikit-learn pipeline round trips, the RF class axis, Streamlit configuration semantics, and native versus container startup. Record smoke evidence in that later block before advertising any combination. Keep the training and loading versions aligned. Record data-dependent behavior and final additivity tolerances separately. No latency, compatibility or vulnerability scan result is available here.

## Technical references for the design

These are supplemental engineering sources consulted on 13 December 2026. They do not replace R01–R29 or establish compatibility. Recheck against the chosen versions and convert cited items to IEEE order in the manuscript.

| Source | Design implication |
|---|---|
| [Scikit-learn, Common pitfalls](https://scikit-learn.org/stable/common_pitfalls.html) | Split before learning transformations and refit within training folds. |
| [Scikit-learn, Model persistence](https://scikit-learn.org/stable/model_persistence.html) | Compare pickle-based loading, skops and ONNX. Reject untrusted artifacts and incompatible environments. |
| [SHAP, TreeExplainer](https://shap.readthedocs.io/en/latest/generated/shap.TreeExplainer.html) | Set the perturbation mode explicitly and validate output shape, scale and background policy. |
| [Streamlit, File uploader](https://docs.streamlit.io/develop/api-reference/widgets/st.file_uploader) · [Session State](https://docs.streamlit.io/develop/api-reference/caching-and-state/st.session_state) · [Configuration](https://docs.streamlit.io/develop/api-reference/configuration/config.toml) | Treat file filters as hints. Plan for session loss on reconnect. Verify binding, telemetry, upload limits and redacted UI errors. |
| [Docker, Port publishing](https://docs.docker.com/engine/network/port-publishing/) | Specify the host IP. Docker documents a same-L2 caveat for releases before 28.0.0. Review the actual engine and routing before acceptance. |
| [OWASP, CSV Injection](https://owasp.org/www-community/attacks/CSV_Injection) | Avoid free text in exports. Quoting alone cannot guarantee safe spreadsheet interpretation. |
| [PyPA, pip-audit](https://github.com/pypa/pip-audit) | A known-vulnerability scan has limited coverage. Record exceptions explicitly. |
| [Zenodo, Archive a release](https://help.zenodo.org/docs/vcs/archive-software/vcs-upload/) | Verify the archived tag, contents and DOI at publication. |


## Block 15 environment and dependency reconciliation (13 December 2026)

The pinned Windows environment used for Blocks 15.14–15.15: CPython 3.12.16, NumPy 2.5.5, pandas 3.1.2, scikit-learn 1.10.0, SciPy 1.18.1, Matplotlib 3.11.2, joblib 1.6.0, pytest 9.2.0, Ruff 0.17.7. Existing pins also include SHAP 0.54.1, Streamlit 1.68.0 and pip-audit 2.10.1; their complete runtime acceptance is not established here. `pyproject.toml` now explicitly declares SciPy 1.18.1; `requirements.txt` already contained the same pin. No version upgrade was needed. Synthetic regression and training-only preprocessing diagnostics passed on the stated Windows stack. See [preprocessing.md](preprocessing.md) and [environment.md](environment.md). The earlier TBD rows describe the historical design proposal; this update supersedes them only for the listed pins. Optional libraries, CI, Docker, SHAP behavior and release audit remain subject to their later verification gates. Matrix buffer storage must not be confused with process peak RAM.

## Block 16 dependency note (13 December 2026)

The sequential evaluator directly uses threadpoolctl 3.8.0 to limit and inspect supported numerical pools. This adds its existing requirements pin to project dependencies. Scikit-learn 1.10.0 supplies the verified LR alpha interface. No pin or estimator family has changed. See the local archived report `block16_work_validation_report.md` for the tested environment and outstanding checks.

## Block 17 dependency note (14 December 2026)

The [DT registration](decision_tree.md) requires the verified scikit-learn 1.10.0 keyword-only API, including `categorical_features=None` and `monotonic_cst=None`. It consumes the existing CSR pipeline, joblib state check and threadpoolctl limit. No dependency or version changed.

## Block 18 dependency note (14 December 2026)

The [RF registration](random_forest.md) uses the existing scikit-learn 1.10.0 classifier with one positional-or-keyword parameter and 19 keyword-only parameters. The existing single-thread policy covers both the estimator and supported numerical pools. No new dependency or pin change is required.

## Block 19 persistence profile

The engineering format uses pinned joblib 1.6.0 with protocol 5, no compression and no memory mapping. One bounded stream preserves the fitted scikit-learn 1.10.0 pipeline. The standard library supplies SHA-256, canonical JSON, private local writes and in-memory loading. Windows independent-mode checks use the fixed system Windows PowerShell executable. No new Python runtime dependency is required. See [model persistence](model_persistence.md) for compatibility, access controls and limits.
