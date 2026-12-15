# Block 36 - Licence and citation review

Date: 2026-12-15. Scope: technical repository metadata; not an academic chapter citation, a legal opinion, or release acceptance.

The operator selected MIT. The installer requires an explicit operator assertion of authority to license the original material and accuracy of the software author/copyright holder metadata. This is self-attestation, not independent ownership verification. If another person or institution holds relevant rights or contributed copyrightable material, stop and resolve those rights and credits before installation. Chapter authorship and software authorship are separate decisions. No advisor authorship, ORCID, DOI, version or release date is inferred.

Source checks:

- Standard MIT wording: https://opensource.org/license/mit (consulted 2026-12-15).
- Citation format: https://github.com/citation-file-format/citation-file-format/blob/main/schema-guide.md and https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-citation-files (consulted 2026-12-15). The YAML is checked locally for the selected metadata; complete official schema validation and GitHub citation rendering have not been observed.
- Dataset rights and provider-required citations: https://research.unsw.edu.au/projects/unsw-nb15-dataset (consulted 2026-12-15). Academic-use permission is not general redistribution permission. The provider lists five required references; verify each bibliographic record and supporting claim before submission.

The installer checks Block 35 ancestry, all 194 expected tracked blobs, clean index and tracked worktree, exact new file content and unchanged README text outside the citation section. It stages only the four new metadata files and the README update. Historical untracked files remain untouched. No tests, model fits, data reads, Docker builds or releases are requested by this documentation-only block. Hosted CI may run automatically after push. The pinned pyproject and requirements are unchanged; licence metadata for a future package distribution must be reviewed separately.

Outstanding release gates: independent ownership/rights and third-party licence review, distribution artifact and history review, dataset and derived-artifact permissions, final citation metadata, instructor-approved chapter authorship/AI-use declaration, SEC-13 and existing security gates. No public release or DOI is claimed. Production model loading and export remain disabled, Windows private audit storage unverified, release BLOCKED.
