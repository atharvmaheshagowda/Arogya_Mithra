# Remediation Report: Finding G-003 (LLM Fallback Configuration Consistency)

**Date:** 2026-11-14T04:10:00+05:30  
**Status:** Completed and Verified  
**Scope:** Remediation of FINDING-G-003 only  
**Coordinator State:** Paused awaiting authorization for next remediation phase  

---

## 1. Executive Summary

Finding **G-003** identified an architectural configuration ambiguity:
- In `backend/app/core/config.py`, the setting `LLM_FALLBACK_TO_MOCK: bool = Field(default=True)` declared an intent to *"Fallback to DeterministicMockSOAPAdapter if external provider fails or times out"*.
- However, `backend/app/services/adapters/factory.py` strictly enforced an invariant: *"Never silently fall back to mock when a real provider was explicitly configured"*, raising `LLMAdapterNotImplementedError` for external providers and never consulting `LLM_FALLBACK_TO_MOCK`.
- In `LocalHybridExtractionAdapter`, failure of local Ollama inference degraded to deterministic pre-parser claims (setting `DETERMINISTIC_ONLY` extraction metadata, as established in G-001/G-001.1), but had no mechanism to enforce strict fail-closed behavior when fallback was intentionally disallowed (`LLM_FALLBACK_TO_MOCK=False`).

**Remediation Action:**
1. Documented the discrepancy and aligned provider selection and fallback semantics across configuration, factory, and adapter.
2. Preserved the clinical safety invariant that **the factory never silently substitutes `DeterministicMockSOAPAdapter`** when an external or local hybrid provider is configured.
3. Implemented explicit fail-closed fallback semantics in `LocalHybridExtractionAdapter`:
   - When `LLM_FALLBACK_TO_MOCK=True` (default resilience mode): local model failure degrades safely to deterministic extraction, explicitly stamped with `execution_status=DETERMINISTIC_ONLY`, `fallback_reason=...`, and `review_required=True`.
   - When `LLM_FALLBACK_TO_MOCK=False` (strict fail-closed mode): local model failure raises an immediate, actionable `RuntimeError` rather than degrading without caller permission.
4. Added a dedicated 11-test validation suite (`backend/tests/test_fallback_configuration.py`). Full test suite: **206 passed out of 206 tests** in 180.37s.
5. Zero modifications to `Arogya.db`, zero Git commands, and zero frontend modifications.

---

## 2. Discrepancy Analysis

| Setting / Flow | Prior Behavior | Problem / Clinical Safety Risk | Remediated Behavior |
| :--- | :--- | :--- | :--- |
| `LLM_FALLBACK_TO_MOCK` description | Claimed to switch adapter to `DeterministicMockSOAPAdapter` | Misleading; silently switching to a mock adapter for real consultations masks failures and fabricates mock text. | Clarified: controls whether `LocalHybridExtractionAdapter` retains deterministic pre-parser claims (`True`) or fails closed with `RuntimeError` (`False`). |
| `factory.get_clinical_note_adapter` | Completely ignored `LLM_FALLBACK_TO_MOCK` | Configuration setting had no effect on adapter instantiation or runtime error handling. | Injects `fallback_to_deterministic=active_settings.LLM_FALLBACK_TO_MOCK` directly into `LocalHybridExtractionAdapter`. |
| `LocalHybridExtractionAdapter` (model failure) | Always degraded to deterministic claims; no toggle for strict mode. | Callers requiring strict LLM verification could not enforce fail-closed rejection on inference failure. | When fallback is disabled (`False`), raises `RuntimeError` describing model failure; when enabled (`True`), outputs `DETERMINISTIC_ONLY` note with warning banners. |
| Unknown provider configuration | Rejected by Settings validator; factory raised `ValueError` | Compliant, but lacked dedicated test coverage. | Explicitly tested at both Settings initialization and factory instantiation boundaries. |

---

## 3. Concrete Code Changes

### A. Application Configuration (`backend/app/core/config.py`)
Clarified provider listing and explicit fallback semantics:
```python
    # Phase 5C LLM Provider Settings
    LLM_PROVIDER: str = Field(
        default="mock",
        description="LLM provider for clinical note generation ('mock', 'local_hybrid', 'gemini', 'openai', 'generic_http')",
    )
    ...
    LLM_FALLBACK_TO_MOCK: bool = Field(
        default=True,
        description=(
            "When True (default), if local model inference fails in LocalHybridExtractionAdapter, "
            "it falls back to deterministic-only extraction (tagged as DETERMINISTIC_ONLY with review_required=True). "
            "When False (fail-closed strict mode), raises an explicit RuntimeError on model failure. "
            "Note: The factory will never silently substitute DeterministicMockSOAPAdapter when a real or hybrid provider is configured."
        ),
    )
```

### B. Adapter Factory (`backend/app/services/adapters/factory.py`)
Passed the fallback toggle into `LocalHybridExtractionAdapter` while maintaining strict fail-closed behavior for unimplemented external providers and unknown strings:
```python
    if provider == "local_hybrid":
        return LocalHybridExtractionAdapter(
            ollama_base_url=active_settings.LLM_BASE_URL or "http://127.0.0.1:11434",
            default_model=active_settings.LLM_MODEL or "llama3.2:latest",
            timeout_seconds=int(active_settings.LLM_TIMEOUT_SECONDS),
            fallback_to_deterministic=active_settings.LLM_FALLBACK_TO_MOCK,
        )
```

### C. Local Hybrid Extraction Adapter (`backend/app/services/adapters/local_hybrid_adapter.py`)
Added `fallback_to_deterministic: bool = True` parameter and enforced strict fail-closed rejection when fallback is disabled:
```python
    def __init__(
        self,
        ollama_base_url: str = "http://127.0.0.1:11434",
        default_model: str = "llama3.2:latest",
        timeout_seconds: int = 30,
        extractor: Optional[LocalHybridClinicalExtractorV2_1] = None,
        fallback_to_deterministic: bool = True,
    ):
        self.ollama_base_url = ollama_base_url
        self.default_model = default_model
        self.timeout_seconds = timeout_seconds
        self.fallback_to_deterministic = fallback_to_deterministic
        ...

    def generate_soap_note(self, request, context=None):
        ...
        model_inference_succeeded = bool(hybrid_result.metadata.get("llm_is_valid_json", False)) and not bool(hybrid_result.failure_mode)

        if not model_inference_succeeded and not self.fallback_to_deterministic:
            fail_reason = hybrid_result.failure_mode or "Local LLM candidate generation failed"
            raise RuntimeError(
                f"Model inference failed under LocalHybridExtractionAdapter and deterministic fallback is disabled "
                f"(fallback_to_deterministic=False): {fail_reason}"
            )
        ...
```

---

## 4. Verification & Test Evidence

### A. Dedicated Test Suite (`backend/tests/test_fallback_configuration.py`)
11 targeted tests verify every permutation:
1. `test_default_configuration_selects_mock`: Verifies `mock` default selecting `DeterministicMockSOAPAdapter`.
2. `test_explicit_local_hybrid_selection`: Verifies `LLM_PROVIDER="local_hybrid"` selects `LocalHybridExtractionAdapter` with `fallback_to_deterministic=True`.
3. `test_explicit_local_hybrid_with_fallback_disabled`: Verifies `LLM_FALLBACK_TO_MOCK=False` correctly passes `fallback_to_deterministic=False`.
4. `test_unknown_provider_rejected_at_settings`: Verifies rejection via Pydantic validator.
5. `test_unknown_provider_rejected_at_factory`: Verifies factory raises `ValueError` and never falls back to mock.
6. `test_unimplemented_providers_raise_not_implemented`: Verifies external providers raise `LLMAdapterNotImplementedError` and never fall back to mock.
7. `test_local_hybrid_model_failure_with_fallback_enabled`: Verifies degraded inference returns `DETERMINISTIC_ONLY` metadata, `fallback_reason`, and `review_required=True`.
8. `test_local_hybrid_model_failure_with_fallback_disabled`: Verifies degraded inference raises explicit `RuntimeError` in strict mode.
9. `test_local_hybrid_success_produces_model_assisted`: Verifies successful inference produces `MODEL_ASSISTED` metadata.
10. `test_factory_never_silently_substitutes_mock_for_configured_local_hybrid`: Verifies factory returns `LocalHybridExtractionAdapter` even if model daemon is offline.
11. `test_end_to_end_service_fallback_workflow`: Verifies end-to-end `SOAPNoteService.generate_draft` marks notes as `DRAFT`, includes warning banners, and records `DETERMINISTIC_ONLY` metadata.

### B. Complete Test Suite Execution
- **Command:** `.\.venv\Scripts\python.exe -m pytest backend/tests`
- **Result:** **206 passed, 2 warnings in 180.37s**
- **Regressions:** Zero.

### C. Database & Working Tree Integrity
- `Arogya.db` file size: **98,304 bytes** (unchanged).
- `Arogya.db` last modified: **2026-11-12 22:37:54** (unchanged).
- Git commands executed: **0**.
- Frontend files modified: **0**.

---

## 5. Decision Log Update

- **Decision 013 (Remediation G-003):** Clarified and unified LLM fallback configuration. Prohibited silent mock substitution at factory level, wired `LLM_FALLBACK_TO_MOCK` to `fallback_to_deterministic` in `LocalHybridExtractionAdapter`, and implemented strict fail-closed `RuntimeError` when fallback is disabled.

