# SentinelIDS | Data preprocessing and duplicate-aware development validation

**Gazi University · Computer Engineering · Cybersecurity · Prof. Dr. Şeref Sağıroğlu**
**Block 15.16 · 13 December 2026 · Implementation and component evidence**

Project: SentinelIDS: Explainable Machine Learning for Network Intrusion Detection and Reproducible Benchmarking.

Blocks 15.13–15.15 delivered and checked preprocessing infrastructure. This document records design choices, actual Windows observations and remaining gates. It does not claim classifier performance, full experimental freeze, completed SHAP integration, release acceptance, or a completed security acceptance test. Final regression and Git commit remain Block 15.17.

## 1. Academic rationale and scope

The benchmark compares complete LR, DT and RF pipelines on the same prepared UNSW-NB15 records. The 42 raw inputs and common development folds are controlled across families; numerical scaling differs deliberately. The comparison is not an isolated causal estimate of classifier effects. The primary metric remains attack-class F1, interpreted alongside recall and FPR. No performance result is available yet. This infrastructure supports C2 (explainable prototype), C3 (controlled empirical benchmark), C4 (reproducible artifact), EQ1 and EQ4 without claiming fulfillment of those contributions or questions. The literature matrix and research-gap decisions remain unchanged. R02/R03 inform the prepared schema/split, R10 motivates explicit imbalance handling and R16 motivates reporting overlap. R17 does not establish StandardScaler superiority; R18's evaluation ambiguity remains a limitation. No new literature verification or citations are asserted in this block.

## 2. Data and feature contract

Schema version `1.0` is defined in `core/contracts.py`. Official prepared input has 45 ordered columns: `id`, the 42 predictors below, `attack_cat`, `label`. Only these predictors enter the model. Target labels are integer 0 (Normal) and 1 (Attack); targets, identifiers and descriptive attack categories are isolated. The loader preserves row order and uses an aligned zero-based RangeIndex. The internal validator requires nonempty, exactly ordered typed predictor frames; supervised targets require unambiguous equal indices and both classes. UI admission and optional evaluation labels remain future work.

Canonical predictor order:

```text
dur
proto
service
state
spkts
dpkts
sbytes
dbytes
rate
sttl
dttl
sload
dload
sloss
dloss
sinpkt
dinpkt
sjit
djit
swin
stcpb
dtcpb
dwin
tcprtt
synack
ackdat
smean
dmean
trans_depth
response_body_len
ct_srv_src
ct_state_ttl
ct_dst_ltm
ct_src_dport_ltm
ct_dst_sport_ltm
ct_dst_src_ltm
is_ftp_login
ct_ftp_cmd
ct_flw_http_mthd
ct_src_ltm
ct_srv_dst
is_sm_ips_ports
```

39 predictors are numerical; `proto`, `service` and `state` are categorical. Numerical values must be real and finite after float64 conversion. Invalid types, missing values and overflow are rejected; no EDA-derived hard range cutoff is imposed. Categorical strings must be nonblank and printable; formula-like leading characters after left stripping (`=`, `+`, `-`, `@`) are rejected except the exact literal `-`. Values are not normalized or imputed. A valid previously unseen category is distinct from a malformed category. No partial batch output is intended; application error handling remains unimplemented.

The verified training loader uses fixed project-relative paths, bounded reads, strict CSV structure and a checked byte snapshot against the local SHA-256 inventory; optional independent manifest pinning is supported. The manifest establishes integrity relative to its reference, not independent dataset authenticity. The stable trusted root is a precondition. Fingerprints are produced on the original lexical predictors before float conversion, using the existing exact Decimal canonicalization and SHA-256 routine. Equivalent numerical representations and signed zero are unified; categorical strings are retained. Neither metadata nor target labels enter fingerprints. The loader returns `TrainingDataset(predictors, target, group_ids, dataset_sha256, schema_version)`. Frozen fields do not make pandas content immutable; treat it as read-only.

## 3. Baseline preprocessing policy

| Property | LR | DT | RF |
|---|---|---|---|
| Numerical predictors | StandardScaler (mean and variance learned on training only) | passthrough | passthrough |
| Categorical predictors | OneHotEncoder | OneHotEncoder | OneHotEncoder |
| Output | canonical CSR float64 | canonical CSR float64 | canonical CSR float64 |
| Feature selection, imputation, resampling, clipping, log/quantile transforms | none | none | none |

The LR scaler reduces scale disparities affecting optimization and regularization; zero-variance columns are handled by the library. It does not remove skew or make data normally distributed. Trees retain raw numerical units at the preprocessing boundary; their internal float32 representation may reduce precision, and the transformer rejects tree-input float32 overflow without clipping. RobustScaler, MinMaxScaler and nonlinear transforms remain alternatives, not evaluated inferiority claims. No automatic selection based on correlations is applied. `is_ftp_login` and `ct_ftp_cmd` are identical on the observed training partition; both remain. Valid extremes, multiplicity and conflicting labels remain. Correlation and identical predictors limit coefficient and attribution interpretation. Normal is the minority class; baseline weights are initially unweighted, with any alternative predeclared and derived only from training-fold labels. No SMOTE, SMOTENC, ADASYN, oversampling, undersampling or label correction is applied. Weight choices and model configurations remain later work.

The encoder uses `categories="auto"`, `drop=None`, `handle_unknown="ignore"`, `sparse_output=True`, `dtype=np.float64`, `min_frequency=None`, `max_categories=None`. The fitted vocabulary is specific to the training fold. Valid unknowns produce an all-zero group for that field; this is not a guarantee of correct detection. One-hot indicators are not scaled. ColumnTransformer emits numerical columns first in numerical source order, followed by categorical groups in the order proto, service, state. It uses `remainder="drop"`, `sparse_threshold=1.0`, `n_jobs=1` and verbose names; strict validation occurs before it, so remainder handling is not the admission mechanism. An explicit CSR normalization handles dense fallback, checks shape and finite values, sums duplicate entries, removes explicit zeros and sorts indices. Full sparse matrices are not deliberately densified during normal preprocessing.

## 4. Implemented architecture and interfaces

`core` depends on neither research nor app; both sibling layers can consume core independently. The new `core/preprocessing.py` is required for a shared fitted pipeline without research imports in application runtime. Research owns provenance, fold planning and fitting orchestration. `SentinelPreprocessor` cannot infer the origin of an arbitrary DataFrame; the caller must enforce training-only fits. Failed refit invalidates the old fitted state. A clone discards learned state. Model factories accept only declared sklearn estimator classes matching the family, and clone the classifier.

| Module | Implemented interface |
|---|---|
| `core/contracts.py` | canonical columns, schema, binary constants, `FeatureMapping` |
| `core/validation.py` | `validate_predictor_frame`, `validate_binary_target`, `validate_alignment`, `is_safe_category` |
| `core/preprocessing.py` | `SentinelPreprocessor(model_family)`, `fit`, `fit_transform`, `transform`, `get_feature_names_out`, `get_feature_mapping` |
| `research/dataset.py` | `load_training_data(root, *, manifest_sha256=None)`, private `TrainingDataset`; existing verification retained |
| `research/eda.py` | shared snapshot and category-safety helpers; existing EDA interfaces retained |
| `research/protocol.py` | `build_validation_folds(dataset, *, n_splits=5, random_state=42)`, `summarize_folds(dataset, folds)` |
| `research/training.py` | `build_preprocessor(model_family)`, `build_model_pipeline(model_family, classifier)` |

Pipeline step names are `preprocessor` and `classifier`. The shared preprocessor is fitted anew for each candidate/fold. Source code adds SciPy 1.18.1 as a direct dependency; the existing frozen requirements already include it. The full training loop, scoring, freeze, artifact trust and UI remain later gates.

## 5. Duplicate-aware validation and leakage policy

Use StratifiedGroupKFold with five splits, shuffle enabled and development splitter seed 42. The real-data feasibility checks below support retaining that configuration for shared development folds; this is not the final experimental freeze or an estimator seed. Fingerprint group codes are derived from sorted digest values. No group or row may occur on both sides of a fold. Both classes must be represented and every record must appear exactly once in validation. Training is the complementary membership. A failure is rejected, not silently retried with a new seed. Class stratification is approximate, not a general guarantee. Fold indices are positional and held privately in immutable-backed arrays. `summarize_folds` returns aggregate counts and a digest over the validation fold ID for each row, encoded as unsigned 64-bit big-endian values without headers or padding. Record dataset hash, ordered membership, splitter parameters and versions together; the digest is a reproducibility check, not a security signature. Exact predictor equality does not establish identical network events or catch near duplicates.

No fitting on validation, final test or uploads. Hyperparameters and thresholds will be selected using development validation only. Full protocol (including seeds, final release seed, thresholds, metrics, tie rules, statistical and explanation policies) must be frozen before selected full-training refits and final evaluation. The full-training fits reported here are disposable transformer diagnostics, not final model fits. The earlier Block 13 integrity inspection accessed the official test partition and found 1,302 shared distinct vectors and 8,541 overlapping test rows (10.3739%); this is a limitation, not model evaluation. No test membership is changed. No overlap identities or final test outcomes are to enter selection. Development grouping cannot remove this historical train-test overlap. Keep raw data, row-level memberships and fingerprints private.

## 6. Actual Windows training-only validation (Block 15.15)

Observed on Windows 11 Home x64, PowerShell 5.1, Python 3.12.16, Ryzen 5 7520U, four physical/eight logical cores, approximately 7.24 GiB physical RAM capacity. NumPy 2.5.5, pandas 3.1.2, scikit-learn 1.10.0, SciPy 1.18.1. Observations are from the operator's supplied console transcript on 13 December 2026; no independent rerun of the raw data occurred during documentation. Baseline HEAD `c552b2a48d3218fc468241bab449903d08935900` with the Block 15.13 overlay applied; no new commit yet.

| Loader / data measure | Observed |
|---|---:|
| Training SHA-256 | `bec7dd5ec88dc2a0ccc7a07879d338395ed7421750f675fd0339e07dfe0648fa` |
| X / y | (175341, 42) / (175341,) |
| Normal / Attack | 56,000 / 119,341 |
| Normal / Attack proportions | 31.9378% / 68.0622% |
| Unique groups | 101,040 |
| Records beyond first per exact vector | 74,301 |
| Duplicate groups | 9,748 |
| Conflicting-label vectors | 229 |
| Categorical cardinalities (proto/service/state) | 133 / 13 / 9 |
| Literal service dash | 94,168 |
| Missing predictors | 0 |
| Guarded bounded-read roles | manifest, training |
| Loader elapsed seconds | 26.236 |

The loader reproduced prior aggregate data statistics. The guarded read interception observed only manifest and training roles; this is component evidence, not an OS-wide access audit. The diagnostic did not open the test CSV or fit classifiers. No raw dataset files or row-level fingerprints are included here.

### 6.1 Fold feasibility

| Fold | Train rows | Validation rows | Train groups | Validation groups | Train normal | Train attack | Val normal | Val attack | Val attack % | Width |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 140274 | 35067 | 80840 | 20200 | 44801 | 95473 | 11199 | 23868 | 68.0640 | 193 |
| 2 | 140272 | 35069 | 80831 | 20209 | 44799 | 95473 | 11201 | 23868 | 68.0601 | 192 |
| 3 | 140270 | 35071 | 80807 | 20233 | 44798 | 95472 | 11202 | 23869 | 68.0591 | 194 |
| 4 | 140274 | 35067 | 80831 | 20209 | 44801 | 95473 | 11199 | 23868 | 68.0640 | 194 |
| 5 | 140274 | 35067 | 80851 | 20189 | 44801 | 95473 | 11199 | 23868 | 68.0640 | 193 |

All five folds had zero group and index overlap, both classes and complete once-only validation coverage. A repeated construction returned identical arrays and digest. Validation sizes span only four rows; attack proportions span 0.0049 percentage points at reported precision. Thus no alternate seed or fold count is warranted on the observed feasibility evidence. Fold widths 192–194 confirm that full-training vocabularies were not forced into fold-local encoders.

Membership SHA-256: `a9fdd4a21282b839936524f6483a6bcf6fef970e3bb23169c7ed71bd89c5c171`. Initial fold construction plus summary: 44.722 s.

### 6.2 Fold-local diagnostics (all 15 passed)

| Fold | Family | Width | Train CSR MiB | Validation CSR MiB | Elapsed s | Result |
|---:|---|---:|---:|---:|---:|---|
| 1 | LR | 193 | 67.96 | 16.99 | 3.20 | PASS |
| 1 | DT | 193 | 44.12 | 11.03 | 2.14 | PASS |
| 1 | RF | 193 | 44.12 | 11.03 | 2.21 | PASS |
| 2 | LR | 192 | 67.96 | 16.99 | 2.71 | PASS |
| 2 | DT | 192 | 44.11 | 11.04 | 2.31 | PASS |
| 2 | RF | 192 | 44.11 | 11.04 | 1.95 | PASS |
| 3 | LR | 194 | 67.96 | 16.99 | 2.54 | PASS |
| 3 | DT | 194 | 44.13 | 11.02 | 2.04 | PASS |
| 3 | RF | 194 | 44.13 | 11.02 | 2.11 | PASS |
| 4 | LR | 194 | 67.96 | 16.99 | 2.88 | PASS |
| 4 | DT | 194 | 44.12 | 11.03 | 2.30 | PASS |
| 4 | RF | 194 | 44.12 | 11.03 | 2.12 | PASS |
| 5 | LR | 193 | 67.96 | 16.99 | 2.63 | PASS |
| 5 | DT | 193 | 44.12 | 11.03 | 1.88 | PASS |
| 5 | RF | 193 | 44.12 | 11.03 | 1.90 | PASS |

Each profile was newly fitted. Learned vocabularies matched training-only values; LR means and sample counts matched the training subset; transformations left inspected fitted state unchanged; mappings matched across families within each fold. All output shapes, dtypes, finite values and canonical CSR checks passed. These checks do not prove an as-yet-unimplemented future training loop respects provenance.

### 6.3 Full-training transformer diagnostics

| Family | Shape | Nonzero entries | Density % | CSR bytes | CSR MiB | Dense equivalent MiB | Storage saving % | Elapsed s |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| LR | 175341 × 194 | 7,364,322 | 21.6495 | 89,073,232 | 84.9469 | 259.5227 | 67.2680 | 1.779 |
| DT | 175341 × 194 | 4,760,819 | 13.9958 | 57,831,196 | 55.1521 | 259.5227 | 78.7486 | 1.574 |
| RF | 175341 × 194 | 4,760,819 | 13.9958 | 57,831,196 | 55.1521 | 259.5227 | 78.7486 | 1.393 |

Every matrix was float64 CSR with 194 mapping entries covering all 42 raw features; only a 100-row sample was explicitly densified. LR centering changes numerical sparsity; DT/RF preserve numerical zeros. Storage is `data.nbytes + indices.nbytes + indptr.nbytes`; the dense equivalent is rows × width × 8. These are measured matrix buffer sizes, not process peak RAM. Timings are single diagnostic observations, including checks and relevant preprocessing, not classifier training/inference latency or an experimental comparison. Total diagnostic elapsed: 159.232 s; exit code 0. No final classifier performance measured.

## 7. Feature identities and future explanations

Each frozen `FeatureMapping` record contains `transformed_index`, `transformed_name`, `raw_feature`, `transformer`, `category` (null for numerical). The implementation cross-checks fitted selectors, output slices, vocabulary order, names, supported configurations and mapping coverage; it does not split feature names. Mapping width is fit-specific. For future RF explanation, aggregate all signed transformed contributions belonging to each raw feature per row, then take the mean absolute grouped value across a documented sample (global maximum 100 rows; local one row). Verify sum preservation. This is grouped transformed-feature attribution, not a newly computed raw-player Shapley value, causality or score calibration. The attack output index must be resolved from fitted `classes_`, and real SHAP output axis, scale, additivity tolerance and training-only background policy remain Block 21 work. Synthetic signed grouping checks passed; no real SHAP computation is claimed.

## 8. Regression evidence and open limitations

Block 15.13 report records Linux synthetic 291 passed, 1 warning, 7.03 s; a separate clean overlay 291 passed in 6.86 s. Linux numerical stack differs from Windows. Block 15.14 operator run: 291 passed, 7 warnings, 35.86 s; imports and Ruff exit 0, original 102 cases retained, 189 added; 17 ZIP members and protected file hashes verified. No failed cases reported. Windows warnings arise from the test LogisticRegression `C` parameter being deprecated in the installed 1.10.0, with `alpha` replacement described by the warning. Evaluate this in Block 16; do not suppress warnings or silently change model semantics. Git CRLF-to-LF notice for pyproject is not a diff-check failure. Work report and local transcript refer to different environments. Preserve historic reports rather than overwrite their earlier status.

Remaining: classifier training and evaluation, freeze, release approval, actual SHAP, UI admission/resource limits, inference-only integration, final benchmark, reproduction tolerance and full-system security tests. FR-02, FR-08, NFR-04, NFR-05, SR-01 and SR-08 have relevant component evidence; no applicable requirement is marked fully accepted here. SEC-14 has partial leakage-regression evidence, not a full pass. No process peak RAM, actual model compatibility across releases, or deployment validation is asserted. Review licenses and privacy before public release; no real rows, model binaries or private assignments are included. The 52-block roadmap is unchanged.

## 9. Implementation decision register (PP-01–PP-110)

These are the approved design choices for this block; later model and application obligations remain pending as recorded in the evidence-status table. They supplement, not replace, existing ADR and FR/NFR/SR IDs.

- PP-01 Preserve the 42-predictor positive allowlist.
- PP-02 Preserve the canonical raw predictor order.
- PP-03 Exclude `id`, `attack_cat`, and `label` from all model inputs.
- PP-04 Use binary target labels with Normal=0 and Attack=1.
- PP-05 Maintain separate predictor and target objects.
- PP-06 Reject missing, duplicate and unauthorized columns.
- PP-07 Preserve row order and predictor-target alignment.
- PP-08 Maintain a common raw feature schema across LR, DT and RF.
- PP-09 Distinguish research targets from optional application evaluation targets.
- PP-10 Require versioning and compatibility review for feature schema changes.
- PP-11 Do not perform missing-value imputation in the baseline pipelines.
- PP-12 Reject missing required predictor values.
- PP-13 Reject non-numeric and non-finite numerical values.
- PP-14 Preserve the literal dash service category.
- PP-15 Do not silently coerce, repair or delete invalid records.
- PP-16 Reject numerical conversion overflow.
- PP-17 Do not derive hard domain boundaries solely from observed training extrema.
- PP-18 Fail closed on invalid predictor batches without producing partial predictions.
- PP-19 Handle optional application targets independently of predictor validity.
- PP-20 Do not expose raw input records in validation errors.
- PP-21 Use one-hot encoding for all three categorical predictors.
- PP-22 Learn categorical vocabularies exclusively from the applicable training fold.
- PP-23 Use automatically learned categories rather than full-dataset category lists.
- PP-24 Handle valid unseen categories through all-zero indicator groups.
- PP-25 Do not drop reference categories.
- PP-26 Do not merge or remove rare categories in the baseline pipelines.
- PP-27 Preserve original valid categorical strings without silent normalization.
- PP-28 Preserve the literal dash category.
- PP-29 Apply the same categorical encoding policy across LR, DT and RF.
- PP-30 Allow transformed feature dimensions to vary across training folds.
- PP-31 Apply StandardScaler to numerical predictors in the baseline LR pipeline.
- PP-32 Preserve original numerical units in the DT and RF pipelines.
- PP-33 Fit numerical scaling parameters exclusively on the applicable training fold.
- PP-34 Apply fitted transformations to validation and test records without refitting.
- PP-35 Do not apply MinMaxScaler in the baseline pipelines.
- PP-36 Do not apply RobustScaler in the baseline pipelines.
- PP-37 Do not apply logarithmic or quantile transformations in the baseline pipelines.
- PP-38 Handle zero-variance training features without division-by-zero failures.
- PP-39 Do not scale one-hot encoded categorical indicators.
- PP-40 Reject non-finite transformed numerical outputs.
- PP-41 Retain all 42 raw predictors in the baseline pipelines.
- PP-42 Do not apply automated feature selection in the baseline pipelines.
- PP-43 Retain correlated and identical predictors and document their interpretation limitations.
- PP-44 Preserve valid extreme numerical observations without clipping.
- PP-45 Do not apply oversampling or undersampling.
- PP-46 Do not generate synthetic samples through SMOTE, SMOTENC or ADASYN.
- PP-47 Preserve original class distributions and row multiplicities.
- PP-48 Use unweighted estimator configurations as the initial baseline and predeclare any class-weight alternatives.
- PP-49 Derive any selected balanced class weights exclusively from the applicable training fold.
- PP-50 Do not remove duplicate records or silently correct conflicting labels.
- PP-51 Preserve the official training and testing partitions.
- PP-52 Use duplicate-aware grouped validation within the training partition.
- PP-53 Reuse the existing exact predictor fingerprint algorithm.
- PP-54 Generate group identifiers before floating-point conversion.
- PP-55 Exclude identifiers and targets from group construction.
- PP-56 Keep conflicting-label predictor vectors in the same group.
- PP-57 Use StratifiedGroupKFold with an initial five-fold configuration and documented development seed.
- PP-58 Share identical validation memberships across all model families.
- PP-59 Verify zero group overlap and complete validation coverage.
- PP-60 Keep final-test overlap as a documented limitation without modifying test membership.
- PP-61 Instantiate a fresh unfitted preprocessing pipeline for every training fold and model candidate.
- PP-62 Never fit preprocessing on validation, final-test or application-upload records.
- PP-63 Perform hyperparameter selection using development validation evidence only.
- PP-64 Perform threshold selection exclusively before final-test evaluation.
- PP-65 Freeze the experimental protocol before full-training refit and final scoring.
- PP-66 Preserve identical development fold memberships across model families.
- PP-67 Prevent application uploads from modifying fitted preprocessing or model parameters.
- PP-68 Document prior test-partition integrity inspection without treating it as model evaluation.
- PP-69 Do not use final-test outcomes or overlap membership to select preprocessing, models or seeds.
- PP-70 Verify fold-local fitting and unchanged transformation state through automated regression tests.
- PP-71 Define separate preprocessing profiles for LR, DT and RF.
- PP-72 Use a ColumnTransformer to process numerical and categorical predictors separately.
- PP-73 Apply StandardScaler only to numerical predictors in the LR profile.
- PP-74 Use numerical passthrough in the DT and RF profiles.
- PP-75 Maintain an identical categorical encoding policy across model families.
- PP-76 Compose preprocessing and classification through Scikit-learn Pipeline.
- PP-77 Instantiate independent preprocessors for each model candidate and training fold.
- PP-78 Reject unsupported model-family identifiers without silent fallback.
- PP-79 Enforce strict schema validation before ColumnTransformer execution.
- PP-80 Document model-specific preprocessing differences in the empirical benchmark.
- PP-81 Use CSR sparse matrices as the common preprocessing output format.
- PP-82 Preserve float64 precision at the preprocessing boundary.
- PP-83 Enable sparse categorical encoding.
- PP-84 Normalize transformed outputs explicitly to CSR regardless of intermediate representation.
- PP-85 Remove explicit zero entries without changing matrix semantics.
- PP-86 Verify transformed shape, data type and finite numerical values.
- PP-87 Avoid full-partition dense conversion during normal preprocessing and scoring.
- PP-88 Restrict SHAP dense conversion to explicitly bounded explanation samples.
- PP-89 Use sequential cross-validation execution as the initial resource policy.
- PP-90 Distinguish theoretical matrix storage estimates from measured process-level peak memory.
- PP-91 Generate feature mappings from fitted transformer metadata.
- PP-92 Preserve transformed feature indices, names and original raw feature identities.
- PP-93 Avoid reconstructing raw feature identities through string parsing.
- PP-94 Generate mappings independently for each fitted preprocessor.
- PP-95 Require complete and non-overlapping transformed feature coverage.
- PP-96 Preserve signed contributions when grouping one-hot SHAP attributions.
- PP-97 Apply absolute values only after per-record raw-feature aggregation for global importance.
- PP-98 Verify contribution-sum preservation after feature grouping.
- PP-99 Resolve the positive-class output using fitted classifier class metadata.
- PP-100 Reject inconsistent feature mappings rather than produce misleading explanations.
- PP-101 Maintain a single canonical feature schema within the shared core.
- PP-102 Preserve existing dataset and EDA interfaces through compatible refactoring.
- PP-103 Provide a dedicated verified training-only dataset loader.
- PP-104 Maintain aligned predictor, target and duplicate-group records.
- PP-105 Implement a reusable Scikit-learn-compatible preprocessing transformer.
- PP-106 Keep pipeline construction and training orchestration within the research layer.
- PP-107 Expose fitted feature mappings through a validated structured interface.
- PP-108 Generate deterministic grouped validation memberships and verify their integrity.
- PP-109 Declare directly imported dependencies explicitly using verified versions.
- PP-110 Preserve all existing regression behavior and add tests covering preprocessing contracts.

### Evidence status by decision range


Ranges are inclusive. Tested means component evidence with synthetic inputs. Deferred items retain the original policy. A mixed status identifies the specific remaining integration step.

| PP IDs | Status | Evidence and remaining work |
|---|---|---|
| 01–08 | Implemented and tested | contracts, validation, loader and all profiles enforce ordered inputs, exclusions, binary semantics and row preservation. |
| 09 | Partial | Required research targets tested. Optional upload evaluation remains deferred. |
| 10 | Partial | Version 1.0 and compatibility checks tested. Future changes require review and matching fixtures. |
| 11–17 | Implemented and tested | No imputation, coercion, silent repair, clipping or EDA-derived cutoffs. Invalid data and overflow fail. |
| 18 | Partial | Entire invalid batch rejected. Application prediction handling deferred. |
| 19 | Deferred | Optional application labels and evaluation warning. |
| 20 | Implemented and tested | Safe error messages and private dataset representation. |
| 21–30 | Implemented and tested | Fold-local one-hot policy, zeros for unknowns, exact strings, dash, variable widths and shared behavior. |
| 31–40 | Implemented and tested | LR-only scaling, tree passthrough, constant columns, unchanged indicators and finite results. Final test use deferred. |
| 41–47 | Implemented and tested | Full feature and row retention. No selection, clipping, sampling or synthetic augmentation. |
| 48–49 | Deferred | Factories preserve supplied settings. Predeclare unweighted baselines and any fold-only weight alternatives before experiments. |
| 50 | Implemented and tested | Equal predictors and conflicting labels retained. |
| 51 | Partial | Fixed training path and no writes tested. Official partitions untouched. |
| 52–59 | Implemented and tested | Original lexical fingerprints, conflict grouping, shared folds, aggregate audit and deterministic membership. Actual feasibility confirmed on Windows (Section 6). |
| 60 | Documented | Historical overlap remains a limitation. No membership adjustment. |
| 61–62 | Partial | Fresh factories and fold isolation tested. Future orchestration must enforce provenance. |
| 63–65 | Deferred | Validation-only selection, threshold choice, freeze and final refit. |
| 66 | Implemented and tested | Shared positional fold plan in synthetic pipeline integration. |
| 67 | Partial | Transform state unchanged in tests. UI integration deferred. |
| 68–69 | Documented and constrained | Prior integrity checks disclosed. No final outcomes or overlap identities enter development. Future selection remains gated. |
| 70–79 | Implemented and tested | Leakage checks, profile construction, clone isolation, family and schema rejection. |
| 80 | Partial | Profile differences documented above. Empirical benchmark reporting deferred. |
| 81–86 | Implemented and tested | Canonical float64 CSR including dense fallback, sparse categories, shape and finite checks. |
| 87 | Partial | Ordinary preprocessing stays sparse. Full scoring and resource measurements deferred. |
| 88 | Deferred | Bounded explanation samples in Block 21. |
| 89 | Partial | Single-worker transformer and sequential synthetic folds. Full CV orchestration deferred. |
| 90 | Documented | No extrapolation from matrix storage to process peak. |
| 91–95 | Implemented and tested | Per-fit metadata mapping, name and index integrity, raw coverage and category identity. |
| 96–98 | Synthetic demonstration | Signed contributions grouped before absolute values, with preserved sums. Actual SHAP work deferred. |
| 99 | Deferred | Resolve class 1 from fitted classes_ in later scoring and explanation work. |
| 100 | Implemented and tested | Corrupt mappings, feature order, selectors, encoder configuration and nonfinite learned parameters rejected. |
| 101–108 | Implemented and tested | Shared schema, legacy interfaces, dedicated loader, protected fold plan, factories and fitted mapping API. |
| 109 | Implemented and locally checked | Direct SciPy declaration only. Local freeze pin and target imports confirmed in Block 15.14. |
| 110 | Tested on Linux and Windows | Original 75 dataset and 27 EDA cases unchanged. 189 added tests; 291 passed on Windows. |



## 10. Reproduction and source trail

From the project root, using the pinned Windows virtual environment:

```powershell
$env:PYTHONPATH = (Resolve-Path ".\src").Path
.\.venv\Scripts\python.exe -m pytest tests/unit -q
.\.venv\Scripts\python.exe -m ruff check --no-cache src tests
```

For the training-only diagnostic, copy the Python body in Appendix A into a temporary script outside the repository and run it with the same interpreter **from the project root** (`.\.venv\Scripts\python.exe -B -u <temporary-script-path>`). Do not use Python optimization (`-O`), which disables assertions. The script requires the approved local training data and manifest. Compare counts, digest and output invariants; elapsed times are not expected to be identical. Final protocol tolerances are not established by these checks.

Local source references: `dataset_verification.md`, `eda_analysis.md`, `architecture.md`, `architecture_decisions.md`, `project_structure.md`, `technology_stack.md`, `requirements.md`, `block15_13_validation_report.md`, `block15_13_local_verification_instructions.md`, Block 15.14 and 15.15 operator transcripts. The 15.13 archive SHA-256 was `fbd9d4a69ad7a63779cb8af71b1f53378df47877b04a362698226ccafeab148d`. Final Windows regression and commit are pending Block 15.17.

### Implementation overlay file hashes (as delivered in the ZIP)

These hashes identify delivered bytes; Git may normalize line endings on commit.

| Path | SHA-256 |
|---|---|
| `pyproject.toml` | `db173a1d8843998b29b21ab5257ec7c977bad943a0fe5fff3ba9bbb0f0f5e864` |
| `src/sentinelids/core/contracts.py` | `d6daae2514ce1358a06efa334aa2e7873fc4356d7d7890a80b455f40f3edfda5` |
| `src/sentinelids/core/validation.py` | `c5f542744499985ed0d1be296871bd7e98022a8b5adc57a853a5d0df292b486d` |
| `src/sentinelids/research/dataset.py` | `671fc0fd860a88c2fe8417d142c6ca0d36c7bb9fbb686d88e3d501f155ce103a` |
| `src/sentinelids/research/eda.py` | `dd5ba0e47d2effb307dd077abded683f9022d164a31c93f4bcfe78750eb1646f` |
| `src/sentinelids/research/protocol.py` | `274286133ecbd6e8f23a1e0154c482e2570529e01ff79d98b1b7215bcd03dc87` |
| `src/sentinelids/research/training.py` | `49b267489761f2e966772b05570da488a1d026e09d966ee024d51c7d48b4fb66` |
| `src/sentinelids/core/preprocessing.py` | `8c0a14f54804fcd38f9c62fa6d4d5ef693b77980519df4e12d4170c8718418c6` |
| `tests/unit/conftest.py` | `b405744694dd49c1dd3c70246c31213434917a8c05e5dbb0c2fab2242ddb2fe0` |
| `tests/unit/test_contracts.py` | `752d60e7a950f0d1926aba269b69bf0ab39e24c834a8b506b6c192e3abc1ceee` |
| `tests/unit/test_validation.py` | `1f6535a21294c5571953de1d6f62b55af6560bf0252a0867177a300d84804452` |
| `tests/unit/test_preprocessing.py` | `4546831639e2da847b6fc6be705ffbd934cf31bfac0c9bcce0728849a3a2dd3b` |
| `tests/unit/test_protocol.py` | `92b7cc6cddb42833cd6335cb8e9b9a3d1fb7b09619a2b45d12eb89b4faccbbaf` |
| `tests/unit/test_training.py` | `25c3600dedcf59b59ce1837cb83606c94bcfe968d84a917c0e13f845778666df` |
| `tests/unit/test_training_loader.py` | `aeacc51f0eeacfe6a15c7e666c2a8543513797e672d7d198be645e1ef858bc87` |

## Appendix A. Executed Block 15.15 diagnostic body

Reproduced from the supplied PowerShell transcript, with the console continuation markers removed. This is the actual assertion-based diagnostic, not a production CLI or a full benchmark.

```python
import gc
import time

from collections import Counter, defaultdict
from pathlib import Path
from unittest.mock import patch

import numpy as np
from scipy.sparse import isspmatrix_csr

from sentinelids.core.contracts import (
    PREDICTOR_COLUMNS,
    NUMERICAL_COLUMNS,
    CATEGORICAL_COLUMNS,
    EXCLUDED_COLUMNS,
)

from sentinelids.research import dataset as dataset_module

from sentinelids.research.dataset import load_training_data

from sentinelids.research.protocol import (
    build_validation_folds,
    summarize_folds,
)

from sentinelids.research.training import build_preprocessor


started = time.perf_counter()

root = Path.cwd()

print("=== BLOCK 15.15 ACTUAL TRAINING VALIDATION ===", flush=True)

# ------------------------------------------------
# 1. Verified training-only dataset loader
# ------------------------------------------------

print("\n=== TRAINING-ONLY LOADER ===", flush=True)

expected_digest = (
    "bec7dd5ec88dc2a0ccc7a07879d338395ed"
    "7421750f675fd0339e07dfe0648fa"
)

original_read = dataset_module._read_bounded

accessed_roles = []

allowed_paths = {
    "manifest": dataset_module._MANIFEST,
    "training": dataset_module._FILES["training"],
}


def guarded_read(root, role, path, limit):

    if role not in allowed_paths:
        raise AssertionError("Prohibited dataset role.")

    if path != allowed_paths[role]:
        raise AssertionError("Prohibited dataset path.")

    accessed_roles.append(role)

    return original_read(
        root,
        role,
        path,
        limit,
    )


load_start = time.perf_counter()

with patch.object(
    dataset_module,
    "_read_bounded",
    side_effect=guarded_read,
):
    data = load_training_data(root)

load_time = time.perf_counter() - load_start

assert accessed_roles == ["manifest", "training"]

assert data.dataset_sha256 == expected_digest

X = data.predictors
y = data.target

assert X.shape == (175341, 42)
assert y.shape == (175341,)
assert len(data.group_ids) == 175341

assert tuple(X.columns) == PREDICTOR_COLUMNS

assert not set(X.columns).intersection(
    EXCLUDED_COLUMNS
)

assert X.index.equals(y.index)

assert y.value_counts().to_dict() == {
    0: 56000,
    1: 119341,
}

print("Training SHA256:", data.dataset_sha256)
print("Schema version:", data.schema_version)
print("X shape:", X.shape)
print("y shape:", y.shape)
print("Normal records:", int((y == 0).sum()))
print("Attack records:", int((y == 1).sum()))
print("Accessed roles:", accessed_roles)
print("Loader seconds:", round(load_time, 3))

print("PASS: verified training snapshot")
print("PASS: predictor-target alignment")
print("PASS: prohibited predictors excluded")
print("PASS: training-only bounded read paths")


# ------------------------------------------------
# 2. EDA consistency checks
# ------------------------------------------------

print("\n=== DATASET CONSISTENCY ===", flush=True)

category_counts = {
    name: int(X[name].nunique())
    for name in CATEGORICAL_COLUMNS
}

assert category_counts == {
    "proto": 133,
    "service": 13,
    "state": 9,
}

assert int((X["service"] == "-").sum()) == 94168

assert X["is_ftp_login"].equals(
    X["ct_ftp_cmd"]
)

assert not X.isna().any().any()

print("Category counts:", category_counts)
print("Literal dash count:", int((X["service"] == "-").sum()))
print("Missing values:", int(X.isna().sum().sum()))

print("PASS: EDA category counts reproduced")
print("PASS: identical predictors retained")


# ------------------------------------------------
# 3. Exact fingerprint group verification
# ------------------------------------------------

print("\n=== DUPLICATE GROUP VERIFICATION ===", flush=True)

group_counts = Counter(data.group_ids)

unique_groups = len(group_counts)

duplicate_rows = len(X) - unique_groups

duplicate_groups = sum(
    count > 1
    for count in group_counts.values()
)

group_label_masks = defaultdict(int)

for group_id, label in zip(
    data.group_ids,
    y.to_numpy(),
    strict=True,
):
    group_label_masks[group_id] |= 1 << int(label)

conflicting_groups = sum(
    mask == 3
    for mask in group_label_masks.values()
)

assert unique_groups == 101040
assert duplicate_rows == 74301
assert duplicate_groups == 9748
assert conflicting_groups == 229

print("Unique groups:", unique_groups)
print("Duplicate rows:", duplicate_rows)
print("Duplicate groups:", duplicate_groups)
print("Conflicting-label groups:", conflicting_groups)

print("PASS: original duplicate statistics reproduced")
print("PASS: all rows and labels preserved")

del group_counts, group_label_masks
gc.collect()


# ------------------------------------------------
# 4. Actual grouped validation
# ------------------------------------------------

print("\n=== GROUPED VALIDATION ===", flush=True)

fold_start = time.perf_counter()

folds = build_validation_folds(
    data,
    n_splits=5,
    random_state=42,
)

summaries, membership_digest = summarize_folds(
    data,
    folds,
)

fold_seconds = time.perf_counter() - fold_start

assert len(folds) == 5

coverage = np.zeros(len(X), dtype=np.int8)

groups = np.asarray(data.group_ids, dtype=object)

for fold, summary in zip(
    folds,
    summaries,
    strict=True,
):

    tr = fold.train_indices
    va = fold.validation_indices

    assert not set(tr).intersection(va)

    assert not set(groups[tr]).intersection(
        groups[va]
    )

    assert set(y.iloc[tr]) == {0, 1}
    assert set(y.iloc[va]) == {0, 1}

    coverage[va] += 1

    print(f"\nFold {summary.fold_id}")
    print("  Training rows:", summary.train_rows)
    print("  Validation rows:", summary.validation_rows)
    print("  Training groups:", summary.train_groups)
    print("  Validation groups:", summary.validation_groups)

    print(
        "  Training normal:",
        summary.train_rows - summary.train_attacks,
    )

    print("  Training attack:", summary.train_attacks)

    print(
        "  Validation normal:",
        summary.validation_rows - summary.validation_attacks,
    )

    print("  Validation attack:", summary.validation_attacks)

    print(
        "  Validation attack ratio:",
        round(
            summary.validation_attacks
            / summary.validation_rows * 100,
            4,
        ),
    )

    print("  Group overlap: 0")
    print("  Index overlap: 0")

assert np.all(coverage == 1)

repeat_folds = build_validation_folds(
    data,
    n_splits=5,
    random_state=42,
)

_, repeat_digest = summarize_folds(
    data,
    repeat_folds,
)

assert repeat_digest == membership_digest

for first, second in zip(
    folds,
    repeat_folds,
    strict=True,
):
    assert np.array_equal(
        first.train_indices,
        second.train_indices,
    )

    assert np.array_equal(
        first.validation_indices,
        second.validation_indices,
    )

print("\nMembership SHA256:", membership_digest)
print("Fold construction seconds:", round(fold_seconds, 3))

print("PASS: complete validation coverage")
print("PASS: zero group overlap")
print("PASS: deterministic fold membership")

del repeat_folds, groups, coverage
gc.collect()


# ------------------------------------------------
# 5. Common preprocessing checks
# ------------------------------------------------

def verify_matrix(matrix, expected_rows, width):

    assert isspmatrix_csr(matrix)
    assert matrix.dtype == np.float64

    assert matrix.shape == (
        expected_rows,
        width,
    )

    assert matrix.has_canonical_format

    assert np.isfinite(matrix.data).all()

    assert not np.any(matrix.data == 0)


def matrix_bytes(matrix):

    return (
        matrix.data.nbytes
        + matrix.indices.nbytes
        + matrix.indptr.nbytes
    )


def fitted_state(preprocessor):

    transformer = preprocessor.transformer_

    encoder = transformer.named_transformers_[
        "categorical"
    ]

    categories = tuple(
        tuple(values)
        for values in encoder.categories_
    )

    scaler_state = None

    if preprocessor.model_family == "lr":

        scaler = transformer.named_transformers_[
            "numerical"
        ]

        scaler_state = (
            scaler.mean_.tobytes(),
            scaler.var_.tobytes(),
            scaler.scale_.tobytes(),
            np.asarray(
                scaler.n_samples_seen_
            ).tobytes(),
        )

    return (
        categories,
        scaler_state,
        preprocessor.get_feature_mapping(),
    )


# ------------------------------------------------
# 6. Fold-local preprocessing
# ------------------------------------------------

print("\n=== FOLD-LOCAL PREPROCESSING ===", flush=True)

for fold in folds:

    X_train = X.iloc[fold.train_indices]
    y_train = y.iloc[fold.train_indices]

    X_val = X.iloc[fold.validation_indices]

    expected_width = 39 + sum(
        X_train[name].nunique()
        for name in CATEGORICAL_COLUMNS
    )

    shared_mapping = None

    for family in ("lr", "dt", "rf"):

        step_start = time.perf_counter()

        preprocessor = build_preprocessor(family)

        train_matrix = preprocessor.fit_transform(
            X_train,
            y_train,
        )

        mapping = preprocessor.get_feature_mapping()

        verify_matrix(
            train_matrix,
            len(X_train),
            expected_width,
        )

        assert len(mapping) == expected_width

        assert {
            record.raw_feature
            for record in mapping
        } == set(PREDICTOR_COLUMNS)

        if shared_mapping is None:
            shared_mapping = mapping
        else:
            assert mapping == shared_mapping

        encoder = (
            preprocessor.transformer_
            .named_transformers_["categorical"]
        )

        for name, categories in zip(
            CATEGORICAL_COLUMNS,
            encoder.categories_,
            strict=True,
        ):
            assert set(categories) == set(
                X_train[name]
            )

        if family == "lr":

            scaler = (
                preprocessor.transformer_
                .named_transformers_["numerical"]
            )

            expected_means = (
                X_train[list(NUMERICAL_COLUMNS)]
                .to_numpy(dtype=np.float64)
                .mean(axis=0)
            )

            np.testing.assert_allclose(
                scaler.mean_,
                expected_means,
                rtol=1e-9,
                atol=1e-9,
            )

            assert int(
                scaler.n_samples_seen_
            ) == len(X_train)

        state_before = fitted_state(preprocessor)

        validation_matrix = preprocessor.transform(
            X_val
        )

        verify_matrix(
            validation_matrix,
            len(X_val),
            expected_width,
        )

        assert fitted_state(
            preprocessor
        ) == state_before

        print(
            f"Fold {fold.fold_id} | "
            f"{family.upper()} | "
            f"Width {expected_width} | "
            f"Train MiB {matrix_bytes(train_matrix) / 2**20:.2f} | "
            f"Validation MiB {matrix_bytes(validation_matrix) / 2**20:.2f} | "
            f"Seconds {time.perf_counter() - step_start:.2f} | PASS",
            flush=True,
        )

        del preprocessor
        del train_matrix
        del validation_matrix

        gc.collect()

    del X_train, X_val, y_train
    gc.collect()

print("\nPASS: all 15 fold-local profiles")
print("PASS: training-only learned categories")
print("PASS: training-only LR statistics")
print("PASS: unchanged validation state")
print("PASS: common feature mapping per fold")


# ------------------------------------------------
# 7. Full-training diagnostic preprocessing
# ------------------------------------------------

print("\n=== FULL TRAINING DIAGNOSTICS ===", flush=True)

shared_mapping = None

for family in ("lr", "dt", "rf"):

    step_start = time.perf_counter()

    preprocessor = build_preprocessor(family)

    matrix = preprocessor.fit_transform(X, y)

    mapping = preprocessor.get_feature_mapping()

    verify_matrix(
        matrix,
        175341,
        194,
    )

    assert len(mapping) == 194

    assert [
        record.transformed_index
        for record in mapping
    ] == list(range(194))

    raw_counts = Counter(
        record.raw_feature
        for record in mapping
    )

    assert len(raw_counts) == 42

    for name in NUMERICAL_COLUMNS:
        assert raw_counts[name] == 1

    assert raw_counts["proto"] == 133
    assert raw_counts["service"] == 13
    assert raw_counts["state"] == 9

    if shared_mapping is None:
        shared_mapping = mapping
    else:
        assert mapping == shared_mapping

    dense_equivalent_bytes = (
        matrix.shape[0] * matrix.shape[1] * 8
    )

    csr_bytes = matrix_bytes(matrix)

    density = matrix.nnz / (
        matrix.shape[0] * matrix.shape[1]
    )

    assert density <= 42 / 194

    # Only a small diagnostic sample becomes dense.
    sample = matrix[:100].toarray()

    assert sample.shape == (100, 194)
    assert np.isfinite(sample).all()

    print(f"\nModel: {family.upper()}")
    print("  Shape:", matrix.shape)
    print("  Format:", matrix.format)
    print("  Dtype:", matrix.dtype)
    print("  Nonzero entries:", matrix.nnz)
    print("  Density percent:", round(density * 100, 4))
    print("  CSR bytes:", csr_bytes)
    print("  CSR MiB:", round(csr_bytes / 2**20, 4))

    print(
        "  Dense equivalent MiB:",
        round(dense_equivalent_bytes / 2**20, 4),
    )

    print(
        "  Matrix storage savings percent:",
        round(
            (1 - csr_bytes / dense_equivalent_bytes)
            * 100,
            4,
        ),
    )

    print("  Mapping records:", len(mapping))
    print("  Raw feature coverage:", len(raw_counts))
    print("  Bounded dense sample:", sample.shape)

    print(
        "  Seconds:",
        round(time.perf_counter() - step_start, 3),
    )

    print("  Status: PASS", flush=True)

    del matrix, sample, preprocessor
    gc.collect()


# ------------------------------------------------
# 8. Final checks
# ------------------------------------------------

assert X.shape == (175341, 42)
assert y.value_counts().to_dict() == {
    0: 56000,
    1: 119341,
}

print("\n=== FINAL VALIDATION ===")

print("PASS: actual training dataset verified")
print("PASS: all 42 raw predictors retained")
print("PASS: exact duplicate groups reproduced")
print("PASS: five deterministic grouped folds")
print("PASS: all 15 fold-local transformations")
print("PASS: all three full-training profiles")
print("PASS: 194 transformed features")
print("PASS: CSR float64 output")
print("PASS: complete feature mappings")
print("PASS: no classifier training requested")

print(
    "Total diagnostic seconds:",
    round(time.perf_counter() - started, 3),
)

print("\nBLOCK 15.15 ACTUAL TRAINING VALIDATION PASSED")

```
