# SentinelIDS — Block 49.6 evidence review

Scope: archived public v1.0.0 snapshot, commit `2ccb829e2591b9251ccdc8937a9d1a1f48de753b`. Operator execution dated 2026-12-15, Windows 11, Python 3.12.16. This review is static inspection and evidence reconciliation, not a fresh execution or penetration test.

## Evidence integrity

- All 12 listed evidence checksums verified; ZIP CRC check passed.
- All 201 archived file SHA-256 digests match the submitted source inventory.
- Archived source SHA-256: `5f7ee868c2b0e0eb696513c9e146fbf15404d067faba02858ac140eeb46e69aa`.
- Bandit 1.9.4: 52 files, 23 alerts, 0 scanner errors, 17 LOW, 6 MEDIUM, 0 HIGH; exit 1 denotes findings.
- Coverage.py 7.13.3: 1,501 passed, 3 skipped, 0 failed, 0 errors, 1,504 collected; 781.39 s. C-tracer import warning recorded.
- Statement coverage: 3758/3970 = 94.65995%; branch coverage: 957/1056 = 90.625%; combined: 93.81218%. 32 source modules, parent pytest process only.
- app/audit.py: 61/145 statements, 8/32 branches; combined 38.98%. Low coverage is relevant to the platform-specific audit code and must not be hidden by the global average.
- Skips: two Windows symlink-privilege checks and one Linux kernel check.

## Individual Bandit alert dispositions

| # | Rule | Severity | Location | Disposition | Rationale |
|---:|---|---|---|---|---|
| 1 | B404 | LOW | `ci/advisories.py:6` | Informational import | Import alone is not a vulnerability; invocation(s) assessed separately. |
| 2 | B603 | LOW | `ci/advisories.py:106` | Contextually mitigated / not confirmed exploitable | Fixed pip-audit command, current interpreter, argument list, private temporary cache and timeout; no application input reaches command. |
| 3 | B404 | LOW | `ci/run.py:5` | Informational import | Import alone is not a vulnerability; invocation(s) assessed separately. |
| 4 | B603 | LOW | `ci/run.py:24` | Contextually mitigated / not confirmed exploitable | Internal CI command wrapper; interpreter and argument lists constructed by trusted build/verification code, not the application input path. |
| 5 | B108 | MEDIUM | `docker/serve.py:48` | Contextually mitigated / not confirmed exploitable | Checks ownership and mode of container temporary directory; not creation of a predictable temporary file. |
| 6 | B108 | MEDIUM | `docker/smoke.py:81` | Contextually mitigated / not confirmed exploitable | Checks mount metadata and tmpfs restrictions. |
| 7 | B108 | MEDIUM | `docker/smoke.py:87` | Contextually mitigated / not confirmed exploitable | Checks tmpfs size using statvfs. |
| 8 | B108 | MEDIUM | `docker/smoke.py:89` | Contextually mitigated / not confirmed exploitable | Uses tempfile.TemporaryFile inside the checked private tmpfs; no predictable named file. |
| 9 | B404 | LOW | `docker/verify.py:9` | Informational import | Import alone is not a vulnerability; invocation(s) assessed separately. |
| 10 | B108 | MEDIUM | `docker/verify.py:139` | Contextually mitigated / not confirmed exploitable | Checks Docker inspect mount configuration; no temporary file created by this statement. |
| 11 | B108 | MEDIUM | `docker/verify.py:141` | Contextually mitigated / not confirmed exploitable | Checks Docker inspect mount configuration; no temporary file created by this statement. |
| 12 | B603 | LOW | `docker/verify.py:353` | Contextually mitigated / not confirmed exploitable | Fixed PowerShell listener query; executable derived from trusted host SystemRoot. Host integrity remains an assumption. |
| 13 | B603 | LOW | `docker/verify.py:399` | Controlled use; residual host trust | Internal Docker verification wrapper with controlled argument lists and local endpoint checks. Docker executable resolution depends on trusted host PATH. |
| 14 | B404 | LOW | `src/sentinelids/app/artifacts.py:5` | Informational import | Import alone is not a vulnerability; invocation(s) assessed separately. |
| 15 | B603 | LOW | `src/sentinelids/app/artifacts.py:66` | Contextually mitigated / not confirmed exploitable | Offline approval harness; fixed PowerShell path, hex session token and reviewer SID validated before invocation, explicit timeout and fail-closed output check. No production loader enabled. |
| 16 | B110 | LOW | `src/sentinelids/app/audit.py:204` | Contextually mitigated / not confirmed exploitable | After exception handler, raises sanitised AuditError; not silent success. Windows protected audit storage remains unverified. |
| 17 | B110 | LOW | `src/sentinelids/core/explanations.py:338` | Contextually mitigated / not confirmed exploitable | Returns explicit Unavailable result after exception; no partial explanation or private exception text is returned. |
| 18 | B110 | LOW | `src/sentinelids/core/scoring.py:55` | Contextually mitigated / not confirmed exploitable | Raises a sanitised error after leaving handler; intended to avoid exposing private exception context. |
| 19 | B404 | LOW | `src/sentinelids/research/benchmark.py:5` | Informational import | Import alone is not a vulnerability; invocation(s) assessed separately. |
| 20 | B603 | LOW | `src/sentinelids/research/benchmark.py:171` | Contextually mitigated / not confirmed exploitable | Fixed child startup measurement code and current Python interpreter, with timeout and stderr validation. |
| 21 | B404 | LOW | `tools/block29_experiments.py:6` | Informational import | Import alone is not a vulnerability; invocation(s) assessed separately. |
| 22 | B607 | LOW | `tools/block29_experiments.py:38` | Residual host trust / hardening | Git is invoked by executable name, with host PATH resolution. Genuine residual hardening concern under compromised/misconfigured host; not evidence of remotely reachable application vulnerability. Keep frozen experiment script unchanged; future revision can bind executable identity and regression-test it. |
| 23 | B603 | LOW | `tools/block29_experiments.py:38` | Contextually mitigated / not confirmed exploitable | Fixed Git subcommands in frozen offline experiment gate. Executable identity depends on trusted host PATH (see B607). |

## Disposition and limitations

SAST and coverage evidence collected and reviewed. No high-severity Bandit alerts and no confirmed application vulnerability identified in these flagged lines; this is not evidence that the system has no vulnerabilities. Keep all 23 alerts in the record. No suppressions or source changes applied. Host executable resolution remains a hardening concern. The existing trust assumptions, SEC-13 OPEN, disabled production loading/export, unverified Windows private audit storage, and blocked production release remain unchanged. No additional model training or official test-partition evaluation was requested or performed by this reviewer. Independent full replication remains unestablished.

This closes the collection and contextual review task, not all security findings or academic submission requirements. Manuscript and repository integration remain pending.

Evidence ZIP SHA-256: `e9af447f5887e35f22b7b4afe35d553a43634bd0aa9fb7eb4215d2c0389f8cb5`.
