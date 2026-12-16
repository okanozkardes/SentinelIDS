# SentinelIDS — M-02 literature review methodology evidence

**Date of supplementary search:** 16 December 2026 (Türkiye).  
**Purpose:** companion search ledger for X.2.2. The search was AI-assisted and bounded; the historical catalogue remains distinct.  
**Status:** Historical shortlist partially recovered; bounded supplementary discovery and preliminary screening completed. Full-text eligibility for newly discovered candidates is not completed. This is a targeted search and does not establish comprehensive native-database coverage or completed full-text screening.

## A. Historical evidence recovered

- The initial plan dated 13 December 2026 listed eight queries and intended platforms (IEEE Xplore, ScienceDirect, SpringerLink, ACM DL, Google Scholar, arXiv, Scopus and Web of Science). The plan does not establish searches on those platforms.
- Recovered initial planned inclusion rules: relevance to IDS/network security, focus 2023–2026, English, reliable academic/institutional source. The complete original IC01–IC08 and EC01–EC08 list and initial result/rejection logs could not be recovered verbatim. Planned targets (60–80, 40–60, 25–35, 25–30) are not observed counts.
- [Historical validation report](source_validation_report.md), [verification log](search_log.csv) and [retained catalogue](literature_matrix.csv): 29 distinct retained works, 22 dated 2023–2026, 941 PDF pages available for targeted evidence review, 26 publication DOIs. On 13 December 2026, 54 public web verification queries and two direct document checks; 252 URL-bearing search cards and 53 retained evidence links (including repeats). These are verification counts, **not** the original discovery/screening denominator. The original 29-source catalogue and chapter bibliography remain unchanged.
- The historical discovery denominator and detailed exclusion log are incomplete. The supplementary search below is separate from the historical catalogue.

## B. Supplementary search (actual execution, 16 December 2026)

Public web scholarly discovery using ChatGPT web search, one request per recovered query; requested up to five results per request. The provider returned 4 cards for Q01–Q07 and 3 for Q08. The search engine may reformulate the entered Boolean terms; no strict Boolean or native database execution is claimed. Year keywords were appended (not a backend date filter); target window 2023–2026 was assessed at screening. Retrieved publisher/platform records include SpringerLink, ScienceDirect, IEEE Xplore, MDPI, Wiley, Nature/Scientific Reports, Bon View Publishing, Tech Science Press, arXiv and institutional repositories. No native Scopus/WoS/ACM DL/Google Scholar search claimed. The count covers only returned result cards, not all indexed results.

### Search strings (exact submitted text)

- Q01: `("Intrusion Detection System" OR "Network Intrusion Detection") AND ("Machine Learning" OR "Supervised Learning") 2023 2024 2025 2026` — 4 returned cards
- Q02: `"UNSW-NB15" AND "Intrusion Detection" AND "Machine Learning" 2023 2024 2025 2026` — 4 returned cards
- Q03: `"Network Intrusion Detection" AND "Random Forest" 2023 2024 2025 2026` — 4 returned cards
- Q04: `"Intrusion Detection" AND ("Logistic Regression" OR "Decision Tree" OR "Random Forest") 2023 2024 2025 2026` — 4 returned cards
- Q05: `("Intrusion Detection" OR "NIDS") AND ("Explainable AI" OR "XAI" OR "SHAP") 2023 2024 2025 2026` — 4 returned cards
- Q06: `"Intrusion Detection" AND ("Data Leakage" OR "Dataset Quality") 2023 2024 2025 2026` — 4 returned cards
- Q07: `"Intrusion Detection" AND ("Reproducibility" OR "Benchmarking" OR "Reproducible Research") 2023 2024 2025 2026` — 4 returned cards
- Q08: `("Network Flow" OR "Flow-Based") AND "Intrusion Detection" AND "Machine Learning" 2023 2024 2025 2026` — 3 returned cards

### Applied preliminary screening criteria

- I1: English-language scholarly publication or identifiable institutional record of one; publication year in 2023–2026 (online or publication year in interval). Year evidence is preliminary where identified as provisional.
- I2: Direct relevance to network IDS, classical ML/flow-based detection, UNSW-NB15, dataset quality and preprocessing leakage, evaluation/benchmarking, or explainability. Broader NIDS reviews can be retained as context when they explicitly address these issues, even if their algorithms differ.
- I3: Identifiable title and reliable publisher/academic record; visible title and search excerpt support apparent relevance. Full-text review and verified publication status are required before incorporating a new candidate as chapter evidence.
- E1: Duplicate title/DOI/URL or alternate landing-page/PDF representation: count only the first returned representation.
- E2: Outside network/flow IDS scope based on available description: exclude from supplementary shortlist.
- P1: If network relevance, publication status or other necessary evidence cannot be established, mark pending rather than infer.
- Distinguish preliminary shortlist from final inclusion; no new paper added to final chapter bibliography here. Existing R01–R29 documents previously assessed separately. These criteria are used for this supplementary sweep, not asserted to have been used identically in the historical search. No PRISMA or systematic-review compliance claim, no independent second reviewer.

### Count reconciliation

| Stage | Observed count |
|---|---:|
| Returned search result cards | 31 |
| Duplicate cards removed | 3 |
| Unique works preliminarily screened (title and available excerpt/metadata) | 28 |
| Scope exclusion | 1 |
| Eligibility unresolved | 5 |
| Preliminary shortlist (apparent relevance) | 22 |
| of shortlist: previously retained existing catalogue works | 4 (R07, R11, R15, R24) |
| of shortlist: new candidates for later full-text review | 18 |
| New sources actually added to bibliography | 0 |

Checks: 31−3=28; 28=1+5+22; 22=4+18. The 28 were **not** all read in full text. The 29 existing works were reviewed separately and are not a subset of the 28. Do not add 29+28 or 252+31 as a count of unique works.

### Card-level screening ledger

Each title and URL is from the returned web search card. The reason column records the applied screening decision in original wording. Existing catalogue matches were checked against `literature_matrix.csv`. For Q04-2, Q05-1 and Q05-2, direct-page follow-up was inaccessible; these remain pending. Follow-up on Q07-2 confirmed Table 8 includes network-flow datasets, and Q06-2/Q06-4/Q07-2 publisher records verified 2026. These follow-up checks are not extra discovery cards.

| Card | Year (as indexed/indicated) | Result and evidence link | Decision | Reason |
|---|---|---|---|---|
| Q01-1 | 2025 | [A comprehensive survey on intrusion detection systems with advances in machine learning, deep learning and emerging cybersecurity challenges](https://link.springer.com/article/10.1007/s44163-025-00578-1) | NEW_SHORTLIST | General ML/DL IDS survey; contextual relevance. |
| Q01-2 | 2025 | [A systematic literature study of machine learning techniques based intrusion detection: datasets, models, challenges, and future directions](https://link.springer.com/article/10.1186/s40537-025-01323-2) | EXISTING_R07 | Exact catalogue identity, DOI 10.1186/s40537-025-01323-2. |
| Q01-3 | 2025 | [Deep learning-driven methods for network-based intrusion detection systems: A systematic review](https://www.sciencedirect.com/science/article/pii/S2405959525000050) | NEW_SHORTLIST | Network IDS review covers datasets and evaluation; DL results not directly comparable. |
| Q01-4 | 2026 | [Supervised machine learning intrusion detection review and multi-criteria evaluation](https://www.nature.com/articles/s41598-026-44773-1) | NEW_SHORTLIST | Supervised ML IDS model review and evaluation. |
| Q02-1 | 2025 | [A systematic literature study of machine learning techniques based intrusion detection: datasets, models, challenges, and future directions](https://link.springer.com/article/10.1186/s40537-025-01323-2) | DUPLICATE | Same title and URL as Q01-2. |
| Q02-2 | 2026 | [A Rigorous Comparative Study of Supervised Machine Learning Techniques for Network Anomaly Detection: Empirical Insights from the UNSW-NB15 Dataset](https://www.mdpi.com/2073-431X/15/5/285) | EXISTING_R11 | Exact catalogue identity, DOI 10.3390/computers15050285. |
| Q02-3 | 2026 | [Late-Fusion Stacking of Machine Learning and Snort Signatures for Multi-Class Intrusion Detection on UNSW-NB15](https://ojs.bonviewpress.com/index.php/AIA/article/download/8592/2065#page=1) | NEW_SHORTLIST | UNSW-NB15 hybrid ML; multiclass contextual evidence only. |
| Q02-4 | 2026 | [Late-Fusion Stacking of Machine Learning and Snort Signatures for Multi-Class Intrusion Detection on UNSW-NB15](https://ojs.bonviewpress.com/index.php/AIA/article/view/8592) | DUPLICATE | Same title/DOI as Q02-3; article landing page rather than PDF. |
| Q03-1 | 2026 | [Random Forest-Based Network Intrusion Detection with Feature Selection and Class Balancing on UNSW-NB15 Traffic](https://www.mdpi.com/2078-2489/17/9/836) | NEW_SHORTLIST | RF, UNSW-NB15, feature selection and class balancing; per-attack tasks differ. |
| Q03-2 | 2025 (online 2024) | [Enhancing Network Threat Detection with Random Forest-Based NIDS and Permutation Feature Importance](https://link.springer.com/article/10.1007/s10922-024-09874-0) | NEW_SHORTLIST | RF NIDS and feature importance. |
| Q03-3 | 2024 | [IDRandom-Forest: Advanced random forest for real-time intrusion detection](https://ra.lib.hksyu.edu.hk/entities/publication/78629551-1bd5-421a-a97e-55284d63a3a9) | NEW_SHORTLIST | Institutional record identifies published IEEE Access work, RF efficiency. |
| Q03-4 | 2024 (indexed 2025) | [Towards the Machine Learning Techniques Based Network Intrusion Detection System \| IEEE Conference Publication \| IEEE Xplore](https://ieeexplore.ieee.org/abstract/document/10896183) | NEW_SHORTLIST | IEEE conference, RF/LR comparisons on NSL-KDD; different dataset. |
| Q04-1 | 2026 | [A Comprehensive Survey of Intrusion Detection Systems in IoT: Datasets, Algorithms, and Emerging Trends](https://onlinelibrary.wiley.com/doi/10.1155/acis/5545578) | NEW_SHORTLIST | IoT IDS survey covers UNSW-NB15 and classical ML; contextual relevance. |
| Q04-2 | 2025 | [A comprehensive survey on intrusion detection algorithms](https://www.sciencedirect.com/science/article/abs/pii/S0045790624007900) | PENDING | Broad intrusion detection survey; network scope needs confirmation; direct page inaccessible to tool. |
| Q04-3 | 2024 | [Explainable AI for Comparative Analysis of Intrusion Detection Models](https://arxiv.org/abs/2406.09684) | PENDING | arXiv record; publication status not established by retrieved evidence. |
| Q04-4 | 2024 | [An efficient network intrusion detection approach based on logistic regression model and parallel artificial bee colony algorithm](https://www.sciencedirect.com/science/article/abs/pii/S0920548923000892) | NEW_SHORTLIST | Network IDS using LR and optimization. |
| Q05-1 | 2024 (provisional) | [A Review of Explainable Artificial Intelligence in Intrusion Detection Systems \| IEEE Conference Publication \| IEEE Xplore](https://ieeexplore.ieee.org/abstract/document/10779325) | PENDING | General XAI/IDS review; network-specific scope needs confirmation; direct page inaccessible to tool. |
| Q05-2 | 2025 | [Explainable artificial intelligence models in intrusion detection systems](https://www.sciencedirect.com/science/article/abs/pii/S0952197625001459) | PENDING | General IDS/XAI abstract; network-specific scope needs confirmation; direct page inaccessible to tool. |
| Q05-3 | 2026 | [A Systematic Literature Review on Machine Learning for Intrusion Detection Systems](https://www.mdpi.com/1999-5903/18/9/470) | EXISTING_R15 | Exact catalogue identity, DOI 10.3390/fi18090470. |
| Q05-4 | 2026 (provisional) | [Generative and agentic artificial intelligence for network intrusion detection: a systematic literature review](https://link.springer.com/article/10.1007/s10207-026-01361-8) | NEW_SHORTLIST | Network IDS review with XAI discussion; primary AI methods differ from project. |
| Q06-1 | 2025 | [Network intrusion datasets: A survey, limitations, and recommendations](https://www.sciencedirect.com/science/article/pii/S0167404825001993) | EXISTING_R24 | Exact catalogue identity, DOI 10.1016/j.cose.2025.104510. |
| Q06-2 | 2026 | [A survey of intrusion detection datasets for communication networks](https://link.springer.com/article/10.1007/s10791-026-10486-2) | NEW_SHORTLIST | Communication-network dataset review addresses duplication and evaluation bias; publisher date verified. |
| Q06-3 | 2023 | [An empirical study of pattern leakage impact during data preprocessing on machine learning-based intrusion detection models reliability](https://www.sciencedirect.com/science/article/pii/S0957417423012174) | NEW_SHORTLIST | Preprocessing leakage in ML IDS including UNSW-NB15. |
| Q06-4 | 2026 | [AutoML for Network-Based Intrusion Detection: Evaluation Practice, Dataset Quality, and Deployment Constraints](https://www.mdpi.com/1999-5903/18/8/383) | NEW_SHORTLIST | Network IDS evaluation and dataset quality; AutoML context. |
| Q07-1 | 2025 | [On the Reproducibility of Provenance-based Intrusion Detection that uses Deep Learning \| UBC Security & Privacy Group](https://spg.cs.ubc.ca/publication/2025-rep/) | EXCLUDED | System-provenance/deep-learning reproducibility focus; network-flow scope not established by abstract. |
| Q07-2 | 2026 | [A PRISMA-Derived Deterministic Scoring Framework for Intrusion Detection Dataset Evaluation](https://www.mdpi.com/2076-3417/16/18/9205) | NEW_SHORTLIST | Dataset scoring framework includes UNSW-NB15 and network-flow datasets (publisher Table 8). |
| Q07-3 | 2024 | [Introducing a Comprehensive, Continuous, and Collaborative Survey of Intrusion Detection Datasets](https://arxiv.org/abs/2408.02521) | PENDING | arXiv record; publication status not established by retrieved evidence. |
| Q07-4 | 2026 | [Large-Scale Benchmarking of Intrusion Detection Datasets With GPU-Accelerated Data Pipelines, Complexity Analysis, and Model Evaluation](https://onlinelibrary.wiley.com/doi/10.1155/int/9925751) | NEW_SHORTLIST | IDS dataset benchmarking and model evaluation; GPU workflow differs. |
| Q08-1 | 2026 | [Deep Learning for Flow-Based Network Intrusion Detection: A Systematic Review of Architectures, Datasets and Evaluation Rigor](https://file.techscience.com/files/onlinefirst/2026/11.2/TSP_CMC_91011/TSP_CMC_91011.pdf#page=1) | NEW_SHORTLIST | Flow-based IDS review with explicit evaluation-rigor scope; DL not directly comparable. |
| Q08-2 | 2026 | [Deep Learning for Flow-Based Network Intrusion Detection: A Systematic Review of Architectures, Datasets and Evaluation Rigor](https://www.techscience.com/cmc/online/detail/28882) | DUPLICATE | Same title and DOI 10.32604/cmc.2026.091011 as Q08-1. |
| Q08-3 | 2025 | [Advanced IDS: a comparative study of datasets and machine learning algorithms for network flow-based intrusion detection systems](https://link.springer.com/article/10.1007/s10489-025-06422-4) | NEW_SHORTLIST | Flow-based IDS datasets and ML comparative study. |

## C. Supplementary eligibility access follow-up — 16 December 2026

A direct-page attempt was made for each of the 18 new shortlisted and five unresolved works. Where appropriate, a publisher PDF or indexed alternative record was attempted. These are follow-up checks, not additional cards in the original 31-card discovery count. No new papers were incorporated into the chapter bibliography.

| Access outcome | Count | Card IDs |
|---|---:|---|
| Article web body or publisher PDF accessible for targeted examination | 12 | Q01-1, Q01-3, Q02-3, Q03-1, Q03-2, Q04-1, Q05-4, Q06-2, Q06-4, Q07-2, Q08-1, Q08-3 |
| Publisher preview or abstract, not full article | 2 | Q04-2, Q06-3 |
| arXiv record available; publication status not independently settled | 2 | Q04-3, Q07-3 |
| Direct full text/record inaccessible via retrieval tool | 7 | Q01-4, Q03-3, Q03-4, Q04-4, Q05-1, Q05-2, Q07-4 |
| Total unique follow-up targets | 23 | 18 + 5 |

Selected body/abstract checks reconfirmed scope rather than extracting comparable numerical results. Examples: Q03-2 is a random-forest study on CICIDS-2017 rather than UNSW-NB15; Q02-3 is a three-class hybrid study ([publisher PDF](https://ojs.bonviewpress.com/index.php/AIA/article/download/8592/2065)); Q08-1 is a flow-based deep-learning evaluation review ([publisher PDF](https://file.techscience.com/files/onlinefirst/2026/11.2/TSP_CMC_91011/TSP_CMC_91011.pdf)). An indexed alternate record for Q01-4 identifies a 2026 publication ([DOI](https://doi.org/10.1038/s41598-026-44773-1)); the alternate PMC page presented a verification challenge. These follow-up observations do not convert the preliminary shortlist into a completed full-text review. Closed-access or inaccessible papers were not declared invalid.

**Reconciliation:** 12 + 2 + 2 + 7 = 23. The previously recorded initial decisions (22 preliminary shortlist, five unresolved, one excluded) are preserved as a dated screening snapshot. No historical search denominator has been reconstructed by assumption. This supplies concrete methodology for the bounded supplementary search, but cannot establish comprehensive native database coverage or full-text completion. The search was AI-assisted; no independent second reviewer or exhaustive screening is claimed.
