# SentinelIDS — Block 8: Threat Model

**Status:** Proposed design, not an implemented or tested security claim. Draft for X.3.1 and Table X.2 of Book_Chapter_Template.docx. Revisit in Blocks 10, 27 and X.8 of the final chapter. Scope follows Block 7 research_gap_and_contributions.md.

## X.3.1 Assets, adversary and assumptions

SentinelIDS is a single-operator, local, offline network-flow classification research prototype. It accepts a documented CSV feature schema, performs inference using locally provisioned model artefacts and displays predictions, alerts and selected SHAP explanations. Training and evaluation are a separate workflow. The default deployment is restricted to the local host, with no public web access, automatic response actions or remote model uploads. The local operating-system account is the operator identity boundary; application-level multi-user authentication and authorization are not provided in the initial scope. Local access does not itself establish strong identity or isolation.

| ID | Asset | Security objective |
|---|---|---|
| A01 | Raw training/test files and their partition membership | Integrity, availability |
| A02 | Uploaded flow records and session data | Confidentiality, integrity |
| A03 | Fitted preprocessing pipeline, model files, configuration | Integrity, availability |
| A04 | Predictions, alerts and explanation outputs | Integrity, confidentiality |
| A05 | Audit metadata, run manifests and raw benchmark outputs | Integrity, traceability |
| A06 | Application host, dependencies, CPU, memory, disk | Integrity, availability |

The adversary may provide untrusted or misleading CSV contents through the supported import interface or an unverified input source, or may attempt to interfere with application-owned files where permissions are weak. A legitimate operator may also accidentally import invalid data or misconfigure an experiment. Potential goals include compromising result integrity, disclosing sensitive data and interrupting processing. No arbitrary host administration or physical access is assumed. The host OS, authorized operator, and locally provisioned application code are trusted assumptions; the data supplied to the application are not trusted merely because they are local. Dependencies and artefact provenance must be checked before use.

## Trust boundaries and conceptual data flow

```text
External CSV source (untrusted data)
             |
       TB1: import
             v
+--------- Local application runtime ---------+
| CSV validation -> preprocessing -> inference|
|                            |          |      |
|                            |          v      |
|                            |    SHAP / alerts|
|                            |          |      |
|                            +----------+      |
|                                       v      |
|                                  Dashboard   |
+---------------------------------------|------+
     ^                                  |
     | TB2: artefact load               | TB3: persistence/export
     |                                  v
Trusted model/config directory      Local results/audit store
     ^
     | verified artefact publication
Separate training/benchmark workflow <- verified dataset files
```

TB1 is the untrusted-input crossing into the parser and validation layer. TB2 is the artefact provisioning/loading boundary; model and preprocessing versions must correspond. TB3 is the boundary at which internal results leave the session or are written to persistent storage. These are logical trust transitions, not a claim of process isolation. Final data flows, persistence choices and implementation details will be decided in Blocks 9–10. The browser/runtime boundary is constrained by local-only binding; browser access on the same host is not authenticated by the app. The supply-chain boundary is handled by developer-controlled dependency installation and review.

## Table X.2 Threat model summary (draft)

| Threat (STRIDE) | Asset | Attack vector | Countermeasure in this work (planned) |
|---|---|---|---|
| T01 — Spoofing | A02, A05 | Misrepresented CSV origin or run identity | Generate run IDs internally; distinguish operator-supplied source labels from verified dataset provenance; log input digest and model version; local-only access. |
| T02 — Tampering | A01, A03, A04, A05 | Unauthorized modification of dataset, model, configuration or result records | Verify reference digests against a separately trusted manifest; restrict artefact write access; validate schema; record configuration and versions; keep benchmark files separate from application input. |
| T03 — Repudiation | A05 | Disputed import or analysis activity with insufficient records | Record UTC timestamp, run ID, input digest, model version, outcome and error category; restrict log access. Do not claim identity proof or immutable logs. |
| T04 — Information disclosure | A02, A04, A05 | Unintended exposure of records, explanations, logs or local files | Local-only UI; minimum necessary log fields; no raw rows or secrets in logs; safe error messages; no external transmission; explicit export and repository exclusions. |
| T05 — Denial of service | A06, A04 | Invalid or oversized imports and excessive explanation workload | Bound upload bytes and rows before expensive processing, validate input, limit explanation sample size, use bounded processing and handle errors without crashing the application. |
| T06 — Elevation of privilege | A03, A06 | Untrusted model artefacts or vulnerable dependencies processed with excessive permissions | Do not accept user model uploads; load only locally generated/verified artefacts from a fixed trusted directory; avoid elevated OS privileges; pin and scan dependencies; do not execute uploaded data. |

STRIDE categories are adapted from Microsoft threat modelling guidance. The table contains representative threats, not an exhaustive enumeration. A CSV schema or SHA-256 digest alone does not authenticate the data source or prove semantic correctness. A digest only detects changes relative to an independently trusted expected value. A local attacker who can modify both an artefact and its reference manifest is outside the stated protection claim.

## Risk and acceptance register

Qualitative, pre-implementation prioritization for the local single-operator assumption; no measured likelihoods. High priority is assigned to high-impact integrity or host compromise, and to predictable resource exhaustion. Residual risks below are expected limitations, not observed test outcomes.

| ID | Initial priority | Proposed validation evidence | Residual risk / limitation |
|---|---|---|---|
| T01 | Medium | A declared source string is treated as metadata, and unique run IDs/digests are recorded | True source/operator identity not established; no multi-user authentication |
| T02 | High | Schema checks; trusted reference hash mismatch stops artefact loading; dataset manifest check | Valid but misleading input remains possible; host compromise or malicious trusted inputs are not covered |
| T03 | Medium | Successful and rejected imports have traceable, privacy-minimized records | No cryptographic non-repudiation or tamper-proof audit storage |
| T04 | High | Check local-only network binding, redacted errors/logs and public repository exclusions | Other privileged host users may see local data; exported results require operator care |
| T05 | High | Benign boundary-size fixtures and malformed inputs rejected; application remains responsive; explanation budget checked | Resource limits are hardware-dependent; no guarantee of availability under hostile load |
| T06 | High | Model upload unavailable; fixed-path provenance verification; non-admin run; dependency scan | Unknown dependency vulnerabilities and compromised host/supply chain remain possible |

## Scope exclusions and ML validity

- No live packet capture, active scanning, attack execution, automated blocking, or operational intrusion response.
- No internet-facing or multi-tenant deployment, enterprise authentication, hostile host administrator, physical compromise or distributed availability guarantee.
- No claimed robustness against adversarial ML, data poisoning, novel attacks or distribution shift. Dataset integrity, separate training and evaluation, and transparent reporting are design controls, not proof of adversarial robustness.
- Predictions are indicators for human review, not evidence that an intrusion occurred. Model explanations are not causal proof. False negatives and false positives remain expected risks; evaluation belongs to the benchmark and validity analysis.
- Data leakage in experimental evaluation is distinct from disclosure of confidential information. Exclude label/attack category/row identifier from predictors, fit transformations on training data and preserve the locked test partition. Uploaded inference data must not update model weights or benchmark data.
- Public source release does not imply public release of user-uploaded records, model artefacts without verified provenance, or restricted datasets.

## Supporting technical guidance (supplemental to R01–R29)

- Microsoft Learn, Threats — Microsoft Threat Modeling Tool: https://learn.microsoft.com/en-us/azure/security/develop/threat-modeling-tool-threats
- OWASP Cheat Sheet Series, File Upload Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html
- OWASP Cheat Sheet Series, Input Validation Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html
- scikit-learn documentation, Model persistence: https://scikit-learn.org/stable/model_persistence.html

Add these as supplemental technical citations at manuscript preparation if used. Do not renumber the validated R01–R29 catalogue. The final recent-reference share must be recalculated after adding citations.

## Handoff to Block 9

Translate T01–T06 into traceable security requirements, alongside functional and non-functional requirements. Establish configurable import and explanation resource budgets after checking the actual dataset sizes and hardware. Decide retention/export policy, manifest provenance and storage design. Keep threat IDs stable; map them to test cases in Block 27 and report actual results and residual risks in X.8. All controls in this file remain proposals at this checkpoint.
