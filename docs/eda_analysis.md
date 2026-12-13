# SentinelIDS — Training-only exploratory data analysis

## Scope and provenance

Block 14 describes the prepared UNSW-NB15 training partition only. The local
Windows run reported on 13 December 2026 used 175,341 rows and 45 source
columns (42 predictors: 39 numerical and three categorical). The test partition
was excluded from EDA. The reported training file SHA-256 was
`bec7dd5ec88dc2a0ccc7a07879d338395ed7421750f675fd0339e07dfe0648fa`
(32,293,018 bytes), matched against the locally recorded baseline. This is
not independent authentication against a publisher-provided checksum.
The Windows report records Python 3.12.16, NumPy 2.5.5, Pandas 3.1.2 and
Matplotlib 3.11.2. Import and Ruff checks returned zero. The local manifest
was unchanged during execution. Run identifier: `b147-3012ff487530481c945f3c5d7f2f07c3`.

## Observed results

| Class | Count | Percentage |
|---|---:|---:|
| Normal | 56,000 | 31.9378% |
| Attack | 119,341 | 68.0622% |

The imbalance ratio is approximately 2.1311:1. Always predicting attack
would yield a descriptive training accuracy of 68.0622%, not a held-out
performance estimate. Attack category counts (including normal traffic):
Normal 56,000; Generic 40,000; Exploits 33,393; Fuzzers 18,184; DoS 12,264;
Reconnaissance 10,491; Analysis 2,000; Backdoor 1,746; Shellcode 1,133; Worms 130.
These counts were reported in the earlier local class-distribution run.

The aggregate summary reports 28 integer and 11 floating-point predictors,
zero missing or blank values, no constant predictors and no near-constant
predictors at the 99% threshold. There are 94,168 literal dash service values
(53.7056%); their semantic interpretation is unresolved. Preserve them as a
category. No negative or non-finite numerical values were observed.

| Categorical feature | Cardinality | Categories below 10 | Categories below 100 |
|---|---:|---:|---:|
| proto | 133 | 1 | 31 |
| service | 13 | 0 | 5 |
| state | 9 | 3 | 5 |

Full-training theoretical one-hot width: 194. Actual fold-specific widths
may differ. This observation is not a fitted transformation.

| Absolute correlation threshold | Pearson pairs | Spearman pairs |
|---|---:|---:|
| 0.70 | 42 | 238 |
| 0.90 | 16 | 59 |
| 0.95 | 12 | 14 |
| 0.99 | 4 | 5 |

Both matrices cover 39 predictors and 741 unordered distinct pairs.
`is_ftp_login` and `ct_ftp_cmd` match across all training rows. Their equality
on unseen data is unknown. Highly correlated inputs can complicate model
coefficient and attribution interpretation; no feature is dropped here.

Skewness screening (absolute skewness <= 0.5, > 0.5 through 1, > 1) reports
2 approximately symmetric, 3 moderate and 34 highly skewed features.
Tukey screening (1.5 times IQR) covers 33 predictors, of which 27 contain
flagged values. Six zero-IQR predictors are excluded from that screening:
`trans_depth`, `response_body_len`, `is_ftp_login`, `ct_ftp_cmd`,
`ct_flw_http_mthd`, `is_sm_ips_ports`. No records or values were removed.
The six histogram count arrays in the submitted JSON each sum to 175,341.

## Reproducible outputs

Run `python -m sentinelids.research.eda --run-id <fresh-id>` from the project
root with `src` on the Python path. Use the existing virtual environment.
The analysis validates the training bytes against the local manifest before
parsing the same snapshot. It writes twelve CSV tables, a JSON summary, nine
PNG and nine SVG figures, and SHA256SUMS under `data/work/eda/run-<id>/`.
The local run inventory reports all 32 files. PNG output is configured for
320 DPI. Histogram displays use 32 bins and sign(x) * ln(1 + abs(x)); this
is a display-only transformation. Skewness plots use symmetric-log display.
Quantiles use linear interpolation; sample standard deviations use ddof=1.
The output checksum list is local and is not an independent trust anchor.
The actual figure files and checksum list were not supplied for independent
inspection; local checksum and visual review are required before closing
this block. Keep all generated data under the ignored local output directory.

## Regression validation

Block 14.8 adds 27 synthetic EDA pytest cases in `tests/unit/test_eda.py`.
They cover training-only input access, read-only analysis, aggregate
consistency, undefined correlations, zero-IQR screening, manifest and
schema failures, skew thresholds, output hashes and duplicate run rejection.
The existing 75 dataset tests and the 27 new cases were run together on
Linux with Python 3.13.5, NumPy 2.3.5, Pandas 2.2.3, Matplotlib 3.10.8 and
Pytest 9.0.2: 102 passed in 10.69 seconds. No production module was changed.
Ruff was unavailable in this environment; Windows regression and lint checks
for the new test file remain pending. Synthetic tests are not model metrics.

## Limitations and future work

The observations describe the complete training partition. Later learned
preprocessing and model selection must be restricted to training folds.
Exact duplicate feature vectors and train-test overlap identified in Block 13
remain limitations; EDA does not resolve them. Correlation is not causation,
feature importance or proof of leakage, and Tukey flags are not attack labels.
No model has been fitted, no scaling or imputation performed, and no category
or feature has been removed. Publication requires a separate rights, privacy,
readability and provenance review; full-system acceptance remains pending.

## Final Windows validation

Validation date: 2026-12-13.

- Python version: 3.12.16.
- Existing dataset tests: 75.
- New EDA tests: 27.
- Total tests passed: 102.
- Failed tests: 0.
- Execution time: 36.54 seconds.
- Pytest exit code: 0.
- Ruff: All checks passed.
- Ruff exit code: 0.
- Output SHA-256 verification: 31/31 passed.
- Total generated output files: 32.
- Generated visualizations: 9 PNG and 9 SVG.
- Output integrity verification exit code: 0.
- Training manifest preserved.
- Generated outputs excluded from Git tracking.

The Windows regression and output integrity checks supersede the
pending checks described above. Publication-quality visual review
remains pending. No model training or full-system security acceptance
testing has been performed.
