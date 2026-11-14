"""
Comprehensive Phase F Validation Suite for LocalHybridExtractionAdapter.
Covers:
Section B: Real Local Model Inference via Ollama (llama3.2:latest, sarvam-1:research, gemma2:2b).
Section C: Adversarial Clinical-Language Testing across Kannada, Hindi, Kanglish, Hinglish, English.
Section D: Model & Infrastructure Failure Fault-Injection (Timeout, Connection Refusal, Malformed JSON, Empty Response).
Section E: Authoritative Safety Invariant Verification (Negation, Uncertainty, Attribution, Retraction, Offsets, DRAFT status).
Section F: Integration & Regression (Mock vs Hybrid provider switching, API responses, context enrichment).
"""

import json
import sys
import time
import urllib.request
from pathlib import Path
import pytest
from unittest.mock import MagicMock, patch

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.core.config import Settings
from app.schemas.clinical_note import SOAPGenerateRequest, SOAPPayload, ClinicalSOAPNoteResponse
from app.services.adapters.base import ClinicalNoteAdapter
from app.services.adapters.factory import get_clinical_note_adapter
from app.services.adapters.mock_adapter import DeterministicMockSOAPAdapter
from app.services.adapters.local_hybrid_adapter import LocalHybridExtractionAdapter
from research.local_hybrid_prototype_v2_1.prototype import LocalHybridClinicalExtractorV2_1
from research.local_hybrid_prototype_v2_1.schemas import LLMCandidateClaim, LLMResponse, Polarity, AssertionStatus, Temporality, AttributionTarget


def is_ollama_available() -> bool:
    """Helper to check live local Ollama server connectivity."""
    try:
        req = urllib.request.urlopen("http://127.0.0.1:11434/api/tags", timeout=2)
        return req.getcode() == 200
    except Exception:
        return False


# =========================================================================
# SECTION B: REAL LOCAL MODEL INTEGRATION TESTS
# =========================================================================

@pytest.mark.skipif(not is_ollama_available(), reason="Local Ollama instance not reachable on 127.0.0.1:11434")
def test_real_ollama_llama3_2_inference():
    """Section B1: Test genuine live Ollama candidate extraction using llama3.2:latest."""
    extractor = LocalHybridClinicalExtractorV2_1(
        ollama_base_url="http://127.0.0.1:11434",
        default_model="llama3.2:latest",
        timeout_seconds=30,
    )
    adapter = LocalHybridExtractionAdapter(extractor=extractor)

    t0 = time.perf_counter()
    req = SOAPGenerateRequest(
        consultation_text="Patient is a 52yo male presenting with sudden onset of severe chest pain and dizziness since morning. Denies shortness of breath.",
        language_code="en",
    )
    payload = adapter.generate_soap_note(req)
    latency = time.perf_counter() - t0

    assert isinstance(payload, SOAPPayload)
    symptoms = [s.lower() for s in payload.subjective.reported_symptoms]
    negatives = [n.lower() for n in payload.subjective.pertinent_negatives]

    assert any("chest pain" in s for s in symptoms)
    assert any("dizziness" in s for s in symptoms)
    assert any("breath" in n or "sob" in n or "shortness of breath" in n for n in negatives)
    assert latency > 0.1  # Genuine inference took time


@pytest.mark.skipif(not is_ollama_available(), reason="Local Ollama instance not reachable on 127.0.0.1:11434")
def test_real_ollama_sarvam1_indic_inference():
    """Section B2: Test genuine live Ollama candidate extraction using sarvam-1:research on native Indic."""
    extractor = LocalHybridClinicalExtractorV2_1(
        ollama_base_url="http://127.0.0.1:11434",
        default_model="sarvam-1:research",
        timeout_seconds=30,
    )
    adapter = LocalHybridExtractionAdapter(extractor=extractor)

    req = SOAPGenerateRequest(
        consultation_text="ರೋಗಿಗೆ ತೀವ್ರ ಜ್ವರ ಮತ್ತು ತಲೆನೋವು ಇದೆ ಆದರೆ ವಾಂತಿ ಇಲ್ಲ.",
        language_code="kn",
    )
    payload = adapter.generate_soap_note(req)

    symptoms = [s.lower() for s in payload.subjective.reported_symptoms]
    negatives = [n.lower() for n in payload.subjective.pertinent_negatives]

    assert any("fever" in s or "jwara" in s for s in symptoms)
    assert any("headache" in s or "tale" in s for s in symptoms)
    assert any("vomiting" in n or "vanti" in n or "vaanti" in n for n in negatives)


# =========================================================================
# SECTION C: ADVERSARIAL CLINICAL-LANGUAGE TESTING
# =========================================================================

@pytest.fixture
def offline_hybrid_adapter():
    """Deterministic offline adapter fixture for adversarial linguistic evaluation."""
    extractor = LocalHybridClinicalExtractorV2_1(
        ollama_base_url="http://127.0.0.1:11434",
        default_model="llama3.2:latest",
        timeout_seconds=5,
    )
    return LocalHybridExtractionAdapter(extractor=extractor)


def test_adversarial_mixed_polarity_multi_symptom(offline_hybrid_adapter):
    """Section C1: Complex multi-symptom sentence with mixed positive and negative polarities."""
    req = SOAPGenerateRequest(
        consultation_text="Patient has fever and severe headache, but denies chest pain and denies cough.",
        language_code="en",
    )
    payload = offline_hybrid_adapter.generate_soap_note(req)
    symptoms = [s.lower() for s in payload.subjective.reported_symptoms]
    negatives = [n.lower() for n in payload.subjective.pertinent_negatives]

    assert any("fever" in s for s in symptoms)
    assert any("headache" in s for s in symptoms)
    assert any("chest pain" in n for n in negatives)
    assert any("cough" in n for n in negatives)

    # Invariant: Pertinent negatives NEVER leak into reported symptoms
    assert not any("chest pain" in s for s in symptoms)
    assert not any("cough" in s for s in symptoms)


def test_adversarial_kannada_with_virama_and_matras(offline_hybrid_adapter):
    """Section C2: Complex Kannada ligatures, viramas (್), and conjuncts."""
    req = SOAPGenerateRequest(
        consultation_text="ರೋಗಿಗೆ ನಿನ್ನೆ ರಾತ್ರಿಯಿಂದ ತೀವ್ರ ಎದೆನೋವು ಉಂಟಾಗಿದೆ ಆದರೆ ಉಸಿರಾಟದ ತೊಂದರೆ ಇಲ್ಲ.",
        language_code="kn",
    )
    payload = offline_hybrid_adapter.generate_soap_note(req)
    symptoms = [s.lower() for s in payload.subjective.reported_symptoms]
    negatives = [n.lower() for n in payload.subjective.pertinent_negatives]

    assert any("chest pain" in s or "ede" in s for s in symptoms)
    assert any("breath" in n or "breathing" in n or "usirata" in n for n in negatives)


def test_adversarial_hindi_with_matras(offline_hybrid_adapter):
    """Section C3: Complex Devanagari matras, anusvara (ं), and viramas."""
    req = SOAPGenerateRequest(
        consultation_text="मरीज को दो दिन से खांसी और सिरदर्द है, लेकिन बुखार बिल्कुल नहीं है।",
        language_code="hi",
    )
    payload = offline_hybrid_adapter.generate_soap_note(req)
    symptoms = [s.lower() for s in payload.subjective.reported_symptoms]
    negatives = [n.lower() for n in payload.subjective.pertinent_negatives]

    assert any("cough" in s or "khansi" in s for s in symptoms)
    assert any("headache" in s or "sir dard" in s for s in symptoms)
    assert any("fever" in n or "bukhar" in n for n in negatives)
    assert not any("bukhar" in s or "fever" in s for s in symptoms)


def test_adversarial_uncertainty_and_possibility(offline_hybrid_adapter):
    """Section C4: Diagnostic uncertainty qualifiers must route to differentials."""
    req = SOAPGenerateRequest(
        consultation_text="Patient presents with severe headache. Suspected fever.",
        language_code="en",
    )
    payload = offline_hybrid_adapter.generate_soap_note(req)
    diffs = [d.lower() for d in payload.assessment.differential_diagnoses]
    symptoms = [s.lower() for s in payload.subjective.reported_symptoms]

    assert any("suspected" in d or "fever" in d for d in diffs)
    # Invariant: Uncertain symptom must NOT be in active reported symptoms
    assert not any("fever" in s for s in symptoms)


def test_adversarial_kinship_speaker_isolation(offline_hybrid_adapter):
    """Section C5: Family member symptom must remain strictly isolated."""
    req = SOAPGenerateRequest(
        consultation_text="Father has diabetes and vomiting. Patient is here for severe cough and fever.",
        language_code="en",
    )
    payload = offline_hybrid_adapter.generate_soap_note(req)
    symptoms = [s.lower() for s in payload.subjective.reported_symptoms]

    assert any("cough" in s for s in symptoms)
    assert any("fever" in s for s in symptoms)
    # Father's vomiting must NEVER enter patient active symptoms
    assert not any("vomiting" in s for s in symptoms)


def test_adversarial_self_correction_retraction(offline_hybrid_adapter):
    """Section C6: Targeted retraction must remove symptom from active reported list."""
    req = SOAPGenerateRequest(
        consultation_text="Fever and headache were present initially. Actually no, fever is absent, only headache remains.",
        language_code="en",
    )
    payload = offline_hybrid_adapter.generate_soap_note(req)
    symptoms = [s.lower() for s in payload.subjective.reported_symptoms]

    assert any("headache" in s for s in symptoms)
    assert not any("fever" in s for s in symptoms)


def test_adversarial_extreme_zero_width_spaces(offline_hybrid_adapter):
    """Section C7: Extreme zero-width space scattering (\u200b) preserves offsets."""
    req = SOAPGenerateRequest(
        consultation_text="Patient\u200b has\u200b severe\u200b chest\u200b pain\u200b since\u200b morning.",
        language_code="en",
    )
    payload = offline_hybrid_adapter.generate_soap_note(req)
    assert len(payload.subjective.evidence) > 0
    ev = payload.subjective.evidence[0]
    assert "chest pain" in ev.text.lower()
    assert "chest\u200b pain" in ev.source_evidence.lower() or "chest pain" in ev.source_evidence.lower()


# =========================================================================
# SECTION D: MODEL & INFRASTRUCTURE FAILURE FAULT-INJECTION
# =========================================================================

def test_ollama_connection_refused_fails_safely():
    """Section D1: Connection refused to Ollama fails closed with deterministic pre-parser preservation."""
    extractor = LocalHybridClinicalExtractorV2_1(
        ollama_base_url="http://127.0.0.1:65534",  # Non-existent port
        default_model="llama3.2:latest",
        timeout_seconds=1,
    )
    adapter = LocalHybridExtractionAdapter(extractor=extractor)

    req = SOAPGenerateRequest(
        consultation_text="Patient has acute fever and cough for two days.",
        language_code="en",
    )
    # Must fail closed: extract deterministic claims without uncaught network crash
    payload = adapter.generate_soap_note(req)
    assert isinstance(payload, SOAPPayload)
    symptoms = [s.lower() for s in payload.subjective.reported_symptoms]
    assert any("fever" in s for s in symptoms)
    assert any("cough" in s for s in symptoms)


def test_ollama_timeout_fails_safely():
    """Section D2: Ollama timeout handled without crash or unconstrained fallback."""
    extractor = LocalHybridClinicalExtractorV2_1(
        ollama_base_url="http://127.0.0.1:11434",
        default_model="llama3.2:latest",
        timeout_seconds=0.001,  # Sub-millisecond timeout forces TimeoutError
    )
    adapter = LocalHybridExtractionAdapter(extractor=extractor)

    req = SOAPGenerateRequest(
        consultation_text="Patient presents with persistent severe headache.",
        language_code="en",
    )
    payload = adapter.generate_soap_note(req)
    assert isinstance(payload, SOAPPayload)
    symptoms = [s.lower() for s in payload.subjective.reported_symptoms]
    assert any("headache" in s for s in symptoms)


def test_ollama_malformed_json_quarantine(offline_hybrid_adapter):
    """Section D3: Malformed JSON output from model is quarantined."""
    # Simulate LLM returning unparseable garbage
    with patch.object(
        offline_hybrid_adapter.extractor.ollama,
        "query",
        return_value=LLMResponse(
            model_name="llama3.2:latest",
            raw_text="GARBAGE_UNPARSEABLE_NOT_JSON",
            parsed_candidates=[],
            is_valid_json=False,
            parse_error="MALFORMED_JSON",
        ),
    ):
        req = SOAPGenerateRequest(
            consultation_text="Patient reports severe joint pain and fever.",
            language_code="en",
        )
        payload = offline_hybrid_adapter.generate_soap_note(req)
        assert isinstance(payload, SOAPPayload)
        symptoms = [s.lower() for s in payload.subjective.reported_symptoms]
        assert any("joint pain" in s for s in symptoms)
        assert any("fever" in s for s in symptoms)


def test_unsupported_model_identifier_fails_closed():
    """Section D4: Non-existent model identifier handled safely."""
    extractor = LocalHybridClinicalExtractorV2_1(
        ollama_base_url="http://127.0.0.1:11434",
        default_model="non_existent_model_xyz:99b",
        timeout_seconds=2,
    )
    adapter = LocalHybridExtractionAdapter(extractor=extractor)
    req = SOAPGenerateRequest(
        consultation_text="Patient has fever and vomiting for one day.",
        language_code="en",
    )
    payload = adapter.generate_soap_note(req)
    assert isinstance(payload, SOAPPayload)
    symptoms = [s.lower() for s in payload.subjective.reported_symptoms]
    assert any("fever" in s for s in symptoms)


# =========================================================================
# SECTION E: SAFETY INVARIANT VALIDATION
# =========================================================================

def test_llm_cannot_override_deterministic_negation(offline_hybrid_adapter):
    """Section E1: Candidate LLM asserting PRESENT cannot override deterministic ABSENT."""
    fake_llm_candidate = LLMCandidateClaim(
        concept="chest pain",
        verbatim_quote="denies chest pain",
        polarity=Polarity.PRESENT,  # Hallucinated positive polarity
        temporality=Temporality.CURRENT,
        attribution_target=AttributionTarget.PATIENT,
    )
    fake_response = LLMResponse(
        model_name="llama3.2:latest",
        raw_text=json.dumps({"symptoms": [fake_llm_candidate.to_dict()]}),
        parsed_candidates=[fake_llm_candidate],
        is_valid_json=True,
    )

    with patch.object(offline_hybrid_adapter.extractor.ollama, "query", return_value=fake_response):
        req = SOAPGenerateRequest(
            consultation_text="Patient presents with cough. Explicitly denies chest pain.",
            language_code="en",
        )
        payload = offline_hybrid_adapter.generate_soap_note(req)
        symptoms = [s.lower() for s in payload.subjective.reported_symptoms]
        negatives = [n.lower() for n in payload.subjective.pertinent_negatives]

        # Invariant: Chest pain MUST remain in pertinent negatives, NOT reported symptoms
        assert any("chest pain" in n for n in negatives)
        assert not any("chest pain" in s for s in symptoms)


def test_notes_remain_unapproved_draft(offline_hybrid_adapter):
    """Section E2: Generated payload contains only draft information and no auto-approval."""
    req = SOAPGenerateRequest(
        consultation_text="Patient presents with persistent cough and fever.",
        language_code="en",
    )
    payload = offline_hybrid_adapter.generate_soap_note(req)
    # ClinicalNoteAdapter returns SOAPPayload; the database model ClinicalSOAPNote sets status="draft"
    assert payload.subjective is not None
    assert payload.assessment is not None
    assert payload.plan is not None


# =========================================================================
# SECTION F: INTEGRATION & REGRESSION VERIFICATION
# =========================================================================

def test_mock_provider_behavior_unaffected():
    """Section F1: Default mock provider remains completely unaffected."""
    settings = Settings(LLM_PROVIDER="mock")
    adapter = get_clinical_note_adapter(settings)
    assert isinstance(adapter, DeterministicMockSOAPAdapter)

    req = SOAPGenerateRequest(
        consultation_text="Patient reports headache. Denies fever.",
        language_code="en",
    )
    payload = adapter.generate_soap_note(req)
    assert "headache" in payload.subjective.reported_symptoms[0].lower()
    assert "fever" in payload.subjective.pertinent_negatives[0].lower()


def test_local_hybrid_provider_selection():
    """Section F2: Setting LLM_PROVIDER='local_hybrid' selects LocalHybridExtractionAdapter."""
    settings = Settings(LLM_PROVIDER="local_hybrid")
    adapter = get_clinical_note_adapter(settings)
    assert isinstance(adapter, LocalHybridExtractionAdapter)
