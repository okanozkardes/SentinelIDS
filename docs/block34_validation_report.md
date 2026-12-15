# Block 34 validation report

**15 December 2026 · Local Linux evidence available. Hosted CI and operator Windows integration pending.** This report concerns the additive implementation on Block 33 commit `3f7c130bf550329f240c6f37555f9e22744c4b9c`. No integration commit was created in the operator repository. No GitHub run, security acceptance or release is asserted.

## Input and preservation

The work-input ZIP SHA-256 was `9a12e17ba5993c55599e4d8e35a4ec3bfe1b1bc9c697e523b9e0e39c07943287`. Both original manifests were checked before editing. All 196 listed input entries and all 175 baseline files matched. The ZIP also contains its own input manifest. Its HEAD and remote status come from the supplied Block 33 closure, since the ZIP does not include a Git database. The installer verifies the real local repository before changing it.

The implementation adds sixteen paths under .github/workflows, ci, tests/ci and docs. No modification to the 175 baseline files is needed. The delivery includes their SHA-256 list, the handoff manifest, a separate list of additions and a package manifest. Paths under overlay are relative to the repository. Only those additions are for Git. The package-only audit JSON contains no log, model or traffic data.

Inputs reviewed included the Block 34 request and design review, working protocol, checkpoints 03 revised through 06, closures through 33, roadmap, chapter template, configuration, security matrix, dependency history, all test modules, fixture and import boundaries, Docker controls and scientific records. Older next-block instructions are historical. The template's Appendix B requires CI build, test, lint and security scan coverage. Academic placement and evidence limits are detailed in [the design](block34_ci.md).

Historical dataset names are used under test-specific temporary roots with fabricated rows or metadata. The suite exercises small existing synthetic fits and mock ledgers. No research training, official partition access, final evaluation, statistical recomputation or figure regeneration was performed. The existing development and final experiment evidence and protocol v1.2 were preserved. Preflight verified the following stable content identities.

| Input | SHA-256 |
|---|---|
| 175-file base manifest | `ad712511eff42bce4a07d27042f5c582d1c533dec0e0b1ce4efd13ecbd48a18a` |
| Requirements, 73 exact pins | `610f23615f216568571cfccb14202f679cbb814625c8e83c199781049f423402` |
| Block 30 summary | `1ccd39a8bd5d1ecf4fa9853d1c9a05346a7e31a48549d65a7ad742e72aa845a5` |
| Block 31 chart data | `d3131f25ea51a5445b9f7fa597adae152eebb225a7398f98d27e710c3dcdc8cb` |

## Local execution

Linux 6.18.64 x86_64, CPython 3.12.16 final. The following commands run from a clean project root. Use trusted CPython 3.12.16 x64. The first two commands create their own temporary environments. The third uses a separately provisioned actionlint executable. No runner or Docker daemon is emulated.

```sh
python -I -B -X utf8 ci/run.py verify
python -I -B -X utf8 ci/run.py audit
actionlint -no-color .github/workflows/ci.yml
```

| Gate | Observed local result |
|---|---|
| Official Actions | Release links and GitHub tag API returned the full commits in the design. Both action.yml files declare Node 24. The Linux x64 Python distribution is listed upstream. No Windows distribution was listed for this patch in the inspected GitHub manifest. |
| Workflow validation | actionlint 1.7.12 exited 0 without diagnostics. The [Linux amd64 archive](https://github.com/rhysd/actionlint/releases/tag/v1.7.12) matched GitHub's asset digest `8aca8db96f1b94770f1b0d72b6dddcb1ebb8123cb3712530b08cc387b349a3d8`. ShellCheck was unavailable. This validates static workflow syntax and semantics within the tool's coverage. |
| Installation | Fresh venv, pip 26.3.1, 73 exact Linux wheel pins with SHA-256 verification, no other distributions, pip check passed. The independent audit environment and the separate wheel builder also passed pip check. |
| Lint and compilation | Ruff 0.17.7 check with no cache passed on src, tests, tools, docker and ci. Forced compileall with warnings as errors passed on the same roots. |
| Build | Offline wheel build using setuptools 84.2.1 passed. All 32 Python module payloads matched their sources. Only the expected four metadata members were additional. Temporary wheel removed. |
| Combined suite | pytest 9.2.0, **1,504 collected, 1,503 passed, 1 skipped, 0 failed, 0 errors, 0 deselected, exit 0, 57.83 s**. Sole skip was tests/unit/test_persistence.py::test_junction, NTFS junction requires Windows. All 55 Docker tests ran, including the Linux loopback kernel denial case. |
| Focused local path | In the already pinned project venv, `python -I -B -X utf8 ci/run.py local` passed the inventory, pip check, Ruff, compileall, deterministic context and 64 CI tests with no skips. These cases are included in the combined count. |
| Negative cases | Structured workflow mutations, additional and ambiguous YAML, privilege or command drift, action substitution, unsafe pins, missing or duplicate distributions, child failure, extra wheel content, malformed or incomplete scans, simulated findings, timeouts, skip and count drift were rejected as specified. |

The original 33 test modules collected 1,440 cases together. There was no collection collision. An exploratory collect-only invocation with interpreter warnings as errors exposed an interpreter-exit ResourceWarning from the temporary directory created by Streamlit 1.68.0 AppTest. A diagnostic allocation trace located app_test.py line 134. The suite explicitly cleans this directory when the module has loaded. No warning filter was relaxed and the final combined run showed no warning. The installer helper's preliminary standalone lint flagged a set construction. It was converted to a literal and the final lint passed. No historical test was edited or excluded.

## Dependency advisory evidence

The fresh isolated scan ran on 15 December 2026 from 02:17:19 to 02:17:25 UTC. **pip-audit 2.10.1, PyPI, exit 0, 73 of 73 exact pairs, zero skipped and zero reported advisories**. The raw stdout SHA-256 was `67492444e3269d00107d09d18ec27641866b63d7a4048f9d55b2c5881f9f7fbd`. A preliminary direct query at 02:13:12–02:13:18 UTC produced the same digest. The package-only evidence/pypi.json is that identical output. It supports a single dated observation and does not extend the older Block 27 conclusion.

The effective command below uses a fresh temporary cache. The runner supplies the temporary path and removes it after evaluation.

```sh
python -I -m pip_audit --strict -r requirements.txt --no-deps --disable-pip \
  --vulnerability-service pypi --cache-dir "$fresh_empty_directory" \
  --progress-spinner off --timeout 20 -f json --desc off --aliases on
```

The scanner warned that the input used no dependency resolution and recommended a fully hashed requirements file. The preserved requirements file lists names and versions only. Installation uses separate hash locks. Advisory coverage was reconciled independently with every listed name and version. Zero reported findings applies only to this source, inventory and date. No auto-fix, ignore rule, severity exemption or historical fallback is configured. Negative fixtures validate the distinction among findings, service unavailability and execution error. A hosted scan is still mandatory.

## Windows compatibility evidence and limits

The fixed Windows CPython 3.12.16 install-only archive from Astral release 20261211 was downloaded and checked against the GitHub release asset digest `f9dad5bbd14035202bf9598e2032ac15d3036b6ab3e1acaaa13d3f9986168b82`. The archive contains python/python.exe and bundled pip 26.3.1. No Windows binary ran here.

PyPI release metadata supplied the wheel names and SHA-256 values for the 73 Windows pins, pip and the build backend. The Windows selection used CPython 3.12 compatible tags for win_amd64, excluding yanked files. The resulting file digest is `af8dafdce9d534319aaaaa7369aaaabdcc6e8713e7aa594daddcf0310f5c5153`. This Linux cross-target check downloaded all 73 Windows candidates under hash enforcement.

```sh
python -I -m pip --isolated --disable-pip-version-check download --dest wincheck \
  --require-hashes --platform win_amd64 --implementation cp --python-version 3.12.16 \
  --abi cp312 --no-deps --only-binary=:all: -r ci/windows.lock
```

A local ZIP metadata check reconciled all 73 names, versions, file hashes and Python requirements plus 104 applicable direct Requires-Dist edges under Windows AMD64 markers, including pip as a tool. This does not prove native importability or optional-extra closure. Hosted Windows must install, run pip check, build and execute the full suite.

PowerShell 7.7.1 on Linux parsed both scripts. Git 2.56.1 and a disposable repository with the 175 exact file contents exercised the PowerShell wrapper and helper using a Linux interpreter launcher and a fixture-only substitution of the expected parent SHA. An unrelated HEAD, changed base, conflicting destination and damaged overlay were rejected. The positive simulation verified LF/CRLF handling, staged exactly 16 files, checked all 191 entries after a synthetic commit and reconstructed the baseline via checkout-index. The delivered helper retains the original Block 33 SHA. This simulation does not validate Windows PowerShell 5.1, local ACLs, a real push or repository permissions.

## Docker evidence

The CI gates reconstructed the reviewed 28-member USTAR with SHA-256 `9153fe8abd0404ccdde795d14fc0e4640812c500e64e2e653a4c982b6a3fe70a`. Additional local parsing used the [Compose 5.8.1 standalone Linux binary](https://github.com/docker/compose/releases/tag/v5.8.1), verified against asset SHA-256 `cf2713394ca63900da5d00e0be12045634cea93a504e1ab2f2ae24eed7f2d359`.

```sh
B33_IMAGE=sentinelids:b3370873aaf4e704a docker-compose -f docker/compose.yaml -p block34 config --format json
env -u B33_IMAGE docker-compose -f docker/compose.yaml -p block34 config -q
```

The first command rendered a single service with UID/GID 10001, read-only root, all capabilities dropped, no pull and only 127.0.0.1:8501 published. The second command deliberately failed because the required image variable was absent. This additional CLI check was local. Hosted jobs use the static digest, deterministic context and synthetic contracts. No Docker build, daemon operation, Desktop verifier execution or new runtime smoke occurred.

[Block 33 Windows closure](block33_windows_closure.md) remains the source for the earlier observed image manifest `sha256:1d0df20b0fc12aacec37a2fc50cffa24ed7047993b0726e760d9f49a2a7daae6`, config `sha256:6a5cec26d072ddcc0cdfe9016ccdf207b09e6bd5b9c39127341d7ff138392d33`, layer inspection, runtime and cleanup. No successful hosted run is inferred.

## Decision

Local implementation evidence is available. **Block 34 remains open** until the operator verifies the Windows integration and reviews the [three hosted jobs for the exact integration commit](block34_hosted_verification.md). SEC-10/11 remain partial. SEC-13 OPEN. Windows private audit storage unverified. Production loading and export disabled. Release BLOCKED. No independent approval, release, publication or later-block work.


## Revision 1: hosted Windows fixture correction

The operator reported that the first hosted run for commit `90c67dec303bfeb5e05957ea2db84eef8bee0cf3` showed green Linux and audit jobs, but Windows failed: 1,504 collected, 1,501 passed, one failed, two documented Docker platform skips, no errors or deselections. The failure was `tests/docker/test_block33.py::test_deterministic_tar`, `RuntimeError: source drift requirements.txt`. The complete hosted run identity and detailed Linux/audit evidence remain to be recorded; green job icons alone are not acceptance.

The original test replaced every LF with CRLF in a cloned requirements file, including when the source already had CRLF. This created CRCRLF and correctly triggered the unchanged context integrity check. The diagnosis was reproduced with the actual context builder and synthetic reviewed sources under LF and CRLF inputs. The revised case constructs both fixtures from canonical LF, checks the same deterministic tar bytes for both, preserves the private-file exclusion assertion, and explicitly checks that malformed CRCRLF is rejected. No test is deleted, skipped or deselected in the hosted suite; the collection remains 1,504. No production code, Docker recipe, pins, context hash, CI policy or scientific evidence changes.

The revision installer runs the corrected case in a disposable copy of the verified project, with an LF and a CRLF source checkout, before committing these two files. Hosted jobs for the new exact commit must all pass and their detailed evidence must be reviewed. Prior failures remain recorded. No release approval is implied. SEC-13 OPEN; production model loading and export disabled; Windows private audit storage unverified; release BLOCKED.
