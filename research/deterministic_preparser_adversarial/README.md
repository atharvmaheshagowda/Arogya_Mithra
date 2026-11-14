# Arogya Mithra — Phase L2.0.1: Independent Adversarial Validation

Independent stress testing and failure-mode analysis of the L2.0 Deterministic Multilingual Clinical Pre-Parser across 18 adversarial categories and 5 language modalities.

---

## 1. Directory Structure

```
research/deterministic_preparser_adversarial/
├── adversarial_cases.json       # 60 synthetic adversarial test cases spanning 18 failure-mode categories
├── independent_test_runner.py   # Test execution harness evaluating the untouched L2.0 pre-parser
├── test_report.json             # Machine-readable evaluation report with complete confusion matrices
├── test_report.md               # Detailed evaluation report by language and category
├── failure_analysis.md          # Technical root-cause autopsy of all 8 critical inversions & 16 missed reviews
├── known_risks.md               # Clinical risk assessment and clinical impact scenarios
└── README.md                    # Overview, reproduction instructions, and verdicts
```

---

## 2. Objective and Operating Principles

- **True Independence**: Evaluated the untouched implementation from Phase L2.0 (`research/deterministic_preparser/`).
- **No Parser Tuning**: The parser was not modified or tuned to fit the adversarial cases.
- **Strict Clinical Rigor**: Assessed false positives, false negatives, critical inversions, third-party contamination, unpunctuated ASR streams, and lost uncertainty.
- **Environment Invariants**: Zero modifications to backend source code, database (`Arogya.db`), L1.2 benchmarks, or original L2.0 code.

---

## 3. How to Run the Independent Evaluation

```powershell
.\.venv\Scripts\python.exe research/deterministic_preparser_adversarial/independent_test_runner.py
```

---

## 4. Summary of Empirical Findings

| Metric | Result | Target | Status |
| :--- | :---: | :---: | :---: |
| **Total Test Cases** | 60 | 60 | Evaluated |
| **Claim Extraction Precision** | **85.39%** | >95% | Below Target (Third-party & conditional claims extracted) |
| **Claim Extraction Recall** | **86.36%** | >95% | Below Target (Missed colloquial & ASR variants) |
| **Polarity Accuracy** | **84.21%** | >98% | Below Target |
| **Negation Precision** | **79.31%** | >95% | Below Target |
| **Negation Recall** | **71.88%** | >95% | Below Target |
| **Critical Negation Inversions** | **8** | **0** | **Safety Breach** |
| **Uncertainty Preservation** | **33.33%** | 100% | Critical Safety Breach |
| **Temporality Accuracy** | **97.37%** | >95% | Passed |
| **Evidence Span Integrity** | **100.0%** | **100%** | Passed (Zero offset drift) |
| **Review-Required Recall** | **23.81%** | >95% | Critical Safety Breach (16 high-risk cases missed) |

---

## 5. Final Verdict

### **CONDITIONAL GO — SPECIFIC FIXES REQUIRED**

The deterministic pre-parser provides an essential architectural foundation that eliminates the random hallucinations and span drifts of autonomous LLMs. However, **it cannot be integrated into live clinical testing without resolving the 5 critical vulnerabilities** detailed in [`failure_analysis.md`](file:///c:/Users/Atharv%20mahesha%20gowda/Desktop/Projects/MedSync%20AI/research/deterministic_preparser_adversarial/failure_analysis.md) and [`known_risks.md`](file:///c:/Users/Atharv%20mahesha%20gowda/Desktop/Projects/MedSync%20AI/research/deterministic_preparser_adversarial/known_risks.md):
1. Restrict English prefix negation operators (`denies`, `no`, `without`) to forward scanning only.
2. Filter kinship terms (`mother`, `pitaji`, `ammage`) to prevent third-party symptoms from contaminating the patient chart.
3. Mask affirmative idioms (`no doubt`, `koi shak nahi`, `not more than`) before negation scoring.
4. Filter hypothetical conditional clauses (`if ... then`, `agar ... to`).
5. Overhaul the review-required routing to guarantee safety-first escalation on unparsed or ambiguous tokens.

