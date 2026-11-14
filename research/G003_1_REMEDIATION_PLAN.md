# Remediation Plan: Finding G-003.1 (Fallback Configuration Naming & Deprecation)

**Date:** 2026-11-14T04:16:00+05:30  
**Phase:** Phase G Targeted Remediation Plan (Awaiting Authorization)  
**Status:** Plan Authored — Implementation Paused Pending Explicit Approval  

---

## 1. Scope & Objectives

The goal of this remediation is to eliminate the semantic contradiction in fallback configuration by transitioning from `LLM_FALLBACK_TO_MOCK` to `ALLOW_DETERMINISTIC_FALLBACK` without breaking existing deployments or compromising clinical safety.

### Objectives:
1. Introduce `ALLOW_DETERMINISTIC_FALLBACK: bool = Field(default=True)` as the canonical configuration setting in `backend/app/core/config.py`.
2. Support `LLM_FALLBACK_TO_MOCK` as a backward-compatible deprecated alias.
3. Emit an explicit `DeprecationWarning` whenever `LLM_FALLBACK_TO_MOCK` is supplied.
4. Implement a fail-closed validator that raises `ValueError` if both flags are explicitly supplied with conflicting boolean values.
5. Provide a `@property` on `Settings` so legacy attribute lookups (`settings.LLM_FALLBACK_TO_MOCK`) continue functioning seamlessly.
6. Update the adapter factory (`backend/app/services/adapters/factory.py`) to reference `active_settings.ALLOW_DETERMINISTIC_FALLBACK`.
7. Expand `backend/tests/test_fallback_configuration.py` to verify:
   - Modern `ALLOW_DETERMINISTIC_FALLBACK` flag works when set to `True` or `False`.
   - Legacy `LLM_FALLBACK_TO_MOCK` alias continues to function with deprecation warnings.
   - Conflicting values between modern and legacy keys raise an immediate `ValueError`.
   - Attribute access via `settings.LLM_FALLBACK_TO_MOCK` mirrors `settings.ALLOW_DETERMINISTIC_FALLBACK`.

---

## 2. Proposed Source Code Modifications

### Step 1: `backend/app/core/config.py`
```python
    # Phase 5C LLM Provider Settings
    LLM_PROVIDER: str = Field(
        default="mock",
        description="LLM provider for clinical note generation ('mock', 'local_hybrid', 'gemini', 'openai', 'generic_http')",
    )
    LLM_API_KEY: Optional[SecretStr] = Field(
        default=None,
        description="Optional API key for external LLM provider (masked in logs/repr)",
    )
    LLM_MODEL: Optional[str] = Field(
        default=None,
        description="Optional model identifier specified by deployment (not hardcoded to outdated models)",
    )
    LLM_TIMEOUT_SECONDS: float = Field(
        default=15.0,
        ge=1.0,
        le=120.0,
        description="Timeout in seconds for LLM generation requests (1.0 - 120.0)",
    )
    ALLOW_DETERMINISTIC_FALLBACK: bool = Field(
        default=True,
        description=(
            "When True (default), if local model inference fails or times out in LocalHybridExtractionAdapter, "
            "the adapter safely retains deterministic pre-parser claims (tagged as DETERMINISTIC_ONLY with review_required=True). "
            "When False (fail-closed strict mode), raises an explicit RuntimeError on model inference failure. "
            "Note: The adapter factory never silently substitutes DeterministicMockSOAPAdapter when a real or hybrid provider is configured."
        ),
    )
    LLM_BASE_URL: Optional[str] = Field(
        default=None,
        description="Optional base URL for OpenAI-compatible or local inference endpoints",
    )
```

Add model-level validator for alias resolution, conflict detection, and deprecation logging:
```python
    @model_validator(mode="before")
    @classmethod
    def resolve_fallback_aliases_and_conflicts(cls, data: Any) -> Any:
        if isinstance(data, dict):
            modern_key = "ALLOW_DETERMINISTIC_FALLBACK"
            legacy_key = "LLM_FALLBACK_TO_MOCK"

            has_modern = modern_key in data
            has_legacy = legacy_key in data

            if has_legacy:
                import warnings
                warnings.warn(
                    f"Configuration setting '{legacy_key}' is deprecated and will be removed in a future release. "
                    f"Use '{modern_key}' instead.",
                    DeprecationWarning,
                    stacklevel=2,
                )

            if has_modern and has_legacy:
                modern_val = bool(data[modern_key])
                legacy_val = bool(data[legacy_key])
                if modern_val != legacy_val:
                    raise ValueError(
                        f"Configuration conflict: Both '{modern_key}={modern_val}' and deprecated "
                        f"'{legacy_key}={legacy_val}' are explicitly configured with contradictory values. "
                        f"Please remove '{legacy_key}' and use '{modern_key}' only."
                    )

            if not has_modern and has_legacy:
                data[modern_key] = data[legacy_key]

        return data
```

Add backward-compatible property accessor:
```python
    @property
    def LLM_FALLBACK_TO_MOCK(self) -> bool:
        """Deprecated alias for ALLOW_DETERMINISTIC_FALLBACK."""
        return self.ALLOW_DETERMINISTIC_FALLBACK
```

### Step 2: `backend/app/services/adapters/factory.py`
Update line 38:
```python
    if provider == "local_hybrid":
        return LocalHybridExtractionAdapter(
            ollama_base_url=active_settings.LLM_BASE_URL or "http://127.0.0.1:11434",
            default_model=active_settings.LLM_MODEL or "llama3.2:latest",
            timeout_seconds=int(active_settings.LLM_TIMEOUT_SECONDS),
            fallback_to_deterministic=active_settings.ALLOW_DETERMINISTIC_FALLBACK,
        )
```

### Step 3: `backend/app/services/adapters/local_hybrid_adapter.py`
Update error message to reference the modern key:
```python
        if not model_inference_succeeded and not self.fallback_to_deterministic:
            fail_reason = hybrid_result.failure_mode or "Local LLM candidate generation failed"
            raise RuntimeError(
                f"Model inference failed under LocalHybridExtractionAdapter and deterministic fallback is disabled "
                f"(ALLOW_DETERMINISTIC_FALLBACK=False): {fail_reason}"
            )
```

### Step 4: `backend/tests/test_fallback_configuration.py`
Add explicit tests:
1. `test_allow_deterministic_fallback_modern_setting`: Verifies `ALLOW_DETERMINISTIC_FALLBACK=True/False`.
2. `test_legacy_llm_fallback_to_mock_alias_warning`: Verifies `LLM_FALLBACK_TO_MOCK` triggers `DeprecationWarning` and correctly sets fallback behavior.
3. `test_conflicting_fallback_settings_raise_error`: Verifies `ALLOW_DETERMINISTIC_FALLBACK=False` + `LLM_FALLBACK_TO_MOCK=True` raises `ValueError`.
4. `test_legacy_property_accessor_mirrors_modern_setting`: Verifies `settings.LLM_FALLBACK_TO_MOCK == settings.ALLOW_DETERMINISTIC_FALLBACK`.

---

## 3. Invariants & Safety Guarantees

| Invariant | Enforcement Mechanism |
| :--- | :--- |
| **No Silent Substitution** | Factory never returns `DeterministicMockSOAPAdapter` when `local_hybrid` is configured, regardless of fallback flag state. |
| **Fail-Closed on Conflict** | Application refuses to boot with `ValueError` if conflicting boolean directives are supplied. |
| **Backward Compatibility** | Existing containers with `LLM_FALLBACK_TO_MOCK` continue working without modification. |
| **Database Immutability** | Zero changes to `Arogya.db` (verified size: 98,304 bytes). |
| **Git Operations** | Zero git commands will be issued. |
| **Frontend Code** | Zero frontend modifications. |

---

## 4. Execution Sequence Upon Approval

1. Apply `backend/app/core/config.py` changes.
2. Apply `backend/app/services/adapters/factory.py` changes.
3. Apply `backend/app/services/adapters/local_hybrid_adapter.py` changes.
4. Update and expand `backend/tests/test_fallback_configuration.py`.
5. Run targeted test suite: `pytest backend/tests/test_fallback_configuration.py -v`.
6. Run full backend suite: `pytest backend/tests`.
7. Verify `Arogya.db` integrity (size & timestamp).
8. Generate `research/G003_1_TEST_RESULTS.json` and update progress trackers.
9. Pause coordinator for review.

---

## 5. Current Coordinator Status

The autonomous coordinator is **PAUSED**. No source files have been modified. Implementation will begin only upon explicit user authorization.

