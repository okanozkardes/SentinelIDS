# Manuscript report reproduction supplement

This post-release supplement is maintained separately from the archived v1.0.0
source (commit 2ccb829e2591b9251ccdc8937a9d1a1f48de753b, DOI
10.5281/zenodo.25221792). It does not change the original release or experiment.

From the repository root, with the existing pinned project environment activated:

```sh
python -I -B report_reproduction/reproduce_report.py ../SentinelIDS-rendered-report
```

On Windows without activation, use `& .\.venv\Scripts\python.exe -I -B report_reproduction/reproduce_report.py ../SentinelIDS-rendered-report`.
Use a new destination directory. The command checks input SHA-256 digests, recalculates
three numerical tables (X.12–X.14) from public summary data, verifies the displayed
values against the reviewed table snapshots, exports the other 14 static tables and
two static architecture diagrams, and renders eight experimental figures (PNG, PDF,
SVG). Figure bytes can vary with library versions and platform. The static tables
are snapshots of the reviewed chapter, not computed experimental results.

`benchmarks/` here contains only previously published aggregate summary data;
`data/` documents authorized provider acquisition and prospective byte verification.
Neither private raw results nor row-level predictions, raw datasets, trained models,
private audit records or credentials are distributed. This is offline report-output
reproduction, **not independent full experimental replication**. No official test
partition is opened, no fitting or inference occurs, and no production feature is enabled.
SEC-13 remains OPEN; production loading/export disabled and production release blocked.

The separate [Windows security and coverage review](../docs/block49_6_security_review.md)
concerns the archived source snapshot, not new supplement code. New main-branch CI
and the supplement's own execution evidence must be interpreted separately.
