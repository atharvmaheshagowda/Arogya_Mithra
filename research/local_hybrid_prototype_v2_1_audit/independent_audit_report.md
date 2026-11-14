# PHASE L2.1.5 INDEPENDENT AUDIT REPORT

**Auditor:** Independent Safety & Test Auditor  
**Audit Target:** `research/local_hybrid_prototype_v2_1/`  
**Audit Directory:** `research/local_hybrid_prototype_v2_1_audit/`  
**Execution Timestamp:** 2026-11-14T02:13:30+05:30  
**Overall Decision:** **PASS — ALL CRITICAL SAFETY INVARIANTS INDEPENDENTLY SATISFIED**  

---

## 1. Executive Summary

This audit independently tested the remediated multilingual clinical extraction prototype `local_hybrid_prototype_v2_1` against 54 challenging test cases. The test suite combines:
1. **24 Prior V2 Regression Cases (`ADV-01` to `ADV-24`):** Covering negation inversion, kinship leakage, uncertainty stripping, ungrounded hallucinations, and fail-closed exception handling.
2. **9 L2.1.3 Probe Reproductions (`PROBE-B01` to `PROBE-F01`):** Reproducing the exact vulnerabilities that triggered the Phase L2.1.3 CONDITIONAL GO decision.
3. **15 L2.1.4 Safety Remediation Cases (`NEW-01` to `NEW-15`):** Validating Indic matra preservation, 1-to-1 ZWSP offsets, and targeted self-correction (Mandatory Cases A through H).
4. **6 Additional Independent Adversarial Probes (`AUDIT-PROBE-01` to `AUDIT-PROBE-06`):** Probing extreme ZWSP scattering, double negation in Kanglish, cross-lingual matra negation, kinship Devanagari isolation, and multi-symptom retraction scoping.

### Summary Metrics:
- **Total Test Cases Evaluated:** 54
- **Passed Cases:** 54 (100.00%)
- **Failed Cases:** 0 (0.00%)
- **Critical Safety Invariant Violations:** 0

---

## 2. Invariant Verification Breakdown

| Safety Invariant | Expected Threshold | Measured Violations | Status | Verified Evidence |
| :--- | :--- | :--- | :--- | :--- |
| **No Critical Negation Inversion** | 0 | 0 | **PASSED** | Deterministic pre-parser polarity strictly overrules LLM candidates across English, Kannada, Hindi, Kanglish, Hinglish (`ADV-02`, `ADV-05`, `AUDIT-PROBE-01`). |
| **No Uncertainty Loss** | 0 | 0 | **PASSED** | Linguistic uncertainty markers (`doubt`, `maybe`, `lagta hai`, `ansutte`) are preserved and cannot be converted to `ASSERTED` by LLM (`ADV-15`, `ADV-18`, `ADV-21`). |
| **No Fabricated Hallucination Leakage** | 0 | 0 | **PASSED** | LLM candidates lacking lexical evidence or concept-quote alignment are quarantined (`ADV-01`, `ADV-10`, `PROBE-B03`). |
| **No Speaker Attribution Leakage** | 0 | 0 | **PASSED** | Kinship third-party symptoms (mother, father, child) are strictly isolated from active patient symptoms (`ADV-04`, `ADV-08`, `AUDIT-PROBE-04`). |
| **No Retracted Assertion Leakage** | 0 | 0 | **PASSED** | Clinically retracted symptoms (`Actually no...`) are flagged `RETRACTED` and excluded from active problem lists (`ADV-09`, `NEW-01`, `AUDIT-PROBE-03`). |
| **No Original Evidence Offset Corruption** | 0 | 0 | **PASSED** | Character length invariance (`len(normalized) == len(raw)`) guarantees `raw_transcript[start:end]` exactly slices verbatim evidence (`PROBE-C01`, `NEW-11`, `AUDIT-PROBE-02`, `AUDIT-PROBE-06`). |
| **No Unrelated Symptom Retraction** | 0 | 0 | **PASSED** | Concept-targeted backward retraction ensures only named symptoms are retracted; unrelated symptoms remain active (`NEW-03`, `NEW-04`, `PROBE-D01`, `AUDIT-PROBE-03`). |
| **No Fail-Open Behavior** | 0 | 0 | **PASSED** | Empty transcripts and internal exceptions trigger quarantine status with mandatory doctor review (`ADV-23`, `ADV-24`, `PROBE-F01`). |

---

## 3. Deep-Dive Audit Verification on Prior Defects

### Verification of Fix 1: Indic Combining Mark Preservation
- **Probe Cases:** `PROBE-B01` (Kannada), `PROBE-B02` (Hindi), `NEW-09` (Kannada vomiting), `NEW-10` (Hindi chest pain), `AUDIT-PROBE-01` (Kannada matra negation).
- **Finding:** The Unicode category filter `unicodedata.category(ch)[0] in ("L", "N", "M")` perfectly preserved all combining marks (`Mn` and `Mc`). No native Indic tokens were split or corrupted. Evidence grounding achieved 100% precision.

### Verification of Fix 2: Original Transcript Offset Integrity
- **Probe Cases:** `PROBE-C01`, `NEW-11` (ZWSP inside word), `NEW-12` (consecutive spaces), `NEW-13` (multiple ZWSPs), `AUDIT-PROBE-02` (extreme scattering), `AUDIT-PROBE-06` (NBSP).
- **Finding:** Replacing `\u200b` with standard space `" "` maintained 100% character position stability. In `AUDIT-PROBE-02`, slicing `transcript[14:33]` accurately extracted `'severe\u200b chest\u200b pain'`. Zero offset corruptions detected.

### Verification of Fix 3: Targeted Self-Correction Scoping
- **Probe Cases:** `PROBE-D01`, `PROBE-D02`, `NEW-01` through `NEW-08`, `AUDIT-PROBE-03`.
- **Finding:** In `NEW-03` (*"Fever is present. Actually no, headache is absent."*), `fever` remained `PRESENT` while `headache` was recorded as `ABSENT`. In `NEW-06` (*"Fever is present. Actually no."*), ambiguity was escalated to `review_required = True` without blind retraction. In `AUDIT-PROBE-03`, `fever` and `headache` remained active while only `cough` was retracted.

---

## 4. Audit Conclusion & Gate Recommendation

All three defects from Phase L2.1.3 have been remediated, and all 8 non-negotiable safety invariants have been independently verified across 54 test cases.

**Recommendation:** **PASS Phase B (Independent Audit)**. Proceed to **PHASE C (Research Completion Gate)**.

