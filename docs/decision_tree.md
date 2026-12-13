# SentinelIDS | Decision Tree development

**Block 17 · 14 December 2026 · development-v1**

**Evidence status.** Synthetic regression, Windows verification and actual training-only DT development completed. Observed results appear below. The operator's earlier six-constructor probe established API compatibility on synthetic inputs only. The prior [LR development record](logistic_regression.md) remains separate.

## Research question and design

How do a depth limit and training-fold class weights affect attack detection and false alarms on the same grouped validation rows? A single tree can represent interactions through successive splits. An unrestricted tree may produce small leaves that follow idiosyncratic observations. The design compares two capacity limits with unrestricted growth. Depth 12 provides a moderate limit and 24 a deeper alternative. Neither is presumed optimal. No result from LR or the official test influenced the grid. Equal candidate counts do not imply equal computational costs or equivalent searches.

| Declaration order | Maximum depth | Class weight |
|---|---:|---|
| DT01 | Unrestricted | None |
| DT02 | 12 | None |
| DT03 | 24 | None |
| DT04 | Unrestricted | balanced |
| DT05 | 12 | balanced |
| DT06 | 24 | balanced |

DT01 at threshold 0.5 is the reference. For balanced fits the classifier computes the weight of class k as the number of fit rows divided by twice the number of class-k fit rows. The majority attack class therefore receives less weight per observation than the minority normal class on the documented folds. Validation counts always give each row unit weight. There is no extra false-alarm constraint or adaptive grid expansion. A methodological revision requires explicit approval and separate versioned evidence, including unfavorable attempts.

### Reproduction contract

Run the fixed command `python -m sentinelids.research.cli develop-dt` from the trusted checkout with its `src` on the import path. Use the guarded Windows procedure for the first actual run. The command accepts no path, configuration or seed options. DT extends baseline `352d21e12ef8aadc7d3c5b8440cd553910991ffa`. The LR implementation retains its own origin at `d9894c12c661e930340cc67187819f07b6e3c253`. Each new design records the current research and core source hashes alongside the family baseline.

The version gate requires CPython 3.12.16 in the reference environment, NumPy 2.5.5, pandas 3.1.2, SciPy 1.18.1, scikit-learn 1.10.0, joblib 1.6.0 and threadpoolctl 3.8.0. The local API probe and signature gate cover all 14 keyword-only parameters of `DecisionTreeClassifier`. Each candidate sets every parameter explicitly. Registration checks the exact estimator, defaults, keys, values and types. Cloning and fitting must preserve the declared settings.

| Parameter | Constructor default | Effective value |
|---|---|---|
| criterion | gini | gini |
| splitter | best | best |
| max_depth | None | As declared above |
| min_samples_split | 2 | 2 |
| min_samples_leaf | 1 | 1 |
| min_weight_fraction_leaf | 0.0 | 0.0 |
| max_features | None | None |
| random_state | None | 42 |
| max_leaf_nodes | None | None |
| min_impurity_decrease | 0.0 | 0.0 |
| class_weight | None | As declared above |
| ccp_alpha | 0.0 | 0.0 |
| monotonic_cst | None | None |
| categorical_features | None | None |

Gini impurity is one minus the sum of squared class proportions. The best-split search uses weighted proportions for balanced fits. Seed 42 controls feature ordering and tie behavior during development. No release seed has been chosen. No extra pruning or leaf cap is imposed. Categorical encoding stays in the shared preprocessing step.

## Data boundary and leakage controls

Only `research.dataset.load_training_data(root)` reads the fixed training snapshot and its inventory. The CLI requires the following identities before fitting.

| Check | Required value |
|---|---|
| Training SHA-256 | `bec7dd5ec88dc2a0ccc7a07879d338395ed7421750f675fd0339e07dfe0648fa` |
| Schema 1.0 | 175,341 aligned rows × 42 predictors, 56,000 normal and 119,341 attack |
| Fingerprint inventory | 101,040 groups, 74,301 rows beyond first occurrences, 9,748 repeated groups, 229 conflicting-label groups |
| Split | StratifiedGroupKFold, five folds, shuffle enabled, random state 42 |
| Membership SHA-256 | `a9fdd4a21282b839936524f6483a6bcf6fef970e3bb23169c7ed71bd89c5c171` |

The [preprocessing record](preprocessing.md) defines canonical decimal and original categorical identities before float conversion. No identifier, attack category or label enters the ordered predictors or fingerprint. The common fold builder, summary audit and evaluator require aligned labels, both classes on both sides, disjoint groups, complementary ordered positions and once-only validation coverage. Membership hashes one big-endian unsigned 64-bit fold number per source row. Failure stops the run without a seed retry.

Each candidate and fold gets a fresh `build_model_pipeline("dt", classifier)` with a cloned estimator. The 39 numerical columns retain original units. OneHotEncoder learns only the training fold's proto, service and state vocabularies. A valid unseen value produces an all-zero group. The checked feature mapping must match fitted width. Canonical sparse CSR float64 is the pipeline boundary. The transformer rejects overflow on possible internal float32 conversion. Finite conversion can still lose precision. No whole-partition densification, imputation, clipping, feature selection, resampling, deduplication or label correction is introduced. Validation transforms use the fitted pipeline, with an in-memory joblib hash comparison before and after prediction.

## Measurements and provisional choice

Six configurations × five folds require 30 independent fits in declaration order. Each successful fit supplies a single validation `predict_proba` call for all five thresholds. The unique integer class 1 column supplies attack scores. The two columns must represent classes 0 and 1, match the row count, be finite in [0, 1] and sum to one within absolute tolerance 1e-12. A score equal to or above **0.3, 0.4, 0.5, 0.6 or 0.7** predicts attack at that cut. Scores remain unrounded. Weighted leaf proportions can be discrete, including 0 and 1. Different cuts can yield identical decisions. All 150 fold measurements and 30 comparisons remain visible. No calibration is claimed.

For each candidate and cut, the shared selector sums the four confusion counts over the five held-out subsets. With attack positive, pooled measures use the following definitions.

| Measure | Formula |
|---|---|
| Accuracy | (TP + TN) / (TP + TN + FP + FN) |
| Precision | TP / (TP + FP) |
| Recall | TP / (TP + FN) |
| F1 | 2TP / (2TP + FP + FN) |
| FPR | FP / (FP + TN) |
| FNR | FN / (FN + TP) |

ROC-AUC uses the original scores once per validation fold. No pooled AUC is calculated. Fold statistics report the number of defined values, arithmetic mean and sample standard deviation using denominator n−1. Zero denominators and single-class AUC carry reasons. A single-class fold fails development admission. With zero defined folds both summaries are unavailable, and with one only the mean is defined. JSON uses null and CSV uses a blank with a reason.

Rank by higher pooled attack F1, lower FPR, higher recall, smaller distance to 0.5, earlier candidate ID and finally lower threshold. Exact rational comparisons preserve ties. No tie is broken by tree size or runtime. Only the complete family receives a provisional choice.

### Diagnostics, runtime and failure handling

Successful DT attempts add a `tree` object with integer `node_count`, `max_depth` and `n_leaves`. Fitted attributes must agree with `get_depth()` and `get_n_leaves()`. For L leaves and depth h, require 1 ≤ L ≤ training rows, nodes = 2L − 1, h + 1 ≤ L ≤ 2^h and the declared depth cap. A single root has depth zero. Invalid structure fails the attempt at stage `tree`. DT has null iterations with reason `not_applicable` and no optimizer convergence requirement. The LR record retains its original fields and budget rules.

The evaluator admits one fit at a time and verifies one thread per supported numerical pool. Pipeline fit seconds include preprocessing. Validation prediction seconds include transformation. Slicing, state and structure checks, metric calculation and output writes fall outside those timers. Throughput divides validation rows by positive prediction seconds. Zero duration gives an explicit reason. The CLI reports elapsed wall time separately. No warm-up, peak RSS, release size, explanation overhead or final latency estimate is inferred.

The private, ignored directory `benchmarks/work/development/<uuid>/` contains 33 payloads on success. These are `design.json`, 30 candidate-fold JSON files, `metrics.csv` and `summary.json`. The manifest hashes each payload. The last marker `COMPLETE` contains the manifest digest. Readback checks the member set, hashes and regular single-link files. The trusted checkout must remain stable and support exclusive hard links. Checksums alone cannot authenticate an author.

Every warning occurrence uses safe category text. Failed attempts retain safe stage codes without private values. Independent fits may continue. Any incomplete, duplicate, failed or inconsistent evidence prevents a usable selection. Retain partial directories and `failure.json` when available. Never resume or overwrite. Review a failed publication even if a summary exists. The ledger excludes raw rows, individual labels, fold indices, group IDs, scores per row, split rules, tree arrays and serialized estimators.

## Interpretation and academic scope

Selection and estimation use the same folds, so selected metrics are optimistic. Overlapping fit subsets limit interpretation of fold dispersion. Exact grouping cannot rule out related events. Earlier integrity inspection found **1,302 shared distinct vectors and 8,541 overlapping official test records**. These remain a limitation. Development never reads test bytes, labels or overlap identities. Complete pipelines differ in numerical scaling. Observed differences cannot isolate classifier effects or establish operational generalization.

| Link | Contribution of this block and remaining evidence |
|---|---|
| C1 | Preserve the R01–R29 synthesis. R04 has conflicting component FPR descriptions. R17 reports generic AUC. R18 has validation-linked estimates with uncertain partition attribution. No new source verification or independent replication. |
| C2 | The DT pipeline supports later integration. UI, release and explanation acceptance remain open. |
| C3, EQ1 and EQ2 | Shared memberships, metrics, tree sizes and timing boundaries prepare a controlled comparison. Actual development validation completed; the frozen benchmark remains a separate gate. |
| EQ3 | Reserved for approved RF explanations and overhead checks. Tree structure counts cannot answer it. |
| C4 and EQ4 | Pinned code, tests and checksums support reproducibility. Independent reproduction, Docker, release and DOI remain unverified. |

Retain the chapter's X.1 architecture panels, X.2 results figure and Table X.6 benchmark allocation. Preserve the ADRs, PP-01–PP-110, 30 requirements and SEC-01–SEC-15. No security acceptance, full-training refit, cross-family winner, freeze, final test, model publication or later block is claimed. Actual aggregate evidence is recorded below following Windows verification.

## Actual Windows development results

Validation date: 2026-12-14.

- Python: 3.12.16.
- Scikit-learn: 1.10.0.
- Regression: 490 passed with warnings treated as errors.
- Pytest duration: 89.10 seconds.
- Pip check, compilation and Ruff: passed.
- Actual development fits: 30/30 successful.
- Threshold measurements: 150.
- Candidate-threshold comparisons: 30.
- Total successful CLI duration: 444.048 seconds.
- Completed run ID: `05461b055bbf4e01b2ca33d9ea8ede8b`.
- Manifest SHA-256: `fa9ec5f68f9c66f15baa249118441cd1fb0ec61422d2625a73394c447aabf194`.
- The interrupted first run was retained and excluded from complete-run results.
- The official test partition was not used.

### Candidate timing and tree diagnostics

| Candidate | Fits | Fit seconds | Prediction seconds | Nodes range | Depth range | Leaves range |
|---|---:|---:|---:|---:|---:|---:|
| DT01 | 5/5 | 82.770 | 1.514 | 9137-9293 | 37-44 | 4569-4647 |
| DT02 | 5/5 | 30.651 | 1.544 | 799-993 | 12-12 | 400-497 |
| DT03 | 5/5 | 72.167 | 1.532 | 7053-7535 | 24-24 | 3527-3768 |
| DT04 | 5/5 | 82.404 | 1.509 | 9691-10099 | 45-51 | 4846-5050 |
| DT05 | 5/5 | 33.773 | 1.729 | 979-1019 | 12-12 | 490-510 |
| DT06 | 5/5 | 67.907 | 1.546 | 6285-7705 | 24-24 | 3143-3853 |

### Provisional selection

DT02: max_depth=12, class_weight=None, threshold=0.4.

| Metric | Observed value |
|---|---:|
| FN | 1941 |
| FP | 7539 |
| TN | 48461 |
| TP | 117400 |
| accuracy | 0.9459339230 |
| f1 | 0.9611920747 |
| fnr | 0.0162643182 |
| fpr | 0.1346250000 |
| precision | 0.9396585534 |
| recall | 0.9837356818 |
| Mean fold ROC-AUC | 0.9862410005 |
| ROC-AUC sample SD | 0.0011725556 |

### Preliminary LR comparison

Compared with the provisional LR02 result on the same grouped memberships,
DT02 achieved higher pooled attack F1 and lower FPR, but slightly lower recall.
DT02 produced 2,186 fewer false-positive decisions and 479 additional false negatives.
These are development observations, not independent test estimates.
Selection on the same validation folds remains optimistic.
The recorded timings are exploratory single-run observations.
No cross-family winner, final refit, release artifact or experiment freeze is claimed.
