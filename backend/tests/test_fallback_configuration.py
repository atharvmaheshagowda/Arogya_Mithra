"""Comprehensive tests for LLM Fallback Configuration Consistency and Renaming (Remediations G-003 and G-003.1).

Verifies:
1. Default configuration uses DeterministicMockSOAPAdapter with canonical ALLOW_DETERMINISTIC_FALLBACK=True.
2. Legacy LLM_FALLBACK_TO_MOCK is supported as a backward-compatible alias with DeprecationWarning.
3. No warning is emitted when legacy LLM_FALLBACK_TO_MOCK is absent.
4. Actual environment variable loading via monkeypatch (neither, modern true/false, legacy true/false, agreement, conflict).
5. Conflicting configurations raise immediate ValueError (fail-closed startup).
6. Factory uses canonical ALLOW_DETERMINISTIC_FALLBACK setting for LocalHybridExtractionAdapter.
7. Local Ollama unavailable with fallback enabled produces DETERMINISTIC_ONLY metadata.
8. Local Ollama unavailable with fallback disabled raises explicit RuntimeError (fail-closed strict mode).
9. Factory never silently substitutes mock adapter when local_hybrid or external providers are configured.
"""

from unittest.mock import MagicMock, patch
import warnings
import pytest
from pydantic import ValidationError

from app.core.config import Settings
from app.schemas.clinical_note import (
    ClinicalNoteStatus,
    ExtractionExecutionStatus,
    SOAPGenerateRequest,
)
from app.services.adapters.factory import (
    LLMAdapterNotImplementedError,
    get_clinical_note_adapter,
)
from app.services.adapters.mock_adapter import DeterministicMockSOAPAdapter
from app.services.adapters.local_hybrid_adapter import LocalHybridExtractionAdapter
from research.local_hybrid_prototype_v2_1.schemas import LLMResponse


@pytest.fixture
def sample_request() -> SOAPGenerateRequest:
    return SOAPGenerateRequest(
        consultation_text="Patient presents with severe fever and cough for three days. Denies chest pain.",
        language_code="en",
    )


# =============================================================================
# 1. DEFAULT AND CONSTRUCTOR CONFIGURATION TESTS
# =============================================================================

def test_default_configuration_selects_mock():
    """Requirement: Default configuration uses mock provider with canonical ALLOW_DETERMINISTIC_FALLBACK=True."""
    settings = Settings()
    assert settings.LLM_PROVIDER == "mock"
    assert settings.ALLOW_DETERMINISTIC_FALLBACK is True
    # Legacy property/attribute accessor sync
    assert settings.LLM_FALLBACK_TO_MOCK is True

    adapter = get_clinical_note_adapter(settings)
    assert isinstance(adapter, DeterministicMockSOAPAdapter)


def test_modern_allow_deterministic_fallback_constructor_no_warning():
    """Requirement: ALLOW_DETERMINISTIC_FALLBACK set directly produces no deprecation warning."""
    with warnings.catch_warnings(record=True) as recorded:
        warnings.simplefilter("always")
        s_true = Settings(ALLOW_DETERMINISTIC_FALLBACK=True)
        assert s_true.ALLOW_DETERMINISTIC_FALLBACK is True
        assert s_true.LLM_FALLBACK_TO_MOCK is True

        s_false = Settings(ALLOW_DETERMINISTIC_FALLBACK=False)
        assert s_false.ALLOW_DETERMINISTIC_FALLBACK is False
        assert s_false.LLM_FALLBACK_TO_MOCK is False

    deprecation_warnings = [w for w in recorded if issubclass(w.category, DeprecationWarning)]
    assert len(deprecation_warnings) == 0


def test_legacy_llm_fallback_to_mock_constructor_emits_warning():
    """Requirement: Supplying legacy LLM_FALLBACK_TO_MOCK directly emits a DeprecationWarning."""
    with warnings.catch_warnings(record=True) as recorded:
        warnings.simplefilter("always")
        s = Settings(LLM_FALLBACK_TO_MOCK=False)
        assert s.ALLOW_DETERMINISTIC_FALLBACK is False
        assert s.LLM_FALLBACK_TO_MOCK is False

    deprecation_warnings = [
        w for w in recorded
        if issubclass(w.category, DeprecationWarning) and "LLM_FALLBACK_TO_MOCK" in str(w.message)
    ]
    assert len(deprecation_warnings) == 1
    assert "ALLOW_DETERMINISTIC_FALLBACK" in str(deprecation_warnings[0].message)


def test_both_variables_agree_constructor():
    """Requirement: Supplying both variables with agreeing values accepts and emits DeprecationWarning."""
    with warnings.catch_warnings(record=True) as recorded:
        warnings.simplefilter("always")
        s = Settings(ALLOW_DETERMINISTIC_FALLBACK=False, LLM_FALLBACK_TO_MOCK=False)
        assert s.ALLOW_DETERMINISTIC_FALLBACK is False
        assert s.LLM_FALLBACK_TO_MOCK is False

    deprecation_warnings = [w for w in recorded if issubclass(w.category, DeprecationWarning)]
    assert len(deprecation_warnings) == 1


def test_both_variables_conflict_constructor_fails_closed():
    """Requirement: Supplying contradictory fallback values raises ValueError at startup."""
    with warnings.catch_warnings(record=True) as recorded:
        warnings.simplefilter("always")
        with pytest.raises(ValueError) as excinfo:
            Settings(ALLOW_DETERMINISTIC_FALLBACK=True, LLM_FALLBACK_TO_MOCK=False)
        assert "Configuration conflict" in str(excinfo.value)
        assert "ALLOW_DETERMINISTIC_FALLBACK=True" in str(excinfo.value)
        assert "LLM_FALLBACK_TO_MOCK=False" in str(excinfo.value)

        with pytest.raises(ValueError) as excinfo2:
            Settings(ALLOW_DETERMINISTIC_FALLBACK=False, LLM_FALLBACK_TO_MOCK=True)
        assert "Configuration conflict" in str(excinfo2.value)

    assert len([w for w in recorded if issubclass(w.category, DeprecationWarning)]) == 2


# =============================================================================
# 2. ACTUAL ENVIRONMENT VARIABLE LOADING TESTS (MONKEYPATCH)
# =============================================================================

def test_env_var_loading_neither_supplied(monkeypatch):
    """Requirement: Neither env var supplied uses default True with zero deprecation warnings."""
    monkeypatch.delenv("ALLOW_DETERMINISTIC_FALLBACK", raising=False)
    monkeypatch.delenv("LLM_FALLBACK_TO_MOCK", raising=False)

    with warnings.catch_warnings(record=True) as recorded:
        warnings.simplefilter("always")
        s = Settings()
        assert s.ALLOW_DETERMINISTIC_FALLBACK is True
        assert s.LLM_FALLBACK_TO_MOCK is True

    deprecation_warnings = [w for w in recorded if issubclass(w.category, DeprecationWarning)]
    assert len(deprecation_warnings) == 0


def test_env_var_loading_modern_setting(monkeypatch):
    """Requirement: Modern env var loads correctly without deprecation warnings."""
    monkeypatch.delenv("LLM_FALLBACK_TO_MOCK", raising=False)

    # Modern False
    monkeypatch.setenv("ALLOW_DETERMINISTIC_FALLBACK", "false")
    with warnings.catch_warnings(record=True) as recorded:
        warnings.simplefilter("always")
        s_false = Settings()
        assert s_false.ALLOW_DETERMINISTIC_FALLBACK is False
        assert s_false.LLM_FALLBACK_TO_MOCK is False
    assert len([w for w in recorded if issubclass(w.category, DeprecationWarning)]) == 0

    # Modern True
    monkeypatch.setenv("ALLOW_DETERMINISTIC_FALLBACK", "true")
    with warnings.catch_warnings(record=True) as recorded:
        warnings.simplefilter("always")
        s_true = Settings()
        assert s_true.ALLOW_DETERMINISTIC_FALLBACK is True
        assert s_true.LLM_FALLBACK_TO_MOCK is True
    assert len([w for w in recorded if issubclass(w.category, DeprecationWarning)]) == 0


def test_env_var_loading_legacy_setting_warns(monkeypatch):
    """Requirement: Legacy env var loads correctly and emits DeprecationWarning."""
    monkeypatch.delenv("ALLOW_DETERMINISTIC_FALLBACK", raising=False)

    # Legacy False
    monkeypatch.setenv("LLM_FALLBACK_TO_MOCK", "false")
    with warnings.catch_warnings(record=True) as recorded:
        warnings.simplefilter("always")
        s = Settings()
        assert s.ALLOW_DETERMINISTIC_FALLBACK is False
        assert s.LLM_FALLBACK_TO_MOCK is False

    legacy_warnings = [
        w for w in recorded
        if issubclass(w.category, DeprecationWarning) and "LLM_FALLBACK_TO_MOCK" in str(w.message)
    ]
    assert len(legacy_warnings) == 1

    # Legacy True
    monkeypatch.setenv("LLM_FALLBACK_TO_MOCK", "true")
    with warnings.catch_warnings(record=True) as recorded2:
        warnings.simplefilter("always")
        s2 = Settings()
        assert s2.ALLOW_DETERMINISTIC_FALLBACK is True
        assert s2.LLM_FALLBACK_TO_MOCK is True

    assert len([w for w in recorded2 if issubclass(w.category, DeprecationWarning)]) == 1


def test_env_var_loading_both_agree(monkeypatch):
    """Requirement: Both env vars set to same boolean value loads and emits warning."""
    monkeypatch.setenv("ALLOW_DETERMINISTIC_FALLBACK", "false")
    monkeypatch.setenv("LLM_FALLBACK_TO_MOCK", "false")

    with warnings.catch_warnings(record=True) as recorded:
        warnings.simplefilter("always")
        s = Settings()
        assert s.ALLOW_DETERMINISTIC_FALLBACK is False
        assert s.LLM_FALLBACK_TO_MOCK is False

    assert len([w for w in recorded if issubclass(w.category, DeprecationWarning)]) == 1


def test_env_var_loading_conflict_fails_closed(monkeypatch):
    """Requirement: Contradictory env vars fail startup with explicit ValueError."""
    with warnings.catch_warnings(record=True) as recorded:
        warnings.simplefilter("always")

        monkeypatch.setenv("ALLOW_DETERMINISTIC_FALLBACK", "true")
        monkeypatch.setenv("LLM_FALLBACK_TO_MOCK", "false")

        with pytest.raises(ValueError) as excinfo:
            Settings()
        assert "Configuration conflict" in str(excinfo.value)

        monkeypatch.setenv("ALLOW_DETERMINISTIC_FALLBACK", "false")
        monkeypatch.setenv("LLM_FALLBACK_TO_MOCK", "true")

        with pytest.raises(ValueError) as excinfo2:
            Settings()
        assert "Configuration conflict" in str(excinfo2.value)

    assert len([w for w in recorded if issubclass(w.category, DeprecationWarning)]) == 2


# =============================================================================
# 3. ADAPTER FACTORY AND PROVIDER RESOLUTION TESTS
# =============================================================================

def test_explicit_local_hybrid_selection():
    """Requirement: LLM_PROVIDER='local_hybrid' selects LocalHybridExtractionAdapter."""
    settings = Settings(LLM_PROVIDER="local_hybrid")
    adapter = get_clinical_note_adapter(settings)
    assert isinstance(adapter, LocalHybridExtractionAdapter)
    assert adapter.fallback_to_deterministic is True


def test_explicit_local_hybrid_with_modern_fallback_disabled():
    """Requirement: ALLOW_DETERMINISTIC_FALLBACK=False propagates to LocalHybridExtractionAdapter."""
    settings = Settings(LLM_PROVIDER="local_hybrid", ALLOW_DETERMINISTIC_FALLBACK=False)
    adapter = get_clinical_note_adapter(settings)
    assert isinstance(adapter, LocalHybridExtractionAdapter)
    assert adapter.fallback_to_deterministic is False


def test_explicit_local_hybrid_with_legacy_fallback_disabled():
    """Requirement: LLM_FALLBACK_TO_MOCK=False propagates to LocalHybridExtractionAdapter with warning."""
    with warnings.catch_warnings(record=True) as recorded:
        warnings.simplefilter("always")
        settings = Settings(LLM_PROVIDER="local_hybrid", LLM_FALLBACK_TO_MOCK=False)
    assert len([w for w in recorded if issubclass(w.category, DeprecationWarning)]) == 1
    adapter = get_clinical_note_adapter(settings)
    assert isinstance(adapter, LocalHybridExtractionAdapter)
    assert adapter.fallback_to_deterministic is False


def test_unknown_provider_rejected_at_settings():
    """Requirement: Unknown provider is rejected with ValidationError at configuration time."""
    with pytest.raises(ValidationError) as excinfo:
        Settings(LLM_PROVIDER="invalid_provider_xyz")
    assert "Unsupported LLM_PROVIDER 'invalid_provider_xyz'" in str(excinfo.value)


def test_unknown_provider_rejected_at_factory():
    """Requirement: Factory raises ValueError for unhandled provider strings and never defaults to mock."""
    dummy_settings = MagicMock()
    dummy_settings.LLM_PROVIDER = "unknown_vendor"
    with pytest.raises(ValueError) as excinfo:
        get_clinical_note_adapter(dummy_settings)
    assert "Unknown LLM provider 'unknown_vendor'" in str(excinfo.value)


def test_unimplemented_providers_raise_not_implemented():
    """Requirement: Real external providers raise LLMAdapterNotImplementedError without silent mock fallback."""
    for provider in ("gemini", "openai", "generic_http"):
        settings = Settings(LLM_PROVIDER=provider)
        with pytest.raises(LLMAdapterNotImplementedError) as excinfo:
            get_clinical_note_adapter(settings)
        assert f"provider '{provider}' is not yet implemented" in str(excinfo.value)
        assert "LLM_PROVIDER='mock'" in str(excinfo.value)


# =============================================================================
# 4. RUNTIME EXTRACTION FALLBACK AND FAIL-CLOSED BEHAVIOR TESTS
# =============================================================================

def test_local_hybrid_model_failure_with_fallback_enabled(sample_request):
    """Requirement: When Ollama fails and fallback is enabled, outputs DETERMINISTIC_ONLY metadata."""
    adapter = LocalHybridExtractionAdapter(fallback_to_deterministic=True)

    failed_llm = LLMResponse(
        raw_text="",
        parsed_candidates=[],
        model_name="llama3.2:latest",
        latency_ms=10.0,
        is_valid_json=False,
        parse_error="ConnectionRefusedError: Ollama daemon is unreachable on http://127.0.0.1:11434",
    )

    with patch.object(adapter.extractor.ollama, "query", return_value=failed_llm):
        note = adapter.generate_soap_note(sample_request)

    meta = note.extraction_metadata
    assert meta is not None
    assert meta.execution_status == ExtractionExecutionStatus.DETERMINISTIC_ONLY
    assert meta.model_inference_succeeded is False
    assert meta.fallback_reason is not None
    assert "ConnectionRefusedError" in meta.fallback_reason
    assert meta.review_required is True


def test_local_hybrid_model_failure_with_fallback_disabled(sample_request):
    """Requirement: When Ollama fails and fallback is disabled, raises explicit fail-closed RuntimeError."""
    adapter = LocalHybridExtractionAdapter(fallback_to_deterministic=False)

    failed_llm = LLMResponse(
        raw_text="",
        parsed_candidates=[],
        model_name="llama3.2:latest",
        latency_ms=10.0,
        is_valid_json=False,
        parse_error="TimeoutError: Ollama inference request timed out after 30s",
    )

    with patch.object(adapter.extractor.ollama, "query", return_value=failed_llm):
        with pytest.raises(RuntimeError) as excinfo:
            adapter.generate_soap_note(sample_request)

    err_msg = str(excinfo.value)
    assert "Model inference failed under LocalHybridExtractionAdapter" in err_msg
    assert "deterministic fallback is disabled" in err_msg
    assert "ALLOW_DETERMINISTIC_FALLBACK=False" in err_msg
    assert "TimeoutError" in err_msg


def test_local_hybrid_success_produces_model_assisted(sample_request):
    """Requirement: When Ollama succeeds, outputs MODEL_ASSISTED metadata."""
    adapter = LocalHybridExtractionAdapter(fallback_to_deterministic=True)

    successful_llm = LLMResponse(
        raw_text='{"clinical_claims": []}',
        parsed_candidates=[],
        model_name="llama3.2:latest",
        latency_ms=15.0,
        is_valid_json=True,
        parse_error=None,
    )

    with patch.object(adapter.extractor.ollama, "query", return_value=successful_llm):
        note = adapter.generate_soap_note(sample_request)

    meta = note.extraction_metadata
    assert meta is not None
    assert meta.execution_status == ExtractionExecutionStatus.MODEL_ASSISTED
    assert meta.model_inference_succeeded is True
    assert meta.fallback_reason is None


def test_factory_never_silently_substitutes_mock_for_configured_local_hybrid():
    """Requirement: Factory strictly instantiates LocalHybridExtractionAdapter without silent mock fallback."""
    settings = Settings(
        LLM_PROVIDER="local_hybrid",
        LLM_BASE_URL="http://127.0.0.1:9999",  # unreachable endpoint
        ALLOW_DETERMINISTIC_FALLBACK=True,
    )
    adapter = get_clinical_note_adapter(settings)
    assert isinstance(adapter, LocalHybridExtractionAdapter)
    assert not isinstance(adapter, DeterministicMockSOAPAdapter)


def test_end_to_end_service_fallback_workflow(db_session, sample_request):
    """Requirement: End-to-end SOAPNoteService with fallback records warning banners and draft state."""
    from app.services.soap_service import SOAPNoteService
    from app.schemas.clinical_note import SOAPPayload

    settings = Settings(LLM_PROVIDER="local_hybrid", ALLOW_DETERMINISTIC_FALLBACK=True)
    adapter = get_clinical_note_adapter(settings)

    failed_llm = LLMResponse(
        raw_text="",
        parsed_candidates=[],
        model_name="llama3.2:latest",
        latency_ms=10.0,
        is_valid_json=False,
        parse_error="RuntimeError: Model unavailable",
    )

    with patch.object(adapter.extractor.ollama, "query", return_value=failed_llm):
        service = SOAPNoteService(adapter=adapter)
        note = service.generate_draft(db_session, sample_request)

    assert note.status == "draft" or note.status == ClinicalNoteStatus.DRAFT.value
    assert "[WARNING: AI Model Offline/Degraded - Fallback to Deterministic Extractions Active]" in note.confidence_notes
    assert any("AI candidate extraction unavailable" in item for item in note.unextracted_or_missing)

    soap = SOAPPayload.model_validate(note.soap_data)
    assert soap.extraction_metadata.execution_status == ExtractionExecutionStatus.DETERMINISTIC_ONLY
    assert soap.extraction_metadata.model_inference_succeeded is False
    assert soap.extraction_metadata.review_required is True
