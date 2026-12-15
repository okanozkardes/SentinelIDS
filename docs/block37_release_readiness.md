# Block 37 — GitHub release readiness and publication hold

Date: 2026-12-15. Status: **READINESS REVIEW RECORDED; ACTUAL RELEASE BLOCKED / DEFERRED**.
Reviewed candidate: `f2f2514264449c9697c261d7ced78c60da51b3d7` (Block 36 metadata commit). Parent: `e3cc4ba49b740f85d19b2d78d024c5a8a497861d`.

This is a release decision record, not a GitHub release, tag, signed attestation, production acceptance or permission to distribute research artifacts. The candidate is checked against the previously reviewed 198-file Git inventory by the local installer. The current repository may already be accessible to others; repository visibility, GitHub release records, forks, access settings and retention were not inspected. No visibility change is authorized. Remote tag references observed by the installer: 0. This is not a verification of GitHub release metadata.

## Evidence and gates

| Gate | Disposition and evidence |
| --- | --- |
| Engineering baseline | Historical Windows verification and hosted CI on `87c0f55e4447980a4f190c9c355758f12afa2617`: Linux 1503 passed/1 skipped; Windows 1502 passed/2 skipped; no failures. The 1504-case inventory is shared. Later documentation commits are not new observed test runs. See [Block 34](block34_hosted_closure.md). |
| Dependency security | Historical PyPI pip-audit 2.10.1, 2026-12-15, 73/73 exact pins, zero reported advisories. No current re-scan or whole-system clearance. SEC-09 matrix disposition is not silently upgraded. |
| Packaging and Docker | Historical ephemeral wheel checks and local synthetic Docker smoke; no reviewed distributable archive or registry image. See [Docker verification](block33_windows_closure.md) and [CI](block34_ci.md). |
| Operational trust boundary | SEC-13 OPEN; independent approval, custody and effective runtime protected-path denial not established. Production model loading and export disabled; Windows private audit storage unverified. No privilege elevation to overcome the known symlink limitation. See [security assessment](security_testing.md). |
| Disclosure and privacy | OPEN: review full reachable history, tracked and ignored exceptions, candidate archive inventory, CI logs/caches/artifacts/retention and actual distribution contents. A clean tracked worktree and a manifest match do not constitute a secret scan or distribution review. |
| Rights and attribution | MIT software metadata is installed subject to the operator's rights/authorship assertion. Independent ownership, third-party licence/notice inventory, dataset/derived artifact distribution permission, package metadata and complete CFF schema validation remain unresolved. See [licence review](block36_license_review.md). |
| Research scope | Single-researcher academic evaluation, not independent replication or operational approval. Freeze and official evaluation remain sealed; no refit, threshold changes, model reselection or test partition access. Missing historical evidence and high false positives remain limitations. |
| Academic publication | Claim-level source verification, author/instructor confirmation of chapter authorship and AI-use rules, final reference metadata and reproducibility limitations remain to be addressed. No final chapter citation, version, tag or DOI asserted. |
| Final release decision | BLOCKED. No operator release approval can be inferred from completing the metadata or engineering blocks. |

## Future release checklist (not executed)

1. Resolve or obtain appropriate documented acceptance for each applicable requirement through the authorized review process; do not bypass SEC-13 or enable production loading/export. Establish independent custody and effective storage controls where required.
2. Review repository history and service settings, actual candidate archive contents and rights, including third-party notices and dataset terms. Exclude private datasets, models, scores, ledgers, audit records, credentials, handoff packages and unapproved local files. Do not rely on .gitignore alone.
3. Review the exact candidate commit, version and citation metadata, artifact hashes, provenance, applicable tests, current dependency advisories, scientific limitations and release notes. Obtain explicit approval before any tag, release, asset publication, registry push or archive deposit.
4. Only after approval, verify the published release and exact artifacts before creating a version-specific archive/DOI record. Do not invent identifiers or retroactively claim publication.

## Decision

Block 37's readiness documentation can be closed separately from its original GitHub Release deliverable. **Actual release remains incomplete**, as does any release-dependent DOI. No publication API, tag creation, GitHub Release, registry push, ZIP distribution or Zenodo operation is performed by the installer. Only this decision document is committed and pushed to the existing main branch. Existing untracked material is left alone. Hosted CI may run automatically. The 1504-test inventory, prior evidence, code, security matrix and research state are preserved unchanged.
