# SentinelIDS | Random Forest explanations

**Block 21 · 14 December 2026 · Component policy `rf-shap-v1` · Input schema 1.0**

## Research question and scope

EQ3 asks whether a Random Forest (RF) prediction can be explained consistently and what extra computation an explanation requires. Consistency here has an operational definition. For an identified row, an additive decomposition must recover the same class-1 score as the [detection engine](intrusion_detection_engine.md), before and after grouping encoded columns. A sampled summary must follow reproducibly from those signed row-level quantities. The experiment uses generated data and the project's fitted preprocessing pipeline. Its results concern arithmetic and software behavior. Real-model results, interaction studies and controlled overhead estimates remain open.

The [architecture decisions](architecture_decisions.md) separate prediction and explanation. A successful prediction remains usable when an optional explanation fails. Only an already bound synthetic RF is eligible. The model ID suffix refers to the provisional RF03 threshold of 0.5. A fixture may have a different number of trees and depth. The decision rule is unchanged. Class 1 means Attack and class 0 means Normal. A model indication cannot confirm an intrusion.

## Calling contract

The caller supplies the exact engine, admitted batch and complete prediction returned for that binding. For example, given a generated fixture with at least two rows, the following calls request a local explanation for the second row and a sampled summary.

```python
from sentinelids.core.explanations import Unavailable, explain_global, explain_local

def inspect_fixture(engine, batch):
    prediction = engine.predict(batch)
    local = explain_local(engine, batch, prediction, row_key=1)
    sample = explain_global(engine, batch, prediction, count=100)
    if isinstance(local, Unavailable):
        return prediction, local.reason
    if isinstance(sample, Unavailable):
        return prediction, sample.reason
    return prediction, local, sample
```

The interfaces accept neither a bare estimator nor a path, explainer, background, threshold or caller-supplied sampling seed. An unsupported LR or DT binding yields `unsupported-model` without transformation or SHAP. Every success is a frozen, slotted record. Ordered tuples of `FeatureValue` pairs use all 42 raw names in schema order. Ordering is independent of magnitude.

| Record | Interpretation |
|---|---|
| `Evidence` | Run UUID, input SHA-256, schema, model reference including version and threshold, fitted class order, class-1 index, width, baseline, scale, background policy, policy version, error maxima and wall times. |
| `LocalExplanation` | Evidence, exact zero-based row key, stored unrounded score, grouped reconstruction minus stored score, signed contributions. Positive values raise the reconstructed score relative to the baseline. |
| `GlobalExplanation` | Evidence, sorted selected keys, eligible population, requested and effective counts, seed and sampling policy, mean absolute grouped importance. |
| `Unavailable` | Fixed reason and elapsed seconds only. There is no partial row vector or summary. |

These private records exclude raw inputs, labels, encoded names, category values, matrices, estimators and exception objects. Success representations omit their fields. Digests, keys and explanations still carry information about the batch and must remain private. No application cache, automatic export, logging or benchmark write is introduced.

## Identity, alignment and score integrity

1. Require built-in integer arguments. A local key must exist. A global count must lie in 1–100 inclusive. Reject invalid types, including booleans, before transforming or computing attributions.
2. Revalidate the immutable batch via its snapshot and the complete result via Block 20 checks. Reconcile the token, run UUID, input digest, schema, model reference, threshold, every ordered key, finite score, decision, totals and ordered row digest. Duplicate predictor vectors retain separate keys. Identical CSV bytes admitted again have a different run and token.
3. Verify the fitted pipeline, class metadata, tree dimensions and [feature mapping](preprocessing.md). The engine now records an internal SHA-256 of the ordered mapping records, class arrays and forest state at RF binding. Tree node counts, children, split features, thresholds, missing directions, path weights and node values are included. Check it before the selected transformation and again before publication. This catches, for example, changes in path weights that leave the selected score unchanged. The final checks also reconcile the prediction and object identities.
4. Select the original rows by position in the verified contiguous index. Check the keys around the frozen transform. Require canonical finite float64 CSR of the exact dimensions, no stored zeros and finite float32 conversion for the tree implementation. Verify that the dense copy preserves every nonzero coordinate and value and introduces no extra nonzeros.
5. Recompute RF probabilities on the selected sparse matrix and dense copy. The shared attack-score validator requires two finite probability columns in range with unit row sums. Check agreement between both arrays and between each selected attack score and its stored counterpart. Use absolute tolerance `1e-12` with zero relative tolerance, consistent with the [engineering parity policy](model_persistence.md). Repeating the same fitted computation allows only a small floating-point discrepancy. Require identical decisions separately, even within tolerance at the threshold.

The digest detects accidental state changes within a trusted process. It supplies no provenance, authentication or protection against arbitrary Python code. The caller must protect the fitted objects and prevent concurrent changes. Block 19 still verifies package source bytes independently. The changed source invalidates earlier candidates for current admission. Historical candidate manifests retain their original pending policy fields. No historical artifact is relabeled, loaded or approved by this component. Production loading remains disabled and SEC-13 remains **open**.

## Estimand and verification

Policy `rf-shap-v1` uses SHAP 0.54.1 TreeExplainer with `data=None`, `feature_perturbation="tree_path_dependent"` and `model_output="raw"`. The call to `shap_values` sets `approximate=False` and `check_additivity=True`. The reference depends on the fitted trees' path weights, which reflect training and bootstrap sampling. No uploaded record acts as an explicit background. A different perturbation model could allocate credit differently. No alternate explainer or perturbation policy is selected on failure.

For an input of shape \(m\times p\), the pinned contract requires a float64 expected-value vector of length two and a finite float64 attribution tensor of shape \((m,p,2)\). Reject masked arrays, unexpected axes, single-output substitutes and nonfinite values. The baseline must be consistent with two probability components within the parity tolerance. Recover the unique index \(k\) of label 1 from fitted integer classes. Internal tree class codes are the encoded positions 0 and 1.

For each row \(i\) and each output \(c\), check the relation

\[
\left|b_c+\sum_{j=1}^{p}\phi_{ijc}-\widehat p_{ic}\right|\le 10^{-6}.
\]

Here \(b_c\) is the TreeExplainer expectation and \(\widehat p_{ic}\) is the corresponding RF probability. The raw scale depends on the estimator. Its probability interpretation for this stack is supported by the pinned synthetic computations and checked on each request. The output being explained is the unrounded score. The threshold, hard decision and observed label have no part in the attribution calculation.

The predeclared absolute tolerance of \(10^{-6}\) permits small errors from tree evaluation and summation over many terms while keeping the same absolute bound near zero. All comparisons use zero relative tolerance. The independent check supplements SHAP's internal check. It provides no calibration evidence. For the attack output, compare both the transformed and grouped reconstructions against the stored, sparse and dense scores and against one another. Record the largest absolute errors against the stored score and the maximum probability parity discrepancy. Any failed row invalidates the request.

## Signed grouping and sampling

The validated mapping assigns every transformed index exactly once. RF preserves the 39 numerical inputs and one-hot encodes proto, service and state. Category names can contain separators, so the algorithm uses explicit origins. An unseen category can produce an all-zero indicator group whose contribution may still be nonzero because split paths depend on absence as well as presence.

For each raw feature \(g\), let \(J_g\) contain its encoded positions. The local attribution and sample importance are

\[
\Phi_{ig}=\sum_{j\in J_g}\phi_{ijk},\qquad
I_g=\frac{1}{m}\sum_{i\in S}|\Phi_{ig}|.
\]

For example, two encoded columns with contributions (5, −4) and (−6, 2) across two rows yield signed totals 1 and −4. The summary is 2.5. Taking absolute values before grouping would give 8.5 and discard cancellation. This algebraic test uses deliberately artificial values. Grouping preserves a transformed-feature decomposition. It does not recompute Shapley values for a game whose players are the raw features.

A local request uses only its specified key. For a global request, all \(N\) rows of the current admitted batch are eligible. Set \(m=\min(N,\text{count})\), with default count 100. A fresh NumPy `Generator(PCG64(42))` selects positions uniformly via `choice(N, size=m, replace=False)`. Sort the positions and record the corresponding keys. No label, decision or score influences selection. Reproducibility presumes the same ordered input and pinned stack. The seed alone cannot identify the sample.

Repeated rows receive repeated sampling opportunities. Correlation, redundant features and alternative tree splits can redistribute attribution. Mean absolute values omit direction and may obscure subgroup variation or rare behavior. The summary describes the selected rows only. Neither the local nor global statistic proves a causal mechanism, detection quality, representativeness or improved human decisions.

## Bounds, timing and failure semantics

Before the selected transform, densification or SHAP call, enforce \(24mp\le 8{,}388{,}608\) bytes. One dense input and two attribution outputs each use eight bytes per cell. At 100 × 194 this estimate is 465,600 bytes. Width comes from the fit. This estimate excludes the batch snapshot, CSR buffers, temporary arrays, model state, SHAP internals and native allocations. Batch and prediction checks can scan all rows. Digest checks scale with forest size. Only selected rows enter transformation and TreeExplainer. The bound supplies no process memory, CPU time or availability guarantee.

Both successful durations use `perf_counter` wall seconds. `elapsed_seconds` starts on entry to the shared request handler and ends after final integrity checks and error calculations, before assembling the final records. Failure time ends at construction of the unavailable state. `compute_seconds` starts immediately before selected slicing and ends after transformation, parity, SHAP, output checks, grouping and feature tuple construction. This includes explainer construction and any first-use SHAP import. It excludes initial snapshot, sampling, outer checks and final revalidation. Neither measure includes prior fitting, CSV admission, initial prediction, rendering or export. Record warm-up separately in future controlled measurements.

| Reason | Action |
|---|---|
| `invalid-request`, `dense-limit` | Correct the key or count, or reduce the sample within the configured budget. |
| `prediction-contract`, `model-contract`, `state-drift` | Discard the explanation request. Re-establish a consistent trusted run before retrying. |
| `unsupported-model` | Disable explanation for the selected family. |
| `transformation`, `score-mismatch` | Suppress the explanation and review the fitted mapping and prediction correspondence. |
| `shap-computation`, `shap-output`, `additivity` | Suppress the entire explanation. Review the pinned runtime, tensor contract and reconstruction. |
| `warning`, `resources` | Report an unavailable state and retry only after correcting the underlying condition. |

Warnings become exceptions in a scoped context. Public failures carry only a fixed category and elapsed time. The core provides no process-wide job guard, audit rotation or secure erasure. Concurrent application coordination remains outside this block.

## Traceability and limitations

| Project obligation | Component evidence | Still open |
|---|---|---|
| FR-06, FR-07, C2, EQ3, ADR-05 | [Mandatory real SHAP tests](../tests/unit/test_explanations.py), local and sampled outputs, parity, signed grouping and additivity | Approved final RF, operator display, usability and integrated acceptance |
| NFR-01, NFR-03, SR-06, SEC-12, T05 | Sample and dense limits, atomic rejection and successful retry | Single active workload, transport controls and bounded audit storage |
| NFR-02, NFR-09, EQ2, EQ3 | Separate request and compute durations | Controlled workload, memory method, overhead comparison and latency targets |
| NFR-05, NFR-08, SR-05, T04 | Separate core API, immutable private records, label isolation and safe failure categories | CI, application lifecycle, offline observation and publication review |
| SR-02, SR-07, SR-08 | No loader or release-policy change, no research writes | Independent trust evidence, SEC-13 and freeze before final scoring |

The original 30 requirements, 15 security cases, ADR-01–07 and PP-01–110 stand. C1 retains the existing literature record. C3 and EQ1 still require the frozen comparison. C4 and EQ4 require independent reproduction and release evidence. This document supports the method and limitations sections of the future chapter. It makes no new literature verification or final empirical claim. The [requirements](requirements.md), [risk register](threat_model.md), [RF design](random_forest.md) and [technical references](technology_stack.md#technical-references-for-the-design) retain their original scope.
