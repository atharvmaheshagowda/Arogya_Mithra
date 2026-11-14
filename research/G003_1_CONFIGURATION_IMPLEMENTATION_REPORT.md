# Implementation Report: Fallback Configuration Rename (Finding G-003.1)

**Date:** 2026-11-14T04:26:00+05:30  
**Status:** Completed and Verified  
**Scope:** Remediation of G-003.1 (Renaming `LLM_FALLBACK_TO_MOCK` to `ALLOW_DETERMINISTIC_FALLBACK` with backward compatibility and fail-closed conflict handling)  
**Coordinator State:** Paused awaiting authorization for next phase  

---

## 1. Executive Summary

Finding **G-003.1** addressed the semantic contradiction in the fallback configuration setting:
- The setting was formerly named `LLM_FALLBACK_TO_MOCK`, despite the fact that `LocalHybridExtractionAdapter` never falls back to `DeterministicMockSOAPAdapter`, but rather retains deterministic regex/lexicon pre-parser claims (`EnhancedDeterministicPreParser`) stamped with `DETERMINISTIC_ONLY`.
- Under this authorization, `ALLOW_DETERMINISTIC_FALLBACK` was established as the canonical configuration setting in `backend/app/core/config.py`, while retaining `LLM_FALLBACK_TO_MOCK` as a backward-compatible legacy alias that emits an operational `DeprecationWarning` only when actually supplied.
- A fail-closed conflict validation policy was implemented: if both environment variables or constructor arguments are supplied with conflicting boolean directives, application startup immediately terminates with `ValueError`.
- The adapter factory and `LocalHybridExtractionAdapter` were updated to operate on the canonical setting.
- An extensive 21-test suite in `backend/tests/test_fallback_configuration.py` was authored, verifying both constructor arguments and actual environment-variable loading via monkeypatching.
- The entire backend test suite passed with **216 passed out of 216 tests** (zero regressions; baseline 206 -> 216).
- `Arogya.db` remained strictly untouched (98,304 bytes, timestamp `2026-11-12 22:37:54`), zero Git commands were executed, and zero frontend modifications were made.

---

## 2. Implemented Code Changes

### A. Application Configuration (`backend/app/core/config.py`)
1. **Canonical Field & Legacy Field Definition:**
   ```python
   ALLOW_DETERMINISTIC_FALLBACK: bool = Field(
       default=True,
       description=(
           "When True (default), if local model inference fails or times out in LocalHybridExtractionAdapter, "
           "the adapter safely retains deterministic pre-parser claims (tagged as DETERMINISTIC_ONLY with review_required=True). "
           "When False (fail-closed strict mode), raises an explicit RuntimeError on model inference failure. "
           "Note: The factory will never silently substitute DeterministicMockSOAPAdapter when a real or hybrid provider is configured."
       ),
   )
   LLM_FALLBACK_TO_MOCK: Optional[bool] = Field(
       default=None,
       description="DEPRECATED: Use ALLOW_DETERMINISTIC_FALLBACK instead. Legacy alias preserved for backward compatibility.",
   )
   ```
2. **Pre-Validation Alias Resolution and Conflict Detection (`mode="before"`):**
   - Inspects raw input dictionary from environment variables, env file, and kwargs.
   - Detects if `LLM_FALLBACK_TO_MOCK` was supplied. If so, emits `DeprecationWarning`.
   - If both `ALLOW_DETERMINISTIC_FALLBACK` and `LLM_FALLBACK_TO_MOCK` are present:
     - If their parsed boolean values agree: cleanly accepted.
     - If their parsed boolean values conflict: raises explicit `ValueError`:
       `"Configuration conflict: Both 'ALLOW_DETERMINISTIC_FALLBACK=...' and deprecated 'LLM_FALLBACK_TO_MOCK=...' are explicitly configured with contradictory values. Please remove 'LLM_FALLBACK_TO_MOCK' and use 'ALLOW_DETERMINISTIC_FALLBACK' only."`
   - If only `LLM_FALLBACK_TO_MOCK` was supplied, it maps the legacy value directly to `ALLOW_DETERMINISTIC_FALLBACK`.
3. **Post-Validation Field Synchronization (`mode="after"`):**
   - Ensures `self.LLM_FALLBACK_TO_MOCK` is synchronized to `self.ALLOW_DETERMINISTIC_FALLBACK`, allowing legacy attribute access (`settings.LLM_FALLBACK_TO_MOCK`) to reliably return the boolean state without raising `AttributeError` or returning `None`.

### B. Adapter Factory (`backend/app/services/adapters/factory.py`)
Wired the canonical setting into adapter instantiation:
```python
    if provider == "local_hybrid":
        return LocalHybridExtractionAdapter(
            ollama_base_url=active_settings.LLM_BASE_URL or "http://127.0.0.1:11434",
            default_model=active_settings.LLM_MODEL or "llama3.2:latest",
            timeout_seconds=int(active_settings.LLM_TIMEOUT_SECONDS),
            fallback_to_deterministic=active_settings.ALLOW_DETERMINISTIC_FALLBACK,
        )
```

### C. Local Hybrid Extraction Adapter (`backend/app/services/adapters/local_hybrid_adapter.py`)
Clarified the runtime fail-closed error message to explicitly name `ALLOW_DETERMINISTIC_FALLBACK=False`:
```python
        if not model_inference_succeeded and not self.fallback_to_deterministic:
            fail_reason = hybrid_result.failure_mode or "Local LLM candidate generation failed"
            raise RuntimeError(
                f"Model inference failed under LocalHybridExtractionAdapter and deterministic fallback is disabled "
                f"(ALLOW_DETERMINISTIC_FALLBACK=False): {fail_reason}"
            )
```

---

## 3. Environment Variable Precedence and Behavior Matrix

The table below illustrates the verified outcomes across all permutations:

| `ALLOW_DETERMINISTIC_FALLBACK` | `LLM_FALLBACK_TO_MOCK` | Resolved `ALLOW_DETERMINISTIC_FALLBACK` | Deprecation Warning Emitted? | Startup Result |
| :---: | :---: | :---: | :---: | :---: |
| *Not set* | *Not set* | `True` | **No** | Boot successful (Default resilience mode) |
| `True` | *Not set* | `True` | **No** | Boot successful (Modern mode) |
| `False` | *Not set* | `False` | **No** | Boot successful (Modern strict fail-closed) |
| *Not set* | `True` | `True` | **Yes** | Boot successful (Legacy mode) |
| *Not set* | `False` | `False` | **Yes** | Boot successful (Legacy strict fail-closed) |
| `True` | `True` | `True` | **Yes** | Boot successful (Agreement mode) |
| `False` | `False` | `False` | **Yes** | Boot successful (Agreement mode) |
| **`True`** | **`False`** | — | **Yes** | **REJECTED (`ValueError` fail-closed)** |
| **`False`** | **`True`** | — | **Yes** | **REJECTED (`ValueError` fail-closed)** |

---

## 4. Verification & Test Evidence

### A. Dedicated Test Suite (`backend/tests/test_fallback_configuration.py`)
21 automated tests covering every aspect of configuration and runtime fallback:
1. `test_default_configuration_selects_mock`: Default config verification.
2. `test_modern_allow_deterministic_fallback_constructor_no_warning`: Direct modern setting suppresses warnings.
3. `test_legacy_llm_fallback_to_mock_constructor_emits_warning`: Direct legacy setting emits warning.
4. `test_both_variables_agree_constructor`: Agreement passes with warning.
5. `test_both_variables_conflict_constructor_fails_closed`: Contradictory inputs fail closed.
6. `test_env_var_loading_neither_supplied`: Environment monkeypatch without env vars defaults to True with no warnings.
7. `test_env_var_loading_modern_setting`: Environment monkeypatch with modern env var (`true`/`false`) produces no warnings.
8. `test_env_var_loading_legacy_setting_warns`: Environment monkeypatch with legacy env var (`true`/`false`) emits warning.
9. `test_env_var_loading_both_agree`: Environment monkeypatch with agreeing env vars emits warning and sets flag.
10. `test_env_var_loading_conflict_fails_closed`: Environment monkeypatch with conflicting env vars raises `ValueError`.
11. `test_explicit_local_hybrid_selection`: Provider selection sanity.
12. `test_explicit_local_hybrid_with_modern_fallback_disabled`: Modern setting disables fallback on adapter.
13. `test_explicit_local_hybrid_with_legacy_fallback_disabled`: Legacy setting disables fallback on adapter.
14. `test_unknown_provider_rejected_at_settings`: Settings validation.
15. `test_unknown_provider_rejected_at_factory`: Factory rejection.
16. `test_unimplemented_providers_raise_not_implemented`: Factory fail-closed behavior for external providers.
17. `test_local_hybrid_model_failure_with_fallback_enabled`: Degraded Ollama returns `DETERMINISTIC_ONLY`.
18. `test_local_hybrid_model_failure_with_fallback_disabled`: Degraded Ollama raises `RuntimeError(ALLOW_DETERMINISTIC_FALLBACK=False)`.
19. `test_local_hybrid_success_produces_model_assisted`: Successful Ollama returns `MODEL_ASSISTED`.
20. `test_factory_never_silently_substitutes_mock_for_configured_local_hybrid`: Anti-silent-substitution guarantee.
21. `test_end_to_end_service_fallback_workflow`: Draft generation retains warning banner and draft status.

### B. Complete Backend Test Suite Execution
- **Command:** `.\.venv\Scripts\python.exe -m pytest backend/tests`
- **Result:** **216 passed, 6 warnings in 191.77s**
- **Regressions:** Zero.

### C. Database & Working Tree Integrity
- `Arogya.db` file size: **98,304 bytes** (strictly untouched).
- `Arogya.db` last modified: **2026-11-12 22:37:54** (strictly untouched).
- Git operations: **0**.
- Frontend modifications: **0**.

---

## 5. Architectural Decisions Log Update

- **Decision 014 (Remediation G-003.1):** Established `ALLOW_DETERMINISTIC_FALLBACK` as the canonical configuration setting in `Settings`. Retained `LLM_FALLBACK_TO_MOCK` as a deprecated legacy alias that emits `DeprecationWarning` upon use and synchronizes to `ALLOW_DETERMINISTIC_FALLBACK`. Enforced medical software fail-closed safety by terminating startup with `ValueError` if conflicting directives are supplied.

