# Block 32 — Literature comparison and discussion

Academic scope only. This is a source-linked update to the Block 6 literature synthesis for Sections X.2.3 and X.7.3. The existing 29-work catalogue (22 published in 2023–2026) is preserved; this is not a new systematic review or a common experimental benchmark. R-identifiers remain internal until IEEE numbering in the manuscript. Reported metrics are not recalculated on a common population. NR means not reported in the reviewed evidence; NA means not applicable. Unverified means not established by that evidence, not evidence of misconduct.

## Updated Table X.1 — Selected recent studies

| Ref. | Year | Method / Tool | Dataset / Environment | Metrics & Result | Limitation |
|---|---:|---|---|---|---|
| R08 | 2026 | Random Forest + SHAP | UNSW-NB15; Fig. 3, 10 classes (35,069 records) | Accuracy 88%; weighted F1 .87; macro F1 .66 (Fig. 3); abstract F1 .85 | Not binary attack F1; split unclear; abstract averaging unclear. |
| R09 | 2024 | LR, DT, RF, SVM; feature selection | UNSW-NB15 full files; binary; custom 70/30 split | Selected LR: accuracy 98.93%; F1 99.38% (Table 7) | Different partition; conflicting accuracy statements; positive-class orientation requires care. |
| R10 | 2024 | LR, DT, RF, Linear SVC, XGBoost | UNSW-NB15; binary; 70/15/15 split | RF test: accuracy 90.39%; F1 90.41%; ROC-AUC 0.91 | Custom split; metric averaging unverified. |
| R11 | 2026 | DT, RF, SVM, XGBoost | UNSW-NB15; binary; stratified five-fold CV | RF: accuracy 96.0 ± 0.8%; F1 95.0 ± 0.8%; ROC-AUC 0.970 ± 0.005 | Exclusion of attack_cat and fold-local preprocessing unverified; code reported available on request. |
| R12 | 2024 | KOMIG feature selection + classical ML | UNSW-NB15; binary | KNN, 15 features: accuracy 96.23%; F1 0.9664 for intrusion class | Conflicting partition descriptions; exact evaluation membership unverified. |
| R13 | 2023 | Stacking ensemble | KDD99, UNSW-NB15, CIC-IDS2017; selected UNSW binary experiment, random 80/20 holdout | Accuracy 93.88%; intrusion F1 0.9149 | Random holdout does not establish temporal generalization. |
| R14 | 2023 | RF-RFE + hybrid ensemble | NSL-KDD, UNSW-NB15, CSE-CIC-IDS2018 subset; selected UNSW multiclass experiment | Accuracy 98.53%; F1 98.78% | Different task; aggregation convention unverified. |
| R16 | 2024 | Balanced bagging, XGBoost and Hellinger-based forest approach | UNSW-NB15; binary; 82,332 test records | Accuracy 97.80%; recall 98.26%; F1 98.01%; FPR 2.76% | Binary metrics do not establish individual attack-family performance. |
| R18 | 2026 | QuadFusion hybrid ML/DL | UNSW-NB15 binary | F1 .9669 (Table 5/Fig. 5); same rounded F1 from Fig. 6 validation counts | Test/validation attribution unclear. |
| R19 | 2024 | XAI-IDS; SHAP and LIME | Selected CICIDS2017 multiclass RF experiment, 15 features | Accuracy 98%; F1 0.93; ROC-AUC 0.99 | Different corpus and task; AUC averaging unverified. |
| R20 | 2025 | XGBoost, TabNet; SHAP and LIME | UNSW-NB15; multiclass; 70/20/10 split | XGBoost test accuracy 85.91%; reported macro ROC-AUC 0.37 | Validation accuracy is 97.8%, not the test result; unusual AUC requires clarification. |
| R21 | 2025 | XGBoost + feature selection + XAI | CIC-DDoS2019, CICIoT2023, 5G traces; selected binary Portmap task | Ten-feature Portmap F1 98.120%; accuracy 98.125% | Attack-specific result and hardware-dependent explanation timings; not UNSW-NB15. |
| R22 | 2025 | RF, XGBoost, SHAP, LIME; interactive platform | NSL-KDD and UNSW-NB15; selected KDD DoS vs normal | ROC-AUC 0.98 (KDD); UNSW results reported separately as PR areas | Different tasks; precision–recall area must not be equated with ROC-AUC. |
| R25 | 2024 | Statistical comparison of flow distributions | Academic corpora including UNSW-NB15 vs university and ISP traffic | Distribution differences in benign traffic | Not a classifier benchmark; limited operational environments. |
| R26 | 2025 | Evaluation of available IDS implementations | Five corpora; selected HELAD binary result on UNSW-NB15 | Accuracy 97.17%; F1 1.40%; recall 1.07% | Native input formats differ; availability filters evaluated systems. |
| This work | 2026 | LR, DT, RF; RF SHAP and offline web prototype | UNSW-NB15 prepared binary split; 10 seeds/model | RF mean accuracy 86.87%; attack F1 89.21%; recall 98.62%; FPR 27.53% | Same fixed test set across seeds; single dataset; operational generalization and production approval not established. |

## X.7.3 — Comparison with the literature

All three SentinelIDS models were refitted on 175,341 training records and evaluated on the same 82,332 held-out records (45,332 attack and 37,000 normal). The matched schedule used ten seeds per model. The attack-class F1 mean and sample standard deviation, in percentage points, are shown below. No best-seed result is substituted for a mean.

| Model | Accuracy (%) | Attack F1 (%) | Recall (%) | FPR (%) | ROC-AUC (%) |
|---|---:|---:|---:|---:|---:|
| LR | 81.0657 ± 0.0000 | 84.9682 ± 0.0000 | 97.1918 ± 0.0000 | 38.6919 ± 0.0000 | 95.5965 ± 0.0000 |
| DT | 84.1300 ± 0.0202 | 87.1592 ± 0.0191 | 97.8210 ± 0.0449 | 32.6441 ± 0.0220 | 96.3260 ± 0.0292 |
| RF | 86.8673 ± 0.1064 | 89.2120 ± 0.0779 | 98.6204 ± 0.0572 | 27.5324 ± 0.2509 | 98.0595 ± 0.0469 |

### Nearest population-level comparison: R16

Zoghi and Serpen (2024) report an ensemble using balanced bagging, XGBoost and a Hellinger-based random forest, with threshold-adjustment methods. Their published binary confusion matrix (Table 9) contains 35,978 TN, 1,022 FP, 790 FN and 44,542 TP. The class totals match our test population counts. This does not verify identical row membership, preprocessing, fitting procedures or experimental equivalence. Table 11 is the source of the reported percentage FPR. The following arithmetic differences use the rounded published metrics and our ten-run means; they are descriptive, not paired differences or inferential tests.

| Metric | SentinelIDS RF mean (%) | R16 reported (%) | Difference (RF − R16, pp) |
|---|---:|---:|---:|
| accuracy | 86.87 | 97.80 | -10.93 |
| precision | 81.44 | 97.76 | -16.32 |
| recall | 98.62 | 98.26 | +0.36 |
| f1 | 89.21 | 98.01 | -8.80 |
| fpr | 27.53 | 2.76 | +24.77 |

RF's higher observed recall does not compensate for the much greater false-positive burden. The comparison motivates research on overlap, imbalance and threshold calibration; it does not demonstrate the causal contribution of any individual method. The R16 classifier was not independently executed. Our RF is not state of the art by these reported numbers.

### Classical models and explanation studies

R03 provides historical prepared-split-size context: DT accuracy 85.56% and LR accuracy 83.15%. Its FAR definition averages FPR and FNR, so it must not be compared with our FPR. R10 reports RF test accuracy 90.39% and F1 90.41% under a custom 70/15/15 partition; the reported class mix is substantially different and averaging is unverified. R09 uses a different 70/30 partition and contains conflicting accuracy statements. R11 reports cross-validation, while R12 has inconsistent split descriptions. R13 uses random holdout. R14 and R20 are multiclass experiments and cannot establish binary superiority. R18's partition attribution remains ambiguous; no leakage allegation is warranted.

R08 reports accuracy 88% and F1 .85 in its abstract; Fig. 3 shows weighted F1 .87 and macro F1 .66 for 10 classes (35,069 records). The split and abstract averaging remain unverified. Therefore our attack F1 of 89.21% is not evidence that we outperform R08. R19–R22 already present explanation techniques and/or interactive IDS interfaces; their different corpora, tasks and explanation workloads prohibit direct speed ranking. SHAP is not novel here and feature attribution is not a causal explanation. R25 documents distribution differences between benchmark and operational traffic. R26 demonstrates that a high reported accuracy can coexist with poor attack recall on a particular evaluation; we use it as a warning about metric interpretation, not a leaderboard entry.

### Computational and operational trade-offs (EQ1–EQ3)

Within our matched benchmark, RF had the highest attack F1 for all ten seeds. DT offered a lower measured fitting cost; LR had the smallest serialized pipeline. RF's full-fit warm local SHAP observations all exceeded 200 ms (30/30), despite the successful small training-only baseline. Full-cohort inference is not comparable to the 1,000-row baseline target. No peak RSS result was available. Explanation overhead cannot be compared with papers using other hardware or workloads without a harmonized protocol. The fixed test set and high false-positive rate limit deployment relevance; no live-network detection or attack-family generalization is demonstrated.

### Contribution and validity (C1–C4, EQ4)

The contribution is integration and documented evaluation of classical models, training-only preprocessing, inspectable bounded explanations and a security-conscious offline prototype. It is not a new classifier, a first-ever XAI IDS, or a claim of outperforming all published systems. The preserved literature catalogue supports C1; implementation and synthetic tests support C2 within the stated limitations; the 30 sealed academic experiments support C3. C4 (public research release and archival DOI) remains pending and blocked under the existing security policy. Independent rerun by another researcher is not established. Historical manifest and test-digest evidence was not recovered; prospective publisher-copy comparison and single-researcher academic freeze are documented in v1.2, without independent approval or custody.

### Statistical reporting and chapter acceptance

Seed repetitions share the same test records and do not constitute independent network populations. The frozen protocol supports descriptive comparisons, not p-values or population confidence intervals based on these ten repetitions. No new test-set tuning, threshold optimization or selective reruns are authorized. The template requests significance testing where comparative claims are made (X.7.2 and Appendix C). That item is not satisfied by this descriptive analysis; limit claims to observed results and seek instructor acceptance of the justified deviation. Do not retrospectively invent a sampling unit or claim inferential significance. The B5 layout and final reference numbering are deferred to manuscript assembly. Any future method improvements require a fresh development/evaluation design and suitable independent data.

## Reference key map (not final IEEE numbering)

- [R03] Nour Moustafa and Jill Slay, The evaluation of Network Anomaly Detection Systems: Statistical analysis of the UNSW-NB15 data set and the comparison with the KDD99 data set (2016). https://doi.org/10.1080/19393555.2015.1125974
- [R08] Niharika Agrawal and Sheila Mahapatra, Employing Random Forest Machine Learning algorithm for Network Intrusion Detection Systems utilizing UNSW-NB15 dataset with Explainable Artificial Intelligence (2026). https://doi.org/10.1016/j.procs.2026.06.255
- [R09] Shweta More and Moad Idrissi and Haitham Mahmoud and A. Taufiq Asyhari, Enhanced Intrusion Detection Systems Performance with UNSW-NB15 Data Analysis (2024). https://doi.org/10.3390/a17020064
- [R10] Sunday Adeola Ajagbe and Joseph Bamidele Awotunde and Hector Florez, Intrusion Detection: A Comparison Study of Machine Learning Models Using Unbalanced Dataset (2024). https://doi.org/10.1007/s42979-024-03369-0
- [R11] Nouf Alkhater, A Rigorous Comparative Study of Supervised Machine Learning Techniques for Network Anomaly Detection: Empirical Insights from the UNSW-NB15 Dataset (2026). https://doi.org/10.3390/computers15050285
- [R12] Akindele S. Afolabi and Olubunmi A. Akinola, Network Intrusion Detection Using Knapsack Optimization, Mutual Information Gain, and Machine Learning (2024). https://doi.org/10.1155/2024/7302909
- [R13] Ngamba Thockchom and Moirangthem Marjit Singh and Utpal Nandi, A novel ensemble learning-based model for network intrusion detection (2023). https://doi.org/10.1007/s40747-023-01013-7
- [R14] Qaiser Abbas and Sadaf Hina and Hamza Sajjad and Khurram Shabih Zaidi and Rehan Akbar, Optimization of predictive performance of intrusion detection system using hybrid ensemble model for secure systems (2023). https://doi.org/10.7717/peerj-cs.1552
- [R16] Zeinab Zoghi and Gursel Serpen, Building an intrusion detection system on UNSW-NB15: Reducing the margin of error to deal with data overlap and imbalance (2024). https://doi.org/10.1002/cpe.8242
- [R18] Janmejaya Mishra and Nilesh Dnyaneshwar Bhandarwar, QuadFusion-IDS: Enhancing Intrusion Detection with Unified Hybrid Deep and Machine Learning Techniques in Cybersecurity Systems (2026). https://doi.org/10.3390/electronics15194388
- [R19] Osvaldo Arreche and Tanish Guntur and Mustafa Abdallah, XAI-IDS: Toward Proposing an Explainable Artificial Intelligence Framework for Enhancing Network Intrusion Detection Systems (2024). https://doi.org/10.3390/app14104170
- [R20] Pamela Hermosilla and Sebastián Berríos and Héctor Allende-Cid, Explainable AI for Forensic Analysis: A Comparative Study of SHAP and LIME in Intrusion Detection Models (2025). https://doi.org/10.3390/app15137329
- [R21] Beny Nugraha and Abhishek Venkatesh Jnanashree and Thomas Bauschert, A versatile XAI-based framework for efficient and explainable intrusion detection systems (2025). https://doi.org/10.1007/s12243-025-01118-9
- [R22] Adam Grabowski and Shengjie Xu, Advancing Cybersecurity Practice: Explainable Machine Learning for Network Intrusion Detection (2025). https://doi.org/10.62915/2472-2707.1247
- [R25] Siamak Layeghy and Marcus Gallagher and Marius Portmann, Benchmarking the benchmark — Comparing synthetic and real-world Network IDS datasets (2024). https://doi.org/10.1016/j.jisa.2023.103689
- [R26] Larry Huynh and Jake Hesford and Daniel Cheng and Alan Wan and Seungho Kim and Hyoungshick Kim and Jin Hong, Expectations Versus Reality: Evaluating Intrusion Detection Systems in Practice (2025). https://doi.org/10.1109/DSN-S65789.2025.00042

All source-specific numerical and methodological caveats are preserved in `block32_literature_comparison.csv`. See `block32_validation_report.md` for evidence boundaries. SEC-13 remains OPEN; release, production loading and application export remain blocked.
