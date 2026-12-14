# SentinelIDS | Random Forest development

**Block 18 · 14 December 2026 · development-v1**

**Evidence status.** The six configurations were specified before RF evaluation. Synthetic tests exercise the workflow. Windows regression and actual training-only RF development completed; observed results are recorded below. The earlier [Logistic Regression](logistic_regression.md) and [Decision Tree](decision_tree.md) observations remain separate training-validation records.

## Question and planned comparisons

How do tree count, depth and class weighting affect attack F1, missed attacks, false alarms and computational cost on the common grouped folds? A forest averages the class probabilities of randomized trees. Bootstrap draws and feature sampling introduce diversity. Increasing the tree count may stabilize the average at additional cost. Deeper trees can learn interactions in smaller regions and may follow idiosyncrasies of the fit data. These are motivations for the contrasts. No direction of improvement is assumed.

| ID | Trees | Maximum depth | Class weight |
|---|---:|---:|---|
| RF01 | 25 | 12 | None |
| RF02 | 50 | 12 | None |
| RF03 | 50 | 24 | None |
| RF04 | 25 | 12 | balanced |
| RF05 | 50 | 12 | balanced |
| RF06 | 50 | 24 | balanced |

**Reference** is RF01 at 0.5. At each fixed weight and threshold, compare 25 against 50 trees at depth 12 and depths 12 against 24 at 50 trees. For weighting, compare RF01 with RF04, RF02 with RF05 and RF03 with RF06. The missing 25-tree depth-24 cell prevents a full factorial interpretation. The 7.24 GiB reference laptop motivates the bounded design. Neither optimality nor equal search effort across model families follows from the candidate count.

The estimator receives every original fit row. With `balanced`, the weight of class k is N/(2 Nₖ) from that fit fold. In the pinned implementation, weights influence internal bootstrap draws. This differs from recomputing weights per bootstrap sample with `balanced_subsample`. There is no external resampling and no validation weighting. No out-of-bag selection, calibration, adaptive expansion, pruning search or seed retry is allowed.

## Reproduction contract

The fixed command is `python -m sentinelids.research.cli develop-rf`. Use the guarded local procedure for the first Windows run. Only the checkout root is accepted. There are no configuration or path switches. The RF origin is `0b0ab84a8dde622bad0749c0efc6ee11075e91df`. The design records the family origin, actual research and core source digests, host information and package versions. Windows acceptance requires Python 3.12.16, NumPy 2.5.5, pandas 3.1.2, SciPy 1.18.1, scikit-learn 1.10.0, joblib 1.6.0 and threadpoolctl 3.8.0.

The registration checks the exact factory, estimator class, complete constructor signature, scalar types and effective settings against the operator's synthetic probe. Only `n_estimators` accepts positional input. All settings are explicitly supplied by name. Cloning and fitting must preserve them.

| Parameter | Constructor default | Development value |
|---|---|---|
| n_estimators | 100 | 25 or 50 |
| criterion | gini | gini |
| max_depth | None | 12 or 24 |
| min_samples_split | 2 | 2 |
| min_samples_leaf | 1 | 1 |
| min_weight_fraction_leaf | 0.0 | 0.0 |
| max_features | sqrt | sqrt |
| max_leaf_nodes | None | None |
| min_impurity_decrease | 0.0 | 0.0 |
| bootstrap | True | True |
| oob_score | False | False |
| n_jobs | None | 1 |
| random_state | None | 42 |
| verbose | 0 | 0 |
| warm_start | False | False |
| class_weight | None | None or balanced |
| ccp_alpha | 0.0 | 0.0 |
| max_samples | None | None |
| monotonic_cst | None | None |
| categorical_features | None | None |

Gini impurity is one minus the sum of squared class proportions. The square-root feature setting refers to transformed columns considered at a split. It leaves all predictors available to the forest. The development seed controls estimator randomness. A release seed remains undecided.

## Data and leakage controls

The only real data route is `research.dataset.load_training_data(root)` on the operator's Windows checkout. It reads the inventory and a single training snapshot. The CLI gates the following identities before fitting.

| Identity | Required value |
|---|---|
| Training SHA-256 | `bec7dd5ec88dc2a0ccc7a07879d338395ed7421750f675fd0339e07dfe0648fa` |
| Schema 1.0 | 175,341 rows × 42 ordered predictors, 56,000 normal and 119,341 attack |
| Exact predictors | 101,040 groups, 74,301 rows beyond first occurrences, 9,748 repeated groups and 229 conflicting groups |
| Grouped split | StratifiedGroupKFold, 5 folds, shuffle enabled, seed 42 |
| Membership SHA-256 | `a9fdd4a21282b839936524f6483a6bcf6fef970e3bb23169c7ed71bd89c5c171` |

The [preprocessing policy](preprocessing.md) defines the fingerprint before conversion to floating point. It excludes `id`, `attack_cat` and `label` from grouping and predictors. All observed multiplicities and labels remain. Exact groups stay together even where labels conflict. The audit requires both classes on both sides, ordered and complementary positions, no group crossing and once-only validation coverage. The membership digest covers one big-endian unsigned 64-bit validation fold ID per row in source order.

Each attempt calls `build_model_pipeline("rf", classifier)` with a fresh preprocessor and cloned classifier. The 39 numeric inputs retain their units. One-hot encoding learns only fit-fold values of proto, service and state. An unseen valid category gives an all-zero group. The fitted mapping must match the forest and constituent tree widths. The boundary is canonical, finite CSR float64. Internal tree conversion can lose precision even after float32 overflow checks. No partition-wide dense conversion, imputation, clipping, deduplication, feature selection or label repair occurs. The in-memory joblib hash of the fitted pipeline must remain unchanged across validation inference.

## Measures and decision rule

Six candidates × five folds give 30 independent fits and 1,250 fitted trees over the entire run. Each successful fit calls pipeline `predict_proba` once. The fitted integer class axis identifies attack class 1. Both columns must be finite, in [0, 1] and sum to one within absolute tolerance 1e−12. At each of **0.3, 0.4, 0.5, 0.6 and 0.7**, a score at or above the cut predicts attack. Values remain unrounded. The 150 measurements yield 30 candidate–threshold comparisons. Equal decisions at multiple cuts are possible.

Sum TP, TN, FP and FN across the five held-out subsets for each comparison. Each validation row contributes one decision at each cut.

| Pooled measure | Definition |
|---|---|
| Accuracy | (TP + TN) / (TP + TN + FP + FN) |
| Precision | TP / (TP + FP) |
| Recall | TP / (TP + FN) |
| Attack F1 | 2TP / (2TP + FP + FN) |
| False-positive rate | FP / (FP + TN) |
| False-negative rate | FN / (FN + TP) |

ROC-AUC uses continuous scores within each fold. Report the arithmetic mean and sample SD with denominator m−1 over m defined folds. There is no pooled AUC. The same fold summaries accompany the six threshold measures. Undefined ratios use `zero_denominator`, with JSON null or a blank CSV value. Single-class AUC has a reason in shared metrics and a single-class partition fails admission. Zero defined folds give neither mean nor SD. One gives only the mean.

Use the existing exact ranking in order of higher pooled F1, lower FPR, higher recall, smaller distance to 0.5, earlier candidate ID and lower threshold. Only complete evidence permits a provisional within-RF selection. Report every comparison and inspect the changes in FP and FN alongside F1. No new false-alarm constraint or runtime tie-break applies.

## Structural checks and resources

A successful RF record alone carries `forest`. It gives `n_estimators` and integer minimum, maximum and total for nodes, depth and leaves across the fitted trees. Depth is the greatest number of edges from root to leaf per tree. Total depth sums these maxima. A tree with a single node has depth zero. Iterations and convergence checks are inapplicable.

The evaluator checks distinct fitted classifier objects, exact count and agreement of tree attributes with the depth and leaf accessors. For L leaves, depth h and N fit rows, require 1 ≤ L ≤ N, 2L − 1 nodes, h + 1 ≤ L ≤ 2ʰ and h within the candidate cap. These checks precede aggregation. The ledger and selector recheck counts, integer types, attainable extrema, sums and the full binary relation across the forest. After accounting for extremes, a bounded calculation checks how many leaves the remaining depth sum can support. No tree arrays, paths, per-tree records, fitted models, row scores, group identifiers or private exception text enter the ledger.

Execution is sequential with one estimator job and one thread per supported numerical pool. Each attempt relinquishes its fitted pipeline before the next. Fit seconds include preprocessing and classifier fitting. Prediction seconds include validation transformation and prediction. Neither includes slicing, structural checks, hashing, metrics or storage. Throughput is validation rows divided by positive prediction seconds, otherwise unavailable with a reason. The CLI reports separate elapsed wall time. These exploratory measurements have no warm-up and establish neither peak RSS nor final throughput, model size or explanation cost.

Each run reserves an exclusive private `benchmarks/work/development/<uuid>/` directory under a trusted, stable checkout supporting hard links. Its 33 payloads comprise the design, 30 ordered candidate-fold records, metrics CSV and summary. The SHA-256 manifest covers payloads. The last marker `COMPLETE` contains its digest. Checksums alone cannot establish authorship. Every warning occurrence is recorded with safe text. Failures retain the stage, including `forest` for structural failures. Independent attempts may continue, with no automatic retry. No failed attempt publishes measures or forest metadata. Missing, altered or failed evidence blocks acceptance. Preserve partial directories and any failure records. Never resume, overwrite or reduce the grid after seeing results.

## Interpretation and academic scope

Selection and estimation reuse the same validation folds, which can favor the selected result. Fit subsets overlap, so fold SD describes variation across these folds. Exact grouping cannot eliminate every dependency between flows. Prior inspection found 1,302 distinct vectors shared with the official test and 8,541 overlapping test rows. Their identities remain unused. No official test input or final model evaluation belongs to this step.

| Link | Evidence boundary |
|---|---|
| C1 | Preserve R01–R29. R04 (2019) Table 4 gives 5.1% component FPR while the prose gives 5.8%. R17 (2024) gives generic AUC. R18 has uncertain validation versus test attribution. No leakage finding or new literature verification follows. |
| C2 and EQ3 | Feature alignment supports later RF explanation work. No SHAP, application, additivity or usability evidence is claimed. |
| C3, EQ1 and EQ2 | Common validation rows, metrics, timings and structural counts support later comparisons. Scaling differs across pipelines. Development cannot establish operational performance, causal classifier effects or a cross-family winner. |
| C4 and EQ4 | Fixed settings, checksums, versions and tests permit an audit. Reproduction, publication and archival acceptance remain separate. |

The 52-block plan, ADRs, PP-01–110, 30 requirements, SEC-01–15 and chapter conventions remain in force. The local verification report and procedure are private working documents. Actual results require operator review before documentation or Git closure. No protocol freeze, final refit, release or test scoring is authorized here.

## Actual Windows development results

Validation date: 2026-12-14.

- Python 3.12.16; scikit-learn 1.10.0; all dependency pins verified.
- Regression: 577 passed in 121.03 seconds with warnings treated as errors. Pip check, compilation and Ruff passed.
- Development: 30/30 successful fits, no fit warnings; 1,250 trees; 150 threshold measurements; 30 comparisons.
- Total CLI wall time: 1,184.434 seconds (one exploratory run).
- Completed run ID: `f85c8574740947278961453eda19efd1`.
- Manifest SHA-256: `477e00e0b1ec725db619a72f638e64e560f9c511e0bab342f60807fb298229f5`.
- Earlier complete LR/DT ledgers, interrupted DT evidence and prior report inventories were verified unchanged.
- Official test partition was not used. No fitted model was published.

### Candidate timing and structural diagnostics

| Candidate | Fits | Fit s | Prediction s | Trees | Nodes min/max/total | Depth min/max/total | Leaves min/max/total |
|---|---:|---:|---:|---:|---|---|---|
| RF01 | 5/5 | 65.493 | 2.659 | 125 | 273/1209/87439 | 12/12/1500 | 137/605/43782 |
| RF02 | 5/5 | 117.531 | 2.995 | 250 | 273/1209/177458 | 12/12/3000 | 137/605/88854 |
| RF03 | 5/5 | 378.347 | 3.605 | 250 | 4189/9877/1858044 | 24/24/6000 | 2095/4939/929147 |
| RF04 | 5/5 | 50.036 | 2.142 | 125 | 387/1375/94133 | 12/12/1500 | 194/688/47129 |
| RF05 | 5/5 | 102.881 | 2.818 | 250 | 363/1375/191990 | 12/12/3000 | 182/688/96120 |
| RF06 | 5/5 | 384.030 | 3.374 | 250 | 4505/9593/1873648 | 24/24/6000 | 2253/4797/936949 |

### All candidate-threshold comparisons

Pooled confusion counts and ratios; AUC is the mean of five fold AUCs. Unrounded values remain in the private ledger.

| Candidate | Cut | TP | TN | FP | FN | Accuracy | Precision | Recall | F1 | FPR | FNR | Mean AUC | AUC SD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| RF01 | 0.3 | 119321 | 44603 | 11397 | 20 | 0.93488688 | 0.91281231 | 0.99983241 | 0.95434278 | 0.20351786 | 0.00016759 | 0.99062266 | 0.00035759 |
| RF01 | 0.4 | 119249 | 44997 | 11003 | 92 | 0.93672330 | 0.91552529 | 0.99922910 | 0.95554763 | 0.19648214 | 0.00077090 | 0.99062266 | 0.00035759 |
| RF01 | 0.5 | 118114 | 47563 | 8437 | 1227 | 0.94488454 | 0.93333123 | 0.98971854 | 0.96069819 | 0.15066071 | 0.01028146 | 0.99062266 | 0.00035759 |
| RF01 | 0.6 | 114770 | 51172 | 4828 | 4571 | 0.94639588 | 0.95963143 | 0.96169799 | 0.96066360 | 0.08621429 | 0.03830201 | 0.99062266 | 0.00035759 |
| RF01 | 0.7 | 111934 | 53029 | 2971 | 7407 | 0.94081247 | 0.97414386 | 0.93793416 | 0.95569615 | 0.05305357 | 0.06206584 | 0.99062266 | 0.00035759 |
| RF02 | 0.3 | 119323 | 44622 | 11378 | 18 | 0.93500664 | 0.91294634 | 0.99984917 | 0.95442366 | 0.20317857 | 0.00015083 | 0.99084635 | 0.00023643 |
| RF02 | 0.4 | 119250 | 45054 | 10946 | 91 | 0.93705408 | 0.91592676 | 0.99923748 | 0.95577009 | 0.19546429 | 0.00076252 | 0.99084635 | 0.00023643 |
| RF02 | 0.5 | 118125 | 47534 | 8466 | 1216 | 0.94478188 | 0.93312321 | 0.98981071 | 0.96063139 | 0.15117857 | 0.01018929 | 0.99084635 | 0.00023643 |
| RF02 | 0.6 | 114770 | 51258 | 4742 | 4571 | 0.94688635 | 0.96032198 | 0.96169799 | 0.96100949 | 0.08467857 | 0.03830201 | 0.99084635 | 0.00023643 |
| RF02 | 0.7 | 111832 | 53132 | 2868 | 7509 | 0.94081818 | 0.97499564 | 0.93707946 | 0.95566161 | 0.05121429 | 0.06292054 | 0.99084635 | 0.00023643 |
| RF03 | 0.3 | 118886 | 46693 | 9307 | 455 | 0.94432563 | 0.92739853 | 0.99618740 | 0.96056299 | 0.16619643 | 0.00381260 | 0.99248539 | 0.00027876 |
| RF03 | 0.4 | 118108 | 48602 | 7398 | 1233 | 0.95077592 | 0.94105461 | 0.98966826 | 0.96474941 | 0.13210714 | 0.01033174 | 0.99248539 | 0.00027876 |
| RF03 | 0.5 | 116638 | 50606 | 5394 | 2703 | 0.95382141 | 0.95579848 | 0.97735062 | 0.96645441 | 0.09632143 | 0.02264938 | 0.99248539 | 0.00027876 |
| RF03 | 0.6 | 114469 | 52481 | 3519 | 4872 | 0.95214468 | 0.97017493 | 0.95917581 | 0.96464402 | 0.06283929 | 0.04082419 | 0.99248539 | 0.00027876 |
| RF03 | 0.7 | 111784 | 53798 | 2202 | 7557 | 0.94434274 | 0.98068184 | 0.93667725 | 0.95817458 | 0.03932143 | 0.06332275 | 0.99248539 | 0.00027876 |
| RF04 | 0.3 | 118868 | 45979 | 10021 | 473 | 0.94015091 | 0.92225093 | 0.99603657 | 0.95772469 | 0.17894643 | 0.00396343 | 0.99076477 | 0.00027813 |
| RF04 | 0.4 | 115457 | 50682 | 5318 | 3884 | 0.94751941 | 0.95596771 | 0.96745460 | 0.96167686 | 0.09496429 | 0.03254540 | 0.99076477 | 0.00027813 |
| RF04 | 0.5 | 112493 | 52783 | 3217 | 6848 | 0.94259757 | 0.97219774 | 0.94261821 | 0.95717951 | 0.05744643 | 0.05738179 | 0.99076477 | 0.00027813 |
| RF04 | 0.6 | 109839 | 53815 | 2185 | 9502 | 0.93334702 | 0.98049525 | 0.92037942 | 0.94948674 | 0.03901786 | 0.07962058 | 0.99076477 | 0.00027813 |
| RF04 | 0.7 | 105868 | 54888 | 1112 | 13473 | 0.91681923 | 0.98960553 | 0.88710502 | 0.93555613 | 0.01985714 | 0.11289498 | 0.99076477 | 0.00027813 |
| RF05 | 0.3 | 118900 | 45949 | 10051 | 441 | 0.94016231 | 0.92205566 | 0.99630471 | 0.95774330 | 0.17948214 | 0.00369529 | 0.99095361 | 0.00029666 |
| RF05 | 0.4 | 115548 | 50659 | 5341 | 3793 | 0.94790722 | 0.95581897 | 0.96821713 | 0.96197810 | 0.09537500 | 0.03178287 | 0.99095361 | 0.00029666 |
| RF05 | 0.5 | 112592 | 52781 | 3219 | 6749 | 0.94315077 | 0.97220471 | 0.94344777 | 0.95761040 | 0.05748214 | 0.05655223 | 0.99095361 | 0.00029666 |
| RF05 | 0.6 | 110035 | 53793 | 2207 | 9306 | 0.93433937 | 0.98033713 | 0.92202177 | 0.95028564 | 0.03941071 | 0.07797823 | 0.99095361 | 0.00029666 |
| RF05 | 0.7 | 106086 | 54895 | 1105 | 13255 | 0.91810244 | 0.98969130 | 0.88893172 | 0.93660940 | 0.01973214 | 0.11106828 | 0.99095361 | 0.00029666 |
| RF06 | 0.3 | 117791 | 49128 | 6872 | 1550 | 0.95196788 | 0.94487538 | 0.98701201 | 0.96548417 | 0.12271429 | 0.01298799 | 0.99265176 | 0.00021011 |
| RF06 | 0.4 | 115912 | 51327 | 4673 | 3429 | 0.95379289 | 0.96124725 | 0.97126721 | 0.96623125 | 0.08344643 | 0.02873279 | 0.99265176 | 0.00021011 |
| RF06 | 0.5 | 113883 | 52836 | 3164 | 5458 | 0.95082725 | 0.97296812 | 0.95426551 | 0.96352607 | 0.05650000 | 0.04573449 | 0.99265176 | 0.00021011 |
| RF06 | 0.6 | 111663 | 53934 | 2066 | 7678 | 0.94442829 | 0.98183401 | 0.93566335 | 0.95819282 | 0.03689286 | 0.06433665 | 0.99265176 | 0.00021011 |
| RF06 | 0.7 | 108965 | 54766 | 1234 | 10376 | 0.93378617 | 0.98880208 | 0.91305587 | 0.94942058 | 0.02203571 | 0.08694413 | 0.99265176 | 0.00021011 |

### Provisional selection and trade-offs

RF03 (50 trees, maximum depth 24, no class weighting, threshold 0.5) was selected by the predeclared pooled F1 ranking.

| Metric | Observed value |
|---|---:|
| TP | 116638 |
| TN | 50606 |
| FP | 5394 |
| FN | 2703 |
| accuracy | 0.9538214109 |
| f1 | 0.9664544087 |
| fnr | 0.0226493829 |
| fpr | 0.0963214286 |
| precision | 0.9557984791 |
| recall | 0.9773506171 |
| Mean fold ROC-AUC | 0.9924853863 |
| AUC sample SD | 0.0002787579 |

At depth 12, increasing tree count from 25 to 50 produced small, mixed changes in F1 at fixed thresholds and weights. With 50 trees, depth 24 improved F1 at every tested threshold relative to depth 12 for each weighting setting, at substantially higher observed fit time and node count. Balanced weighting reduced false positives at fixed thresholds but increased false negatives in the observed paired comparisons; its F1 effect depended on threshold. This is a bounded, incomplete factorial design.

For RF03, increasing the cut from 0.4 to 0.5 reduced false positives from 7,398 to 5,394 while increasing false negatives from 1,233 to 2,703. At 0.6, false positives fell to 3,519, with 4,872 false negatives. RF06 at 0.4 had 4,673 false positives and 3,429 false negatives and a slightly lower pooled F1 (0.96623125). RF06 had the higher mean fold AUC; the selection rule prioritizes pooled F1, not AUC.

### Preliminary cross-family comparison

| Family | Pooled attack F1 | Recall | FPR | FP | FN | Mean fold AUC |
|---|---:|---:|---:|---:|---:|---:|
| LR02 | 0.95469841 | 0.98774939 | 0.17366071 | 9725 | 1462 | 0.98437247 |
| DT02 | 0.96119207 | 0.98373568 | 0.13462500 | 7539 | 1941 | 0.98624100 |
| RF03 | 0.96645441 | 0.97735062 | 0.09632143 | 5394 | 2703 | 0.99248539 |

RF03 had the highest observed pooled F1 and lowest FPR of the three provisional choices, but the lowest recall. Compared with LR02, RF03 produced 4,331 fewer false positives and 1,241 additional false negatives; compared with DT02, 2,145 fewer false positives and 762 additional false negatives. These are development observations on shared grouped folds, not independent test estimates. Selection optimism, shared flows, overlapping fit subsets, unequal search spaces and single-run timing limit interpretation. No statistically established winner, final refit, protocol freeze, release artifact, peak RSS, SHAP performance or independent test performance is claimed.
