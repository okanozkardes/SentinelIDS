# Block 31 — Academic result visualizations

Eight English-language figures summarize the 30 successful academic fits on the fixed UNSW-NB15 split (175,341 training rows; 82,332 test rows). LR02 (0.5), DT02 (0.4), RF03 (0.5), seeds 42–51, ten fits each. No model fitting, score recomputation, threshold selection or raw dataset access is required. Block 30's pinned summary and Block 29's pinned minimized aggregate supply the plot values. `block31_chart_data.json` is a minimized, shareable academic derivative (no row-level features, labels, probabilities, predictions, identifiers or model artifacts). Error bars represent sample SD across the ten fits, not confidence intervals. Warm measurements are averaged within each fit before summary statistics; repeated seeds on a common test set are not independent network observations. ROC-AUC is carried from the verified experiment ledger, not recomputed without scores.

| Figure | Suggested caption |
| --- | --- |
| 1 — Classification | Mean binary classification scores across ten matched fits per model, with sample SD. Attack F1 is the primary outcome. RF03 has the highest observed mean Attack F1, but this does not establish external generalization. |
| 2 — Confusion | Mean cell counts (fractional values denote means) and percentages conditional on actual class. Each fit has 37,000 normal and 45,332 attack records. Counts are not sums over replicated test partitions. The common grayscale scale is 0–100%. |
| 3 — Seed F1 | Attack F1 for each of the ten pre-specified matched seeds. LR02 scores are identical; RF03 leads at every observed seed. The vertical axis is zoomed for comparison. |
| 4 — Detection errors | Mean FPR and FNR with sample SD. Panels have separate vertical scales. Substantial FPR remains even for RF03. |
| 5 — Computation | Fit time and first/warm total inference time (82,332 records per request); mean ± sample SD. First request is not necessarily a fresh process. Full-cohort latency is not directly comparable with the 1,000-row baseline target. |
| 6 — Pipeline size | Serialized pipeline size, KiB, logarithmic axis; mean ± sample SD. This is not peak process RSS. |
| 7 — SHAP | Full-fit RF03 local first and within-fit warm mean, and global explanation (100 rows); mean ± sample SD. All 30 observed warm local requests exceed the 200 ms target. The separate training-only baseline passed; that is not a full-fit guarantee. |
| 8 — Trade-off | Observed mean Attack F1 versus warm full-cohort total inference time with marginal sample SD. The plot does not imply independent observations or a causal trade-off. |

## Reproduction and distribution

From the project root, run `python -I tools/block31_figures.py <new-output-directory>` using the pinned environment. The tool only reads the published chart-data derivative and produces eight PNG (300 dpi), eight PDF and eight SVG files. Use a new output directory; existing directories are rejected. The installer independently reconstructs the chart data from the pinned local sources, checks exact bytes against the packaged derivative and exercises fresh rendering using the project environment. Static packaged figures were generated with Matplotlib 3.10.8 in the authoring environment; the project pins 3.11.2. Numerical inputs are pinned; file-level or pixel-level equality across renderer versions, platforms and fonts is not claimed. PNG/SVG files are proposed academic Git additions. PDF copies are provided separately for manuscript use, not staged (the existing repository ignores PDFs). Do not override the ignore rules. Publication of these aggregate figures is not a model release or application export.

SEC-13 OPEN; production model loading and application export disabled; Windows private application audit storage unverified; release blocked. No independent human approval or custody; historical digest limitation and symlink privilege limitation retained. No new RSS, inference or SHAP measurements, inferential p-values, or generalization claims.

## Book template compliance (revision 1)

Figures use achromatic fills, black outlines, hatch patterns and distinguishable line styles/markers. PNG outputs are 300 dpi at original size; vector copies are provided. Fonts are sized for legibility when placed at full B5 text width (136 mm); verify final placement during manuscript assembly. No numerical inputs changed.
