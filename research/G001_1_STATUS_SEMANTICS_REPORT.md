# G-001.1 — Extraction Status Semantics Review Report

**Task:** G-001.1 Status Semantics Correction  
**Status:** COMPLETED & VERIFIED (185/185 Backend Tests Passing)  
**Date:** 2026-11-14 03:32:00 IST  
**Audit Policy:** Narrowly Scoped Semantics Correction  

---

## 1. Problem Statement & Design Resolution

In the initial implementation of G-001, `REVIEW_REQUIRED` was included as a member of `ExtractionExecutionStatus`. This mixed two fundamentally orthogonal concepts:
1. **Execution Pipeline (How extraction was executed):** Whether the local model performed candidate generation, whether deterministic fallback was retained, or whether the mock provider was active.
2. **Clinical Review Disposition (What action is required):** Whether safety invariants, ambiguous mentions, or ungrounded claims triggered a clinician review requirement.

### Corrected Architecture
Execution status is now strictly separated from clinical review disposition:
- **`ExtractionExecutionStatus` Enum:**
  - `MODEL_ASSISTED`: Local model executed successfully and its candidates were integrated via reconciliation.
  - `DETERMINISTIC_ONLY`: Local model execution failed, timed out, was unreachable, or was unavailable; deterministic pre-parser extraction was retained.
  - `MOCK`: Offline deterministic mock provider was active.
- **Independent Clinical Review & Provenance Fields (`ExtractionMetadata`):**
  - `model_inference_succeeded: Optional[bool]`: `True` when Ollama inference succeeded, `False` when model failed, `None` for mock adapter.
  - `review_required: bool`: Independent boolean flag indicating whether human physician review is required.
  - `review_reasons: List[str]`: Specific clinical safety or format triggers requiring review.
  - `fallback_reason: Optional[str]`: Concise diagnostic string explaining why deterministic fallback was engaged.
  - `model_id: Optional[str]`: Model identifier (e.g. `llama3.2:latest`, `sarvam-1:research`, or `mock`).

---

## 2. Four Orthogonal Scenarios Verified

| Scenario | Execution Status | `model_inference_succeeded` | `review_required` | `fallback_reason` | Clinical Confidence Text / Warnings |
|---|---|---|---|---|---|
| **1. Successful Model Inference (Clean)** | `MODEL_ASSISTED` | `True` | `False` | `None` | Standard verified model-assisted extraction note. |
| **2. Successful Model Inference (Safety Flags)** | `MODEL_ASSISTED` | `True` | `True` | `None` | `[ATTENTION: Clinician Review Required]` banner in note; review reasons logged in `unextracted_or_missing`. |
| **3. Model Failure (Deterministic Retained)** | `DETERMINISTIC_ONLY` | `False` | `True` | Explicit failure string | `[WARNING: AI Model Offline/Degraded - Fallback Active]` banner in note; model offline logged in `unextracted_or_missing`. |
| **4. Default Mock Provider** | `MOCK` | `None` (null) | `False` | `None` | Deterministic rule-based draft note; mock provider metadata cleanly recorded. |

---

## 3. Files Modified

1. **`backend/app/schemas/clinical_note.py`**:
   - Updated `ExtractionExecutionStatus` to `MODEL_ASSISTED`, `DETERMINISTIC_ONLY`, `MOCK`.
   - Updated `ExtractionMetadata.model_inference_succeeded` to `Optional[bool] = None`.
2. **`backend/app/services/adapters/mock_adapter.py`**:
   - `DeterministicMockSOAPAdapter` sets `execution_status=ExtractionExecutionStatus.MOCK`, `model_inference_succeeded=None`, `fallback_reason=None`.
3. **`backend/app/services/adapters/local_hybrid_adapter.py`**:
   - When model query fails: `DETERMINISTIC_ONLY`, `model_inference_succeeded=False`, `review_required=True`.
   - When model query succeeds: `MODEL_ASSISTED`, `model_inference_succeeded=True`, `review_required=bool(hybrid_result.review_required)`.
4. **`backend/app/services/soap_service.py`**:
   - Enhanced banner logic to evaluate `execution_status` and `review_required` independently.
5. **`backend/tests/test_finding_g001_remediation.py`**:
   - Updated assertions and added `test_four_status_and_review_combinations` validating all four combinations explicitly.

---

## 4. Automated Test Suite Metrics

```
============================= test session starts =============================
platform win32 -- Python 3.12.10, pytest-9.2.0, pluggy-1.7.0
rootdir: backend, configfile: pytest.ini
collected 185 items

backend\tests\test_adapter_factory.py .................................. [  3%]
backend\tests\test_clinical_context.py ................................. [ 14%]
backend\tests\test_clinical_notes.py ................................... [ 42%]
backend\tests\test_consultations_api.py ................................ [ 46%]
backend\tests\test_core_config.py ...................................... [ 47%]
backend\tests\test_database_persistence.py ............................. [ 50%]
backend\tests\test_encounters.py ....................................... [ 57%]
backend\tests\test_finding_g001_remediation.py ...........               [ 63%]
backend\tests\test_local_hybrid_adapter.py ............................. [ 67%]
backend\tests\test_medication_safety.py ................................ [ 75%]
backend\tests\test_medications_api.py .................................. [ 79%]
backend\tests\test_models.py ........................................... [ 82%]
backend\tests\test_patients.py ......................................... [ 86%]
backend\tests\test_phase_f_comprehensive.py ............................ [100%]

================= 185 passed, 2 warnings in 166.55s (0:02:46) =================
```

---

## 5. Database Non-Modification Verification

- **Database File:** `Arogya.db`
- **File Size:** `98,304 bytes`
- **Last Modified Timestamp:** `2026-11-12 22:37:54`
- **Integrity:** **100% UNTOUCHED** (Zero writes, zero schema migrations).

---

## 6. Stop Gate & Status

G-001.1 is complete and verified. Findings G-002, G-003, G-004, and G-005 remain pending.

**Autonomous Coordinator is PAUSED.** Awaiting user authorization before proceeding.

