# First hosted run and evidence procedure

**Status on delivery — pending.** No hosted URL, run ID, SHA, Windows result or remote security decision is available. Local evidence is in [the validation report](block34_validation_report.md).

## Before the first push

1. Use the ZIP guide and installer from outside the repository. Review exactly 16 additions, including the workflow, helpers, locks and tests. A changed helper deserves the same review as a changed workflow.
2. Use the existing authorized account and repository. Check the push destination privately. Do not print credentials, paste remote configuration or add a token to a URL. The existing repository is [okanozkardes/SentinelIDS](https://github.com/okanozkardes/SentinelIDS).
3. Create the implementation commit only after the installer passes. Run the supplied read-only CheckCommit mode. Record the full 40-character SHA it prints. Confirm the parent is `3f7c130bf550329f240c6f37555f9e22744c4b9c`. The index and commit must contain the same 191-file tree.
4. Use normal authorized push or the repository's existing review process. Never override branch protection or force a push. A workflow-file permission denial is a blocker. Stop and consult the repository owner using the normal GitHub UI. Do not create a PAT or broaden permissions in this procedure. If review creates a new merge or squash SHA, identify the actual integration commit, compare its tree and parent history separately and capture the run for that exact SHA. CheckCommit intentionally accepts only a direct child of the declared base.

## Observe GitHub

Open [Actions](https://github.com/okanozkardes/SentinelIDS/actions) and choose **SentinelIDS CI**. Prefer the automatic push run on main. If Actions is disabled, use Settings → Actions → General to inspect the repository policy. An authorized owner must separately decide whether to enable it. Do not weaken action restrictions, secret handling, fork controls or token settings. A queued run, invalid workflow, billing restriction or missing runner supplies no successful result.

For a manual run, the workflow must exist on the default branch. Select Run workflow, choose main and run with no inputs only if main still points at the reviewed SHA. A canceled run is incomplete. To retry a transient failure on the same SHA, open that run and use GitHub's re-run controls. Record every attempt. Do not move a tag, use a different head or silently discard failed attempts. Re-run only failed jobs when the exact revision and unaffected evidence are preserved.

Open the run and confirm repository, event, branch, attempt, UTC times, **full commit SHA** and overall conclusion. The short SHA opens the commit detail. The pull-request merge SHA can differ from the pushed commit. Inspect all three jobs, including setup and post-action results. In Set up job, record runner version, image release and OS, GITHUB_TOKEN permissions and resolved full action SHAs. Compare to [the policy](block34_ci.md). The configured contents scope is read-only. GitHub may also display implicit metadata read access. No write scope is acceptable.

| Job | Evidence to retain privately | Gate |
|---|---|---|
| linux | OS image, Python, 73-version inventory plus pip, pip check, Ruff, compileall, wheel module count, context digest, pytest counts and exact skip reason | 1,504 collected, 1,503 passes, one Windows-only NTFS junction skip, no errors, failures or deselections. Kernel denial case must execute. |
| windows | Same observations plus Windows runtime archive digest, NTFS junction outcome and symlink privilege result | 1,504 collected. Two fixed Docker skips for linked-parent and Linux kernel fixtures. A third skip is allowed only for the persistence symlink case on WinError 1314. Expect 1,502 or 1,501 passes accordingly. No privilege changes. |
| audit | UTC start/end, service PyPI, pip-audit 2.10.1, requirements and JSON SHA-256, raw scanner exit, coverage, count and any advisory IDs | CLEAN requires exit 0 and exactly 73 unique matching name/version pairs with no skipped record, fix or advisory. |

These are **expected gates**, not observed hosted numbers. A passing badge alone is insufficient. The wheel must contain 32 source modules for this snapshot. The context must contain 28 files with SHA-256 `9153fe8abd0404ccdde795d14fc0e4640812c500e64e2e653a4c982b6a3fe70a`. No job should produce a downloadable artifact, publish an image or start the application for users.

## Handling failures

- FINDINGS means a complete scanner result with findings and scanner exit 1. Retain each package, installed version and advisory ID. Review affected range, fix versions, exposure, severity, owner, mitigation and decision date. Block acceptance pending review and a verified correction. Never auto-update the scientific pins, ignore a vulnerability or treat a new finding as an authorized risk decision.
- UNAVAILABLE means a classified timeout or feed access failure. ERROR includes malformed, incomplete or inconsistent output and execution failures. Any unrecognized failure also blocks. A failure provisioning Python or wheels before the query means the scan was not completed. No zero-advisory inference is valid.
- Missing runtime or wheels, changed digests, installation problems, unexpected test counts, missing libseccomp support and test errors require the first failing step and a short redacted diagnostic. Stop dependent work. Do not change Python, elevate privileges, skip coverage or edit locks to make a job green. Submit material compatibility or methodology changes for separate review.
- For changed code, record a new commit and assess all its required jobs again. An integration commit alone does not close Block 34. A subsequent documentation-only closure may cite the precise verified implementation SHA and attempts. Distinguish it from the implementation and avoid an endless chain of evidence commits. Preserve failures on any subsequent run.

## Minimal evidence record

Keep the following fields in a private operator note. Share only a sanitized summary. Do not attach environment dumps, private paths, raw logs, uploaded data, models, approval material or credentials.

| Field | To record |
|---|---|
| Identity | Repository, workflow path, run URL, numeric ID, attempt, trigger, branch, full SHA and UTC start/end |
| Setup | Runner versions, OS images, two action SHAs, Python versions, Windows archive digest and read-only permissions |
| Linux and Windows separately | Job conclusion, pip check, lock verification, Ruff, compilation, wheel and context checks, collected / passed / failed / errors / skipped / deselected, precise skip IDs and reasons |
| PyPI | Job conclusion, time, command version, input digest, report digest, scanner exit, coverage, status, advisories and dispositions |
| Decision | All prior failed attempts, unresolved issues, operator review date and exact evidence-covered commit |

Even a successful workflow leaves SEC-13 OPEN, Windows private audit storage unverified, production loading and export disabled and release BLOCKED. This protocol stops at Block 34.

GitHub references cover [manual execution](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow), [reviewing run logs](https://docs.github.com/en/actions/how-tos/monitor-workflows/use-workflow-run-logs) and [workflow syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax).
