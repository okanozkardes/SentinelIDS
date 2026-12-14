# Block 28 — Windows closure and academic protocol lock

## Scope and evidence

Operator-supplied Windows PowerShell transcripts record successful installation of the original Block 28 overlay, additive v1.1 and corrected v1.2 Rev1. The original 103 Git blobs and 73 pinned dependencies were verified. No production security approval is implied. Original validation reports are retained as historical records; their pending gates are superseded only as explicitly described below.

| Procedure | Observed result |
|---|---|
| Original focused benchmark tests | 59 passed (57.78 s) |
| Original full Windows regression | 1270 passed, 1 skipped, 27 modules (452.93 s) |
| v1.1 focused validation | 35 passed (3.05 s) |
| Initial v1.2 focused validation | 21 passed, 1 failed; Windows text fixture digest mismatch |
| v1.2 Rev1 focused validation | 22 passed (3.80 s), corrected fixture, no production gate change |
| Dependency checks, Ruff and compileall | Passed in respective installers |

The combined inventory is 1328 cases across 29 modules (1327 successful across separate verified runs and one known Windows symlink privilege skip). This is not a single combined full-suite result. No combined rerun was performed for closure. The previous full regression and focused additive tests are preserved as separate evidence. Do not elevate privileges. Raw JUnit reports were not supplied for independent inspection; results are operator transcript evidence.

## Training-only engineering measurements

The 4096-row training-only baseline used seed 42, three families and three warm measurements of a 1000-row inference cohort; no final evaluation. Times in milliseconds, as reported by the operator:

| Measurement | Warm observations (ms) |
|---|---|
| LR inference | 46.9166, 49.3062, 38.4830 |
| DT inference | 36.7376, 38.3746, 36.0613 |
| RF inference | 38.9218, 53.3378, 66.5498 |
| RF local SHAP | 75.9205, 74.2709, 60.7899 |

Frozen engineering targets: 150 ms warm 1000-row inference and 200 ms warm local RF explanation. These are preliminary host-specific targets, not final model performance claims. No previous development experiment or baseline was rerun during closure.

## Academic protocol v1.2

The historical independent manifest and testing SHA-256 pins could not be recovered from 49 archive candidates, local backup search or Git path history. They remain missing; historical training and fold pins remain binding. v1.1 required an independent reviewer, but no reviewer or independent custody was obtained. The operator approved v1.2 before final evaluation, explicitly adopting a single-researcher academic protocol. No independent approval was claimed. Institutional requirements, if applicable, still govern permission to evaluate.

The operator reported fresh publisher-copy acquisition from the UNSW distribution on 2026-12-14T23:39:47+00:00, with hashes computed in a separate Google Colab runtime. The observation is self-reported provenance, not independent custody or historical proof. The v1.2 gate compared the reported split sizes/digests to the current manifest metadata, rebuilt the bound candidate and verified the academic freeze twice. The final partition bytes themselves have not been rehashed or evaluated by this closure. Block 29 must separately verify actual partition bytes and integrate the reviewed evaluator outside the bound source tree before scoring. Private candidate, source observation, freeze and ledger records remain local; only methodological decisions and aggregate evidence are committed. Retain local pins separately.

Frozen scientific design: LR02/0.5, DT02/0.4, RF03/0.5; 10 matched seeds 42–51 (30 planned experiments); release seed 42 is a predeclared research selection, not release authorization; Attack F1 primary; matched official partitions, unchanged preprocessing, single worker/thread and bounded SHAP. No official held-out scoring, final refit or statistical analysis in Block 28. No outcome-driven changes or automatic retries.

## Security and next gate

SEC-13 OPEN; production model loading and export disabled; Windows application audit storage unverified; SEC-11/14 partial and release blocked. Academic freeze is not production security approval. No public raw datasets, models, private review or receipt. Block 29 requires a separate fail-closed integration and authorization gate. The source-bound files must remain unchanged; any additional evaluator must respect the frozen binding. Earlier aggregate Block 13 diagnostics preclude claiming the held-out file has never been read.
