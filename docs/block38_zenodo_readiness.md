# Block 38 — Zenodo archival readiness and DOI hold

Date: 2026-12-15. Status: **READINESS RECORDED; DEPOSIT AND DOI DEFERRED**.
Reviewed source: `245d33e1d6b7a73e009b664a7aee8787782fd014` (Block 37 decision), parent `f2f2514264449c9697c261d7ced78c60da51b3d7` (Block 36).

This is a planning record only. No Zenodo account, draft, upload, reservation, integration, deposit, published record or DOI is created or verified by this procedure. Repository and service visibility and any pre-existing external records are not independently assessed. The original Block 38 publication deliverable remains outstanding. See [release readiness](block37_release_readiness.md), [license review](block36_license_review.md) and [citation metadata](../CITATION.cff).

## Proposed metadata (not submitted)

| Field | Proposed or pending value |
| --- | --- |
| Resource type | Software |
| Title | SentinelIDS |
| Creator | Okan Özkardeş (operator-asserted software authorship; verify before deposit) |
| Affiliation | Gazi University |
| Software license | MIT for authorized original software only; dataset and third-party rights separate |
| Repository | https://github.com/okanozkardes/SentinelIDS |
| Description | Research prototype for binary network intrusion detection and explanation, evaluated on UNSW-NB15 with LR, DT and RF. Not approved for production. Final description to be reviewed. |
| Suggested keywords | network intrusion detection; machine learning; explainability; UNSW-NB15; reproducibility |
| Version, publication date, DOI, ORCID | Not assigned or asserted here |
| Archive contents, file hashes, access settings | Pending independent release/disclosure/rights review and explicit approval |

## Future deposit sequence (not executed)

1. Resolve the Block 37 hold and obtain documented approvals for the exact distributable source and metadata. SEC-13 OPEN; production loading and export disabled; Windows private audit storage unverified. No bypass or privilege elevation. Confirm author and institutional rights, third-party notices and dataset terms. Review actual archive contents and service settings; exclude private data, models, scores, audit records, credentials and handoffs. Do not deposit the private research workspace or assume a Git archive is approved.
2. Verify a reviewed version and tag, release commit and distributable file hashes. Validate CITATION.cff against the complete schema and compare its author and license metadata with the approved release. No fabricated version, author identity, publication date or DOI.
3. Choose one authorized archival route: GitHub release integration or an explicitly reviewed manual software deposit. Zenodo automatically ingests new releases for enabled repositories [Z1]; do not enable the integration during the hold. Zenodo supports CITATION.cff and .zenodo.json, with the latter taking precedence if both exist [Z2]. No additional metadata file is introduced here.
4. In the authorized workflow only, verify metadata, files, access and exact version before publication. Zenodo normally registers a DOI on publication and supports advance reservation [Z3]; a reservation is not a published record. Do not reserve a DOI during the hold or use a restricted/draft deposit to circumvent it.
5. After authorized publication, verify DOI resolution, record identity, creator, license, publication date, version and actual downloadable archive contents/hashes. Capture the version-specific identifier and any record-family identifier separately, and record evidence before updating README, citation metadata or chapter. Zenodo's versioning creates separate linked records with their own identifiers [Z4]. Do not silently substitute a Git commit URL for a DOI or invent a final citation.

## Official documentation consulted on 2026-12-15

- [Z1] Zenodo, Enable a repository: https://help.zenodo.org/docs/vcs/enable-repository/
- [Z2] Zenodo, Describe software: https://help.zenodo.org/docs/vcs/describe-software/
- [Z3] Zenodo, Digital Object Identifier (DOI): https://help.zenodo.org/docs/deposit/describe-records/reserve-doi/
- [Z4] Zenodo, Manage versions: https://help.zenodo.org/docs/deposit/manage-versions/

These are operational documentation sources, not new scholarly references for the book chapter. Recheck the service documentation at the actual publication stage. The local installer adds only this decision record to the existing Git main branch; no release, tag, archive distribution, or external archival action. Historical tests, official evaluation freeze and private evidence remain unchanged. Academic writing may proceed with release and DOI explicitly marked pending; the instructor's acceptance of missing publication deliverables is not established.
