# SentinelIDS | Intrusion detection engine

**Block 20 · 14 December 2026 · Component implementation for controlled synthetic verification**

The engine answers a narrow question. Given an admitted batch and an independently trusted in-memory pipeline, can every flow be traced to exactly one checked binary indication? An operator may separately request metrics for the same batch if all labels are usable. This component makes no claim about operational accuracy, calibrated risk, traffic origin, real deployment or a final model choice. See [architecture](architecture.md), [ADRs](architecture_decisions.md), [requirements](requirements.md), [threat model](threat_model.md), [preprocessing](preprocessing.md) and [persistence](model_persistence.md).

## Interfaces and flow

1. At TB1, call `core.validation.admit_csv(data: bytes, *, limits=UploadLimits())`. Only the immutable byte snapshot enters. A future transport adapter must limit reads before allocating this snapshot. File extensions and MIME cannot authorize content. No path, decompression, filename, model or threshold input exists.
2. Admission returns a private `ValidatedBatch`. Inspect `evaluation_eligible`, `evaluation_reason` and `warning` independently of prediction. The run receives a fresh UUIDv4. The lowercase SHA-256 covers every byte including optional BOM, quoting, line endings and ignored metadata. Equality with this digest identifies content and cannot establish authenticity.
3. The trusted test harness binds a previously fitted, separately generated synthetic Pipeline using `core.scoring.DetectionEngine(pipe, family="dt")`. The same interface supports `lr` and `rf`. The family is the trusted caller's declaration, cross-checked against the fitted profile. The binding assigns a fresh UUIDv4 version, a synthetic ID and a code-owned threshold. Rebinding creates a different identity even for the same Python object. The API has no release identity parameter.
4. `engine.predict(batch, batch_size=1024)` publishes one complete `PredictionResult` after all checks. The result has no target, predictor, estimator, raw identifier or metadata text. A future consumer can address a row by run ID, model version and zero-based row key, checking the digest and schema before use.
5. Only an explicit `engine.evaluate(batch, result)` request returns `UserInputEvaluation`. Its scope is `user-input-only`. Rejection leaves the completed prediction unchanged. There are no automatic evaluations, writes or benchmark updates.

### Generated example

The following function receives a protected Decision Tree pipeline from the synthetic test harness. Its input rows are independent of the fitting rows. The ordinary prediction call works with the label column omitted too.

```python
from sentinelids.core.contracts import PREDICTOR_COLUMNS
from sentinelids.core.scoring import DetectionEngine
from sentinelids.core.validation import admit_csv

def synthetic_example(fitted_test_tree, *, request_metrics=False):
    columns = (*PREDICTOR_COLUMNS, "label")
    flow = dict.fromkeys(PREDICTOR_COLUMNS, "0")
    flow.update(proto="unseen", service="-", state="FIN", dur="2e-1")
    lines = [",".join(columns)]
    for label in ("0", "1"):
        lines.append(",".join([*(flow[k] for k in PREDICTOR_COLUMNS), label]))
    batch = admit_csv("\n".join(lines).encode("utf-8"))
    engine = DetectionEngine(fitted_test_tree, family="dt")
    predictions = engine.predict(batch, batch_size=1)
    assert predictions.normal + predictions.attack == 2
    if request_metrics and batch.evaluation_eligible:
        return predictions, engine.evaluate(batch, predictions)
    return predictions, None
```

The two equal feature vectors keep distinct row keys despite conflicting labels. Executable cases with real scikit-learn fixtures are in [engine tests](../tests/unit/test_detection_engine.py) and [admission tests](../tests/unit/test_upload_validation.py).

## TB1 limits and data semantics

| Dimension | Inclusive ceiling | Enforcement and rationale |
|---|---:|---|
| Input | 67,108,864 bytes | Existing 64 MiB application budget, checked before parsing or decoding. |
| Data records | 100,000 | Header excluded. The next logical row fails immediately. No truncation. |
| Fields per record | 45 | 42 required predictors and up to 3 optional fields. A further delimiter fails before allocating another field. |
| Logical record | 65,536 bytes | Matches the conservative research ceiling. Includes separators, encoded fields and quoted newlines. Excludes initial BOM and terminating LF or CRLF. |
| Encoded field | 4,096 bytes | Includes quotes and doubled quotes. Limits a single token's scan, decoding and numeric conversion while allowing long unseen categories. |
| Prediction call | 1,024 rows | Default and maximum. Bounds the transient transformed slice and its two probability columns. A smaller positive built-in integer is permitted. |

Record, field and chunk bounds are provisional engineering decisions. No empirical capacity, latency target, accuracy guarantee or experimental freeze follows. All injected budgets must be exact positive integers at or below their respective ceilings. The separate research loader, its fixed paths, verification, lexical grouping policy and budgets remain unchanged.

The local byte scanner reads one logical record at a time. It recognizes ASCII comma, escaped doubled quotes inside whole quoted fields, LF or CRLF, an optional last terminator and at most one leading UTF-8 BOM. It bounds searches before slicing or decoding. A quoted newline remains inside its field. Bare quotes, trailing characters after closing quotes, malformed UTF-8, NULs anywhere, blank rows, ragged widths and empty tables fail. Compressed inputs are never expanded and fail the plain CSV contract. No global CSV parser settings change. Header names are checked before pandas sees them. Order may vary, names are exact and unique, and the only optional columns are id, attack_cat and label.

The canonical 42 names and their 39 numerical and three categorical subsets come from core/contracts.py. ASCII decimals may have a sign, fractional part and signed decimal exponent. They must fully match the research lexical grammar and produce finite float64. There is no whitespace repair, clipping, extrema filter, imputation, resampling or merging. Ordinary float64 conversion has finite precision. The existing is_safe_category check preserves printable nonblank strings, including exact dash and unfamiliar Unicode, and rejects controls and formula-like prefixes. Fitted unknown handling uses the existing all-zero indicator group. Unknowns can degrade predictions.

Structurally valid id and attack_cat cells are discarded even if repeated, empty or uninterpretable. They do not define keys. Optional label must decode to exactly 0 or 1. Absence gives `label-absent` and no target. One invalid or missing cell gives `invalid-label`, a fixed warning and no target for the entire batch. A missing field that changes row width remains a structural rejection. An otherwise valid single-class target is eligible.

The admitted representation holds immutable numeric byte columns, tuples of categorical strings, optional separate unsigned label bytes and contiguous integer keys 0 through N−1. It discards raw CSV. Each pandas projection is newly constructed. Both admission and prediction revalidate ordered finite predictors, key type and cardinality, and any supervised target and exact alignment with require_both_classes=False. Only the predictors reach the pipeline. Memory includes the incoming bytes during admission, typed columns, temporary copies, strings, a working frame and O(N) complete results. Chunking bounds inference work per call, not total process memory. Python and library allocations, host resources and abrupt process termination remain limitations.

## TB2, score semantics and integrity

The protected caller and fitted object are prerequisites. A type test, dataclass, UUID or digest cannot approve executable content. Never connect an uploaded estimator, engineering harness or unverified deserializer to this interface. Production load_approved continues to reject with release-disabled. SEC-13 remains **OPEN** because separate identities and effective denial of modification have yet to be demonstrated.

Block 19 hashes every package Python source in bundles.source_digest. The new code changes working_source_sha256. inspect_candidate reconstructs the expected manifest before any candidate can load. Old engineering bundles therefore fail admission under this code. Preserve those historical bytes, approvals and ledgers untouched. A future authorized fresh bundle ceremony and independent approval are required before real-model runtime acceptance. No digest substitution, approval reuse, alternate deserialization, release gate or actual refit occurs here.

| Fixture ID | Exact classifier | Engineering reference | Provisional cut |
|---|---|---|---:|
| synthetic-LR02 | LogisticRegression | LR02 | 0.5 |
| synthetic-DT02 | DecisionTreeClassifier | DT02 | 0.4 |
| synthetic-RF03 | RandomForestClassifier | RF03 | 0.5 |

The suffix identifies the threshold reference only. The synthetic fits have their own small training data and test settings. Each binding checks exact Pipeline and steps preprocessor then classifier, no cache or verbosity, exact SentinelPreprocessor family, fitted mapping, selectors, canonical schema order, estimator width and class labels. LR coefficient and intercept dimensions and finiteness, tree dimensions, binary outputs and forest cardinality are checked. Checks run again before prediction. The fold-specific dimensions and constructor verification in bundles.fitted belong to the independent artifact gate. A future approved release would require a separate trusted binding policy. No such policy exists here.

The original research.training.attack_scores name now references core.scoring.attack_scores. Research publication retains the same function. Classes must be a nonmasked integer array of shape (2,) with exactly 0 and 1. The two floating probability columns must be finite, within [0,1], unmasked and correctly sized, with row sums within absolute 1e-12 of one and zero relative tolerance. The unique class-1 position determines the attack score. The engine accepts scalar scores up to float64 width and promotes narrower values before comparing. A score greater than or equal to the unrounded cut means Attack (1), otherwise Normal (0). No estimator predict, calibration or rounding occurs.

Contiguous slices preserve original keys, including repeated predictors. Pipeline.predict_proba runs the existing frozen transformations, LR scaling or DT/RF numerical identity and sparse encoding. Keys and classes are checked around inference. The trusted estimator must preserve positional order internally since probability arrays carry no row IDs. No model hash per chunk, refitting or thread reconfiguration occurs. The caller must prevent concurrent model mutation. Scoped warning filters also require future application coordination.

Only after the last slice does the engine publish immutable rows and reconciled counts. A SHA-256 over ordered big-endian uint32 key, binary64 score and uint8 decision triples detects accidental changes. A private object token ties the result to the original admitted instance without retaining its contents. This is in-process consistency checking only. Python callers with arbitrary code execution remain trusted. There is no persistent prediction format.

## Explicit evaluation and failures

Evaluation checks the batch token, schema, run, digest, version, model ID, family, cut, ordered keys, decisions, row digest and totals. The existing binary_metrics receives identically keyed target and score Series. Attack is positive. The confusion matrix has actual rows and predicted columns ordered Normal, Attack, giving TN and FP in the first row, FN and TP in the second. Measurement.values() supplies accuracy, precision, recall, F1, FPR, FNR and ROC-AUC. Measurement.reasons() identifies zero_denominator and single_class. Undefined values stay None. Predicted positive and negative totals and actual positives must reconcile.

In the synthetic hand check, labels (1,0,1,0,0) and scores (0.9,0.8,0.4,the float immediately below 0.4,0.1) give TP 2, TN 2, FP 1 and FN 0 at 0.4. Five of six positive–negative pairs are concordant. Thus accuracy and F1 are 0.8, precision 2/3, recall 1, FPR 1/3, FNR 0 and ROC-AUC 5/6. These are fixture expectations only.

| Public failure | Meaning and response |
|---|---|
| InputError | Unsupported bytes, malformed CSV, header, value, encoding or batch contract. Reject the import and correct the source. |
| LimitError | Invalid budget or slice size, byte, row, record, field, column or admission resource limit. Reduce the request. |
| CompatibilityError | Invalid model reference or incompatible fitted pipeline. Disable that binding without fallback. |
| ComputationError | Warning, resource failure or invalid output during inference. Discard all temporary predictions and retry only after correction. |
| EvaluationError | Missing eligibility, stale or inconsistent result, metric warning or failure. Retain the complete prediction. |

Expose only constant categories and safe warnings. Never serialize exception traces, locals, filenames, row contents or arbitrary estimator text. A future coordinator must provide admission-attempt IDs for rejected imports, busy handling, stale-view invalidation, audit coverage, transport limits, private lifetime and reset. No secure erasure, UI, alert, export or SHAP acceptance is implied.

## Traceability and research implications

| Requirements | Component evidence | Remaining boundary |
|---|---|---|
| FR-01, FR-02, SR-01, SR-06, NFR-01 | SEC-01–04 and SEC-14 cases cover raw admission, limits, predictor isolation and unseen values. | Framework, concurrency, explanations and log budgets. |
| FR-03, SR-02, NFR-05 | Three synthetic pipelines, shared helper, import-direction tests, retained SEC-05 regression. | Independent TB2, CI and SEC-09 review. SEC-13 remains open under SR-07. |
| FR-05, NFR-03, NFR-08, SR-05 | Reconciled totals, safe recovery and scope metadata support SEC-04, SEC-05 and SEC-07. | Session, display, SEC-06 audit, SEC-08 publication review and SEC-11 offline observation. |
| FR-12, SR-08 | Explicit hand-count and isolation cases support SEC-14. | Official test remains sealed. No benchmark evidence is written. |

The 30 requirements, 15 SEC cases, ADR-01–07 and PP-01–PP-110 remain in force. Component tests do not grant system acceptance. C1 retains the existing literature catalogue. C2 gains a bounded detection component. C3 gains common decision semantics. C4 gains synthetic regression and an inventory. EQ1 still needs a controlled comparison. EQ2 still needs resource measurements. EQ3 still needs RF additivity and overhead checks. EQ4 still needs a controlled reproduction. The final experiment is unfrozen. No benchmark ranking, independent replication, operational efficacy or new literature verification is claimed.
