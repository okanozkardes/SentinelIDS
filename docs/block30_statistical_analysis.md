# Block 30 — Statistical analysis

## Evidence and method

The uploaded minimized Block 29 aggregate matched its SHA-256 pin `1dac4f084ce3b4b839a0807a32d58be5c5dacb9fa75e4219f30991c796e0c7e9`. It binds the reported sealed manifest and academic freeze. Thirty successful fits, ten per family, exact seeds 42–51 and LR/DT/RF order, no failed or unmatched attempts. All 30 confusion matrices reconcile to 45,332 attack and 37,000 normal rows (82,332 total); the six derived metrics and recorded throughput reconcile to their definitions. ROC-AUC is recorded from the validated ledger, not recalculated from scores (not supplied). All classification metrics are defined. Training rows: 175,341; width: 194. This is analysis of the minimized handoff, not independent verification of raw scores or a repeat evaluation.

The frozen protocol specifies mean and sample SD (n−1), with per-fit means of three warm requests and seed-matched LR−DT, LR−RF and DT−RF contrasts. No hypothesis testing, p-values, confidence intervals or independent-network inference. All detection and fit-level timing summaries use n=10 per family; repeated requests are not independent fits. Zero SD denotes exact equality of recorded values, not zero population uncertainty. No models, thresholds or seeds are selected or changed after evaluation.

## Detection metrics (mean ± sample SD, percentage scale)

| Metric | LR02 | DT02 | RF03 |
|---|---:|---:|---:|
| accuracy | 81.0657 ± 0.0000 | 84.1300 ± 0.0202 | 86.8673 ± 0.1064 |
| precision | 75.4758 ± 0.0000 | 78.5931 ± 0.0090 | 81.4425 ± 0.1350 |
| recall | 97.1918 ± 0.0000 | 97.8210 ± 0.0449 | 98.6204 ± 0.0572 |
| f1 | 84.9682 ± 0.0000 | 87.1592 ± 0.0191 | 89.2120 ± 0.0779 |
| roc_auc | 95.5965 ± 0.0000 | 96.3260 ± 0.0292 | 98.0595 ± 0.0469 |
| fpr | 38.6919 ± 0.0000 | 32.6441 ± 0.0220 | 27.5324 ± 0.2509 |
| fnr | 2.8082 ± 0.0000 | 2.1790 ± 0.0449 | 1.3796 ± 0.0572 |

RF03 has the highest observed Attack F1 in every matched seed, with the highest average recall and lowest average FPR among the three fixed configurations. LR metrics are invariant across these seeds. DT and RF show small but nonzero seed variation. The FPR remains substantial, so good recall does not imply acceptable operational false-alarm burden. These are descriptive findings on one prepared, fixed held-out partition, not evidence of external network generalization.

| Matched F1 contrast (left minus right) | n | Mean difference (percentage points) | Sample SD (pp) | Range (pp) | Negative pairs |
|---|---:|---:|---:|---:|---:|
| DT-RF | 10 | -2.0528 | 0.0801 | [-2.1937, -1.8927] | 10 |
| LR-DT | 10 | -2.1910 | 0.0191 | [-2.2137, -2.1612] | 10 |
| LR-RF | 10 | -4.2438 | 0.0779 | [-4.3617, -4.0931] | 10 |

Mean confusion counts are per fit, not pooled independent observations; fractional means are not individual confusion matrices.

| Model | TP | TN | FP | FN |
|---|---:|---:|---:|---:|
| LR | 44059.0 | 22684.0 | 14316.0 | 1273.0 |
| DT | 44344.2 | 24921.7 | 12078.3 | 987.8 |
| RF | 44706.6 | 26813.0 | 10187.0 | 625.4 |

## Computational performance (mean ± sample SD)

Host reported by the aggregate: AMD Ryzen 5 7520U, 8 logical CPUs, 7,773,351,936 bytes host RAM, Windows build 10.0.26300, SHAP 0.54.1. One numerical thread/worker, fixed order. Separate process startup observation: 3.1319778 s (n=1). First inference is first-use within fit, not a fresh-process cold-start observation. Serialized size is the uncompressed joblib counting sink, not a disk artifact, RAM or deployed bundle size.

| Measurement | LR | DT | RF |
|---|---:|---:|---:|
| Pipeline fit (s) | 10.1141 ± 0.5647 | 5.1716 ± 1.0736 | 77.5959 ± 7.6914 |
| First full-cohort inference (s) | 1.4658 ± 0.5332 | 1.3573 ± 0.2198 | 2.6344 ± 0.3124 |
| Warm full-cohort inference (s) | 1.3764 ± 0.1642 | 1.3676 ± 0.1240 | 2.6147 ± 0.2759 |
| Warm transform (s) | 1.3137 ± 0.1569 | 1.2927 ± 0.1167 | 1.3007 ± 0.1445 |
| Warm prediction (s) | 0.0424 ± 0.0055 | 0.0554 ± 0.0056 | 1.2928 ± 0.1296 |
| Warm throughput (rows/s) | 60533.2291 ± 5712.4555 | 60826.2517 ± 5159.7060 | 31850.1869 ± 3131.0077 |
| Serialized pipeline (MiB) | 0.0179 ± 0.0000 | 0.1079 ± 0.0000 | 46.3253 ± 0.5767 |

DT has the lowest observed mean fit time; LR and DT have similar whole-cohort inference totals. RF improves detection scores at a substantial training, serialization and inference cost. Preprocessing dominates LR and DT warm totals. Fixed ordering and host load may affect timing; no causal speed ranking or latency guarantee is claimed. All 30 process peak RSS values are unavailable under the Windows measurement contract; no memory proxy is invented.

## Explainability and NFR-09

| RF workload (n=10 fits each) | Mean | Sample SD |
|---|---:|---:|
| First local explanation (ms) | 405.6865 | 284.4761 |
| Warm local explanation (ms) | 318.9126 | 16.4742 |
| Global 100-row explanation (s) | 25.6017 | 0.8917 |

The frozen 150 ms inference and 200 ms local RF targets apply to the training-only engineering baseline (4,096 training rows and 1,000 inference rows). Baseline maxima were 66.5498 and 75.9205 ms respectively; both meet that narrowly defined baseline rule. Final inference times cover all 82,332 rows in slices of at most 1,000. They are not directly comparable with the standalone 1,000-row target; no per-batch latency is reconstructed from total time. For full-fit RF, all 30 warm local explanation observations exceeded 200 ms (297.9829–380.2987 ms), indicating a responsive-interaction limitation even though the engineering baseline passed. Do not extend the baseline pass into a final application SLA. LR and DT explanation fields are inapplicable (not zero).

## Limitations and scope

Repeated seeds share the same training/test partition; prepared-vector overlap, class distribution, fixed model order, hardware variation, single-researcher prospective source verification, missing independent historical digest evidence and no independent human approval remain limitations. No causal inference, new model selection, threshold adjustment, full independent replication or production readiness claim. SEC-13 OPEN; Windows audit permissions unverified; symlink privilege limitation retained; production model loading, export and release blocked.

The accompanying JSON contains descriptive summaries and contrasts, not per-row scores, raw features, labels or model artifacts. The local aggregate remains ignored and private. No retraining, new held-out scoring, or new model artifact creation was performed during Block 30.
