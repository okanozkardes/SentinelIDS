# Manuscript report reproduction supplement — v1.0.2
The designated version is v1.0.2, DOI 10.5281/zenodo.25265501. The original v1.0.0 tag and DOI (10.5281/zenodo.25221792) identify the fixed experimental archive. Prior report supplement: v1.0.1 (10.5281/zenodo.25263824). This version adds the literature evidence under docs/literature_evidence; verify publication before citing.
From the repository root, using the pinned project environment:
```
python -I -B report_reproduction/reproduce_report.py ../SentinelIDS-rendered-report
```
The output must be a new directory. Recomputes three numerical tables (X.12–X.14) and conditional sensitivity results, exports the other 14 static chapter tables, renders eight experimental charts (PNG/PDF/SVG) and copies two architecture diagrams. No training, official test access or raw per-row predictions. The conditional calculation is post-hoc; fixed consecutive seeds do not establish the i.i.d. sampling assumptions. SEC-13 OPEN, production model loading/export disabled.
