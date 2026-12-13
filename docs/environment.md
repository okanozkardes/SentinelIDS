# SentinelIDS — Development Environment

- **Project:** SentinelIDS: Explainable Machine Learning for Network Intrusion Detection and Reproducible Benchmarking
- **Recorded:** 2026-12-13
- **Scope:** Stage 2, Block 11 — local Windows development environment
- **Evidence:** User-supplied PowerShell outputs and user confirmation of the Streamlit smoke test. This is a development baseline, not the final experimental environment or a release certification.

## 1. Hardware and operating system

| Parameter | Recorded value |
|---|---|
| Processor | AMD Ryzen 5 7520U with Radeon Graphics |
| Physical CPU cores | 4 |
| Logical processors | 8 |
| Reported physical memory | 7.24 GiB (Windows-reported; not free memory) |
| Operating system | Microsoft Windows 11 Home |
| OS version | 10.0.26300 |
| OS architecture | 64-bit |
| GPU acceleration | Not planned |

## 2. Development tools

| Tool | Version / configuration |
|---|---|
| CPython | 3.12.16, Windows x86-64 distribution installed through uv |
| uv | 0.13.15 |
| pip (project environment) | 26.3.1 |
| Git | 2.53.0.windows.1 |
| Visual Studio Code | 1.148.0 x64 |
| VS Code Python extension | 2026.10.0 |
| Pylance | 2026.4.1 |
| Python Debugger | 2026.6.0 |
| Python Environments extension | 1.44.0 |
| Virtual environment | `.venv/`, created using standard-library `venv` |
| Package manager | pip |
| Docker | Not checked at this stage |

The original system Python 3.12.8 installation was retained. An obsolete Stability Matrix Python 3.12.11 launcher registration failed to resolve to an executable. The uv installation reported a PATH warning and an existing unmanaged executable alias; neither blocked use of the explicitly resolved CPython 3.12.16 interpreter. No forced alias replacement or global PATH modification was required for the recorded project commands.

The project virtual environment was verified to run Python 3.12.16 and to have `sys.prefix != sys.base_prefix`. Its pip installation was located inside `.venv`. The VS Code interpreter selection was acknowledged by the user, but the final IDE terminal output was not supplied; command-line interpreter verification is the direct evidence.

## 3. Direct dependencies

| Package | Installed version | Purpose |
|---|---|---|
| numpy | 2.5.5 | Numerical computation |
| pandas | 3.1.2 | Tabular data processing |
| scikit-learn | 1.10.0 | Classification and evaluation |
| shap | 0.54.1 | Model explanations |
| streamlit | 1.68.0 | Local web interface |
| matplotlib | 3.11.2 | Research figures |
| joblib | 1.6.0 | Model persistence |
| pytest | 9.2.0 | Automated testing |
| ruff | 0.17.7 | Code quality checks |
| pip-audit | 2.10.1 | Known dependency vulnerability checks |

SciPy 1.18.1 was also imported successfully in the compatibility smoke test. The repository-root `requirements.txt` was generated with `pip freeze` and its contents were supplied by the user. It records exact installed direct and transitive package versions for this Windows environment; Python and pip versions are recorded separately. It is a version-pinned snapshot, not a hash-locked or cross-platform-validated dependency specification. Do not commit `.venv/` to version control.

## 4. Verification results

| Check | Status | Evidence |
|---|---|---|
| Project interpreter and venv isolation | PASS | Python 3.12.16; virtual environment: True |
| Dependency metadata consistency | PASS | `pip check`: No broken requirements found. |
| ML library imports | PASS | NumPy, pandas, scikit-learn, SHAP, SciPy, Matplotlib, joblib |
| Logistic Regression fit and predict | PASS | Synthetic-data smoke test |
| Decision Tree fit and predict | PASS | Synthetic-data smoke test |
| Random Forest fit and predict | PASS | Synthetic-data smoke test |
| SHAP local and sampled global calculations | PASS | Five synthetic test examples, class 1 |
| SHAP additivity | PASS | Maximum absolute error: 2.220446049250313e-16 |
| Streamlit hello application | USER-CONFIRMED PASS | User reported successful operation; raw server output and screenshot not supplied |
| Dependency version snapshot | CREATED | `requirements.txt` creation message and contents supplied |
| Known vulnerability scan | NO KNOWN VULNERABILITIES REPORTED | `pip-audit` output, 2026-12-13 |

### 4.1. Machine learning and SHAP smoke test

The compatibility test used `make_classification` with 200 synthetic rows, six numerical features (four informative, zero redundant), random seed 42, and a stratified 80/20 train/test split (160/40). Logistic Regression used `StandardScaler` and `max_iter=1000`; the Decision Tree and Random Forest used seed 42. The Random Forest used 20 estimators and `n_jobs=1`.

All three estimators fitted and predicted successfully. Predictions had the expected shape and binary labels. Synthetic F1 values were 0.8571 (Logistic Regression), 0.9268 (Decision Tree), and 0.9231 (Random Forest). These values are diagnostic only, not SentinelIDS benchmark results or evidence of superiority on UNSW-NB15.

SHAP `TreeExplainer` was exercised with `feature_perturbation="tree_path_dependent"` and `model_output="raw"`. The Random Forest class order was `[0, 1]`, the SHAP array shape was `(5, 6, 2)`, and the expected-value shape was `(2,)`. Class 1 was selected using `classes_`. Local contributions and sampled mean absolute contributions were computed. For the tested scikit-learn Random Forest, the reconstructed class-1 output matched `predict_proba` within `rtol=1e-5` and `atol=1e-6`. The maximum absolute difference was approximately 2.22e-16.

The smoke test was executed inline through PowerShell; no persistent test script or automated test suite was verified. It does not validate the final preprocessing pipeline, grouped one-hot SHAP explanations, model persistence, or real IDS performance.

### 4.2. Streamlit smoke test

The instructed command was:

```powershell
.\.venv\Scripts\python.exe -m streamlit hello --server.address 127.0.0.1 --server.port 8501 --browser.gatherUsageStats false
```

The user confirmed that Streamlit worked without problems. The intended binding was loopback-only; the actual listening address was not independently inspected. This was the bundled example application, not the SentinelIDS interface.

### 4.3. Dependency audit

Command executed in the project environment:

```powershell
.\.venv\Scripts\python.exe -m pip_audit
```

Reported output on 2026-12-13:

```text
No known vulnerabilities found
```

This is a point-in-time result from the installed-package audit. It does not establish that packages, application code, operating system, or the future deployment are vulnerability-free. The scan should be repeated after dependency changes and before release.

## 5. Recreating the development environment

The following is the proposed Windows recreation procedure for a fresh checkout with uv available and no existing `.venv`. Run from the repository root. A clean reconstruction has not yet been executed or verified.

```powershell
uv python install 3.12.16
$pythonPath = uv python find 3.12.16
& $pythonPath --version
& $pythonPath -m venv .venv
.\.venv\Scripts\python.exe -m pip install pip==26.3.1
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pip_audit
```

Use the explicit `.venv` interpreter for project commands and select it in VS Code. Do not reuse or overwrite another project's environment. Package availability, clean reconstruction, platform differences, and Docker compatibility must be checked before claiming reproducibility across systems.

## 6. Remaining verification and limitations

- UNSW-NB15 local file schemas, hashes, row counts, duplicates and partition overlap have not yet been verified.
- No production SentinelIDS model has been trained or benchmarked; no final test partition has been used in the smoke tests.
- The final application, preprocessing pipeline, artifact integrity controls, automated security tests and container deployment remain unimplemented or unverified.
- The development machine has limited memory; actual resource requirements and benchmark conditions must be measured later.
- Update this record with the actual experimental configuration, dependency changes, clean-environment checks and audit results before the academic report and release.
