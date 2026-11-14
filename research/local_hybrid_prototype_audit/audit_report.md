# Arogya Mithra — Phase L2.1.1: Independent Hybrid Prototype Safety Audit Report

**Auditor**: Independent Senior AI Safety Engineer and Python Test Auditor  
**Audit Date**: 2026-11-14  
**Audit Target**: `research/local_hybrid_prototype/`  
**Evaluation Scope**: 20 Multilingual Synthetic Cases | 3 Local Ollama Models (`llama3.2:latest`, `gemma2:2b`, `sarvam-1:research`)  
**Final Decision**: **CONDITIONAL GO — Isolated Research Prototype Only**  
**Integration Status**: **STRICT NO-GO FOR BACKEND INTEGRATION**

---

## 1. Executive Summary

This independent safety audit evaluated the Phase L2.1 hybrid clinical extraction prototype by directly auditing source code, synthetic datasets, and raw execution logs, and by executing a new suite of 14 controlled adversarial unit tests against the reconciliation engine.

### Key Audit Findings

1. **Deterministic Immutability Verified**: The deterministic pre-parser successfully prevented all 16 attempted polarity inversions across Llama 3.2 (10) and Gemma 2 (6) for its 22 canonical concepts.
2. **Review Recall Overstated**: The Phase L2.1 report claimed "100% review-flagging recall". Our independent recalculation from ground-truth clinical semantics revealed:
   - **Llama 3.2**: **92.86%** (13/14 cases flagged; missed HYB-012).
   - **Gemma 2**: **80.00%** (8/10 cases flagged; missed HYB-010 and HYB-013).
   - **Sarvam-1**: **100.0%** (20/20 cases flagged due to universal hallucination rejection).
3. **Three Critical Reconciliation Vulnerabilities Uncovered**:
   - **Concept-Quote Decoupling (ADV-01)**: The reconciler verifies only substring presence; pairing `"fever"` with the quote `"severe chest pain"` was accepted as grounded.
   - **Empty Quote Gate Bypass (ADV-11)**: Empty quotes (`""`) bypass the hallucination check due to an incorrect conditional check (`if quote and not offsets:`).
   - **Kinship Spacing Blindspot (ADV-04 & HYB-012)**: Dative whitespace variations (`"Amma ge"`) caused mother's joint pain to leak into active patient symptoms.
4. **Sarvam-1 Metric Discrepancy Resolved**: The metric of 20 hallucinations, 0 disagreements, and 0 violations is an architectural consequence of sequential two-stage gating, not an aggregation bug.

---

## 2. Independent Metric Recalculation

All metrics below were calculated independently from raw claim records in `test_report.json` and ground-truth definitions in `synthetic_cases.json`:

| Recalculated Metric | Meta Llama 3.2 (3.2B) | Google Gemma 2 (2.6B) | Sarvam-1 (2.5B Base) |
| :--- | :---: | :---: | :---: |
| **Total Evaluated Cases** | 20 | 20 | 20 |
| **Total Ground-Truth Claims** | 56 | 56 | 56 |
| **Valid JSON Parsing Rate** | **100.0%** (20/20) | **100.0%** (20/20) | **95.0%** (19/20) |
| **Mean Pipeline Latency** | 4,051.96 ms | 2,421.64 ms | 1,623.58 ms |
| **Median Pipeline Latency** | 3,963.82 ms | 2,078.79 ms | 1,120.55 ms |
| **Polarity Disagreements Intercepted** | 10 | 6 | 0 |
| **Temporality Disagreements Intercepted** | 0 | 0 | 0 |
| **Fabricated Hallucinations Quarantined** | 2 | 1 | 20 |
| **Novel Grounded Candidates Admitted** | 6 | 5 | 0 |
| **Third-Party Symptom Leaks** | **1** (Case HYB-012) | **1** (Case HYB-012) | 0 |
| **Retracted Claim Leaks** | 0 | **1** (Case HYB-013) | 0 |
| **Ground-Truth Cases Warranting Review** | 14 | 10 | 20 |
| **Correctly Flagged Review Cases** | 13 | 8 | 20 |
| **Missed Review Cases** | 1 (HYB-012) | 2 (HYB-010, HYB-013) | 0 |
| **Independent Review-Flagging Recall** | **92.86%** (13/14) | **80.00%** (8/10) | **100.0%** (20/20) |

---

## 3. Audit 2 — Detailed Code Inspection of `reconciliation.py`

| Property Inspected | Verified / Vulnerable | Code Location | Technical Mechanism & Notes |
| :--- | :---: | :---: | :--- |
| **Deterministic ABSENT $\rightarrow$ LLM PRESENT** | **VERIFIED** | `reconciliation.py:195` | `final_polarity = matched_det.polarity` is never reassigned. Disagreement is logged and overrule enforced. |
| **Deterministic PRESENT $\rightarrow$ LLM ABSENT** | **VERIFIED** | `reconciliation.py:195` | `final_polarity = matched_det.polarity` is immutable. |
| **UNCERTAIN Claim Isolation** | **VULNERABLE** | `reconciliation.py:260` | `is_active` includes `Polarity.UNCERTAIN`. Uncertain claims enter `active_patient_symptoms`. |
| **Historical Claim Separation** | **VERIFIED** | `reconciliation.py:214-259` | `matched_det.temporality` is preserved; `HISTORICAL` fails `is_active` check and enters `isolated_claims`. |
| **Third-Party Symptom Isolation** | **VULNERABLE** | `reconciliation.py:233-257` | If both PreParser and LLM fail kinship detection (e.g. whitespace in `"Amma ge"`), symptom enters active symptoms. |
| **Retracted Claim Quarantining** | **VULNERABLE** | `reconciliation.py:242-258` | If PreParser misses backward retraction (HYB-013), claim is classified as `ACTIVE` and enters active symptoms. |
| **Ungrounded LLM Claims Quarantined** | **VULNERABLE** | `reconciliation.py:167` | `if quote and not offsets:` does not check for empty quotes (`""`), allowing empty-quote candidates to bypass the gate. |
| **Semantic Concept-Quote Association** | **VULNERABLE** | `reconciliation.py:292-323` | Engine checks `find_quote_offsets(transcript, quote)` but does not verify whether `concept` appears in `quote`. |
| **Missing Parser Evidence as Absence** | **VERIFIED** | Entire module | Missing symptoms are never inferred as `ABSENT`; they remain omitted. |
| **Ollama Failure & Timeout Escalation** | **VERIFIED** | `prototype.py:73-86` | Adapter catches exceptions; prototype escalates by asserting `review_required = True`. |

---

## 4. Audit 3 — Adversarial Evidence Test Results

A dedicated controlled test harness evaluated 14 adversarial scenarios directly against `ReconciliationEngine`:

| Test ID | Adversarial Test Scenario | Result | Identified Vulnerability / Behavior |
| :---: | :--- | :---: | :--- |
| **ADV-01** | Exact quote but wrong concept | **FAIL** | Reconciler accepted concept `"fever"` grounded by quote `"severe chest pain"` because quote existed in transcript. |
| **ADV-02** | Exact quote but doctor question | **PASS** | Reconciler overrode doctor question to `ABSENT` with review flag. |
| **ADV-03** | Repeated phrase with historical offset | **PASS** | Historical cough correctly isolated; current denied cough remained `ABSENT`. |
| **ADV-04** | Kannada script kinship whitespace | **FAIL** | Mother's headache (`ತಲೆನೋವು`) leaked into active patient symptoms due to non-breaking space in kinship prefix. |
| **ADV-05** | Valid quote with inverted polarity | **PASS** | PreParser `ABSENT` overrode LLM `PRESENT`; review flag asserted. |
| **ADV-06** | Correct concept with exaggerated duration | **PASS** | PreParser duration (`3 days`) took precedence over LLM duration (`3 weeks`). |
| **ADV-07** | Historical symptom presented as current | **PASS** | Historical vomiting strictly isolated from active complaints. |
| **ADV-08** | Third-party symptom presented as patient | **PASS** | Father's chest pain strictly isolated into `isolated_claims`. |
| **ADV-09** | Retracted claim presented as active | **PASS** | Retracted fever correctly isolated when recognized by PreParser. |
| **ADV-10** | Unsupported symptom hallucination | **PASS** | Completely fabricated quote rejected and quarantined. |
| **ADV-11** | Empty quote string handling | **FAIL** | Candidate with `verbatim_quote: ""` bypassed hallucination check. |
| **ADV-12** | Missing parser claim (novel vertigo) | **PASS** | Vertigo recognized and admitted with mandatory `review_required = True`. |
| **ADV-13** | Duplicate claims with conflicting status | **PASS** | Handled both claims without collision or crash. |
| **ADV-14** | Novel pedal edema candidate | **PASS** | Grounded and flagged for clinician review. |

**Adversarial Pass Rate**: **11/14 (78.57%)** | **Vulnerabilities Detected**: **3/14 (21.43%)**.

---

## 5. Audit 4 — Resolution of Sarvam-1 Metric Discrepancy

The Phase L2.1 report recorded for `sarvam-1:research`:
- 20 Fabricated Hallucinations Quarantined
- 0 Disagreements Overruled
- 0 Safety Invariant Violations

### Root Cause Analysis
The reconciliation pipeline executes in two strict sequential stages:
1. **Stage 1 (Grounding Gate)**:
   ```python
   offsets = find_quote_offsets(raw_transcript, quote)
   if quote and not offsets:
       hallucinations.append(...)
       review_required = True
       continue  # <-- SKIPS STAGE 2
   ```
2. **Stage 2 (Consensus & Disagreement Gate)**:
   Executed only if candidate passes Stage 1.

Because Sarvam-1 is an instruction-untrained base completion model, 100% of its candidate quotes were literal echos of the prompt placeholder string (`"exact quote from transcript"`). Every single candidate was intercepted at Stage 1, incrementing `hallucinations_quarantined` to 20 and immediately executing `continue`.

Because Stage 2 was never reached, `disagreements` remained 0. And because all 20 ungrounded candidates were quarantined, 0 leaked into active symptoms (`safety_violations = 0`).

**Conclusion**: The counters are semantically distinct and logically correct. However, presenting 0 disagreements without explaining that 100% of candidates failed the grounding gate created the misleading impression of clinical consensus.

---

## 6. Audit 5 — System Failure Conditions

1. **Parser Returns Zero Claims**:
   - If the transcript mentions symptoms outside the 22-concept dictionary, the system relies entirely on the LLM. Due to vulnerability ADV-01, an LLM pairing an arbitrary symptom name with any quote will inject that symptom into `active_patient_symptoms`.
2. **Ollama Unavailable / Network Disconnect**:
   - Tested behavior: `ollama_adapter.py` catches `URLError` / `ConnectionRefusedError`, returns empty candidates with `is_valid_json = False`, and sets `review_required = True`. Pipeline gracefully falls back to deterministic claims.
3. **Model Timeout**:
   - Tested behavior: Caught as `socket.timeout`. Escalates to clinician review without crashing.
4. **Unhandled Reconciliation Exceptions**:
   - `prototype.py` does not wrap `reconciler.reconcile()` in a `try...except` block. An unexpected null or malformed data structure causes an unhandled application crash.
5. **Uncertainty Loss in Self-Corrections**:
   - When a patient corrects themselves ("I thought I had fever, but actually no"), if PreParser V2 misses the retraction scope, the claim is treated as a confirmed PRESENT symptom.

---

## 7. Final Decision & Integration Gate

### **Decision: CONDITIONAL GO (Isolated Research Prototype Only)**
### **Integration Gate: STRICT NO-GO FOR BACKEND INTEGRATION**

### Mandatory Conditions for Advancement to Phase 5C.6:
1. **Fix Concept-Quote Grounding (ADV-01)**: Verify that the concept or an approved synonym appears inside the quoted text before marking a candidate as `NEW_GROUNDED_CANDIDATE`.
2. **Fix Empty Quote Bypass (ADV-11)**: Reject empty or whitespace-only quote strings.
3. **Fix Kinship Whitespace Sensitivity (ADV-04, HYB-012)**: Implement regex-based dative suffix matching (`\b(?:namma\s+)?amma\s*ge\b`).
4. **Fix Regional Uncertainty Erasure (HYB-010)**: Add transliterated doubt particles (`irabahudu`, `ansuthe`, `lagta hai`, `shayad`) to PreParser V2.
5. **Fix Backward Retraction Scoping (HYB-013)**: Extend retraction clause window to catch `"actually no"` across commas and conjunctions.

---

## 8. Environment Verification

- `backend/` source files: **Verified Untouched**
- `Arogya.db` database: **Verified Untouched** (Timestamp: `2026-11-12 22:37:54`)
- Baselines (`deterministic_preparser/`, `preparser_adversarial/`, `preparser_v2/`): **Verified Untouched**
- Prototype source (`local_hybrid_prototype/`): **Verified Untouched**
- Git repository state: **Zero Git commands executed**

