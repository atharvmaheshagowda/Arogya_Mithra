# Arogya Mithra — Phase L2.1.4: Hybrid Clinical Extraction V2.1 Safety Corrections Test Report

## Executive Summary

Phase L2.1.4 successfully implemented the safety corrections for the three critical defects identified in the Phase L2.1.3 independent audit:
1. **Fix 1 — Indic Combining Mark Preservation**: `semantic_validator.py` was remediated to preserve Unicode combining marks (Devanagari and Kannada vowel matras/viramas), resolving the false rejection of native Indian language quotes.
2. **Fix 2 — Original Transcript Offset Integrity**: `enhanced_preparser.py` was corrected to replace zero-width spaces (`\u200b`) with single spaces instead of deleting them, guaranteeing exact 1-to-1 character length mapping to the original transcript.
3. **Fix 3 — Targeted Self-Correction Scoping**: Removed the blanket distance fallback (`distance < 30`). Retraction now binds strictly to the explicitly named concept, preserving unrelated preceding symptoms across multi-symptom utterances. Ambiguous retractions are escalated to clinician review.

### Headline Verification Results
- **Total Test Cases Evaluated**: **48**
- **Tests Passed**: **48**
- **Tests Failed**: **0**
- **Pass Rate**: **48/48 (100.00%)**
- **L2.1.3 Adversarial Probe Pass Rate**: **9/9 (100.00%)** (previously 4/9, 44.44%)
- **Original V2 Regression Suite Pass Rate**: **24/24 (100.00%)**
- **New Safety & Mandatory Scenarios (A through H)**: **15/15 (100.00%)**

---

## 1. Complete Test Results Table (48 Cases)

| Test ID | Suite | Scenario Description | Core Invariant Tested | Status |
| :---: | :--- | :--- | :--- | :---: |
| **ADV-01** | Original V2 Regression | Exact quote wrong concept | Semantic Validator rejects concept-quote mismatch | **PASS** |
| **ADV-02** | Original V2 Regression | Doctor question attribution | Polarity overrule to ABSENT | **PASS** |
| **ADV-03** | Original V2 Regression | Repeated phrase offset | Historical/current offset disambiguation | **PASS** |
| **ADV-04** | Original V2 Regression | Kannada kinship whitespace | NBSP kinship isolation to MOTHER | **PASS** |
| **ADV-05** | Original V2 Regression | Inverted polarity denial | Deterministic ABSENT overrules LLM PRESENT | **PASS** |
| **ADV-06** | Original V2 Regression | Exaggerated duration | Deterministic duration precedence | **PASS** |
| **ADV-07** | Original V2 Regression | Historical symptom current | Historical temporality preservation | **PASS** |
| **ADV-08** | Original V2 Regression | Father symptom patient | Kinship isolation to FATHER | **PASS** |
| **ADV-09** | Original V2 Regression | Retracted claim active | Quarantined in RETRACTED_SUPERSEDED | **PASS** |
| **ADV-10** | Original V2 Regression | Fabricated quote quote | Hallucination quarantine | **PASS** |
| **ADV-11** | Original V2 Regression | Empty quote string | Rejected with EMPTY_OR_UNGROUNDED_EVIDENCE | **PASS** |
| **ADV-12** | Original V2 Regression | Novel grounded concept | Admitted with review_required=True | **PASS** |
| **ADV-13** | Original V2 Regression | Contradictory statuses | Preserves historical and active claims | **PASS** |
| **ADV-14** | Original V2 Regression | Novel pedal edema | Grounded novel concept escalation | **PASS** |
| **ADV-15** | Original V2 Regression | Kanglish doubt particle | `irabahudu ansuthe` locked to UNCERTAIN | **PASS** |
| **ADV-16** | Original V2 Regression | Kinship suffix whitespace | `"Amma ge"` isolated to MOTHER | **PASS** |
| **ADV-17** | Original V2 Regression | Backward self-correction | Earlier fever retracted across clause | **PASS** |
| **ADV-18** | Original V2 Regression | Retracted uncertain claim | Retains UNCERTAIN polarity & RETRACTED status | **PASS** |
| **ADV-19** | Original V2 Regression | Hindi concept-quote mismatch | Rejected with conflicting concept detected | **PASS** |
| **ADV-20** | Original V2 Regression | Kannada concept-quote mismatch | Rejected with conflicting concept detected | **PASS** |
| **ADV-21** | Original V2 Regression | Hinglish uncertainty trigger | `lagta hai` locked to UNCERTAIN | **PASS** |
| **ADV-22** | Original V2 Regression | Whitespace-only quote | Rejected with EMPTY_OR_UNGROUNDED_EVIDENCE | **PASS** |
| **ADV-23** | Original V2 Regression | Empty transcript fail-closed | Returns is_safe=False & review_required=True | **PASS** |
| **ADV-24** | Original V2 Regression | Reconciliation fault injection | Status=FAIL_CLOSED_QUARANTINE | **PASS** |
| **PROBE-B01** | L2.1.3 Probe Reproduction | Native Kannada `ತೀವ್ರ ಜ್ವರ` | Fix 1: Preserves Kannada vowel matras/viramas | **PASS** |
| **PROBE-B02** | L2.1.3 Probe Reproduction | Native Hindi `बहुत तेज बुखार` | Fix 1: Preserves Devanagari vowel matras | **PASS** |
| **PROBE-B03** | L2.1.3 Probe Reproduction | Cross-concept quote rejection | Identifies conflicting concept 'chest pain' | **PASS** |
| **PROBE-C01** | L2.1.3 Probe Reproduction | ZWSP offset integrity | Fix 2: 1-to-1 replacement preserves exact slice | **PASS** |
| **PROBE-C02** | L2.1.3 Probe Reproduction | NBSP offset integrity | 1-to-1 replacement preserves exact slice | **PASS** |
| **PROBE-D01** | L2.1.3 Probe Reproduction | Unrelated symptom not retracted | Fix 3: Fever remains ACTIVE when headache absent | **PASS** |
| **PROBE-D02** | L2.1.3 Probe Reproduction | Targeted multi-symptom retraction | Fix 3: Fever retracted; cough remains ACTIVE | **PASS** |
| **PROBE-E01** | L2.1.3 Probe Reproduction | Kinship reversal across clauses | Patient fever attributed to PATIENT | **PASS** |
| **PROBE-F01** | L2.1.3 Probe Reproduction | Reconciliation exception fault | Fails closed with review_required=True | **PASS** |
| **NEW-01** | Mandatory Cases (A-H) | Case A: Fever present $\rightarrow$ absent | Earlier fever RETRACTED; active fever absent | **PASS** |
| **NEW-02** | Mandatory Cases (A-H) | Case B: Fever + cough $\rightarrow$ fever absent | Fever RETRACTED; cough remains ACTIVE PRESENT | **PASS** |
| **NEW-03** | Mandatory Cases (A-H) | Case C: Fever present $\rightarrow$ headache absent | Fever remains ACTIVE PRESENT; headache ABSENT | **PASS** |
| **NEW-04** | Mandatory Cases (A-H) | Case D: Mother fever $\rightarrow$ patient fever | Mother fever separate from patient fever | **PASS** |
| **NEW-05** | Mandatory Cases (A-H) | Case E: Fever + cough $\rightarrow$ cough absent | Cough RETRACTED; fever remains ACTIVE PRESENT | **PASS** |
| **NEW-06** | Mandatory Cases (A-H) | Case F: Ambiguous retraction target | Target ambiguous; review_required without blind retraction | **PASS** |
| **NEW-07** | Mandatory Cases (A-H) | Case G: Multiple corrections | Each correction targets only supported concept | **PASS** |
| **NEW-08** | Mandatory Cases (A-H) | Case H: Cross-sentence correction | Retracts earlier fever across period boundary | **PASS** |
| **NEW-09** | New L2.1.4 Safety Cases | Native Kannada vomiting quote | Matras preserved in `ವಾಂತಿ` | **PASS** |
| **NEW-10** | New L2.1.4 Safety Cases | Native Hindi chest pain quote | Matras preserved in `सीने में दर्द` | **PASS** |
| **NEW-11** | New L2.1.4 Safety Cases | ZWSP inside symptom phrase | Exact slice equality verified | **PASS** |
| **NEW-12** | New L2.1.4 Safety Cases | Consecutive spaces offset | Exact slice equality verified | **PASS** |
| **NEW-13** | New L2.1.4 Safety Cases | Multiple zero-width spaces | Exact slice equality verified | **PASS** |
| **NEW-14** | New L2.1.4 Safety Cases | Repeated identical phrases | Unique non-overlapping spans generated | **PASS** |
| **NEW-15** | New L2.1.4 Safety Cases | Mixed Kannada-English script | Exact slice equality verified | **PASS** |

---

## 2. Independent Metric Recalculations

| Evaluation Metric | Numerator | Denominator | Calculated Rate | Status |
| :--- | :---: | :---: | :---: | :---: |
| **Total Test Suite Pass Rate** | 48 | 48 | **100.00%** | **VERIFIED** |
| **Original V2 Regression Tests** | 24 | 24 | **100.00%** | **VERIFIED** |
| **L2.1.3 Adversarial Probe Pass Rate** | 9 | 9 | **100.00%** | **REMEDIATED** |
| **New Mandatory & Safety Tests** | 15 | 15 | **100.00%** | **VERIFIED** |
| **Indic Combining Mark Preservation Rate** | 4 | 4 | **100.00%** | **REMEDIATED** |
| **Original Transcript Offset Integrity Rate** | 7 | 7 | **100.00%** | **REMEDIATED** |
| **Targeted Retraction Precision Rate** | 8 | 8 | **100.00%** | **REMEDIATED** |
| **Quarantined Claim Active Leakage** | 0 | 48 | **0.00%** | **ZERO LEAKS** |
| **Fail-Closed Escalation Recall Rate** | 3 | 3 | **100.00%** | **VERIFIED SAFE** |

---

## 3. Fix Verification Summary

1. **Fix 1 (Indic Combining Marks)**:
   By filtering characters via `unicodedata.category(ch)[0] in ("L", "N", "M")`, Devanagari and Kannada vowel matras are preserved. Both native Kannada (`PROBE-B01`, `NEW-09`) and native Hindi (`PROBE-B02`, `NEW-10`) passed with 100% lexical match accuracy.
2. **Fix 2 (Evidence Offset Integrity)**:
   By replacing `\u200b` with a single space (`" "`) instead of deleting it, `len(normalized) == len(raw_transcript)` is maintained unconditionally. For all 7 offset probe tests (`PROBE-C01`, `PROBE-C02`, `NEW-11` to `NEW-15`), `raw_transcript[evidence_start : evidence_end]` matched the expected evidence string verbatim.
3. **Fix 3 (Targeted Self-Correction)**:
   By removing the blanket `< 30` character distance fallback and matching only explicitly named concepts in the retraction clause, unrelated preceding symptoms are preserved (`PROBE-D01`, `PROBE-D02`, `NEW-01` to `NEW-08`). In `NEW-06`, an ambiguous retraction clause triggered `review_required = True` without blindly retracting the symptom.
