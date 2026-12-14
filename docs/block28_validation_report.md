# Block 28 | Validation record

**14 December 2026 · Synthetic engineering evidence · Windows and operator gates pending**

## Provenance

The input contained 184 members. All 183 entries of the top-level handoff manifest matched SHA-256, with exact coverage excluding only that manifest. All 103 tracked names and blob payload SHA-256 values matched the supplied snapshot. The eight historical ZIPs passed CRC checks. The supplied revision is `7338a67e4c80fde3a789273349098c1fd05f9d4d`. The snapshot contains no Git repository, production models, actual datasets or private run directories. Remote state and earlier Windows closure are operator evidence. Work made no commit, push or connection for data.

| Input | SHA-256 |
|---|---|
| Work input ZIP | `25e950d482ffde9d9f67194330629e81bda705ce7018b00af9a651732af6ad8e` |
| HANDOFF_SHA256SUMS.txt | `4daccdd24df46be081ab3200610088e88e01386bc9cd2cae1d663e65b26d7ade` |
| SNAPSHOT_TRACKED_FILES.json | `2cb3551c34a24282363da60fc7c2040946075383c3e24fbc02090a6c0dc555c6` |
| Original requirements | `610f23615f216568571cfccb14202f679cbb814625c8e83c199781049f423402` |
| Corrected Block 22 test, preserved | `d5cdbda438262b5bda917158644ed5e4e6552ef30775f23d00508d4a985b2971` |

The Block 28 prompt, design review, Block 27 closure, Checkpoints 03 revised, 04, 05 and 06 and protocol v2 govern this change. Earlier next actions remain historical. No conflicting later prescribed seed list was identified. Interpret the Block 19 engineering choices as provisional development selections. No existing artifact was admitted or re-signed. Source identity changes invalidate any incompatible earlier source binding.

## Change control

Only the two tracked paths below change. The remaining 101 tracked payloads including every prior test remain byte-identical. The overlay adds two research modules, one test module, the machine proposal and three documents. The delivery inventory gives all nine digests. The helper, reference hashes, evidence and start note remain outside the checkout.

| Existing path | Original SHA-256 | Replacement SHA-256 | Reason |
|---|---|---|---|
| src/sentinelids/research/benchmark.py | `26fa01db16caaa22b209b57523fb9eb3b1d77c3086590483756095b522730b18` | `d4b33d1b1f48d73ff62c7ff44f72f6922fae74c3b57dd50fe3911030b790d1ea` | Replace the reserved skeleton with matched computation and bounded fixture and training-only cohorts. |
| src/sentinelids/research/cli.py | `b17928fe917ea12c8f1c1c02dbb0cba83a12f4d537c1cacaf5889d5f6d53054c` | `e2274d33433172a2f7c0c759cd931c200d31b4cafb10b5ef6e56db9f89cd57f7` | Dispatch only benchmark-prefixed commands through the existing research entry point. Preserve previous command paths. |

## Executed checks

A disposable Linux x86-64 environment used CPython 3.12.16 and all 73 exact requirements installed as wheels. No operator environment was modified. The lock supplies versions without independent wheel hashes. No vulnerability scan was repeated.

| Procedure | Observed result |
|---|---|
| Distribution checks | All 73 version matches and 12 direct declarations. pip check found no broken requirements. |
| Ruff and bytecode | Ruff 0.17.7 check passed on src, tests, tools and helper under project rules. Five changed or new project Python files passed format check. compileall passed on src, tests and tools. |
| Focused final test | python -I -m pytest -q -W error tests/unit/test_block28_benchmark.py with temporary JUnit, 59 passed in 6.29 seconds. |
| Full final test | python -I -m pytest -q -W error with temporary JUnit, 1,270 passed and one skipped in 57.39 seconds. All 1,271 cases across 27 modules reconciled. |
| Platform difference | Only test_persistence.py::test_junction skipped because NTFS requires Windows. The Linux symlink test ran. The prior Windows No symlink privilege skip at test_symlink remains a known limitation. Do not elevate. |
| Packaging helper | Verified module counts and pins. In a temporary copy using simulated Git output the helper accepted exact and CRLF-only text, rejected a changed byte, binary EOL substitution, NUL and lone CR, installed the allowlist and rejected reinstallation. The installed proposal validated. Windows native Git and NTFS execution remain unobserved. |

The initial 57-case focused test and 1,268-pass/one-skip suite did not catch an import-order issue. A separate reader rejected an earlier synthetic run because native OpenMP and OpenBLAS pools appeared in a different order. The correction sorts their canonical records, preserving multiplicity, implementation, version and thread count. Two tests now cover enumeration order and fresh-process readback. The superseded synthetic runs are excluded from the final evidence. Earlier runs used different source digests. No earlier development experiments were repeated.

The final tests cover strict protocol drift, forbidden roles and CLI options, untrusted pin rejection, training-only loader failure, fold drift, deterministic sample order, predictor and label alignment, cohort mutation, real synthetic fits and RF TreeExplainer, measurement and size integrity, undefined ratios, timing and resource limits, extra or linked files, interruption, write failure, convergence and runtime warnings, exact freeze review, missing approval, stale target, tampered freeze and exclusive creation. The positive freeze-path test uses synthetic stand-ins, dummy targets and a temporary simulated receipt. It grants no operator approval.

## Measured synthetic run

One fresh standalone CLI invocation created the included final synthetic record. An independent Python process then validated the complete member set, proposal, environment, cohort, records, CSV and marker. The experiment used PCG64(28) with 512 generated training records and 1,000 generated query records, 42 raw features and 45 transformed columns. All three fitted pipelines used seed 42, equal ordered query rows and single-thread pools. No real traffic or official input contributed to these observations.

| Identity | Value |
|---|---|
| Run | `c8355f44fd6f444999f971f95d82e177` |
| Evidence manifest SHA-256 | `e0c307aed515e3d1190e5ebe9e1fd989404310c8aeebe3651eea64a786b5b2e6` |
| Proposed protocol SHA-256 | `804717799a85478d76d24c7e6ef6a98cd13221174d95c01a2a0e5cb4b014a0a6` |
| Canonical source SHA-256 | `deee5a37beb769e9fc385a2c25c20bb9c8e87623e500d247da6d8227e194e927` |
| Host | Linux 6.18.64, AMD EPYC 9V45 96-Core Processor, 9 logical CPUs reported, 10,451,402,752 RAM bytes visible |
| Numerical environment | NumPy 2.5.5, pandas 3.1.2, SciPy 1.18.1, scikit-learn 1.10.0, joblib 1.6.0, threadpoolctl 3.8.0, SHAP 0.54.1 |
| Fresh interpreter import probe | 1.017813592 seconds. OS caches uncontrolled. |

| Pipeline | Fit ms | First request ms | Three warm totals in ms | Serialized bytes | Fixture attack F1 |
|---|---:|---:|---|---:|---:|
| LR02 | 33.413 | 10.273 | 7.026, 6.501, 6.918 | 8,861 | 0.797017 |
| DT02 | 19.156 | 7.301 | 6.624, 6.622, 6.168 | 22,611 | 0.704297 |
| RF03 | 98.244 | 14.027 | 12.631, 11.894, 10.820 | 878,464 | 0.795715 |

RF first local explanation took 350.262 ms. The three warm locals took 9.939, 8.428 and 8.343 ms. The deterministic global sample covered 100 of 1,000 rows in 74.226 ms. Its maximum grouped reconstruction error was 1.388 × 10⁻¹⁵ and maximum score parity error was zero. The final cumulative process RSS high water was 291,921,920 bytes. Refer to the evidence directory for unrounded timings, throughput, confusion counts and other fields. Values reflect fixture construction and this host. They supply no UNSW-NB15 result, deployment expectation, target or family ranking.

## Open acceptance gates

Windows verification, a real local training-only timing baseline, numerical NFR-09 target decisions, independent historical pin verification, external operator approval, freeze verification and local Git closure are pending. The historical held-out SHA-256 and independent manifest SHA-256 are absent from this handoff. Their presence in the operator's live manifest alone cannot resolve that gap. No official test access, final refit, final scoring, statistical analysis or publication occurred.

SEC-13 remains OPEN. Production loading and export stay disabled. Windows private audit permissions remain unverified. SEC-11/14 remain partial, with no new security acceptance. Release remains blocked. The existing UI and historical security matrix are unchanged. Stop at Block 28.
