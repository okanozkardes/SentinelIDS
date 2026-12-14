# SentinelIDS | Current-run dashboard

Block 23 · 14 December 2026 · Development implementation (synthetic scope)

The dashboard is a read-only projection of the existing Block 22 session snapshot. It does not invoke admission, scoring, SHAP, training, model loading, audit writes, benchmark reads or optional evaluation. The existing core integrity check reconciles the exact batch token, digest, model, run, ordered predictions and counts before display. A selection mismatch or invalid aggregate fails closed through the existing UI error boundary; no new result is published. The model and run identities and registered decision threshold remain visible. No approved production release exists.

## Views and measures

| Element | Definition |
|---|---|
| Accepted rows | Number of predictions in the current checked result, not an input-file line count. |
| Normal / attack indications | Counts of stored class 0 / class 1 decisions. They sum to the number of accepted rows. |
| Attack indication share | Class 1 count divided by accepted rows; display as a percentage with two decimal places. It is neither recall nor the ground-truth attack prevalence. |
| Decision distribution | Two bars with the same counts. |
| Attack score distribution | Ten fixed bins [0.0,0.1), ...,[0.9,1.0]. The final interval includes 1.0. Binning uses the original finite score, not its rounded display or an approximation of a class decision. |
| Upload evaluation | Only an already explicitly requested, current-run measurement. Check run/digest/model, evaluation scope, label eligibility, threshold and predicted class totals. Preserve undefined values and reasons. No benchmark substitution. |
| Row decisions | Generated row key, displayed score and stored decision, 25 per page. No raw predictors, uploaded metadata, labels, filename or digest. |

Both charts carry only fixed labels and aggregate integer counts (2 and 10 records respectively). There is no per-row chart series, export action, new dependency, shared cache or persistent store. Built-in data export remains disabled by the verified launch profile. The local operator can still copy displayed values. Aggregation takes O(N) time and O(1) additional storage apart from the fixed ten bins; existing core verification has its own costs. These are algorithmic bounds, not measured runtime or total memory guarantees. The 100,000-row limit is checked again. Row decisions continue to use the same presentation routine in Analysis and Dashboard, with separate view-specific widget keys.

A missing snapshot yields an empty state, not zero attack claims. Reset, expiry and changes to selections continue to discard the prior snapshot under the Block 22 coordinator. Navigation does not create a new analysis or audit event. All alert-generation and review functionality remains pending Block 24; an attack indication count is not an alert count. Benchmark remains empty. No threshold selection, experimental freeze or actual data access occurs in this block. FR-05 has component coverage only; whole-system acceptance remains open, including alerts and approved model availability. SEC-13, Windows audit permission verification and the previously skipped symlink test remain open. No change to the production loader or security settings is authorized.
