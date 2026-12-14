# SentinelIDS | Unit testing and regression assurance (Block 25)

## Scope and evidence hierarchy

Baseline: Checkpoint 06, HEAD `f33e643265884e315ea2430a478564f517c619b8`. The operator's recorded Windows suite has 1,180 collected cases (1,179 passed, one skipped for symlink privilege). Those results are historical evidence, not an independent rerun here. Checkpoint 03 Revised, Checkpoint 04, Checkpoint 05 and the v2 protocol remain binding. This block makes no production-source, dependency, schema, threshold, model, protocol, or existing-test changes. No dataset read, fitted model load, fitting, official evaluation, audit storage change, or network operation is required by the new tests. No SEC case or requirement acceptance status is changed in the original traceability matrix.

The `tests/unit` directory historically includes isolated tests, synthetic estimator fits, CLI and Streamlit AppTest checks, and local filesystem fixtures. Its name does not make all cases strict unit tests. Retain the existing classification/path and evidence rather than moving tests or claiming that a passing suite equals integration, system acceptance or security certification. Block 26 will validate integrated flows; Block 27 will handle the SEC evidence register and OS-level limitations.

## Inventory and review

`unit_test_inventory.csv` inventories every existing test module (23) and the new module. `conftest.py` supplies shared generated fixtures and is not a test case. Counts are pytest cases after parametrization, not counts of source-level test functions. Of the 1,180 historical cases, 1,038 were collected locally under an unsupported alternate runtime before adding tests. Four modules could not collect because Streamlit was unavailable (three modules) and the installed scikit-learn does not implement the pinned LR `alpha` API (one module). Their expected counts are 113 (Block 22 historical focused count), 8 and 8 (Blocks 23 and 24 focused counts less their standalone projection tests), and 13 (three clone, six family, three wrong-classifier and one round-trip case). These reconcile to the 1,180 baseline but require pinned verification. The Windows installer checks the per-file counts from the actual full run. Expected post-overlay inventory: 24 modules, 1,199 cases. The historical Windows skip remains explicitly distinguished from a pass.

Review priorities: input and model identity, predictor/target separation, grouped fold boundaries, correct class-1 score extraction and metric arithmetic, reject-before-fit/inference, SHAP output/additivity, result and session correlation, no partial success, private audit schema, and ledger completion. Existing modules already cover schema/limit rejection, unknown categories, independent fits, registry drift, stale results, rollback/recovery, SHAP bounds, and UI projection. New tests target the narrower gaps below rather than duplicating those existing fixture flows.

## Added isolated tests

All 19 cases are in `test_block25_unit_contracts.py`:

| Area | Cases | Rationale and independent assertion |
|---|---:|---|
| Metric arithmetic | 4 | Exhaustive 80 nonempty small integer confusion tables with exact fraction oracle; mixed ties verified by pairwise rank AUC and permutation/threshold invariance; masked label/score vectors rejected. Existing tests already cover representative metrics, endpoints and indexed alignment. |
| Canonical integrity records | 7 | Acceptance exactly at map/list/depth/scalar limits and rejection immediately above map/list/depth bounds at both serialization and parsing boundaries. Existing malformed JSON tests are retained. No untrusted model stream is opened. |
| Audit correlation | 4 | Version-4 identity requirement independently for attempt, run and model version; an event lacking a digest must use its attempt ID as run ID. The test exercises only event encoding, not OS privacy or actual audit persistence. |
| Research ledger publication | 4 | Exact exclusive file creation, no replacement of prior content, staging readback mismatch, link failure, and fsync failure must not publish a marker. Fixtures are temporary files, not experiment records. Existing run/CLI-level incomplete-evidence tests are retained. |

The writer intentionally retains incomplete private run evidence. A pre-link fsync error may leave a staging `.tmp` file; the new test asserts that no `COMPLETE` marker becomes visible, not that all staging is erased. This follows the existing incomplete-run retention policy (LR/RF docs). No cleanup policy or historical run is changed. Local hard-link semantics are a prerequisite already used by the existing development suite. No simulated bypass is accepted as proof of real permission enforcement.

## Requirements evidence index (component evidence only)

The original 30 requirement IDs remain unchanged. The inventory lists supporting test modules, not acceptance dispositions. The following identifies coverage scope and outstanding evidence without overwriting `traceability_matrix.csv`.

| ID | Existing/new evidence scope | Remaining gate |
|---|---|---|
| FR-01 | validation, upload_validation, Block 22 | Integrated admission and rejection; Block 26/27 |
| FR-02 | contracts, preprocessing, training_loader, detection_engine | Integrated and frozen training provenance |
| FR-03 | persistence, detection_engine, Block 22 | Approved production artifact and SEC-13 |
| FR-04 | alerts, Block 24 UI | Integrated flow with verified release when available |
| FR-05 | dashboard, Block 23 UI | Integrated session acceptance |
| FR-06 | explanations, Block 22 | Integrated RF path, benchmark timing |
| FR-07 | explanations, Block 22 | Integrated sampled path, benchmark timing |
| FR-08 | metrics, protocol, development/DT/RF, new metric oracle | Frozen comparison and actual benchmark |
| FR-09 | Block 22, CLI ledgers, new audit/writer tests | Windows audit storage, pre-callback rejection, frozen provenance |
| FR-10 | Block 22 empty/disabled benchmark view | Implement/read frozen evidence at benchmark stage |
| FR-11 | Existing disabled export route | Explicit scope decision; SEC-15 not passed |
| FR-12 | metrics, detection_engine, Block 22, new metric oracle | Integrated labeled/unlabeled fixture acceptance |
| NFR-01 | upload_validation, detection_engine, explanations, Block 22 | Integrated workload recovery |
| NFR-02 | development CLI and result records | Actual timing/hardware measurement in Block 28/29 |
| NFR-03 | detection_engine, Block 22, projection tests, new writer | Integrated failure recovery |
| NFR-04 | training_loader, protocol, preprocessing, development/DT/RF | Freeze, final repeat and clean rerun |
| NFR-05 | contracts/import boundaries, this inventory | CI, integration/security gates |
| NFR-06 | Streamlit AppTest | Operator task acceptance; no usability study claim |
| NFR-07 | Historical pinned Windows native startup | Docker/native deployment verification |
| NFR-08 | metrics, explanations, UI projection | End-to-end wording and benchmark provenance |
| NFR-09 | Bounded scoring/explanation components | Actual interactive baseline, Block 28 |
| SR-01 | upload_validation, validation, detection_engine | SEC-01–04 controlled evidence |
| SR-02 | persistence, new canonical record tests | SEC-05 and approved runtime trust |
| SR-03 | Block 22 config and historical native listener | SEC-10 native/Docker binding evidence |
| SR-04 | Block 22, new audit identity tests | SEC-06 event coverage and private storage |
| SR-05 | Block 22 safe error/import direction checks | SEC-07/08/11 release and offline-transfer review |
| SR-06 | validation, explanations, Block 22, new canonical bounds | SEC-04/12 integrated limits and log retention |
| SR-07 | persistence fixture | SEC-09/13 dependency scan, independent OS write denial |
| SR-08 | dataset, training_loader, protocol, development CLI | SEC-14 freeze and benchmark isolation |
| SR-09 | Export disabled | SEC-15 conditional; not passed |

## Acceptance and non-claims

Require the existing pinned Windows environment, exact baseline and corrected Block 22 test, successful pip check/Ruff/compileall, 19 new cases passing, and full suite with 1,199 cases (1,198 passed plus exactly the historical privilege skip, or all 1,199 passed). Warnings remain errors. Any different count, new skip, failure or preflight mismatch stops closure; do not change tests merely to make counts match. Report per-module evidence and review explicit paths before commit/push. No new dependencies are introduced. A coverage package exists in the alternate sandbox, but there is no pinned coverage tool in the Windows environment and the sandbox cannot collect the full suite; no misleading coverage percentage or threshold is asserted. Coverage measurement is not a substitute for the contract review. No training-only development ledger, final partition, release model, private audit record or protected path is touched by the new checks. SEC-13 OPEN, production loading disabled, Windows audit privacy unverified, prior symlink privilege limitation retained. The 52-block roadmap and C1–C4/EQ1–EQ4/ADR/PP decisions are unchanged.
