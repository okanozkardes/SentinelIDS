# SentinelIDS

**Explainable offline network-flow intrusion detection | Academic research prototype**

[![CI](https://github.com/okanozkardes/SentinelIDS/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/okanozkardes/SentinelIDS/actions/workflows/ci.yml)

**Development status:** academic source archive v1.0.0 published; production release blocked. Production model loading and application export are disabled. This is not an operational IDS, an approved security product or a live packet monitor.

SentinelIDS combines a controlled comparison of Logistic Regression (LR), Decision Tree (DT) and Random Forest (RF) on the prepared UNSW-NB15 dataset with a local Streamlit interface and bounded RF SHAP explanations. The implementation separates offline research from the operator interface. Its contribution is the integrated engineering and documented evaluation workflow, not a new classifier or a claim of superiority over published systems.

## Features and availability

| Component | Current scope |
| --- | --- |
| Flow admission | Bounded CSV parsing; 42 predictors; strict schema, numeric and categorical checks. |
| Detection | Shared preprocessing, binary scoring and fixed thresholds; evaluated offline and exercised with controlled fixtures. |
| Explainability | Local and sampled global RF SHAP attributions with output reconstruction checks; not causal explanations. |
| Interface | Local Streamlit dashboard, analysis, alerts, explanation and benchmark views; fixture-tested components. Normal launch does not admit a production model. |
| Security | Artifact-integrity checks, fail-closed admission, audit contracts and negative tests. Windows private audit storage remains unverified. |
| Engineering | Hash-checked Docker build context, restricted local container, pinned CI and platform regression checks. |

No trained model is distributed or approved for interactive production use. The restricted container demonstrates the interface and refusal paths, not live classification of user traffic.

## Architecture

![SentinelIDS original system design](docs/architecture_diagram.png)

*Original design diagram: the approved-release and optional-export paths shown are design intentions, not enabled capabilities. The actual prototype preserves the production refusal and disabled export.*

- `src/sentinelids/core/`: input contracts, preprocessing, scoring, metrics, explanation and integrity checks.
- `src/sentinelids/research/`: offline dataset, development and benchmark infrastructure.
- `src/sentinelids/app/`: local UI, session coordination, dashboard, alerts and audit boundaries.
- `tools/`: reviewed experimental, statistical and visualization utilities.
- `tests/`, `ci/`, `.github/workflows/`, `docker/`: synthetic regressions and engineering verification.
- `docs/`: architecture, requirements, evidence, limitations and aggregate academic figures.

See [architecture](docs/architecture.md), [design decisions](docs/architecture_decisions.md), [requirements](docs/requirements.md) and [threat model](docs/threat_model.md).

## Quick start: safe engineering checks

Use an authorized checkout on a trusted Windows or Linux x64 host, CPython **3.12.16**, and a normal user account. Work from the repository root. Do not place private datasets, artifacts or audit records in a shared checkout or container. The limited academic source release is public; see the publication record below.

The CI verifier provisions temporary environments using the reviewed wheel locks, verifies all 73 project pins, runs lint and compilation, builds an ephemeral Python wheel and runs the synthetic suite. No dataset or trained model is required. On Windows, the following assumes the existing verified project virtual environment; on Linux, `python` must resolve to the reviewed CPython 3.12.16 interpreter.

Windows PowerShell:

```powershell
& .\.venv\Scripts\python.exe -I -B -X utf8 ci/run.py verify
```

Linux shell:

```sh
python -I -B -X utf8 ci/run.py verify
```

This may download dependencies from PyPI and creates temporary environments, not a released package. To query current known advisories for the listed pins, use the same interpreter with `ci/run.py audit` instead. Stop on any failure; do not relax pins, permissions or test gates. See the [environment](docs/environment.md) and [CI design](docs/block34_ci.md). The Windows virtual environment setup is described in the environment documentation; the CI verifier's hash-locked provisioning is the preferred verification route.

## Local Docker demonstration

The verified Docker profile is Windows Docker Desktop with a local Linux/amd64 engine, Engine 28 or newer, modern Compose/Buildx, standard local NAT and cgroup v2 resource accounting. Port 8501 must be free. Read the [Docker design](docs/block33_docker.md), [Windows prerequisites](docs/block33_windows_verification.md) and [observed closure](docs/block33_windows_closure.md) before running. The older installation guide describes the original delivery; for a current verified checkout, the underlying verifier can be invoked directly:

```powershell
& .\.venv\Scripts\python.exe -I -B -u docker/verify.py
```

This is an opt-in clean local build and automated smoke verification; it downloads hash-checked dependencies, inspects the image, starts a temporary Compose project, checks HTTP/WebSocket and refusal behavior, and removes its own container/network. It leaves the local image and build cache. The UI is bound to host `127.0.0.1:8501` during the check, not kept running afterwards. The verified container uses UID/GID 10001, read-only root, dropped capabilities, no-new-privileges, bounded temporary storage, 2 CPUs, 2 GiB memory and 128 PIDs. Do not use a direct repository-wide Docker build, wildcard publishing, additional mounts or elevated privileges. No general LAN isolation, authentication or production security guarantee is made.

## Benchmark results

Evidence: [frozen protocol v1.2](docs/block28_protocol_v1_2.md), [observed experiment closure](docs/block29_windows_closure.md) and [statistical analysis](docs/block30_statistical_analysis.md). Thirty successful final fits (10 per family, matched seeds 42-51), with the same 175,341 training and 82,332 held-out records. Preprocessing is fitted on training only; 42 raw predictors and 194 transformed columns in the observed evaluation. Attack is the positive class. Fixed thresholds: LR02 0.5, DT02 0.4, RF03 0.5.

Mean +/- sample standard deviation across ten fits per family, percentages (SD in percentage points):

| Model | Accuracy | Attack F1 | Recall | ROC-AUC | FPR |
| --- | ---: | ---: | ---: | ---: | ---: |
| LR02 | 81.07 +/- 0.00 | 84.97 +/- 0.00 | 97.19 +/- 0.00 | 95.60 +/- 0.00 | 38.69 +/- 0.00 |
| DT02 | 84.13 +/- 0.02 | 87.16 +/- 0.02 | 97.82 +/- 0.04 | 96.33 +/- 0.03 | 32.64 +/- 0.02 |
| RF03 | 86.87 +/- 0.11 | 89.21 +/- 0.08 | 98.62 +/- 0.06 | 98.06 +/- 0.05 | 27.53 +/- 0.25 |

![Mean classification metrics with sample standard deviation](docs/figures/block31/01_classification.png)

RF03 has the highest observed Attack F1 in this matched evaluation, but still flags approximately 27.53% of normal records as attacks. The repeated seeds use the same test records; their variation is not population uncertainty. No significance, independent-network generalization or operational readiness claim is made.

| Model | Mean pipeline fit (s) | Mean warm full-cohort inference (s) | Mean serialized pipeline (MiB) |
| --- | ---: | ---: | ---: |
| LR02 | 10.11 | 1.38 | 0.018 |
| DT02 | 5.17 | 1.37 | 0.108 |
| RF03 | 77.60 | 2.61 | 46.325 |

Times are host-specific; warm inference covers all 82,332 records, not one 1,000-row request. Serialized size is an uncompressed counting sink, not disk or peak memory. Windows peak RSS is unavailable. Full-fit RF warm local SHAP averaged 318.91 ms; all 30 warm observations exceeded the 200 ms reference. The smaller training-only baseline passed its distinct latency gates; it is not a final application SLA.

See all [eight academic figures](docs/block31_academic_figures.md), [summary JSON](docs/block30_statistics_summary.json) and [contextual literature comparison](docs/block32_literature_comparison.md). The external literature comparison remains subject to claim-level source verification before academic submission; unlike protocols are not a shared leaderboard.

## Reproduce the available academic figures

With the pinned environment installed, from the repository root run the following with a **new, nonexistent** output directory:

```sh
python -I tools/block31_figures.py ../SentinelIDS-block31-rendered
```

On Windows use the verified virtual environment's Python in place of `python`. This reads the tracked aggregate [chart data](docs/block31_chart_data.json) and renders eight grayscale figures as PNG (300 dpi), SVG and PDF. It does not fit models, access the official dataset or recompute individual scores. Keep generated outputs local unless reviewed for distribution. Renderer, font and platform changes can affect output bytes.

**Full experimental reproduction is separate and currently restricted.** The [research procedure](docs/block29_repeated_experiments.md) describes the reserved evaluator, freeze, source verification and private ledger. Its historical implementation status is superseded by the observed Block 29 closure above. Actual training/test files, row-level scores, trained models and private ledgers are not distributed. The [dataset verification guide](docs/dataset_verification.md) records acquisition and terms, including academic-use and citation constraints; verify the provider's current terms before use. Do not regenerate a completed experimental reservation or rerun final evaluation on this project's behalf. Independent replication and a public one-command raw-result reproduction package are not established. This README's figure-rendering command is not a claim of full experimental reproducibility.

## Continuous integration and security evidence

The [hosted CI closure](docs/block34_hosted_closure.md) records GitHub Actions run #2 for implementation commit `87c0f55e4447980a4f190c9c355758f12afa2617` (15 December 2026):

| Job | Observed outcome |
| --- | --- |
| Linux | 1,503 passed, 1 platform skip, 0 failures (1,504 collected). |
| Windows | 1,502 passed, 2 platform skips, 0 failures (1,504 collected). |
| Dependency audit | pip-audit 2.10.1, PyPI, 73/73 listed pins, 0 reported advisories at query time. |

The first hosted run failed on a Windows CRLF test fixture; the corrected run passed without changing the Docker integrity rule. Counts describe one test inventory across two platforms, not 3,005 distinct tests. The audit is dated and limited to the named pins and known advisories; it is not a container, OS or whole-system security assessment. The CI badge shows a changing service status, not the fixed historical evidence. The Docker runtime observation is separate from hosted CI.

## Security and responsible use

Use only authorized offline research and synthetic engineering tests. Do not ingest other people's traffic or upload private records, expose the application to untrusted clients, or use its results for automatic blocking. A high false-positive rate, shared prepared vectors across partitions, missing historical digest evidence and single-researcher evaluation limit interpretation. Independent human approval and custody have not been established. SEC-13 remains OPEN. Production model loading and export are disabled; Windows private audit storage is unverified. See the [security assessment](docs/security_testing.md), [security matrix](docs/security_test_matrix.csv) and [traceability matrix](docs/traceability_matrix.csv).

## Citation, licence and availability

Project: SentinelIDS, Department of Computer Engineering, Gazi University. The [software citation metadata](CITATION.cff) identifies the software; cite a specific reviewed Git commit with the corresponding evidence documents. Chapter authorship, final bibliographic metadata and permitted AI assistance must be confirmed by the author and instructor. The original experiment archive is v1.0.0 ([DOI](https://doi.org/10.5281/zenodo.25221792)); the prior report supplement is v1.0.1 ([DOI](https://doi.org/10.5281/zenodo.25263824)). The current documentation and literature evidence supplement is v1.0.2 ([DOI](https://doi.org/10.5281/zenodo.25265501)), not a production package release. The Python package retains its development metadata. Cite the [v1.0.0 academic source release](https://github.com/okanozkardes/SentinelIDS/releases/tag/v1.0.0) at commit `2ccb829e2591b9251ccdc8937a9d1a1f48de753b`, archived on Zenodo as [DOI 10.5281/zenodo.25221792](https://doi.org/10.5281/zenodo.25221792). The DOI identifies the software version, not a published book chapter. See [publication verification](docs/block38_publication_closure.md).

Original software and associated documentation for which the copyright holder has licensing authority are provided under the [MIT License](LICENSE). Third-party material, dependencies and UNSW-NB15 retain their own terms; see [third-party notices](THIRD_PARTY_NOTICES.md) and the [licence review](docs/block36_license_review.md). The software licence is not a grant of dataset or model redistribution rights.

**Production release BLOCKED.** The operator has approved a narrowly scoped academic source-only distribution, under [the scope decision](docs/block37_academic_scope.md). SEC-13 remains OPEN. The academic source release is not production approval. The chapter reference list and AI-use declaration remain subject to author/instructor review.

## Manuscript report reproduction supplement

See [offline report-output reproduction](report_reproduction/README.md) and the [Windows SAST and coverage review](docs/block49_6_security_review.md). This post-release material is not part of the v1.0.0 DOI archive. It does not establish independent experimental replication or production approval.

## Literature review evidence

The [search ledger](docs/literature_evidence/SentinelIDS_M02_Search_Ledger.md), historical catalogue, verification log and evidence manifest are in [docs/literature_evidence](docs/literature_evidence/). The 16 December 2026 search was AI-assisted and bounded; no native subscription-database or exhaustive full-text search is claimed. The original experimental data, results and protocol are unchanged. Verify the version DOI before citing.
