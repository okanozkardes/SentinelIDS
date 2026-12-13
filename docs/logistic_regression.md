# SentinelIDS | Logistic Regression development

**Block 16 · 13 December 2026 · development-v1**
Baseline `d9894c12c661e930340cc67187819f07b6e3c253` plus this overlay. The archive identifies the baseline. No local repository history was supplied. The implementation has synthetic evidence. **Windows verification and actual training-only development completed.** Section 6 records the observed provisional candidate.

## 1. Scope and input

The only research composition command for these changes is `python -m sentinelids.research.cli develop-lr`. Use the local archived procedure `block16_local_verification_instructions.md`. The command takes no configuration or path overrides. It requires the checkout containing the imported CLI as its working directory. The trusted operator keeps that directory stable and private during execution.

The CLI calls only `research.dataset.load_training_data(root)`. The approved loader matches the training inventory entry and parses one verified snapshot. The CLI additionally requires the identities below. The fold builder and summary audit enforce schema, target alignment, both classes on both sides, full complementary unique rows, no crossing groups and once-only validation coverage. The evaluator rechecks membership and ascending source positions before fitting.

| Required input | Value |
|---|---|
| Prepared training SHA-256 | `bec7dd5ec88dc2a0ccc7a07879d338395ed7421750f675fd0339e07dfe0648fa` |
| Schema 1.0 | 175,341 rows, 42 ordered predictors, 56,000 normal and 119,341 attack |
| Grouped split | StratifiedGroupKFold, five folds, shuffle enabled, development seed 42 |
| Membership SHA-256 | `a9fdd4a21282b839936524f6483a6bcf6fef970e3bb23169c7ed71bd89c5c171` |

The [Block 15 record](preprocessing.md) documents 101,040 exact groups, 74,301 rows beyond first occurrences, 9,748 repeated groups and 229 conflicting groups. All remain in place. Identities derive from the original predictor strings and canonical decimals before conversion. Exact agreement cannot establish event identity. Historical integrity inspection found 1,302 distinct shared vectors and 8,541 overlapping test rows. This limits interpretation even with grouped training folds. No overlap identities, official test bytes or labels participate here. Earlier full-training transformer checks did not train an actual classifier.

## 2. Predeclared LR design

The unweighted unit-strength model at 0.5 is the baseline. The grid compares one decade on either side of that strength, with and without inverse-frequency class weighting. The estimator computes balanced weights from each fit subset only. No additional false-alarm constraint applies.

| ID | alpha | class_weight |
|---|---:|---|
| LR01 | 1.0 | None |
| LR02 | 0.1 | None |
| LR03 | 10.0 | None |
| LR04 | 1.0 | balanced |
| LR05 | 0.1 | balanced |
| LR06 | 10.0 | balanced |

The operator's local API probe and pinned 1.10.0 constructor establish positive alpha, default `l1_ratio=0.0` and pure L2 with `solver="lbfgs"`. The code passes `fit_intercept=True`, `max_iter=2000`, `tol=1e-4`, `warm_start=False`, `random_state=42`. L-BFGS does not use that seed for stochastic shuffling. Neither seed establishes the release seed. The API gate checks keyword-only defaults, the full effective parameter set, estimator type and numerical package versions. Deprecated C, dual and intercept_scaling retain their sentinel defaults. No penalty argument or legacy runtime branch is used. The previous synthetic C=0.3 fixture now uses alpha=1/0.3, preserving assertions. An independent synthetic optimality test checks the L2 coefficient on a symmetric sparse example.

For each candidate and fold, `build_model_pipeline` constructs fresh `preprocessor` and cloned `classifier` steps. Training labels supply supervision only. The 39 numerical columns use training-fold standardization for LR. The three categorical columns use full fold-local one-hot vocabularies with unknown groups mapped to zero. The existing transformer checks ordered inputs, canonical finite CSR float64 and the feature map. No id, attack category or label enters predictors. No imputation, clipping, deduplication, feature selection, sampling or repairs occur. State hashes before and after prediction check for mutation in memory. The hashes are never published as model artifacts.

`protocol.Development` and `Candidate` hold immutable ordered declarations. A code-owned `training.Registration` binds a declaration to an estimator factory. The shared evaluator accepts the audited fold tuple and expected membership digest. A later family can reuse the evaluator, class-axis checks, metric calculations, aggregate writer and selector with its own declaration and estimator checks. Tree profiles retain native numerical units. There is no new tree grid, training command or cross-family selection. Existing synthetic pipeline regression covers all three factory profiles.

## 3. Evidence and decision

Six candidates × five folds give 30 independent fit attempts in sequence. Each successful attempt calls pipeline predict_proba once. Fitted integer classes must be exactly 0 and 1 in either order. The two finite probabilities must be in [0,1] and sum to one within absolute tolerance 1e-12. The column for 1 supplies every decision. An unrounded score at or above 0.3, 0.4, 0.5, 0.6 or 0.7 indicates attack at that threshold. No calibration is claimed.

Shared metrics require equal-length positional arrays or paired Series with identical ordered, unique, nonmissing keys. Targets are integer 0/1. For each threshold the four counts determine accuracy, attack precision, recall, F1, FPR and FNR under the [architecture definitions](architecture.md). A zero denominator gives a null with a reason. Fold ROC-AUC uses both classes and the original scores, calculated once per batch. Single-class AUC is undefined in the shared API and such folds fail development admission.

Summing each confusion cell over held-out rows gives pooled metrics. There is no pooled AUC. Unweighted fold means and sample standard deviations use defined values only and report their number. Zero defined folds leave both statistics unavailable. One defined fold leaves sample dispersion unavailable. The five folds share training observations. Their dispersion describes this split and cannot establish independent network variation.

Rank all 30 candidate/threshold pairs by higher pooled attack F1, lower FPR, higher recall, smaller distance to 0.5, earlier declared ID, then lower threshold. Integer fractions and decimal threshold distances determine exact ties. Selection on these same folds is optimistic. No final performance inference, winner across families, seed search, repeated final benchmark, full refit or protocol freeze follows.

## 4. Resources, failure and local records

The evaluator limits supported numerical libraries to one thread with threadpoolctl and checks the reported pools. The existing preprocessor uses one worker. Only one candidate/fold pipeline is active at a time. No full dense conversion is requested. Fit seconds cover pipeline fit including preprocessing. Validation seconds cover pipeline predict_proba including transformation. Slicing, metadata checks, state hashes, metrics and disk writes fall outside those timers. Throughput is validation rows divided by positive validation seconds on successful attempts. There is no warm-up. The CLI also reports total wall duration with a monotonic clock. These observations are exploratory. Peak RSS, serialized size, warm benchmark latency and SHAP cost are unmeasured.

Each run reserves a fresh private `benchmarks/work/development/<uuid>/` directory. Existing or linked output directories at the run ID are refused. Files are staged, flushed, checked and linked exclusively on a local filesystem supporting hard links. No resume, replacement or public index is provided. Host stability and trusted parent directories are assumptions. Checksums detect changes relative to the recorded bytes and do not authenticate their author.

| Member | Meaning |
|---|---|
| design.json | Split identities, aggregate folds, effective constructors, order, seeds, scope, code hashes and versions |
| LRxx-foldN.json | One attempt, parameter set, durations, throughput, iterations, convergence, warnings, status and threshold measures |
| metrics.csv | 150 rows on success. Undefined values are empty with reasons in the undefined column |
| summary.json | All 30 comparisons, fold statistics and provisional choice |
| manifest.json and COMPLETE | SHA-256 by member, then manifest SHA-256 in the last marker |
| failure.json | Stage and completed attempt inventory on handled failure when storage allows |

JSON excludes nonfinite numbers. Missing measurements carry reasons. A null class weight means unweighted. Warning occurrences use safe category-specific text to avoid interpolated records or secrets. A convergence warning or iteration count reaching 2,000 fails that fit. Construction, fit, state, probability and metric failures retain safe stage codes. Independent attempts continue without retries. Invalid inputs, changed membership, resource policy failure or storage failures stop dependent work. A missing, duplicate, failed or inconsistent attempt blocks selection. Abrupt termination or unavailable storage may leave only partial files. Treat every directory without a verified completion marker as incomplete. Retain failures for review before any authorized revision.

## 5. Academic status and pending evidence

This work contributes development machinery for C2–C4 and future EQ1, EQ2 and EQ4 evidence. C1 and the R01–R29 catalogue remain unchanged. EQ3 awaits approved RF explanations. Preserve the chapter's X.1 architecture panels and X.2 results figure allocation. Reserve Table X.6 for actual benchmark results. Keep R04's conflicting component FPR descriptions explicit, R17's generic AUC distinct from ROC-AUC and R18's validation-linked estimates separate from independent test evidence. No new literature verification or copying of published scores into local results is claimed.

Local archived Work report `block16_work_validation_report.md` records synthetic checks only. The operator evidence is recorded in Section 6 and the verified private run ledger. Keep local results private until reviewed. The 30 requirements, SEC-01–SEC-15, ADRs, PP-01–PP-110 and subsequent roadmap gates remain intact. No project closure, security acceptance or release follows from these unit tests.

## 6. Actual Windows development results

Validation date: 2026-12-13.

- Python: 3.12.16.
- Scikit-learn: 1.10.0.
- Windows regression: 423 passed, zero failures and warnings.
- Pytest duration: 60.88 seconds.
- Pip check, compilation and Ruff: passed.
- Development fits: 30/30 successful.
- Threshold measurements: 150.
- Candidate-threshold comparisons: 30.
- Total development CLI duration: 241.540 seconds.
- Local run ID: `c3f51e53dcbc49dd938c1129df1a3def`.
- Verified result manifest SHA-256: `eb369ec3a2b30c8e2c29a42f8a257153137c2625d4ae803c7d3ecd663e4a7121`.
- Official test partition: not used in this development run.

### Candidate timing observations

| Candidate | Successful fits | Fit seconds | Prediction seconds |
|---|---:|---:|---:|
| LR01 | 5/5 | 27.316 | 1.522 |
| LR02 | 5/5 | 37.229 | 1.464 |
| LR03 | 5/5 | 18.102 | 1.512 |
| LR04 | 5/5 | 30.364 | 1.493 |
| LR05 | 5/5 | 39.243 | 1.447 |
| LR06 | 5/5 | 20.025 | 1.564 |

### Provisional selection

LR02: alpha=0.1, class_weight=None, threshold=0.5.

| Metric | Observed value |
|---|---:|
| FN | 1462 |
| FP | 9725 |
| TN | 46275 |
| TP | 117879 |
| accuracy | 0.9361986073 |
| f1 | 0.9546984146 |
| fnr | 0.0122506096 |
| fpr | 0.1736607143 |
| precision | 0.9237876556 |
| recall | 0.9877493904 |
| Mean fold ROC-AUC | 0.9843724704 |
| ROC-AUC sample SD | 0.0004789092 |

These results originate from grouped training-partition validation.
Selection on the same folds is optimistic and does not establish independent test performance.
The observed false-positive rate remains an important comparison criterion.
Timings are exploratory single-run measurements, not final benchmark estimates.
No final refit, release model, cross-family winner or experiment freeze is claimed.
All aggregate evidence remains in the verified private run ledger.
