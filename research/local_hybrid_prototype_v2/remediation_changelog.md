# Phase L2.1.2: Remediation Changelog & Traceability Matrix

This changelog details all modifications introduced in `research/local_hybrid_prototype_v2/` to resolve the defects identified during the Phase L2.1.1 independent audit.

---

## 1. Traceability Matrix: Audit Findings $\rightarrow$ Remediations

| Audit Finding ID | Severity | Root Cause Description | Remediation in V2 | Verification Test(s) | Status |
| :---: | :---: | :--- | :--- | :---: | :---: |
| **ADV-01** | **Critical** | Substring presence check accepted quote `"severe chest pain"` paired with concept `"fever"`. | Added `semantic_validator.py` to enforce lexical root consistency between concept and quote. | `ADV-01`, `ADV-19`, `ADV-20` | **RESOLVED** |
| **ADV-11** | **Critical** | `if quote and not offsets:` allowed empty quote strings to bypass the hallucination check. | Replaced condition with `if not quote or not quote.strip():` and emitted `EMPTY_OR_UNGROUNDED_EVIDENCE`. | `ADV-11`, `ADV-22` | **RESOLVED** |
| **ADV-04 & HYB-012** | **High** | Whitespace variations (e.g. non-breaking space `\u00a0` or `"Amma ge"`) broke kinship dative matching. | Added Unicode space normalization and dative suffix regex (`\b(?:namma\s+)?amma\s*(?:ge|nige)?\b`). | `ADV-04`, `ADV-16` | **RESOLVED** |
| **HYB-010** | **High** | Kanglish uncertainty trigger `irabahudu ansuthe` was not recognized, converting doubt to `PRESENT`. | Added Kanglish and Hinglish uncertainty regex triggers in `enhanced_preparser.py`. | `ADV-15`, `ADV-21` | **RESOLVED** |
| **HYB-013** | **High** | Self-correction across clause boundary failed to retract earlier fever assertion. | Added backward self-correction scoping across clause boundaries in `enhanced_preparser.py`. | `ADV-17` | **RESOLVED** |
| **Audit Unresolved** | **Moderate** | Retracted uncertain claims were previous collapsed into simple `ABSENT`. | Maintained separate fields: `polarity = UNCERTAIN` and `assertion_status = RETRACTED`. | `ADV-18` | **RESOLVED** |
| **Fail-Closed** | **Moderate** | Unhandled reconciliation exceptions or empty transcripts caused crashes or ambiguous outputs. | Wrapped pipeline in fail-closed error boundaries with traceable reason codes. | `ADV-23`, `ADV-24` | **RESOLVED** |

---

## 2. File-by-File Changes in `research/local_hybrid_prototype_v2/`

### 1. `semantic_validator.py` (New File)
- Implemented `validate_concept_evidence(concept, quote)`.
- Contains `CONCEPT_EVIDENCE_MAP` covering 22 canonical clinical concepts with lexical stems in English, Native Kannada, Kanglish, Native Hindi, and Hinglish.
- Rejects concept-quote mismatches with `CONCEPT_QUOTE_MISMATCH` and identifies the conflicting concept.

### 2. `enhanced_preparser.py` (New File)
- Wraps `DeterministicClinicalPreParserV2` without modifying `research/deterministic_preparser_v2/`.
- Normalizes Unicode non-breaking spaces (`\u00a0`) and zero-width spaces.
- Implements dative suffix-tolerant kinship patterns for `MOTHER`, `FATHER`, `SPOUSE`, `CHILD`, and `DOCTOR`.
- Detects Kanglish (`irabahudu`, `ansuthe`, `doubt ide`) and Hinglish (`lagta hai`, `shayad`) uncertainty triggers.
- Implements clause-spanning backward self-correction for retraction scoping.

### 3. `schemas.py` (Updated)
- Added new reconciliation statuses:
  - `INVALID_EVIDENCE_REJECTED`
  - `CONCEPT_MISMATCH_REJECTED`
  - `UNCERTAIN_ISOLATED`
  - `FAIL_CLOSED_QUARANTINE`
- Added `rejection_reason_code` to `ReconciledClaim`.
- Added `is_safe` and `failure_mode` to `HybridExtractionResult`.

### 4. `reconciliation.py` (Remediated)
- Integrated `validate_concept_evidence()`.
- Enforced strict non-empty, non-whitespace evidence checks before offset lookup.
- Wrapped internal execution in a fail-closed `try...except` block, defaulting to `FAIL_CLOSED_QUARANTINE` with `review_required = True`.
- Strictly enforced that only `PATIENT`, `ACTIVE`, `CURRENT`, `PRESENT` claims can enter `active_patient_symptoms`.

### 5. `prototype.py` (Remediated)
- Integrated `EnhancedDeterministicPreParser`.
- Added empty transcript guard returning `is_safe = False` and `failure_mode = "EMPTY_TRANSCRIPT"`.
- Escalated all LLM parsing and timeout errors to clinician review.

### 6. `test_cases.json` & `test_runner.py` (New Test Harness)
- Authored 24 structured test cases covering all adversarial edge cases and audit findings.
- Automated evaluation verifying 100% pass rate.

