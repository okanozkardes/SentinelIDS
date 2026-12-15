# Block 34 closure: hosted CI evidence

Decision date: 2026-12-15. Scope: academic CI infrastructure only.

## Observed implementation and attempts

Repository: `okanozkardes/SentinelIDS`; branch `main`; workflow `SentinelIDS CI` (`.github/workflows/ci.yml`). Evidence source: operator-supplied GitHub Actions screenshots and sanitized console excerpts. The first run (#1), commit `90c67dec303bfeb5e05957ea2db84eef8bee0cf3`, failed on Windows (1501 passed, 1 failed, 2 skipped) in `test_deterministic_tar` due to malformed CRCRLF fixture bytes; Linux and audit jobs were green. See [revision report](block34_validation_report.md). The defect was corrected without changing the Docker context or integrity check.

Run #2, title `CI: correct deterministic tar CRLF fixture`, push on main, implementation commit `87c0f55e4447980a4f190c9c355758f12afa2617`, parent `90c67dec303bfeb5e05957ea2db84eef8bee0cf3`, showed all three jobs successful. Overall duration shown: 4m 31s. Audit checkout explicitly printed that full commit. Numeric workflow run ID, direct run URL, exact run start/end timestamps, and full runner setup and token-permission logs for all jobs were not supplied; no such observations are asserted here. Workflow history remains accessible to the authorized operator through the repository Actions page.

| Hosted job | Collected | Passed | Failed | Errors | Skipped | Deselected | Exit | Pytest duration |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Linux | 1504 | 1503 | 0 | 0 | 1 | 0 | 0 | 89.13 s |
| Windows | 1504 | 1502 | 0 | 0 | 2 | 0 | 0 | 179.26 s |

Linux skip: `tests/unit/test_persistence.py:262` (NTFS junction requires Windows). Windows skips: `tests/docker/test_block33.py:110` (do not request Windows symlink privilege), and `tests/docker/test_block33.py:418` (Linux kernel check runs in image). The 1504 cases are one test inventory; platform runs are not added to inflate the inventory. Both exit-zero summaries and all three successful job conclusions satisfy the test and audit outcome gates. Other successful checks within those jobs are supported by the fail-closed workflow outcome, not separately reproduced here. Earlier local Windows CI-only run: 64/64; corrected deterministic tar case passed with LF and CRLF sources and rejected malformed CRCRLF.

## Hosted dependency audit

Audit job duration shown: 12s. Runner version shown: 2.338.2. Audit runtime: Linux 7.0.0-1020-azure x86_64, CPython 3.12.16. `pip-audit` 2.10.1, PyPI service. Query start UTC 2026-12-15T02:38:49.914006+00:00; CLEAN UTC 2026-12-15T02:38:51.558373+00:00; exit 0; coverage 73 of 73; advisories 0.

Requirements digest: `610f23615f216568571cfccb14202f679cbb814625c8e83c199781049f423402`. Report SHA-256 printed by hosted scanner: `67492444e3269d00107d09d18ec27641866b63d7a4048f9d55b2c5881f9f7fbd`. The hosted report bytes were not supplied; digest recorded as reported, not independently recomputed. Exact listed pins only, no dependency resolution; requirements.txt lacks inline hashes. Zero reported advisories is a time- and scope-limited result, not evidence of absence of vulnerabilities or an OS/container scan.

The configured workflow uses read-only contents permission and immutable checkout/setup-python references, verified from the reviewed repository files. The audit job logs show checkout `3d3c42e5aac5ba805825da76410c181273ba90b1` and setup-python `6d4fd22b20465ccc0f7354476588e8df7c9ca0e0`. Full runner permission output was not supplied. No changes to workflow, pins, tests, scientific evidence or Docker context are made by this closure document.

## Disposition

Block 34 CI outcome gates passed on the exact implementation SHA above. This document records the observed results and evidence limitations; it is not an independent security acceptance. Documentation-only closure may trigger a new automatic run because main pushes are configured to run CI. The cited evidence belongs to the implementation SHA, not a later documentation commit. Record any subsequent failures rather than treating this evidence as their replacement.

SEC-13 OPEN. Production model loading and export disabled. Windows private audit storage unverified. Known Windows symlink privilege limitation preserved. Release BLOCKED. No release, DOI, model training, official test partition access or new local Docker build authorized by this closure. Next: Block 35 Professional README.
