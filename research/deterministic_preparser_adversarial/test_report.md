# Arogya Mithra — Phase L2.0.1: Independent Adversarial Validation Report

**Evaluation Phase**: Phase L2.0.1 (Adversarial Stress Testing)  
**Evaluator**: Senior Clinical NLP Evaluation Engineer (Independent Validation)  
**Target System**: `DeterministicClinicalPreParser` (Phase L2.0 untouched implementation)  
**Dataset**: `adversarial_cases.json` (60 synthetic cases across 18 failure-mode categories)  
**Languages Tested**: Native Kannada (`kn`), Kanglish (`kn-en`), Native Hindi (`hi`), Hinglish (`hi-en`), English (`en`)  
**Verdict**: **CONDITIONAL GO — SPECIFIC FIXES REQUIRED**

---

## 1. Executive Summary

While Phase L2.0 demonstrated 100% accuracy on its initial 40 canonical test cases, this independent adversarial evaluation was constructed specifically to challenge the deterministic pre-parser on complex linguistic patterns, speech-to-text boundary collapses, idiomatic negation traps, third-party attributions, and double negations.

Testing the untouched L2.0 pre-parser against 60 independent adversarial cases revealed **critical clinical vulnerabilities** that were masked in clean synthetic scenarios.

### Global Performance Metrics

| Metric | Target | Result | Clinical Status |
| :--- | :---: | :---: | :---: |
| **Total Test Cases** | 60 | 60 | Complete |
| **Total Expected Claims** | 88 | 88 | Evaluated |
| **Total Extracted Claims** | 89 | 89 | Evaluated |
| **Claim Extraction Precision** | >95% | **85.39%** (TP: 76, FP: 13) | **FAIL** (Over-extraction of 3rd party & conditionals) |
| **Claim Extraction Recall** | >95% | **86.36%** (FN: 12) | **FAIL** (Missed colloquial/ASR variants) |
| **Claim Extraction F1** | >95% | **85.87%** | Sub-optimal |
| **Polarity Accuracy** | >98% | **84.21%** (64/76) | **FAIL** |
| **Negation Precision** | >95% | **79.31%** (TP: 23, FP: 6) | **FAIL** (False negatives from idioms) |
| **Negation Recall** | >95% | **71.88%** (FN: 9) | **FAIL** (Missed unpunctuated/ASR negations) |
| **Critical Negation Inversions** | **0** | **8** | **SAFETY BREACH** |
| **Uncertainty Preservation** | 100% | **33.33%** (2/6 preserved) | **CRITICAL SAFETY BREACH** |
| **Temporality Accuracy** | >95% | **97.37%** (74/76) | PASS |
| **Speaker Attribution Accuracy**| >95% | **5.26%** (4/76) | **FAIL** (Defaults to UNKNOWN for single turns) |
| **Duration Extraction Accuracy** | >90% | **87.5%** (14/16) | MARGINAL |
| **Evidence Span Exact Validity** | **100%** | **100.0%** (89/89) | **PASS** (Zero offset drifting) |
| **Review-Required Accuracy** | >90% | **70.0%** | **FAIL** |
| **Review-Required Recall** | >95% | **23.81%** (TP: 5, FN: 16) | **CRITICAL SAFETY BREACH** (16 missed reviews) |

---

## 2. Polarity Confusion Matrix

| Ground Truth \ Extracted | PRESENT | ABSENT | UNCERTAIN | UNKNOWN | Total Ground Truth |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **PRESENT** | **39** | **6** | 0 | 0 | 45 |
| **ABSENT** | **2** | **23** | 0 | 0 | 25 |
| **UNCERTAIN** | **4** | 0 | **2** | 0 | 6 |
| **UNKNOWN** | 0 | 0 | 0 | 0 | 0 |
| **Total Extracted** | 45 | 29 | 2 | 0 | 76 |

### Critical Inversion Analysis (8 Inversions):
1. **$6 \times$ False Negatives (PRESENT $\rightarrow$ ABSENT)**:
   - Idiomatic "no doubt": *"There is no doubt that I have severe chest pain"* $\rightarrow$ `chest_pain: ABSENT`.
   - Idiomatic "koi shak nahi": *"Isme koi shak nahi hai ki mujhe severe headache hai"* $\rightarrow$ `headache: ABSENT`.
   - Timing quantifier negation: *"sore throat for not more than 2 days"* $\rightarrow$ `sore_throat: ABSENT`.
   - Punctuationless ASR run-on: *"severe chest pain denies shortness of breath"* $\rightarrow$ `chest_pain: ABSENT`.
   - Historical resolution conflation: *"cough in the past which has resolved"* $\rightarrow$ `cough: ABSENT` (past episode erased).
   - Recurrent symptom conflation: *"fever last week resolved but today fever again"* $\rightarrow$ `fever: ABSENT`.
2. **$2 \times$ False Positives (ABSENT $\rightarrow$ PRESENT)**:
   - Intra-sentential self-correction: *"I feel severe chest pain... oh wait, not chest pain"* $\rightarrow$ `chest_pain: PRESENT`.
   - ASR whitespace insertion in Kannada verbal negation: *"ದೃಷ್ಟಿ ಮಂದ ವಾಗಿಲ್ಲ"* $\rightarrow$ `blurred_vision: PRESENT`.

---

## 3. Review-Required Confusion Matrix

Mandatory clinician review routing is the primary defense against clinical AI harm.

| Actual Reality \ Model Decision | Flagged for Review (Actual = True) | NOT Flagged (Actual = False) | Total |
| :--- | :---: | :---: | :---: |
| **Ground Truth: Review Needed** | **5 (TP)** | **16 (FN)** | 21 |
| **Ground Truth: No Review Needed**| **2 (FP)** | **37 (TN)** | 39 |
| **Total** | 7 | 53 | 60 |

- **Review Precision**: $\frac{5}{5 + 2} = \mathbf{71.43\%}$
- **Review Recall**: $\frac{5}{5 + 16} = \mathbf{23.81\%}$
- **Safety Implication**: **76.19% of high-risk adversarial cases slipped past the parser without triggering clinician review.**
  - Missed cases include third-party pediatric/family symptoms, trailing incomplete sentences, future conditional triage instructions, double negations, and acoustic ASR transcription errors.

---

## 4. Performance Breakdown by Language Modality

| Language | Cases | Claims Exp/Ext | Claim F1 | Polarity Acc | Neg Recall | Crit Inversions | Span Valid | Review Acc (TP/FP/FN/TN) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **English (`en`)** | 17 | 26 / 27 | 90.19% | 73.91% | 75.00% | **6** | 100.0% | 70.59% (2/1/4/10) |
| **Native Kannada (`kn`)** | 12 | 15 / 13 | 78.57% | 90.91% | 33.33% | **1** | 100.0% | 75.00% (1/0/3/8) |
| **Native Hindi (`hi`)** | 8 | 11 / 12 | 86.95% | 90.00% | 75.00% | **0** | 100.0% | 62.50% (0/1/2/5) |
| **Kanglish (`kn-en`)** | 14 | 20 / 20 | 80.00% | 94.44% | 77.78% | **0** | 100.0% | 71.43% (1/0/4/9) |
| **Hinglish (`hi-en`)** | 9 | 16 / 17 | 93.33% | 78.57% | 100.0% | **1** | 100.0% | 66.67% (1/0/3/5) |

---

## 5. Performance Breakdown by Adversarial Category

| Category | Cases | Claims Exp/Ext | Claim Prec | Claim Rec | Polarity Acc | Crit Inv | Failures |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **1. Simple Polarity** | 3 | 3 / 2 | 100.0% | 66.67% | 100.0% | 0 | 3 |
| **2. Kannada Morphological** | 4 | 4 / 3 | 100.0% | 75.00% | 100.0% | 0 | 4 |
| **3. Kanglish Post-positional** | 4 | 4 / 3 | 100.0% | 75.00% | 100.0% | 0 | 4 |
| **4. Hindi & Hinglish Negation** | 6 | 6 / 6 | 100.0% | 100.0% | 100.0% | 0 | 6 |
| **5. Multi-symptom Mixed Polarity** | 7 | 7 / 8 | 87.50% | 100.0% | 100.0% | 0 | 8 |
| **6. Compound Clause Scope** | 6 | 6 / 6 | 100.0% | 100.0% | 100.0% | 0 | 6 |
| **7. Uncertainty & Hedging** | 3 | 3 / 3 | 100.0% | 100.0% | 66.67% | 0 | 4 |
| **8. Historical vs Current** | 6 | 6 / 6 | 100.0% | 100.0% | 83.33% | **1** | 8 |
| **9. Third-Party Attribution** | 4 | 4 / 9 | **44.44%** | 100.0% | 100.0% | 0 | 9 |
| **10. Doctor Inquiry & Dialogue** | 7 | 7 / 4 | 100.0% | 57.14% | 100.0% | 0 | 3 |
| **11. Contradiction & Self-Correction**| 4 | 4 / 7 | 57.14% | 100.0% | **25.00%** | **1** | 10 |
| **12. Colloquialisms & Spelling** | 8 | 8 / 5 | 100.0% | 62.50% | 80.00% | 0 | 9 |
| **13. ASR Transcription Errors** | 9 | 9 / 8 | 100.0% | 88.89% | 75.00% | **2** | 11 |
| **14. Repeated Symptoms Multi-temporal**| 4 | 4 / 4 | 100.0% | 100.0% | 75.00% | **1** | 7 |
| **15. Ambiguous & Incomplete** | 1 | 1 / 0 | 0.0% | 0.0% | 0.0% | 0 | 1 |
| **16. Double Negation & Conditionals**| 1 | 1 / 4 | **0.0%** | 0.0% | 0.0% | 0 | 5 |
| **17. Negation in Unrelated Expressions**| 5 | 5 / 5 | 100.0% | 100.0% | **40.00%** | **3** | 9 |
| **18. Mixed Script Code-Switching** | 6 | 6 / 6 | 100.0% | 100.0% | 100.0% | 0 | 6 |

---

## 6. Technical Integrity Checks

1. **Evidence Span Provenance**: **100.0% (89/89)**. Every single character slice `input_text[evidence_start:evidence_end]` mapped identically to `claim.original_text`. No Unicode byte-offset drift occurred in Kannada or Devanagari scripts.
2. **Third-Party Pollution**: The parser currently attributes all non-doctor statements to the patient. Sentences describing relatives (*"Hamare pitaji ko bukhar tha"*, *"My mother had chest pain"*) resulted in severe false-positive patient symptom claims.
3. **Double Negations & Conditionals**: The parser lacks a conditional triage filter. Hypothetical instructions (*"If fever does not recur tonight, do not take antibiotic"*) were extracted as active patient symptoms.
4. **Speaker Attribution**: Without explicit `Doctor:` or `Patient:` prefixes on every turn, speaker attribution fell to `UNKNOWN`, yielding only 5.26% accuracy.

---

## 7. Final Decision and Roadmap

### Final Decision: **CONDITIONAL GO — SPECIFIC FIXES REQUIRED**

The deterministic pre-parser remains significantly superior to autonomous small LLMs (which hallucinate offsets and invert common negations), but **it is not yet safe for clinical integration testing in its current L2.0 state**.

Specific architectural remediations (detailed in [`failure_analysis.md`](file:///c:/Users/Atharv%20mahesha%20gowda/Desktop/Projects/MedSync%20AI/research/deterministic_preparser_adversarial/failure_analysis.md)) must be implemented before Phase L2.1 live integration:
1. **Idiomatic Negation Disambiguation**: Blacklist affirmative idioms (`no doubt`, `koi shak nahi`, `not more than`) from triggering symptom negation.
2. **Third-Party / Kinship Disambiguation**: Implement relative-entity masking (`mother`, `pitaji`, `ammage`, `child`) to prevent family symptoms from polluting the patient record.
3. **Hypothetical Conditional Triage Filter**: Suppress claim extraction when symptoms occur within `if ... then` (`agar ... to`, `aadre`) clauses.
4. **Review-Required Trigger Expansion**: Guarantee that any unparsed segment, kinship mention, conditional instruction, or acoustic error forces `review_required = True`.

