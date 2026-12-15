# Block 35 - README validation record

Date: 2026-12-15. Base commit: `daef03f5458ba44940922b660699a448a0d81117` (192 tracked paths). Scope: technical repository documentation only; not chapter prose or release approval.

## Claim-to-evidence checks

| README claim | Evidence / boundary |
| --- | --- |
| Offline research, core/application separation | Existing architecture diagram and architecture/requirements documents; the diagram is explicitly labelled original design, not a production topology. |
| Dataset shape, split and metrics | `dataset_verification.md`, `block29_windows_closure.md`, and pinned `block30_statistics_summary.json`; the installer checks the rounded table directly against that summary. |
| SHAP timing and computing costs | `block30_statistical_analysis.md`; 10 fits per family, within-fit warm means, no Windows RSS or independent-network inference. |
| Figure rendering | `block31_academic_figures.md` and `tools/block31_figures.py`; command reads the tracked chart-data derivative only. |
| Docker | `block33_docker.md`, `block33_windows_closure.md`, `docker/verify.py`; local Windows Docker Desktop observation only, no public deployment. |
| CI | `block34_hosted_closure.md`: exact observed implementation commit, test counts, dated advisory coverage and limitations. Later documentation commits are not represented as independently verified runs. |
| Security and availability | `security_test_matrix.csv`, Block 33 and Block 34 closure records; SEC-13 OPEN, production loading and export disabled, Windows private audit storage unverified, release BLOCKED. |

The README is an AI-assisted technical documentation draft for operator review. It is not submitted as the student's chapter text. The instructor's restriction on AI-written academic prose and requirement for accurate citations remain binding. Before any chapter submission, verify each paper's author order, title, publication metadata and DOI against authoritative records, then link each factual claim to the supporting section, page or table. The existing literature matrix is not a substitute for this claim-level check. Unsupported claims must be removed or qualified; permitted assistance and the AI-use declaration must be confirmed with the instructor. No new external scholarly claim is introduced in this README.

## Validation and outstanding work

Authoring checks: internal relative link targets reconciled with the pinned inventory; displayed numerical tables checked against the Block 30 summary; command arguments inspected against the reviewed CLI implementations. The installer repeats the inventory, checkout, link and numerical checks before staging only README.md and this record. It does not run new experiments, tests, scans, Docker or figure rendering. Windows execution and any later hosted CI are separate observations. Commands have not been independently rerun in this documentation block. Final licence, citation metadata, dataset redistribution permission, public release, DOI and independent replication are not established. Full benchmark reproduction cannot be represented by the figure-only command. Prior untracked historical documentation remains untouched.
