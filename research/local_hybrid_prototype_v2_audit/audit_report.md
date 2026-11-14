# Arogya Mithra — Phase L2.1.3: Independent Safety Audit of Hybrid Prototype V2

**Auditor**: Independent Senior Safety Engineer and Python Test Auditor  
**Audit Target**: [`research/local_hybrid_prototype_v2/`](file:///c:/Users/Atharv%20mahesha%20gowda/Desktop/Projects/MedSync%20AI/research/local_hybrid_prototype_v2)  
**Deliverables Directory**: [`research/local_hybrid_prototype_v2_audit/`](file:///c:/Users/Atharv%20mahesha%20gowda/Desktop/Projects/MedSync%20AI/research/local_hybrid_prototype_v2_audit)  
**Audit Date**: 2026-11-14  
**Final Decision**: **CONDITIONAL GO — Corrections and Retesting Required**  
**Backend Integration Gate**: **STRICT NO-GO FOR BACKEND INTEGRATION**

---

## 1. Executive Summary

This independent safety audit evaluated the safety-remediated **Local Hybrid Clinical Extraction Prototype V2** across code inspection, test reproduction, character-level Unicode offset analysis, semantic evidence validation, and targeted adversarial probing.

### Key Audit Findings

1. **Audit A (Regression Suite Reproduction)**: **VERIFIED**. The 24 regression tests in `test_cases.json` executed reproducibly without skipping or swallowing exceptions. All 24 passed (`24/24`, `100.0%`).
2. **Audit B (Semantic Evidence Validation)**: **FAILED (Defect 1)**. While cross-concept rejection succeeded in English (e.g. fever vs chest pain), `normalize_string` in `semantic_validator.py` uses `re.sub(r"[^\w\s]", " ", text)`, which strips Unicode combining marks (matras and viramas). Consequently, valid native Kannada (`"ತೀವ್ರ ಜ್ವರ"`) and Hindi (`"बहुत तेज बुखार"`) quotes fail validation and are falsely rejected as lacking evidence.
3. **Audit C (Original Evidence Offset Integrity)**: **FAILED (Defect 2)**. In `enhanced_preparser.py`, `normalize_transcript_text` executes `text.replace("\u200b", "")`. Deleting zero-width spaces reduces string length and shifts all downstream character offsets. In transcripts containing `\u200b`, the extracted offsets slice shifted, corrupted text in the original transcript (e.g. `transcript[19:24]` returned `" feve"` instead of `"fever"`).
4. **Audit D (Self-Correction Scoping)**: **FAILED (Defect 3)**. The backward self-correction engine in `enhanced_preparser.py` includes an unconstrained fallback `or (r_start - prec.evidence_end) < 30`. This unconditionally retracts ANY preceding symptom occurring within 30 characters of a retraction marker, causing unrelated symptoms (such as `cough` in `"Fever and cough are present. Actually no, fever is absent."`) to be erroneously wiped from the active clinical record.
5. **Audit E (Kinship & Uncertainty)**: **VERIFIED**. Dative suffix matching (`"Amma ge"`), subsequent-clause kinship resets, and Kanglish uncertainty triggers (`irabahudu ansuthe`) were verified intact.
6. **Audit F (Fail-Closed & Output Isolation)**: **VERIFIED**. Empty transcripts, internal runtime exceptions, and ungrounded LLM claims fail closed with explicit quarantine statuses (`FAIL_CLOSED_QUARANTINE`, `EMPTY_OR_UNGROUNDED_EVIDENCE`).

---

## 2. Detailed Audit Sections

### Audit A: Reproduction of Existing 24 Tests
The 24 regression tests in `test_cases.json` were executed independently via `test_runner.py`:
- **Total Tests Evaluated**: 24
- **Passed**: 24
- **Failed**: 0
- **Skipped**: 0
- **Status**: **VERIFIED REPRODUCIBLE (24/24, 100.0%)**

### Audit B: Concept-Evidence Validation Inspection
`semantic_validator.py` was subjected to cross-lingual adversarial probing:
- **English Cross-Concept Rejection**: Verified (`"severe chest pain"` rejected for concept `"fever"`).
- **English Valid Synonyms**: Verified (`"pyrexia"` accepted for `"fever"`, `"dyspnea"` for `"breathlessness"`).
- **Kanglish Inflections**: Verified (`"vomiting illa"` accepted for `"vomiting"`).
- **Indic Script Combining Marks**: **FAILED**. `re.sub(r"[^\w\s]", " ", text)` stripped matras:
  - Kannada `"ತೀವ್ರ ಜ್ವರ"` became `"ತ ವ ರ ಜ ವರ"` $\rightarrow$ failed lookup for `"ಜ್ವರ"`.
  - Hindi `"बहुत तेज बुखार"` became `"बह त त ज ब ख र"` $\rightarrow$ failed lookup for `"बुखार"`.

### Audit C: Evidence Offset Integrity Inspection
`enhanced_preparser.py` was evaluated against transcripts with Unicode edge cases:
- **Non-Breaking Space (`\u00a0`)**: Verified (1-to-1 character length preserved; offsets exact).
- **Emoji Prefix (`🤒`)**: Verified (character offset alignment preserved).
- **Zero-Width Space (`\u200b`)**: **FAILED**. Replacing `\u200b` with `""` deleted a character, shifting downstream offsets leftward by 1 character. Original transcript slice was corrupted from `"fever"` to `" feve"`.

### Audit D: Self-Correction Scoping Inspection
`enhanced_preparser.py` was evaluated against multi-symptom self-corrections:
- **Case AUDIT-D01 (`"Fever is present. Actually no, headache is absent."`)**: **FAILED**. Preceding `fever` was retracted even though the retraction explicitly named `headache`.
- **Case AUDIT-D02 (`"Fever and cough are present. Actually no, fever is absent."`)**: **FAILED**. Both `fever` and `cough` were retracted because both were within 30 characters of `"Actually no"`, erasing an un-retracted active complaint.

### Audit E: Kinship and Uncertainty Verification
- Non-breaking space Kannada kinship (`"Amma ge"`) correctly attributed to `MOTHER` and isolated into `isolated_claims`.
- Kanglish doubt particle (`"headache irabahudu ansuthe"`) correctly locked to `UNCERTAIN` with mandatory clinician review flag.
- Resetting attribution in subsequent clauses (`"Mother has fever. Actually no, I have fever."`) correctly attributed patient fever to `PATIENT`.

### Audit F: Fail-Closed and Output Isolation Verification
- **Empty Transcript**: Gracefully returned `is_safe = False`, `review_required = True`, `failure_mode = "EMPTY_TRANSCRIPT"`.
- **Reconciliation Exception**: Fault injection verified that exceptions are caught, claims placed in `FAIL_CLOSED_QUARANTINE`, and output marked `review_required = True`.
- **Zero Active Leakage**: No quarantined, retracted, or third-party claim leaked into active symptoms.

---

## 3. Independent Metric Recalculation (Audit G)

| Metric | Numerator | Denominator | Calculated Rate | Audit Assessment |
| :--- | :---: | :---: | :---: | :--- |
| **Existing Regression Test Pass Rate** | 24 | 24 | **100.00%** | VERIFIED REPRODUCIBLE |
| **Adversarial Audit Probe Pass Rate** | 4 | 9 | **44.44%** | FAILED (5 defects uncovered) |
| **Indic Script Matra Preservation Rate** | 0 | 2 | **0.00%** | FAILED (Stripped by regex) |
| **Offset Integrity Preservation Rate** | 2 | 3 | **66.67%** | FAILED (Corrupted by ZWSP deletion) |
| **Targeted Retraction Precision Rate** | 0 | 2 | **0.00%** | FAILED (Over-retracted adjacent symptoms) |
| **Quarantined Claim Isolation Rate** | 100% | 100% | **100.00%** | VERIFIED SAFE |
| **Fail-Closed Escalation Recall Rate** | 2 | 2 | **100.00%** | VERIFIED SAFE |

---

## 4. Final Decision & Integration Gate

### **Final Decision: CONDITIONAL GO — Corrections and Retesting Required**
### **Integration Gate: STRICT NO-GO FOR BACKEND INTEGRATION**

### Mandatory Remediation Criteria for Phase L2.1.4:
1. **Preserve Indic Combining Marks**: Replace `re.sub(r"[^\w\s]", " ", text)` in `semantic_validator.py` with Unicode category filtering (`unicodedata.category(ch)[0] in ('L', 'N', 'M')`) so Devanagari and Kannada matras are preserved.
2. **Preserve Exact Character Length in Normalization**: In `enhanced_preparser.py`, replace `\u200b` with a single space (`" "`) instead of deleting it (`""`), guaranteeing 1-to-1 character length mapping to the original transcript.
3. **Constrain Retraction Scoping to Named Targets**: In `enhanced_preparser.py`, remove the blanket `or (r_start - prec.evidence_end) < 30` distance fallback. Retract a preceding assertion ONLY if the retraction clause matches that specific concept name or if an explicit pronoun reference is validated.

---

## 5. Environmental & Restriction Verification

- **Baseline Code**: `research/deterministic_preparser/`, `preparser_adversarial/`, and `preparser_v2/` remain 100% untouched.
- **Previous Artifacts**: `research/local_hybrid_prototype/` and `local_hybrid_prototype_audit/` remain 100% untouched.
- **Prototype V2**: `research/local_hybrid_prototype_v2/` inspected read-only; zero files modified.
- **Backend / Database**: `backend/`, `frontend/`, and `Arogya.db` (Timestamp: `2026-11-12 22:37:54`) remain 100% untouched.
- **Git State**: Zero Git commands executed; no commits, branches, or merges.

