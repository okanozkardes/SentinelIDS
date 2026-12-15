# Block 30 — Validation evidence

The supplied aggregate SHA-256 matched the operator-provided Block 29 closure pin. All 30 attempt summaries passed the schedule, model, threshold, confusion-support, metric, timing, throughput, SHAP and RSS contract checks. Six classification metrics were recomputed from counts; ROC-AUC was not recomputed. The descriptive summary was generated from these verified records.

The 25 focused synthetic tests passed in the analysis environment. The tests cover sample SD, zero SD, missing and unmatched observations, fit-level aggregation, matched differences, schema/measurement drift and invalid JSON/pins. The complete prior regression suite and model fits were not rerun. Local Windows Ruff, compileall, dependency and focused test verification are pending. The installer uses the unchanged pinned project interpreter and compares the local aggregate-derived summary against the delivered summary before installing any files.

No independent human review or raw data validation is implied by this analysis. SEC-13 remains OPEN; production model loading, export and release remain blocked.
