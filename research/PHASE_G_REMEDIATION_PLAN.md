# Phase G — Remediation Plan

**Project:** Arogya Mithra  
**Status:** PROPOSED (Awaiting User Authorization Before Execution)  
**Policy:** Read-Only First Adherence  

---

## 1. Overview

The Phase G audit identified 5 findings (0 Critical, 1 High, 2 Medium, 1 Low, 1 Informational). This plan outlines specific, low-risk remediation steps to harden the system for academic demonstrations without breaking existing contracts or baseline tests.

---

## 2. Prioritized Remediation Roadmap

### Priority 1: Remediate Finding G-001 (HIGH) — Clinical Observability of Model Failures
- **Objective:** Ensure clinicians are clearly informed if candidate LLM generation failed and the system fell back to deterministic-only extraction.
- **Affected Files:**
  - `backend/app/services/adapters/local_hybrid_adapter.py`
  - `backend/app/services/soap_service.py`
- **Proposed Action:**
  1. In `LocalHybridExtractionAdapter`, attach an `extraction_provenance` or `generation_metadata` dictionary to `SOAPPayload.patient_context` or via an adapter attribute.
  2. In `soap_service.py`, check whether the active adapter reports `review_required=True` or an Ollama connection/timeout failure.
  3. Prepend `"[WARNING: AI Model Offline - Generated via Deterministic Fallback] "` to `confidence_notes` and append `"AI candidate extraction unavailable (Ollama offline/timeout)"` to `unextracted_or_missing`.
- **Validation:** Add test in `backend/tests/test_phase_f_comprehensive.py` asserting that when Ollama query fails, `payload.confidence_notes` contains the warning banner.

---

### Priority 2: Remediate Finding G-003 (MEDIUM) — Configuration Consistency
- **Objective:** Eliminate ambiguity between `LLM_FALLBACK_TO_MOCK` in `Settings` and fail-closed behavior in `factory.py`.
- **Affected Files:**
  - `backend/app/core/config.py`
- **Proposed Action:**
  1. Update the description of `LLM_FALLBACK_TO_MOCK` in `config.py` to clarify that clinical safety invariants strictly enforce hard exceptions against silent mock fallback when a real provider (`gemini`, `openai`, `local_hybrid`) is requested.
- **Validation:** Run `backend/tests/test_adapter_factory.py`.

---

### Priority 3: Remediate Finding G-002 (MEDIUM) — CORS Configuration
- **Objective:** Avoid wildcard CORS in non-development deployments.
- **Affected Files:**
  - `backend/app/core/config.py`
  - `backend/app/main.py`
- **Proposed Action:**
  1. Add `CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]` to `Settings`.
  2. In `app/main.py`, use `settings.CORS_ORIGINS` instead of `["*"]`.
- **Validation:** Re-run `backend/tests/test_consultations_api.py`.

---

### Priority 4: Remediate Finding G-004 (LOW) — Deprecation Warnings
- **Objective:** Remove Starlette deprecation warnings in test suite.
- **Affected Files:**
  - `backend/tests/test_clinical_notes.py`
- **Proposed Action:**
  1. Replace `status.HTTP_422_UNPROCESSABLE_ENTITY` with `status.HTTP_422_UNPROCESSABLE_CONTENT` (or standard `422`).
- **Validation:** Confirm 0 warnings in `pytest backend/tests/test_clinical_notes.py`.

---

### Priority 5: Remediate Finding G-005 (INFORMATIONAL) — Academic Demonstration Playbook
- **Objective:** Document pre-warming commands and recommended demo profile.
- **Affected Artifact:**
  - `research/DEMONSTRATION_PLAYBOOK.md`
- **Proposed Action:**
  1. Document step-by-step commands to start Ollama, pre-warm models (`ollama run llama3.2:latest ""`), launch backend via `uvicorn app.main:app --port 8000`, and execute sample multilingual synthetic cases.

---

## 3. Human Authorization Gate

In accordance with strict audit instructions:
- **Zero code modifications have been made during Phase G.**
- The coordinator is now paused.
- The user must review and authorize the proposed remediation items before any implementation commences.

