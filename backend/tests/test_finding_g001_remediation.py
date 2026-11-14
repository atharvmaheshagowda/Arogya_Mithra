"""
Test suite validating remediation of FINDING-G-001:
Visibly distinguishing Model-Assisted extraction from Deterministic-Only fallback
and Review-Required safety states throughout backend responses and review workflows.
"""

import json
import pytest
from unittest.mock import patch, MagicMock

from app.core.config import Settings
from app.models.patient import Patient
from app.models.clinical_note import ClinicalSOAPNote
from app.schemas.clinical_note import (
    ClinicalNoteStatus,
    ClinicalSOAPNoteResponse,
    ExtractionExecutionStatus,
    ExtractionMetadata,
    SOAPGenerateRequest,
    SOAPPayload,
)
from app.services.adapters.factory import get_clinical_note_adapter
from app.services.adapters.mock_adapter import DeterministicMockSOAPAdapter
from app.services.adapters.local_hybrid_adapter import LocalHybridExtractionAdapter
from app.services.soap_service import SOAPNoteService
from research.local_hybrid_prototype_v2_1.prototype import LocalHybridClinicalExtractorV2_1
from research.local_hybrid_prototype_v2_1.schemas import (
    LLMCandidateClaim,
    LLMResponse,
    Polarity,
    Temporality,
    AttributionTarget,
)


@pytest.fixture
def hybrid_adapter():
    extractor = LocalHybridClinicalExtractorV2_1(
        ollama_base_url="http://127.0.0.1:11434",
        default_model="llama3.2:latest",
        timeout_seconds=5,
    )
    return LocalHybridExtractionAdapter(extractor=extractor)


# =========================================================================
# 1. SCENARIO: OLLAMA CONNECTION REFUSED -> DETERMINISTIC_ONLY
# =========================================================================

def test_ollama_connection_refused_sets_deterministic_only_and_warning(client, db_session):
    """When Ollama port is unreachable, execution status is DETERMINISTIC_ONLY with warning banner."""
    extractor = LocalHybridClinicalExtractorV2_1(
        ollama_base_url="http://127.0.0.1:65534",  # Unreachable port
        default_model="llama3.2:latest",
        timeout_seconds=1,
    )
    adapter = LocalHybridExtractionAdapter(extractor=extractor)
    service = SOAPNoteService(adapter=adapter)

    req = SOAPGenerateRequest(
        consultation_text="Patient presents with acute headache and high fever for two days.",
        language_code="en",
    )
    note = service.generate_draft(db_session, req)

    soap = SOAPPayload.model_validate(note.soap_data)
    assert soap.extraction_metadata is not None
    meta = soap.extraction_metadata

    assert meta.execution_status == ExtractionExecutionStatus.DETERMINISTIC_ONLY
    assert meta.model_inference_succeeded is False
    assert meta.model_id == "llama3.2:latest"
    assert meta.fallback_reason is not None
    assert "LLM_ERROR" in meta.fallback_reason or "connection" in meta.fallback_reason.lower()
    assert meta.review_required is True

    # Note confidence notes must have prominent visible warning banner
    assert "[WARNING: AI Model Offline/Degraded - Fallback to Deterministic Extractions Active]" in note.confidence_notes
    assert any("AI candidate extraction unavailable" in u for u in note.unextracted_or_missing)

    # Invariant: Symptoms extracted deterministically are still preserved
    assert any("headache" in s.lower() for s in soap.subjective.reported_symptoms)
    assert any("fever" in s.lower() for s in soap.subjective.reported_symptoms)


# =========================================================================
# 2. SCENARIO: OLLAMA TIMEOUT -> DETERMINISTIC_ONLY
# =========================================================================

def test_ollama_timeout_sets_deterministic_only_and_warning(db_session):
    """When Ollama times out, execution status is DETERMINISTIC_ONLY with timeout explanation."""
    extractor = LocalHybridClinicalExtractorV2_1(
        ollama_base_url="http://127.0.0.1:11434",
        default_model="llama3.2:latest",
        timeout_seconds=0.001,  # Sub-millisecond forces timeout
    )
    adapter = LocalHybridExtractionAdapter(extractor=extractor)
    service = SOAPNoteService(adapter=adapter)

    req = SOAPGenerateRequest(
        consultation_text="Patient reports severe dry cough and fever for three days.",
        language_code="en",
    )
    note = service.generate_draft(db_session, req)
    soap = SOAPPayload.model_validate(note.soap_data)

    assert soap.extraction_metadata.execution_status == ExtractionExecutionStatus.DETERMINISTIC_ONLY
    assert soap.extraction_metadata.model_inference_succeeded is False
    assert "timed out" in soap.extraction_metadata.fallback_reason.lower() or "timeout" in soap.extraction_metadata.fallback_reason.lower()
    assert "[WARNING: AI Model Offline/Degraded" in note.confidence_notes


# =========================================================================
# 3. SCENARIO: MODEL NOT FOUND (HTTP 404) -> DETERMINISTIC_ONLY
# =========================================================================

def test_ollama_model_not_found_sets_deterministic_only(hybrid_adapter, db_session):
    """When model does not exist on Ollama, execution status is DETERMINISTIC_ONLY."""
    mock_resp = LLMResponse(
        model_name="non_existent_model:99b",
        raw_text="",
        parsed_candidates=[],
        is_valid_json=False,
        parse_error="HTTP Error 404: Not Found",
    )
    with patch.object(hybrid_adapter.extractor.ollama, "query", return_value=mock_resp):
        service = SOAPNoteService(adapter=hybrid_adapter)
        req = SOAPGenerateRequest(
            consultation_text="Patient presents with nausea and severe vomiting since morning.",
            language_code="en",
        )
        note = service.generate_draft(db_session, req)
        soap = SOAPPayload.model_validate(note.soap_data)

        assert soap.extraction_metadata.execution_status == ExtractionExecutionStatus.DETERMINISTIC_ONLY
        assert soap.extraction_metadata.model_inference_succeeded is False
        assert "404" in soap.extraction_metadata.fallback_reason or "Not Found" in soap.extraction_metadata.fallback_reason
        assert "[WARNING: AI Model Offline/Degraded" in note.confidence_notes


# =========================================================================
# 4. SCENARIO: MALFORMED JSON -> DETERMINISTIC_ONLY
# =========================================================================

def test_ollama_malformed_json_sets_deterministic_only(hybrid_adapter, db_session):
    """When model returns unparseable garbage, execution status is DETERMINISTIC_ONLY with format warning."""
    mock_resp = LLMResponse(
        model_name="llama3.2:latest",
        raw_text="<<<NOT JSON AT ALL>>>",
        parsed_candidates=[],
        is_valid_json=False,
        parse_error="Expecting value: line 1 column 1",
    )
    with patch.object(hybrid_adapter.extractor.ollama, "query", return_value=mock_resp):
        service = SOAPNoteService(adapter=hybrid_adapter)
        req = SOAPGenerateRequest(
            consultation_text="Patient reports joint pain and fever for two days.",
            language_code="en",
        )
        note = service.generate_draft(db_session, req)
        soap = SOAPPayload.model_validate(note.soap_data)

        assert soap.extraction_metadata.execution_status == ExtractionExecutionStatus.DETERMINISTIC_ONLY
        assert soap.extraction_metadata.model_inference_succeeded is False
        assert "Expecting value" in soap.extraction_metadata.fallback_reason or "format" in soap.extraction_metadata.fallback_reason.lower()
        assert "[WARNING: AI Model Offline/Degraded" in note.confidence_notes


# =========================================================================
# 5. SCENARIO: EMPTY RESPONSE -> DETERMINISTIC_ONLY
# =========================================================================

def test_ollama_empty_response_sets_deterministic_only(hybrid_adapter, db_session):
    """When model returns empty text, execution status is DETERMINISTIC_ONLY."""
    mock_resp = LLMResponse(
        model_name="llama3.2:latest",
        raw_text="",
        parsed_candidates=[],
        is_valid_json=False,
        parse_error="Empty response from LLM",
    )
    with patch.object(hybrid_adapter.extractor.ollama, "query", return_value=mock_resp):
        service = SOAPNoteService(adapter=hybrid_adapter)
        req = SOAPGenerateRequest(
            consultation_text="Patient reports acute fever and headache since yesterday.",
            language_code="en",
        )
        note = service.generate_draft(db_session, req)
        soap = SOAPPayload.model_validate(note.soap_data)

        assert soap.extraction_metadata.execution_status == ExtractionExecutionStatus.DETERMINISTIC_ONLY
        assert soap.extraction_metadata.model_inference_succeeded is False
        assert "Empty response" in soap.extraction_metadata.fallback_reason


# =========================================================================
# 6. SCENARIO: SUCCESSFUL INFERENCE & RECONCILIATION -> MODEL_ASSISTED
# =========================================================================

def test_successful_model_assisted_extraction_status(hybrid_adapter, db_session):
    """When model succeeds and candidates pass reconciliation, status is MODEL_ASSISTED."""
    candidate = LLMCandidateClaim(
        concept="fever",
        verbatim_quote="high fever",
        polarity=Polarity.PRESENT,
        temporality=Temporality.CURRENT,
        attribution_target=AttributionTarget.PATIENT,
    )
    mock_resp = LLMResponse(
        model_name="llama3.2:latest",
        raw_text=json.dumps({"symptoms": [candidate.to_dict()]}),
        parsed_candidates=[candidate],
        is_valid_json=True,
        parse_error=None,
    )
    with patch.object(hybrid_adapter.extractor.ollama, "query", return_value=mock_resp):
        service = SOAPNoteService(adapter=hybrid_adapter)
        req = SOAPGenerateRequest(
            consultation_text="Patient presents with high fever since yesterday.",
            language_code="en",
        )
        note = service.generate_draft(db_session, req)
        soap = SOAPPayload.model_validate(note.soap_data)

        assert soap.extraction_metadata.execution_status == ExtractionExecutionStatus.MODEL_ASSISTED
        assert soap.extraction_metadata.model_inference_succeeded is True
        assert soap.extraction_metadata.model_id == "llama3.2:latest"
        assert soap.extraction_metadata.fallback_reason is None
        assert "Model-assisted extraction verified" in note.confidence_notes


# =========================================================================
# 7. SCENARIO: INFERENCE WITH REJECTED CANDIDATE -> MODEL_ASSISTED + REVIEW_REQUIRED
# =========================================================================

def test_inference_with_rejected_hallucination_sets_review_required(hybrid_adapter, db_session):
    """When model generates an ungrounded candidate, execution status is MODEL_ASSISTED with review_required=True."""
    hallucinated_candidate = LLMCandidateClaim(
        concept="vomiting",
        verbatim_quote="non-existent text quote not in transcript",
        polarity=Polarity.PRESENT,
        temporality=Temporality.CURRENT,
        attribution_target=AttributionTarget.PATIENT,
    )
    mock_resp = LLMResponse(
        model_name="llama3.2:latest",
        raw_text=json.dumps({"symptoms": [hallucinated_candidate.to_dict()]}),
        parsed_candidates=[hallucinated_candidate],
        is_valid_json=True,
        parse_error=None,
    )
    with patch.object(hybrid_adapter.extractor.ollama, "query", return_value=mock_resp):
        service = SOAPNoteService(adapter=hybrid_adapter)
        req = SOAPGenerateRequest(
            consultation_text="Patient reports mild cough and headache.",
            language_code="en",
        )
        note = service.generate_draft(db_session, req)
        soap = SOAPPayload.model_validate(note.soap_data)

        # Execution was model-assisted, but safety review is required
        assert soap.extraction_metadata.execution_status == ExtractionExecutionStatus.MODEL_ASSISTED
        assert soap.extraction_metadata.model_inference_succeeded is True
        assert soap.extraction_metadata.review_required is True
        assert any("Hallucination" in r or "quote" in r.lower() for r in soap.extraction_metadata.review_reasons)
        assert "[ATTENTION: Clinician Review Required]" in note.confidence_notes


# =========================================================================
# 8. SCENARIO: MOCK PROVIDER BACKWARD COMPATIBILITY -> MOCK
# =========================================================================

def test_mock_provider_backward_compatibility_metadata(db_session):
    """DeterministicMockSOAPAdapter explicitly reports MOCK with model_inference_succeeded=None."""
    adapter = DeterministicMockSOAPAdapter()
    service = SOAPNoteService(adapter=adapter)

    req = SOAPGenerateRequest(
        consultation_text="Patient reports mild fever and dry cough. Denies shortness of breath.",
        language_code="en",
    )
    note = service.generate_draft(db_session, req)
    soap = SOAPPayload.model_validate(note.soap_data)

    assert soap.extraction_metadata is not None
    assert soap.extraction_metadata.execution_status == ExtractionExecutionStatus.MOCK
    assert soap.extraction_metadata.model_inference_succeeded is None
    assert soap.extraction_metadata.model_id == "mock"
    assert soap.extraction_metadata.review_required is False
    assert "Deterministic rule-based draft extraction" in note.confidence_notes


# =========================================================================
# 9. SCENARIO: API RESPONSE DIRECTLY EXPOSES EXTRACTION METADATA
# =========================================================================

def test_api_clinical_notes_generate_response_exposes_extraction_metadata(client):
    """POST /api/v1/clinical-notes/generate response surfaces extraction_metadata at root and in soap."""
    response = client.post(
        "/api/v1/clinical-notes/generate",
        json={
            "consultation_text": "Patient has headache and fever. Explicitly denies vomiting.",
            "language_code": "en",
        },
    )
    assert response.status_code == 201
    data = response.json()

    # Verify extraction_metadata exposed in top-level response
    assert "extraction_metadata" in data
    assert data["extraction_metadata"] is not None
    assert data["extraction_metadata"]["execution_status"] == "MOCK"
    assert data["extraction_metadata"]["model_inference_succeeded"] is None
    assert data["extraction_metadata"]["model_id"] == "mock"

    # Verify nested in soap payload as well
    assert data["soap"]["extraction_metadata"]["execution_status"] == "MOCK"


# =========================================================================
# 10. SCENARIO: DRAFT STATUS AND REVIEW INTEGRITY PRESERVED
# =========================================================================

def test_review_required_cannot_be_treated_as_approved_draft_status_retained(hybrid_adapter, db_session):
    """Even with review_required=True, initial note status is strictly DRAFT and requires human sign-off."""
    candidate = LLMCandidateClaim(
        concept="chest pain",
        verbatim_quote="chest discomfort not quite sure",
        polarity=Polarity.UNCERTAIN,
    )
    mock_resp = LLMResponse(
        model_name="llama3.2:latest",
        raw_text=json.dumps({"symptoms": [candidate.to_dict()]}),
        parsed_candidates=[candidate],
        is_valid_json=True,
    )
    with patch.object(hybrid_adapter.extractor.ollama, "query", return_value=mock_resp):
        service = SOAPNoteService(adapter=hybrid_adapter)
        req = SOAPGenerateRequest(
            consultation_text="Patient presents with vague chest discomfort not quite sure.",
            language_code="en",
        )
        note = service.generate_draft(db_session, req)

        # Invariant: note MUST be draft
        assert note.status == ClinicalNoteStatus.DRAFT.value
        assert note.reviewing_doctor is None
        assert note.reviewed_at is None


# =========================================================================
# 11. FOUR INDEPENDENT STATUS & REVIEW COMBINATION SCENARIOS
# =========================================================================

def test_four_status_and_review_combinations(hybrid_adapter, db_session):
    """Explicitly verify the 4 distinct execution and review combinations:
    1. MODEL_ASSISTED + review_required=False
    2. MODEL_ASSISTED + review_required=True
    3. DETERMINISTIC_ONLY + review_required=True
    4. MOCK + model_inference_succeeded=None
    """
    service_hybrid = SOAPNoteService(adapter=hybrid_adapter)

    # 1. Successful model without safety concerns
    clean_claim = LLMCandidateClaim(concept="fever", verbatim_quote="fever", polarity=Polarity.PRESENT)
    clean_resp = LLMResponse(model_name="llama3.2:latest", raw_text="{}", parsed_candidates=[clean_claim], is_valid_json=True)
    with patch.object(hybrid_adapter.extractor.ollama, "query", return_value=clean_resp):
        note1 = service_hybrid.generate_draft(db_session, SOAPGenerateRequest(consultation_text="Patient has fever.", language_code="en"))
        soap1 = SOAPPayload.model_validate(note1.soap_data)
        assert soap1.extraction_metadata.execution_status == ExtractionExecutionStatus.MODEL_ASSISTED
        assert soap1.extraction_metadata.review_required is False
        assert soap1.extraction_metadata.model_inference_succeeded is True

    # 2. Successful model with safety concerns (ungrounded quote)
    flagged_claim = LLMCandidateClaim(concept="fever", verbatim_quote="not present quote", polarity=Polarity.PRESENT)
    flagged_resp = LLMResponse(model_name="llama3.2:latest", raw_text="{}", parsed_candidates=[flagged_claim], is_valid_json=True)
    with patch.object(hybrid_adapter.extractor.ollama, "query", return_value=flagged_resp):
        note2 = service_hybrid.generate_draft(db_session, SOAPGenerateRequest(consultation_text="Patient has fever.", language_code="en"))
        soap2 = SOAPPayload.model_validate(note2.soap_data)
        assert soap2.extraction_metadata.execution_status == ExtractionExecutionStatus.MODEL_ASSISTED
        assert soap2.extraction_metadata.review_required is True
        assert soap2.extraction_metadata.model_inference_succeeded is True

    # 3. Model failure with deterministic retained
    fail_resp = LLMResponse(model_name="llama3.2:latest", raw_text="", parsed_candidates=[], is_valid_json=False, parse_error="Connection refused")
    with patch.object(hybrid_adapter.extractor.ollama, "query", return_value=fail_resp):
        note3 = service_hybrid.generate_draft(db_session, SOAPGenerateRequest(consultation_text="Patient has fever.", language_code="en"))
        soap3 = SOAPPayload.model_validate(note3.soap_data)
        assert soap3.extraction_metadata.execution_status == ExtractionExecutionStatus.DETERMINISTIC_ONLY
        assert soap3.extraction_metadata.review_required is True
        assert soap3.extraction_metadata.model_inference_succeeded is False

    # 4. Mock provider
    service_mock = SOAPNoteService(adapter=DeterministicMockSOAPAdapter())
    note4 = service_mock.generate_draft(db_session, SOAPGenerateRequest(consultation_text="Patient has fever.", language_code="en"))
    soap4 = SOAPPayload.model_validate(note4.soap_data)
    assert soap4.extraction_metadata.execution_status == ExtractionExecutionStatus.MOCK
    assert soap4.extraction_metadata.model_inference_succeeded is None
    assert soap4.extraction_metadata.review_required is False

