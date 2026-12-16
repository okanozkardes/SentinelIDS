# SentinelIDS source validation report

**Checkpoint 01 · Block 5.6 · 13 December 2026**  
Gazi University, Computer Engineering · Cybersecurity · Prof. Dr. Şeref Sağıroğlu

## Decision

Retain **29 distinct works** under R01–R29. Their bibliographic identities are supported by the supplied PDFs and external records. All 29 have local full-text evidence. Twenty-six have a verified publication DOI. The other three have stable citation targets. Experimental verification is narrower. The review checked reported results and selected calculations, with no new model training, replication or independent validation of the underlying data.

The chapter template’s References paragraph requires 25 or more references, at least 60% published during 2023–2026 and IEEE numbering in citation order. It expresses a preference for peer-reviewed journals or conferences and international reports. It does not say that every item must be a journal article.

| Counting rule | Works | 2023–2026 | Share | Minimum count | Recency |
|---|---:|---:|---:|---|---|
| Entire candidate bibliography | 29 | 22 | 75.86% | Pass | Pass |
| Exclude the three current institutional reports R27–R29 | 26 | 19 | 73.08% | Pass | Pass |
| Academic publications only, also exclude NIST R01 | 25 | 19 | 76.00% | Pass | Pass |
| Journals and conference proceedings only, also exclude chapter R05 | 24 | 19 | 79.17% | Short by one | Pass |

The third line includes one academic book chapter. The last line is a sensitivity check on publication types. It is not a certification of review procedures for each venue. The actual requirement passes on the full list and on the academic subset. These are **candidate counts**. Only works actually cited in the chapter count toward its final bibliography. For 29 citations the minimum recent count is 18, obtained by rounding 17.4 up to the next integer. At 25 citations it is 15.

| Publication year | Count | Keys |
|---|---:|---|
| Before 2023 | 7 | R01–R06, R23 |
| 2023 | 2 | R13, R14 |
| 2024 | 7 | R09, R10, R12, R16, R17, R19, R25 |
| 2025 | 6 | R07, R20, R21, R22, R24, R26 |
| 2026 | 7 | R08, R11, R15, R18, R27, R28, R29 |

The 29 comprise 19 journal publications including three reviews, five conference papers including R08 in Procedia Computer Science, one book chapter, one government guide and three institutional reports. The 19 recent academic items are R07–R22 and R24–R26. Reviews and non-classification studies within that set are useful evidence but cannot be counted as independent binary benchmark runs.

## Evidence and access

The available earlier discussion described R27 as pending. It did not establish a complete historical search trail. The current ZIP contains **29 different PDFs, 941 PDF pages in total**, including the full 121-page [Verizon report](https://www.verizon.com/business/resources/T1e0/reports/2026-dbir-data-breach-investigations-report.pdf). Its contents, introduction, findings, methodology and copyright page match the 2026 DBIR. The executive summary is separate. No replacement or new ID is required. The ID-to-title mapping follows the supplied filenames and document contents. The historical shortlist could not be independently reconstructed line by line.

All archive members were read from copies. Text extraction covered all PDFs. Review focused on title pages and publication notices, methods, result tables, figure captions, limitations and availability statements, as applicable. Selected figures and tables were inspected visually, including R04, R12, R16, R18, R20 and R22. This is a targeted full-text review, with no claim that every page was read linearly. Page numbers in the matrix are **one-based PDF positions**, which can differ from printed page numbers and two-page spreads. Full-text access to a supplied manuscript does not establish access to every version of record.

Use the matrix’s Source URL to locate each work. Verification Status links to the evidence IDs in the search log. Each row’s Experimental Methodology identifies the selected result. Where an authority conflicts with an aggregator, the publisher, official proceedings or report itself takes precedence. A publication DOI was checked against the document or a matching external record. A separate live DOI resolution test was not performed for every identifier.

### Search accounting

- The log contains **54 public web queries** (S01–S54) and two additional document checks (V23 and V05). The first 29 searches correspond to matching R numbers. Later queries resolve specific fields, find stronger sources or document unsuccessful attempts. The scope was verification of known works, not discovery of every eligible paper.
- Each query requested up to five result cards. The log counts returned URL-bearing cards screened at title/URL level, including repeated hits. A program checked card text against terms from the target title. Selected evidence was then reviewed using the available snippet, record or document. Editorial selection favored exact identifiers, authors and publication context. A retained URL is evidence for an existing key, not a newly included study.
- Across S01–S54, **252 cards** were screened at this level and **53 evidence links** retained, with repeats across searches. Excluded placeholders had no result URL. V23 and V05 each count one existing work examined directly and are excluded from the 252 and 53. Document opens and in-document searches within a result do not create extra discovery records.
- Searches used no date filter. Years inside query text are literal search terms. A site restriction targets public pages and does not establish a native database search. No direct Scopus, Web of Science, ACM DL or other subscription database search is claimed. Previous dates, strings, screening totals and rejection counts remain **Unverified**. They were excluded from the CSV. Do not use the 252 cards as the denominator of a systematic review or describe this as a PRISMA search.

## Publication and version decisions

| Key | Evidence and citation decision |
|---|---|
| R01 | Use the [final NIST SP 800-94](https://csrc.nist.gov/pubs/sp/800/94/final), February 2007. The 2012 draft revision was retired. |
| R02–R04 | Use 2015 for the MilCIS paper. R03’s cover gives 11 January 2016 despite “2015” in its DOI. R04 p. 1 gives first publication on 14 June 2017 and the 2019 issue in volume 5. Use 2019 for R04. |
| R05 | The 33-page standalone file uses manuscript pagination. The [published book](https://www.qou.edu/ar/sciResearch/pdf/dataAnalyticsBook.pdf#page=137) supplies the 2017 imprint and chapter DOI. The book’s section 6.5 and Table 3 support the same UNSW endpoint as the upload. The citation uses pp. 127–156. The first online year remains **Unverified**. A complete textual comparison was outside the evidence reviewed. |
| R06 | The file is [arXiv:2011.09144v1](https://arxiv.org/abs/2011.09144v1) dated 18 November 2020. The [EUDL record](https://eudl.eu/doi/10.1007/978-3-030-72802-1_9) lists publication on 9 April 2021 for the 2020 event. The final abstract foregrounds the five datasets, shared format and Extra Trees evaluation. The preprint abstract also summarizes binary versus multiclass outcomes. The proceedings record and abstract were checked. The final result tables were **not** independently obtained. Attribute numerical claims to v1 pending a final-table check. |
| R07–R08 | R07’s [Crossmark record](https://crossmark.crossref.org/dialog/?doi=10.1186%2Fs40537-025-01323-2) confirms seven authors in order. R08’s [ScienceDirect record](https://www.sciencedirect.com/science/article/pii/S1877050926018879) supplies its DOI and pp. 1800–1809. The superscript affiliation markers are separate from the surnames Agrawal and Mahapatra. |
| R09–R15 | Journal records matched the local titles and bylines. R12 is article 7302909. R14 is PeerJ Computer Science e1552. Its p. 33 also lists a [Zenodo software archive](https://doi.org/10.5281/zenodo.7801597). The archive identifier belongs to the authors’ software and is excluded from the count of publication DOIs. R15 was published in 2026, but its review searched through May 2025. |
| R16–R17 | Two different Zoghi and Serpen papers. R16 is volume 36(25), e8242. For R17, [Wiley](https://onlinelibrary.wiley.com/doi/abs/10.1002/spy2.331) gives **27 June 2023** as first publication. The uploaded first-page citation and issue header give **2024**, volume 7(1), e331. The doubled PDF extension has no bibliographic significance. |
| R18–R21 | The journal records agree with the supplied publications. R18’s performance partition remains disputed below. R19 and R21 provide transferable XAI methods on other corpora. |
| R22 | The [journal record](https://digitalcommons.kennesaw.edu/jcerp/vol2025/iss1/25/) and recommended citation designate 15 December 2025, volume 2025(1), article 25. Running headers and a footer also show 2024. The cited year is 2025. The footer alone does not establish a prior version. |
| R23 | The upload is [arXiv:1705.07874v2](https://arxiv.org/abs/1705.07874v2), 25 November 2017. The [official paper](https://proceedings.neurips.cc/paper/2017/file/8a20a8621978632d76c43dfd28b67767-Paper.pdf) and v2 share the title, authors, additive framework, Kernel and Deep SHAP and MNIST examples. No change was identified in those checked claims. No complete text identity is asserted. [Official metadata](https://proceedings.neurips.cc/paper_files/paper/2017/file/8a20a8621978632d76c43dfd28b67767-Metadata.json) gives pp. 4765–4774, resolving the secondary range 4768–4777. Cite volume 30, 2017. |
| R24–R26 | R24 was available online on 12 May 2025. R25 p. 1 gives 2 January 2024 and volume 80 (2024), even though its DOI contains 2023. R26 is in the DSN supplemental volume, pp. 56–62. For R02 and R26 the online year is the year added to IEEE Xplore. |
| R27–R29 | Use Verizon as corporate author for DBIR. [ENISA](https://www.enisa.europa.eu/publications/enisa-threat-landscape-2026) released R28 on 22 September 2026 for events observed during 2025. PDF pp. 2–3 identify ENISA and DOI 10.2824/0806036, ISBN 978-92-9204-807-5. [IBM](https://www.ibm.com/reports/data-breach) is the corporate citation for R29. Its p. 3 credits the Ponemon Institute with conducting the research and IBM with sponsorship, analysis and publication. |

The online year refers to the published work rather than an earlier repository deposit. For online proceedings, reports and articles without a separate advance date, it identifies the documented electronic edition year. **R23, R27 and R29** have DOI marked NR because the checked publication evidence did not provide a verified DOI for that edition. This leaves open the possibility of a separate identifier. An arXiv identifier, ISBN, publisher item number or third-party URL was never substituted for a DOI. The BibTeX omits missing identifiers. No duplicate entry was added for a preprint.

## How to interpret the matrix

The matrix has 24 columns. It selects one result context per work to prevent combining metrics from different models, splits or class definitions. There are **19 entries with classifier evidence** (R03–R06, R08–R14, R16–R22 and R26). R17 reports generic AUC in the method field. The other ten works provide guidance, data provenance, synthesis, methodology, distribution analysis or contextual evidence. Their six classifier-performance cells are NA.

- **NR** means the requested quantity was not reported as a usable scalar for the selected configuration in the material examined. The matrix does not impute scores from plots or unrelated rows.
- **NA** means the question is inapplicable to the work or selected analysis. **Unverified** means evidence exists but its identity, definition, date or experimental attribution could not be established.
- Percent signs preserve percentage units. Plain decimals preserve the source’s fraction scale. R11 uses mean ± standard deviation. Detection rate or sensitivity is entered as recall only where it describes detected positives. Generic AUC and PR area are not automatically assigned to ROC-AUC. An unqualified feature ranking does not establish SHAP use.
- Limitations include reviewer assessments of transferability as well as issues identified in the sources. Reproducibility describes reported resources. Repository availability, executable versions, random seeds and downloaded data were not independently validated. The source PDFs were reviewed without executing their code.

### Findings that affect comparisons

| Evidence | Finding | Decision |
|---|---|---|
| R03 p. 10, Eqs. 20–22 and p. 12, Table 8 | The DT false alarm rate of 15.78% is (FPR + FNR)/2. | Leave FPR as NR. The same abbreviation has a different denominator in R09. |
| R04 p. 9, Tables 3–4 | At K=10 the original features yield 5.8% FPR. Components yield 5.1% in Table 4, although the prose also says 5.8% for components. | Retain 5.1% only with the table citation and discrepancy. |
| R06 pp. 10–12 and R08 pp. 1, 5–10 | NF-UNSW-NB15 is regenerated from packet captures. R08 shows class-specific SHAP examples but lacks an unambiguous task and split for its overall 88% result. | Neither score is a target for an official-split binary run. |
| R09 pp. 12–14, Tables 5–8 | Table 7 reports LR accuracy 0.9893. Table 5 test AUC is about 0.9829. The later comparison quotes 98.28% as LR accuracy. Table 6 lists 5728 FP and 93652 TN, giving 0.05764 FPR. | Use Table 7 for classification measures and Table 5 for AUC. The printed LR counts support the Table 7 accuracy and FAR. Class orientation still needs confirmation. |
| R10–R14 | R10 uses an unbalanced custom split. R11 uses CV and reports impurity and permutation importance in section 4.5. R12 gives conflicting partition descriptions. R13 uses a random holdout. R14 reports selected-feature multiclass results. | Retain within-study comparisons. A joint ranking would conceal differences in task and sampling. |
| R16 pp. 14–16 and R17 pp. 15–16 | R16 reports both binary and attack-family outcomes. R17 compares transformations using generic AUC. | Use the binary attack row for R16. Preserve the R17 AUC in prose pending curve identification. |
| R18 pp. 24–25, 27 and 34 | Table 5 and Figure 6 explicitly label validation. Figure 5 uses locked-test language. The same point estimates appear in Table 14. | Treat these numbers as validation-linked. Independent locked-test performance is **Unverified**. Keep the five-seed mean separate. |
| R19–R22 | R19 uses three other datasets. R20’s XGBoost test accuracy is 85.91% with printed macro ROC-AUC 0.37. R21’s ten-feature Portmap F1 is 98.120%. R22’s 0.98 ROC-AUC is for KDD DoS versus normal. | Keep task, curve, dataset and aggregation attached. Do not replace R20’s unusual result or generalize R21’s headline. R22’s UNSW curves are precision–recall curves. |
| R24–R29 | R25 documents distribution differences. R26 reports HELAD accuracy 0.9717 but F1 0.0140 on UNSW-NB15. R27–R29 describe incidents or organizations. | Report class counts, recall and FPR alongside accuracy. Keep economic and threat context outside the benchmark. |

### Arithmetic checks on two published confusion matrices

With attack positive, accuracy is (TP + TN)/N, precision is TP/(TP + FP), recall is TP/(TP + FN), F1 is 2TP/(2TP + FP + FN), and FPR is FP/(FP + TN).

| Source | TP | TN | FP | FN | N | Accuracy | Precision | Recall | F1 | FPR |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| R16 Table 9, test | 44,542 | 35,978 | 1,022 | 790 | 82,332 | 97.80% | 97.76% | 98.26% | 98.01% | 2.76% |
| R18 Figure 6, validation | 14,582 | 6,339 | 661 | 336 | 21,918 | 0.9545 | 0.9566 | 0.9775 | 0.9669 | 0.0944 |

R16 agrees with its Tables 10–11 to published precision. R18’s five recalculated values match the proposed row of Table 14 to four decimals and total exactly the validation size in Table 2. This does not prove any data leakage. It does prevent treating the row as independently verified performance on 82,332 test examples. A single confusion matrix cannot verify ROC-AUC.

## Handoff for the next block

1. Use R02–R03 for dataset provenance. Verify the actual file hashes, schema, class counts and split membership before comparing with published results. Exclude the target, attack category and row identifier from predictors.
2. Keep training-only transformations, validation decisions and locked test results distinct. R16 supplies a metric check and R18 illustrates why a split identifier must accompany each table. No benchmark was executed here.
3. Use R09–R11 for LR, DT and RF context, R17 for transformations, R23 for attribution theory, and R08 and R19–R22 for explanation design. State the explained class, feature mapping, background sample, output scale and aggregation rule. Do not interpret attribution as a causal explanation.
4. Keep R24–R26 for external-validity limitations and R27–R29 for context. If exact final figures from R06 are required, verify its proceedings tables first. Use a genuine discovery search if the chapter later claims systematic coverage.
5. Keep R01–R29 as citation keys. Assign IEEE numbers by first appearance when the chapter is written. Recount cited works after editing. No Block 6 implementation, publication or DOI registration was performed.

## File integrity and evidence index

The table below identifies each local source by its original basename, number of PDF pages and the first 16 hexadecimal characters of its SHA-256 digest. The complete archive digest identifies the input snapshot. The originals were left unchanged.

- `Book_Chapter_Template(1).docx` SHA-256 `749ec21c394b00774381573f8f6a9469dc9f42af485ebdd25dd73e0c658226d9`
- `literature.zip` SHA-256 `526429ed57805149b9a7fc746e624be9058df09d797e0df92be11b819fa1b1f9`

| Key | Uploaded PDF | Pages | SHA-256 prefix |
|---|---|---:|---|
| R01 | `R01_2007_NIST_IDS.pdf` | 127 | `289c2ed27f7e3aac` |
| R02 | `R02_2015_UNSW_NB15.pdf` | 6 | `5d4f899d7e02236d` |
| R03 | `R03_2016_UNSW_Statistical_Analysis.pdf` | 15 | `d478e7632479a265` |
| R04 | `R04_Geometric_Area_Analysis.pdf` | 14 | `8068f9fdf892453c` |
| R05 | `R05_2017_Big_Data_Analytics_IDS.pdf` | 33 | `c4dfe6d1b2f429c9` |
| R06 | `R06_2021_NetFlow_Datasets.pdf` | 16 | `22aa9af8613d8e54` |
| R07 | `R07_2025_ML_IDS_Systematic_Review.pdf` | 36 | `6bf7e76ce53889f3` |
| R08 | `R08_2026_Random_Forest_SHAP_UNSW_NB15.pdf` | 10 | `d34db0d393869baf` |
| R09 | `R09_2024_Enhanced_IDS_UNSW_NB15.pdf` | 16 | `eec7cbffb6129fef` |
| R10 | `R10_2024_Unbalanced_Dataset_IDS_Comparison.pdf` | 10 | `c62f483f26732337` |
| R11 | `R11_2026_Rigorous_ML_UNSW_NB15_Benchmark.pdf` | 18 | `aaf98d829f346fc2` |
| R12 | `R12_2024_Feature_Selection_ML_IDS.pdf` | 21 | `39de1af156bd8ab3` |
| R13 | `R13_2023_Ensemble_Learning_Network_IDS.pdf` | 22 | `7cd0008df296f682` |
| R14 | `R14_2023_Hybrid_Ensemble_IDS_Reproducibility.pdf` | 35 | `4edc2e687afb1047` |
| R15 | `R15_2026_Systematic_Review_ML_IDS.pdf` | 36 | `c07b3d1d89dc6f23` |
| R16 | `R16_2024_UNSW_Data_Overlap_Imbalance.pdf` | 20 | `fc9239e05d0ac9be` |
| R17 | `R17_2023_UNSW_Dataset_Visualization.pdf.pdf` | 29 | `d194d599f85bbc69` |
| R18 | `R18_2026_QuadFusion_IDS_Leakage_Prevention.pdf` | 40 | `0361ceb0271e07e1` |
| R19 | `R19_2024_XAI_IDS_Framework.pdf` | 41 | `362eeb0cf2127124` |
| R20 | `R20_2025_SHAP_LIME_UNSW_NB15_Forensic.pdf` | 29 | `b6c60455991974ad` |
| R21 | `R21_2025_Efficient_XAI_IDS_Framework.pdf` | 26 | `b794984db4d97441` |
| R22 | `R22_2025_Explainable_ML_Network_IDS.pdf` | 14 | `86add160a7ddc970` |
| R23 | `R23_2017_Original_SHAP_Paper.pdf` | 10 | `01c7aa8f7d9edcf0` |
| R24 | `R24_2025_Network_Intrusion_Datasets_Survey.pdf` | 33 | `25e22c2c58e5c6a8` |
| R25 | `R25_2024_Synthetic_vs_Real_World_IDS_Datasets.pdf` | 18 | `886a62a6e4117929` |
| R26 | `R26_2025_Evaluating_IDS_In_Practice.pdf` | 7 | `333c9b6ca24600f8` |
| R27 | `R27_2026_Verizon_DBIR.pdf` | 121 | `4a2788bc5afb2ecd` |
| R28 | `R28_2026_ENISA_Threat_Landscape.pdf` | 101 | `f5e4575085dbb643` |
| R29 | `R29_2026_IBM_Cost_of_Data_Breach.pdf` | 37 | `0c7808f23134ff9e` |
