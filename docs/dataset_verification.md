# UNSW-NB15 dataset verification

**SentinelIDS | Block 13 | 13 December 2026**

## Provenance and permitted use

The operator reported obtaining the dataset through the download link on the
[official UNSW research page](https://research.unsw.edu.au/projects/unsw-nb15-dataset).
The supplied `ReadMe.pdf` and `The UNSW-NB15 description.pdf` describe the
source data. The official page was checked on 13 December 2026. It permits
academic research use, requires citations to five listed publications, and
requires author agreement for commercial use. The bundled ReadMe permits
academic research and prohibits commercial use. SentinelIDS is academic-only;
raw data and third-party documents are not redistributed. Review the five
requested references against the literature inventory before final publication.
No general redistribution permission or independent publisher checksum has
been established. The operator's acquisition statement is not cryptographic
proof of source authenticity.

## Fixed research inventory

The original data directory contained 13 files (758.60 MiB, rounded). The
verifier uses only the following five files, relative to the project root:

- `data/raw/CSV Files/Training and Testing Sets/UNSW_NB15_training-set.csv`
- `data/raw/CSV Files/Training and Testing Sets/UNSW_NB15_testing-set.csv`
- `data/raw/CSV Files/NUSW-NB15_features.csv`
- `data/raw/ReadMe.pdf`
- `data/raw/CSV Files/The UNSW-NB15 description.pdf`

The existing local baseline is `data/work/dataset_sha256.csv`, with fields
`RelativePath`, `SizeBytes`, `Algorithm`, `SHA256`, and `RecordedAtUTC`.
The actual digest strings were not supplied to the author of this document.
Do not regenerate the baseline to clear a verification failure. The manifest
must be independently protected; the optional `approved_manifest_sha256`
argument pins its bytes when an independently trusted digest is available.
The user confirmed manifest and schema checks in Blocks 13.3–13.4; the
Block 13.7 terminal result independently reported five verified inputs using
the local manifest. This establishes agreement with that baseline, not
publisher authenticity. The feature dictionary and auxiliary documents are
byte-checked, not semantically parsed by the module.

## Prepared partition contract

The original prepared partitions are preserved: 175,341 training rows and
82,332 testing rows. Each CSV has 45 ordered columns. `id`, `attack_cat`, and
`label` are excluded from the predictor allowlist. The remaining 42 predictors
comprise 39 numerical predictors and three categorical predictors (`proto`,
`service`, `state`). The binary target is `label` (0 normal, 1 attack).
Both binary classes must occur in training. Test labels are checked only for
binary syntax. No model has been fitted or evaluated during this block.

## Method

`sentinelids.research.dataset.verify_dataset` streams the fixed CSV inputs,
checks manifest sizes and SHA-256 digests, enforces the expected schema, and
returns aggregate diagnostics. Predictor fingerprints use exact Decimal
canonicalization (no rounding, signed zero unified), original categorical
strings, compact JSON in feature order and SHA-256. Fingerprints exclude
identifiers, attack categories and targets. Repeated rows beyond the first
are N minus the number of distinct vectors; a duplicate group has at least
two rows. Conflicting training vectors contain both target classes. Shared
vectors contribute once to the intersection and their full row multiplicity
to each partition's overlap count.

## Observed local results

Source: operator-supplied Windows PowerShell outputs for Blocks 13.5–13.7.
The Block 13.7 module returned `DATASET VERIFICATION PASSED` with exit code 0,
matching the earlier independent temporary script in Block 13.6.
The original CSVs were not supplied to the assistant's execution environment.

| Measure | Training | Testing |
|---|---:|---:|
| Records | 175341 | 82332 |
| Unique predictor vectors | 101040 | 53946 |
| Repeated rows beyond first | 74301 | 28386 |
| Duplicate groups | 9748 | 6318 |
| Duplicate percentage | 42.3751% | 34.4775% |
| Rows with vectors shared across partitions | 10279 | 8541 |
| Overlap percentage | 5.8623% | 10.3739% |

Shared unique predictor vectors: 1302. Conflicting training-label vectors: 229.
The conflict count measures distinct vectors, not affected rows. Both training
classes were present in Block 13.5. Import and Ruff passed locally for the
Block 13.7 version. These are dataset diagnostics, not model metrics.

## Research controls and limitations

Preserve original rows and labels; do not silently deduplicate, relabel or
alter the test partition. Equal predictors do not prove identical network
events, and overlap does not quantify metric inflation. Exact Decimal
matching is not near-duplicate detection and does not guarantee equality
under all downstream floating-point transformations. Assess training-only
feature-vector grouping when freezing the validation protocol. Do not use
test overlap membership, labels or final performance to select models,
features, preprocessing or thresholds. Report the fixed-partition overlap
as a limitation of generalization claims. No test release or training logic
is introduced here.

## Block 13.8 regression tests

The Block 13.8 patch adds an explicit both-classes training check without
changing the public API or the fingerprint method. The previous Windows
Block 13.5 result already establishes both classes in the local input, but
rerun the patched module to confirm its actual behavior. The accompanying
`tests/unit/test_dataset.py` uses only synthetic temporary fixtures; expected
partition sizes are monkeypatched only for small fixture tests.

- Assistant execution environment: CPython 3.13.5, pytest 9.0.2, Linux.
- Command: `PYTHONPATH=src python -m pytest -q tests/unit/test_dataset.py`.
- Result: 75 passed. Ruff was not available in that environment.
- Coverage includes missing files, integrity failures, malformed manifests,
  header/record/field errors, both training classes, exact fingerprint
  normalization, conflicting labels, aggregate overlap and file preservation.
- Windows execution of this patched version and its formal pytest suite:
  pending operator execution. No full project acceptance/security test claim.

After installation, run pytest and Ruff using the project's pinned Windows
virtual environment, then repeat `verify_dataset` and compare the aggregate
results to this document. Review changes before committing. Keep all original
CSV/PDF files and the local manifest out of the repository.

## Final Windows verification

Date: 13 December 2026.

- Operating system: Windows 11 Home x64.
- Python: 3.12.16.
- Pytest: 9.2.0.
- Unit tests: 75 passed in 4.25 seconds.
- Pytest exit code: 0.
- Ruff: all checks passed.
- Ruff exit code: 0.
- Actual UNSW-NB15 verification: passed.
- Source files verified: 5.
- Training rows: 175341.
- Testing rows: 82332.
- All duplicate and overlap results matched the previous observations.
- Python verification exit code: 0.

This completes the local verification of the Block 13.8 implementation.
Full system acceptance and security testing remain outside this block.
