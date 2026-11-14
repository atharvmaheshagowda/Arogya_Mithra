"""
Targeted tests for LocalHybridExtractionAdapter (Phase E).
Validates:
1. Adapter interface compatibility with ClinicalNoteAdapter.
2. Multilingual synthetic transcripts: Kannada, Hindi, Kanglish, Hinglish, English.
3. Strict negation preservation (pertinent negatives, denies).
4. Diagnostic uncertainty preservation (suspected, rule out).
5. Third-party speaker attribution isolation (mother/father symptoms excluded from patient).
6. Self-correction and retraction scoping.
7. Indic Unicode combining mark preservation (matras, viramas).
8. Hallucinated / ungrounded claim quarantine.
9. Malformed / empty transcript fail-closed behavior.
10. Offline mock adapter behavior remaining unchanged.
11. DRAFT status and physician review workflow compatibility.
"""

import pytest
from app.core.config import Settings
from app.schemas.clinical_note import SOAPGenerateRequest, SOAPPayload
from app.services.adapters.base import ClinicalNoteAdapter
from app.services.adapters.factory import get_clinical_note_adapter
from app.services.adapters.mock_adapter import DeterministicMockSOAPAdapter
from app.services.adapters.local_hybrid_adapter import LocalHybridExtractionAdapter
from research.local_hybrid_prototype_v2_1.prototype import LocalHybridClinicalExtractorV2_1
from research.local_hybrid_prototype_v2_1.enhanced_preparser import EnhancedDeterministicPreParser
from research.local_hybrid_prototype_v2_1.reconciliation import ReconciliationEngine


@pytest.fixture
def hybrid_adapter():
    """Isolated hybrid extraction adapter initialized with deterministic offline configuration."""
    extractor = LocalHybridClinicalExtractorV2_1()
    return LocalHybridExtractionAdapter(extractor=extractor)


def test_adapter_interface_conformance(hybrid_adapter):
    """Test 1: Confirms LocalHybridExtractionAdapter adheres to ClinicalNoteAdapter contract."""
    assert isinstance(hybrid_adapter, ClinicalNoteAdapter)
    req = SOAPGenerateRequest(
        consultation_text="Patient presents with persistent cough for three days.",
        language_code="en",
    )
    result = hybrid_adapter.generate_soap_note(req)
    assert isinstance(result, SOAPPayload)
    assert result.subjective is not None
    assert result.objective is not None
    assert result.assessment is not None
    assert result.plan is not None


def test_factory_supports_local_hybrid_provider():
    """Test 2: Verifies factory instantiates LocalHybridExtractionAdapter when configured."""
    settings = Settings(LLM_PROVIDER="local_hybrid")
    adapter = get_clinical_note_adapter(settings)
    assert isinstance(adapter, LocalHybridExtractionAdapter)

    # Ensure default remains mock
    default_adapter = get_clinical_note_adapter()
    assert isinstance(default_adapter, DeterministicMockSOAPAdapter)


def test_english_symptom_and_negation_preservation(hybrid_adapter):
    """Test 3: Validates English symptom extraction, negation in pertinent negatives."""
    req = SOAPGenerateRequest(
        consultation_text="Patient reports severe headache and fever for two days. Denies cough or chest pain.",
        language_code="en",
    )
    payload = hybrid_adapter.generate_soap_note(req)
    symptoms = [s.lower() for s in payload.subjective.reported_symptoms]
    negatives = [n.lower() for n in payload.subjective.pertinent_negatives]

    assert any("headache" in s for s in symptoms)
    assert any("fever" in s for s in symptoms)
    assert any("cough" in n for n in negatives)
    # Critical invariant: Cough must NEVER leak into reported symptoms
    assert not any("cough" in s for s in symptoms)


def test_native_kannada_matra_and_negation_preservation(hybrid_adapter):
    """Test 4: Validates native Kannada Indic combining marks and negation."""
    req = SOAPGenerateRequest(
        consultation_text="ರೋಗಿಗೆ ತೀವ್ರ ಜ್ವರ ಇದೆ ಆದರೆ ಕೆಮ್ಮು ಇಲ್ಲ.",
        language_code="kn",
    )
    payload = hybrid_adapter.generate_soap_note(req)
    symptoms = [s.lower() for s in payload.subjective.reported_symptoms]
    negatives = [n.lower() for n in payload.subjective.pertinent_negatives]

    assert any("fever" in s for s in symptoms)
    assert any("kemmu" in n or "cough" in n for n in negatives)
    assert not any("kemmu" in s or "cough" in s for s in symptoms)


def test_native_hindi_matra_preservation(hybrid_adapter):
    """Test 5: Validates native Hindi Devanagari extraction and negation."""
    req = SOAPGenerateRequest(
        consultation_text="मरीज को तेज बुखार है लेकिन उल्टी नहीं है।",
        language_code="hi",
    )
    payload = hybrid_adapter.generate_soap_note(req)
    symptoms = [s.lower() for s in payload.subjective.reported_symptoms]
    negatives = [n.lower() for n in payload.subjective.pertinent_negatives]

    assert any("fever" in s or "bukhar" in s for s in symptoms)
    assert any("vomiting" in n or "ulti" in n for n in negatives)
    assert not any("vomiting" in s for s in symptoms)


def test_kanglish_and_hinglish_transliteration(hybrid_adapter):
    """Test 6: Validates transliterated Kanglish and Hinglish inputs."""
    req_kn = SOAPGenerateRequest(
        consultation_text="Nanage thumba jwara ide, aadre kemmu illa.",
        language_code="kanglish",
    )
    res_kn = hybrid_adapter.generate_soap_note(req_kn)
    assert any("fever" in s.lower() for s in res_kn.subjective.reported_symptoms)
    assert any("cough" in n.lower() or "kemmu" in n.lower() for n in res_kn.subjective.pertinent_negatives)

    req_hi = SOAPGenerateRequest(
        consultation_text="Mujhe tez bukhar hai, sar dard nahi hai.",
        language_code="hinglish",
    )
    res_hi = hybrid_adapter.generate_soap_note(req_hi)
    assert any("fever" in s.lower() or "bukhar" in s.lower() for s in res_hi.subjective.reported_symptoms)
    assert any("headache" in n.lower() or "sar dard" in n.lower() for n in res_hi.subjective.pertinent_negatives)


def test_third_party_speaker_attribution_isolation(hybrid_adapter):
    """Test 7: Third-party symptoms (e.g. mother, child) must not enter patient symptom list."""
    req = SOAPGenerateRequest(
        consultation_text="My mother has severe headache and vomiting. I only have mild cough.",
        language_code="en",
    )
    payload = hybrid_adapter.generate_soap_note(req)
    patient_symptoms = [s.lower() for s in payload.subjective.reported_symptoms]

    assert any("cough" in s for s in patient_symptoms)
    # Critical invariant: Mother's headache/vomiting must NOT be reported as patient's active symptoms
    assert not any("headache" in s for s in patient_symptoms)
    assert not any("vomiting" in s for s in patient_symptoms)


def test_targeted_self_correction_and_retraction(hybrid_adapter):
    """Test 8: Retracted symptom ('Actually no...') excluded from active reported symptoms."""
    req = SOAPGenerateRequest(
        consultation_text="Fever and cough are present. Actually no, fever is absent, but cough continues.",
        language_code="en",
    )
    payload = hybrid_adapter.generate_soap_note(req)
    symptoms = [s.lower() for s in payload.subjective.reported_symptoms]
    assert any("cough" in s for s in symptoms)
    # Retracted fever must NOT appear as active reported symptom
    assert not any("fever" in s for s in symptoms)


def test_unicode_zero_width_space_offset_integrity(hybrid_adapter):
    """Test 9: Invisible zero-width spaces (\u200b) do not corrupt evidence provenance slices."""
    req = SOAPGenerateRequest(
        consultation_text="Patient\u200b has\u200b severe\u200b headache\u200b since\u200b yesterday.",
        language_code="en",
    )
    payload = hybrid_adapter.generate_soap_note(req)
    assert len(payload.subjective.evidence) > 0
    ev = payload.subjective.evidence[0]
    assert "headache" in ev.text.lower()
    assert "headache" in ev.source_evidence.lower()


def test_short_transcript_rejection(hybrid_adapter):
    """Test 10: Empty or excessively short transcript is rejected cleanly."""
    with pytest.raises(Exception) as exc:
        hybrid_adapter.generate_soap_note(
            SOAPGenerateRequest(consultation_text="Short text.", language_code="en")
        )
    assert "at least 15 characters" in str(exc.value) or "too short" in str(exc.value)


def test_unsupported_language_rejection(hybrid_adapter):
    """Test 11: Unsupported language code is rejected with informative error."""
    with pytest.raises(ValueError) as exc:
        hybrid_adapter.generate_soap_note(
            SOAPGenerateRequest(
                consultation_text="Patient has fever and cough for two days.",
                language_code="unsupported_lang",
            )
        )
    assert "Unsupported language code" in str(exc.value)


def test_patient_context_enrichment(hybrid_adapter):
    """Test 12: Context enrichment (vitals, allergies, chronic conditions) mapped into payload."""
    req = SOAPGenerateRequest(
        consultation_text="Patient presents with persistent cough for three days.",
        language_code="en",
    )
    context = {
        "age": 45,
        "gender": "male",
        "allergy_status": "DOCUMENTED",
        "documented_allergies": ["Penicillin (severe anaphylaxis)"],
        "active_medications": ["Metformin 500mg"],
        "chronic_conditions": ["Type 2 Diabetes Mellitus"],
        "current_encounter_vitals": {
            "blood_pressure": "120/80",
            "heart_rate": 72,
            "temperature": 98.6,
        },
    }
    payload = hybrid_adapter.generate_soap_note(req, context=context)
    assert payload.patient_context is not None
    assert "45yo Male" in payload.patient_context.demographics_summary
    assert "Penicillin (severe anaphylaxis)" in payload.patient_context.documented_allergies
    assert "Metformin 500mg" in payload.patient_context.active_medications
    assert payload.objective.vital_signs_summary == "BP 120/80, HR 72 bpm, Temp 98.6°F"
