# SentinelIDS | Model persistence and independent admission

## Research scope

Block 19 tests whether a fitted transformation and classifier retain the same meaning across a storage boundary. A classifier weight or tree split refers to an encoded column position. A newly fitted encoder can change the category occupying that position even when the total width is unchanged. We therefore preserve the complete fitted pipeline, bind the ordered mapping into the review request and verify both the reconstructed mapping and model outputs. This implements the engineering portion of ADR-03 and TB2, subject to the freeze sequence of ADR-04.

The development choices come from [LR](logistic_regression.md), [DT](decision_tree.md) and [RF](random_forest.md). Each previous run recorded 30 fits and 150 threshold measurements. The following SHA-256 values are independent handoff pins in core/contracts.py. The model code identifies an earlier within-family choice. A new UUID identifies each engineering session.

| Family and fixed choice | Development run ID | SHA-256 of original manifest.json |
|---|---|---|
| LR02, alpha 0.1, threshold 0.5 | c3f51e53dcbc49dd938c1129df1a3def | eb369ec3a2b30c8e2c29a42f8a257153137c2625d4ae803c7d3ecd663e4a7121 |
| DT02, depth 12, threshold 0.4 | 05461b055bbf4e01b2ca33d9ea8ede8b | fa9ec5f68f9c66f15baa249118441cd1fb0ec61422d2625a73394c447aabf194 |
| RF03, 50 trees, depth 24, threshold 0.5 | f85c8574740947278961453eda19efd1 | 477e00e0b1ec725db619a72f638e64e560f9c511e0bab342f60807fb298229f5 |

All use class_weight=None and the registered random_state=42. The seed is retained even for the LR lbfgs solver. The preflight checks every registered constructor with the existing registration code, including defaults and scalar types. The three completed directories must each contain a pinned manifest, its exact COMPLETE marker, 30 candidate-fold records, design, metrics and summary. Each of the 33 payload hashes must agree. No folder discovery by recency, development retraining or reselection occurs. The interrupted DT directory 461c518bbf4f40ad9a1ed539e18e073f stays incomplete and outside all choices.

## Predetermined engineering experiment

1. The operator verifies main at 410c36d540d82afb3f2109a2ea1a21e8059bc4db, then installs only the reviewed overlay. The base identifies Block 18. The working source hash covers canonical JSON mapping every Python file relative to src/sentinelids to its exact byte SHA-256, with POSIX separators. The separately authenticated transport ZIP also covers the driver, tests and documents. No new commit is asserted.
2. The only data API is research.dataset.load_training_data. It checks data/work/dataset_sha256.csv and the prepared training CSV. The fixed training digest is bec7dd5ec88dc2a0ccc7a07879d338395ed7421750f675fd0339e07dfe0648fa. Required dimensions are 175,341 × 42 with 119,341 positives. The inventory is 101,040 distinct vectors, 74,301 repeat observations, 9,748 repeated groups and 229 conflicting groups. Keep duplicates and conflicts under [PP-01–110](preprocessing.md). No test CSV, aggregate dataset verifier or test-derived parameter enters this step.
3. Rebuild all five shuffled StratifiedGroupKFold partitions with seed 42. The existing audit rejects group overlap, index errors, omissions and missing classes. SHA-256 of the validation fold IDs in original row order, each unsigned big-endian 64-bit, must equal a9fdd4a21282b839936524f6483a6bcf6fef970e3bb23169c7ed71bd89c5c171. Use only fold 1. Its 140,274 fit positions are separately hashed as ascending zero-based unsigned big-endian 64-bit values. The first 100 ascending positions among the 35,067 validation rows provide a fixed unlabeled parity sample.
4. Fit one fresh factory pipeline per family sequentially. The harness sets a one-thread limit and verifies the reported numerical pools. The RF itself has one job. Any warning stops the run. A reached LR iteration budget also fails. Each family retains its own fitted transformation. LR scales 39 numerical features. DT and RF preserve numerical values. All one-hot encode proto, service and state with unknown values ignored at transform time. The fold-1 contract requires 193 mapped CSR float64 columns. Raw id, attack_cat and label are excluded. Only the original probability arrays and sample needed for comparison remain in process memory during review.
5. Resolve class 1 by the fitted classes. Require integer binary metadata and finite two-column probabilities in [0,1] with row sums within 1e-12 of one. Compare every probability and attack score at absolute tolerance 1e-12 and relative tolerance zero. Independently require identical decisions using the unrounded score greater than or equal to the family threshold. A tiny change crossing a threshold fails. Exact equality is also recorded. An in-memory joblib state hash must stay unchanged across each prediction. This hash has no trust role.

These probes cannot estimate independent performance, generalization, calibration or benchmark latency. Fit timing covers pipeline fitting, stage timing covers serialization and writing, admission covers the verification and load of all three models, and check timing includes the loaded prediction, state checks and comparison. Times use perf_counter seconds with no warm-up. Approval waiting is excluded. A sample match cannot prove equality on every input.

## Files and data contracts

All paths below are private. The producer creates a new models/work/&lt;session&gt; directory exclusively. The 32 lowercase hexadecimal session ID is generated locally. The only model directories are lr, dt and rf.

| Location | Exact purpose |
|---|---|
| Each family/pipeline.joblib | One fitted sklearn Pipeline, SentinelPreprocessor then the exact registered classifier. Protocol 5, compress=0, no sidecars or memory map. Maximum 268,435,456 bytes per stream. |
| Each family/manifest.json | sentinel-candidate-v1 with pp110-v1, schema 1.0 and a session-code candidate ID. release_id is null. Contains development-only purpose, unfrozen status, pending Block 21 explainer and background, model and ledger provenance, UTC creation time, source, environment, class semantics, threshold, full constructor parameters, matrix contract, raw order and FeatureMapping records. Artifact descriptor fixes name, serializer, protocol, compression, mmap, byte count and digest. |
| request.json | sentinel-review-v1 with session, cohort digest, purpose, null release and exactly three references. Each binds candidate ID, manifest hash and length, mapping hash and the exact stream descriptor. The mapping hash covers canonical JSON with the single key map and the ordered record list. |
| COMPLETE | 64 lowercase hexadecimal characters followed by LF. Commits the request SHA-256 only after all members pass readback. This is a publication marker, never an approval. |
| External &lt;session&gt;/approval.json | sentinel-approval-v1, exact mode, session, reviewer SID and request_sha256. Separate read-only decision with a maximum size of 2,048 bytes. No caller-supplied location. |
| benchmarks/work/persistence/&lt;session&gt;/ | New result.json and COMPLETE on success. A failed check attempts failure.json and leaves no success marker. Candidate completion does not imply parity. |

Canonical UTF-8 JSON has sorted keys, no BOM, whitespace padding or final newline. Separators are comma and colon. Re-encoding must match the original bytes, rejecting duplicate keys and alternate representations. Exact expected records reject unknown keys and scalar substitutions such as true for 1. The common ceiling is 1 MiB per JSON file, depth 8, 64 object keys of at most 80 printable characters, 1,024 list elements, 256 printable characters per string, 128 per category, integer magnitude below 2^63 and finite floats. UTC timestamps carry microseconds and +00:00. Legacy development JSON is checked against its original byte pins before interpretation and retains its original encoding.

A bounded BytesIO limits the joblib writer. Uncompressed storage avoids a decompression step and makes byte accounting direct. The reader checks size before reading at most that size plus one sentinel byte. The three admitted snapshots can together approach 768 MiB, with additional memory needed for Python objects, arrays and temporary copies. These ceilings cannot bound arbitrary pickle execution or guarantee host memory availability. Keep candidate bundles private. The feature dictionary and fitted statistics may reveal training information. No raw rows, per-row labels, predictions, private paths or credentials belong in a manifest or result.

## Approval protocol and limitations

The research publisher cannot create an approval. The offline driver pauses after publication and retains the newly computed request digest and cohort digest in memory. A reviewer must verify the build origin, selections, hashes and provenance separately and provision the decision in a second process. The driver requires an explicit CHECK. It cannot resume by reading a candidate digest back as its sole authority.

Independent mode uses C:\Program Files\SentinelIDS-B19 on a stable local Windows installation. SYSTEM and Administrators own and control the trust tree. Only the named non-admin runtime identity receives read and execute. The adapter verifies allowed owners, a protected root DACL, allowed entries and access masks, distinct reviewer and runtime SIDs, a non-elevated process and the read-only decision file. An absent or inconclusive check stops admission. The host administrator must separately demonstrate effective denial of write, delete, replacement and ACL modification by the runtime, including parent directory permissions. The ACL check alone cannot establish all effective privileges or host provenance.

Fixture mode uses the explicitly selected local test root under the user's home, SentinelIDS-B19-fixture. A separate operator decision and read-only file exercise the byte contract. The same account can change permissions or replace the directory. This fixture provides no independent OS security evidence. No mode falls back to another. The production allowlist is empty and load_approved always fails closed. Future production requires an independently mounted read-only approved store and policy, a separate low-privilege runtime and real permission evidence. The UI receives no staging or research access.

The adapter verifies both the external decision and live request pin. It reconstructs each manifest against local expectations, including the actual environment, full parameter set, ordered feature origins and fitted width. All three snapshots must pass before the first joblib.load. The loader consumes those exact bytes through BytesIO and checks complete stream consumption. It checks pipeline, transformer, class and estimator identities, fitted selectors, categories, scaler state, feature dimensions and mapping, LR coefficients and iterations, DT structure and RF constituent settings, seeds and dimensions. No sibling package imports or automatic release promotion are involved.

Joblib uses pickle and may execute code. A SHA-256 comparison only establishes agreement with a reference. An attacker who controls the producer and approval path can provide a malicious matching pair. Post-load checks cannot undo code execution. Never admit downloaded, user-supplied or otherwise untrusted model bytes. The trusted checkout, approved dependencies, local host, stable ancestors and exclusive writer are assumptions. Paths reject links, junctions and reparse points, nonregular files, multiply linked files and unexpected inventory entries. Descriptor identity, size and modification time are compared across reads. This reduces substitution risk while preserving the exact verified snapshot. It cannot prevent a hostile privileged writer from racing parent traversal or compromising the process.

Exclusive writes are flushed, fsynced and read back. A closed temporary marker is linked without replacement on the same volume. A crash can leave partial members or an extra linked name. Inventory and link checks reject such leftovers. No guarantee of power-loss durability across directory operations is made. Retain failed directories and use fresh session IDs only after review.

## Evidence and acceptance

The synthetic tests in tests/unit/test_persistence.py cover positive parity and negative admission, including no-call assertions, interrupted writes, permission failures, the three ledger pins, warning handling and threshold crossings. These are component-level SEC-05 observations under SR-02. SEC-13 and the full set of 15 security acceptance tests remain open. No change to the 30 requirements, 52-block plan, C1–C4, EQ1–EQ4, literature corpus or report template follows. C2 gains a storage boundary. C3 and EQ1 retain their original evaluation design. EQ2 needs final measurements. EQ3 remains pending. C4 and EQ4 gain repeatable checks but still need an independent clean rerun and release work. C1 is unchanged.

Actual Windows verification and fixture-mode engineering parity completed; independent access-control evidence remains pending. The observed results are recorded below. The separate local instructions describe the checks. No experiment freeze, final refit, family winner, deployed release, SHAP computation, scoring engine or final test outcome is claimed.

## Actual Windows fixture verification

Validation date: 2026-12-14. Python 3.12.16, scikit-learn 1.10.0.

- Regression: 687 passed, one skipped, zero failures (163.54 s); warnings treated as errors.
- Symlink test skipped because the standard Windows account lacked symlink creation privilege; the NTFS junction case passed. No elevation was used.
- Pip check, compilation, Ruff and persistence preflight passed.
- All three prior complete development ledgers, the interrupted DT history and 14 historical reports were preserved.
- Fold 1 only: 140,274 fit rows, 193 transformed features; 100 unlabeled validation rows for parity.
- The separate review and local fixture decision succeeded; all three engineering pipelines reloaded successfully.
- Session: `8a3205bef2354d509e0d295a5a902539`.
- Request SHA-256: `6e8ffea5e32d80a8de5a9c19db67b8a52e1786a85f9e987e81c2b5f40e242e3e`.
- Fit positions SHA-256: `664e13674963307e678219ed82f0367f82a1e95cec1547fd53bd1bde959e24a1`.
- Result SHA-256: `13bb3b4d20f9e6d6f94672f712ce4bc02638b67f86bf4a3a9f428b54969dbed1`.

| Candidate | Joblib bytes | Fit (s) | Stage (s) | Parity check (s) | Decisions matched | Max absolute probability difference |
|---|---:|---:|---:|---:|---:|---:|
| LR02 | 18745 | 12.735066 | 0.298023 | 0.235233 | 100/100 | 0 |
| DT02 | 129699 | 11.634314 | 0.644777 | 0.053077 | 100/100 | 0 |
| RF03 | 41939024 | 132.036826 | 3.031447 | 0.298114 | 100/100 | 0 |

Combined admission took 0.949152 seconds. All three comparisons were exactly equal on the fixed sample.

The fixture decision used the same Windows identity in a separate process. No independent OS authorization or effective-access denial was demonstrated. SEC-13 remains open; production load_approved remains disabled. The skipped symlink case remains a coverage limitation. Component observations do not constitute completion of all 15 security acceptance tests.

The three private engineering artifacts are not final models or release artifacts. No official test access, final refit, experiment freeze, SHAP or independent benchmark performance is claimed. These timings are single-run engineering observations; approval waiting is excluded.
