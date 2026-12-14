# Block 25 | Package-builder validation (not Windows closure)

## Input integrity

Checkpoint 06 handoff archive read directly. All listed SHA-256 manifest entries passed; the 85 selected tracked snapshot hashes matched their files. Local evidence records HEAD and remote main as `f33e643265884e315ea2430a478564f517c619b8`, clean tracked tree and Block 24 closure. This is supplied operator evidence, not a live remote check. Corrected `tests/unit/test_block22.py` SHA-256 remains `d5cdbda438262b5bda917158644ed5e4e6552ef30775f23d00508d4a985b2971`.

## Observed validation in the alternate sandbox

- Python 3.13.5, pytest 9.0.2, NumPy 2.3.5, pandas 2.2.3, SciPy 1.17.0, scikit-learn 1.8.0, SHAP 0.50.0. These are not the pinned Windows versions. Streamlit and Ruff are unavailable. No dependency change or installation attempted.
- Before the overlay, `python -m pytest --collect-only -q tests/unit` returned 1,038 collected cases and four collection errors (Block 22/23/24 UI: no Streamlit; test_training: unsupported LR alpha API). Retained as environment limitations, not claimed as a full pass. No old suite was executed in this environment.
- `python -m pytest -q -W error tests/unit/test_block25_unit_contracts.py`: **19 passed in 1.50s**, no reported warnings/errors. These are isolated synthetic tests and temporary file operations only. No actual training, model loading, official test data or audit storage access.
- `python -m compileall -q src tests tools`: exit 0. Existing source and tests preserved. Ruff and pinned Windows checks not run here.

## Pending Windows gate

Expected focused 19/19, full 1,199 collected (1,198 passed, one previously documented symlink privilege skip; or 1,199 passed), per-file count reconciliation with the inventory, Ruff, compileall, pip check and exact dependency pins. Do not treat this report as Windows acceptance. No commit or push performed by the package builder. SEC-13 remains OPEN; Windows private audit storage unverified; SEC-15 not passed. Do not advance to Block 26 until the local gate and Git closure are evidenced.
