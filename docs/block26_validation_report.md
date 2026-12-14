# Block 26 — Validation report (pre-Windows)

Baseline: `5befa90d329b3933c080b6834f52740ee5894fc0`. Operator output verifies Block 25's five-file commit and synchronized main; local checkout in the assistant environment is the Checkpoint 06 snapshot plus the exact Block 25 overlay, not a live Git checkout.

Assistant environment: Python 3.13.5, scikit-learn 1.8.0, SHAP 0.50.0, pytest 9.0.2, NumPy 2.3.5, pandas 2.2.3; Streamlit and Ruff unavailable. This is not the supported pinned environment. First test command failed to import `sentinelids` because the alternate configuration did not set the source path. Repeated with `PYTHONPATH=src`, strict warnings, and browser excluded: four passed, one failed, one deselected (2.17 s). The RF workflow failed at the local explanation with `computation`; the existing `_tree_shap` gate explicitly rejects SHAP versions other than 0.54.1. No version gate was bypassed or changed. Browser and full SHAP workflows remain unverified locally. No source modification was necessary to accommodate these environment constraints.

Pinned Windows focused six-case run, full regression, Ruff, dependency check and JUnit reconciliation remain pending. A successful pinned run is required before Git closure. No actual model training, official test partition, production deserialization, durable journal acceptance, or SEC-13 closure is claimed.
