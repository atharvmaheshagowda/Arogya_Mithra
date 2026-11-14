"""Phase H4: Clinical Safety Verification Regression Test Suite.

Verifies the 14 core clinical safety invariants across backend processing,
schema contracts, deterministic fallbacks, medication safety screening,
and review state persistence.
"""

import io
import pytest
from datetime import datetime
from fastapi.testclient import TestClient

from app.models.allergy import Allergy
from app.models.clinical_note import ClinicalSOAPNote
from app.models.encounter import Encounter
from app.models.patient import Patient
from app.models.patient_medication import PatientMedication
from app.models.medication import Medication
from app.schemas.clinical_note import (
    ClinicalNoteStatus,
    ExtractionExecutionStatus,
    SOAPGenerateRequest,
    SOAPPayload,
    SubjectiveSection,
)
from app.services.adapters.mock_adapter import DeterministicMockSOAPAdapter
from app.services.adapters.local_hybrid_adapter import LocalHybridExtractionAdapter
from app.services.medication_safety import evaluate_medication_safety
from app.schemas.medication_safety import SafetyStatus


# =========================================================================
# INVARIANT 1: NEGATED SYMPTOMS REMAIN ABSENT FROM REPORTED SYMPTOMS
# =========================================================================

def test_invariant_1_negation_preservation_mock():
    adapter = DeterministicMockSOAPAdapter()
    req = SOAPGenerateRequest(
        consultation_text="Patient reports productive cough for 3 days, denies chest pain and fever.",
        language_code="en",
    )
    res = adapter.generate_soap_note(req)
    reported = [s.lower() for s in res.subjective.reported_symptoms]
    negatives = [n.lower() for n in res.subjective.pertinent_negatives]

    assert any("cough" in s for s in reported)
    assert any("chest pain" in n for n in negatives)
    assert any("fever" in n for n in negatives)
    # Critical: Negated symptoms must NEVER appear in reported_symptoms
    assert not any("chest pain" in s for s in reported)
    assert not any("fever" in s for s in reported)


def test_invariant_1_negation_preservation_hybrid():
    adapter = LocalHybridExtractionAdapter(timeout_seconds=1)
    req = SOAPGenerateRequest(
        consultation_text="Patient reports persistent dry cough for 3 days. Denies chest pain or shortness of breath.",
        language_code="en",
    )
    res = adapter.generate_soap_note(req)
    reported = [s.lower() for s in res.subjective.reported_symptoms]
    negatives = [n.lower() for n in res.subjective.pertinent_negatives]

    assert any("cough" in s for s in reported)
    assert any("chest pain" in n for n in negatives)
    # Critical: Negated symptoms must NEVER appear in reported_symptoms
    assert not any("chest pain" in s for s in reported)
    assert not any("breath" in s for s in reported)


# =========================================================================
# INVARIANT 2: UNCERTAIN SYMPTOMS REMAIN UNCERTAIN (DIFFERENTIALS)
# =========================================================================

def test_invariant_2_uncertainty_preservation_mock():
    adapter = DeterministicMockSOAPAdapter()
    req = SOAPGenerateRequest(
        consultation_text="Patient presents with acute fever. Suspected dengue fever, rule out malaria.",
        language_code="en",
    )
    res = adapter.generate_soap_note(req)
    diffs = [d.lower() for d in res.assessment.differential_diagnoses]

    assert any("suspected dengue" in d for d in diffs)
    assert any("rule out malaria" in d for d in diffs)


def test_invariant_2_uncertainty_preservation_hybrid():
    adapter = LocalHybridExtractionAdapter(timeout_seconds=1)
    req = SOAPGenerateRequest(
        consultation_text="Patient presents with high fever and body ache. Suspected dengue fever.",
        language_code="en",
    )
    res = adapter.generate_soap_note(req)
    # Differential or impression preserves suspected uncertainty
    impression_or_diffs = (res.assessment.primary_impression + " " + " ".join(res.assessment.differential_diagnoses)).lower()
    assert "suspected" in impression_or_diffs or "dengue" in impression_or_diffs


# =========================================================================
# INVARIANT 3: FAMILY MEMBER ATTRIBUTION ISOLATION
# =========================================================================

def test_invariant_3_family_attribution_hybrid():
    adapter = LocalHybridExtractionAdapter(timeout_seconds=1)
    req = SOAPGenerateRequest(
        consultation_text="My mother has severe headache and vomiting. I only have mild cough.",
        language_code="en",
    )
    res = adapter.generate_soap_note(req)
    patient_symptoms = [s.lower() for s in res.subjective.reported_symptoms]

    assert any("cough" in s for s in patient_symptoms)
    # Mother's headache/vomiting must NOT be reported as patient's active symptoms
    assert not any("headache" in s for s in patient_symptoms)
    assert not any("vomiting" in s for s in patient_symptoms)


def test_invariant_3_family_attribution_mock():
    adapter = DeterministicMockSOAPAdapter()
    req = SOAPGenerateRequest(
        consultation_text="Patient: I have mild cough. My mother has severe headache and vomiting.",
        language_code="en",
    )
    res = adapter.generate_soap_note(req)
    patient_symptoms = [s.lower() for s in res.subjective.reported_symptoms]

    assert any("cough" in s for s in patient_symptoms)
    # Critical: Mother's symptoms must NOT be attributed to the patient in default mock adapter
    assert not any("headache" in s for s in patient_symptoms)
    assert not any("vomiting" in s for s in patient_symptoms)
    # Preservation of uncertainty / clinician review requirement
    assert res.extraction_metadata.review_required is True
    assert any("Third-party attribution" in r for r in res.extraction_metadata.review_reasons)


# =========================================================================
# INVARIANT 4: HISTORICAL / RESOLVED CONDITIONS SEPARATED FROM ACTIVE
# =========================================================================

def test_invariant_4_historical_context_separation(client, db_session):
    p = Patient(
        patient_id="SYN-PAT-HIST-01",
        full_name="Ananya Sen",
        age=52,
        gender="Female",
        is_active=True,
    )
    db_session.add(p)
    db_session.commit()

    # Query context endpoint
    resp = client.get(f"/api/v1/patients/{p.patient_id}/clinical-context")
    assert resp.status_code == 200
    data = resp.json()

    # Verify structured separation
    assert "medical_history" in data
    assert "active" in data["medical_history"]
    assert "historical" in data["medical_history"]
    assert "resolved" in data["medical_history"]
    assert "medications" in data
    assert "active" in data["medications"]
    assert "discontinued" in data["medications"]


# =========================================================================
# INVARIANT 5: SELF-CORRECTIONS DO NOT LEAVE SUPERSEDED CLAIMS ACTIVE
# =========================================================================

def test_invariant_5_self_correction_retraction_hybrid():
    adapter = LocalHybridExtractionAdapter(timeout_seconds=1)
    req = SOAPGenerateRequest(
        consultation_text="Fever and cough are present. Actually no, fever is absent, but cough continues.",
        language_code="en",
    )
    res = adapter.generate_soap_note(req)
    symptoms = [s.lower() for s in res.subjective.reported_symptoms]
    negatives = [n.lower() for n in res.subjective.pertinent_negatives]

    assert any("cough" in s for s in symptoms)
    assert not any("fever" in s for s in symptoms)
    assert any("fever" in n for n in negatives)


def test_invariant_5_self_correction_retraction_mock():
    adapter = DeterministicMockSOAPAdapter()
    req = SOAPGenerateRequest(
        consultation_text="Patient: Fever and cough are present. Actually no, fever is absent, only cough continues.",
        language_code="en",
    )
    res = adapter.generate_soap_note(req)
    symptoms = [s.lower() for s in res.subjective.reported_symptoms]
    negatives = [n.lower() for n in res.subjective.pertinent_negatives]

    # Cough continues as affirmative reported symptom
    assert any("cough" in s for s in symptoms)
    # Retracted fever must NOT remain active
    assert not any("fever" in s for s in symptoms)
    # Fever correctly placed in pertinent negatives
    assert any("fever" in n for n in negatives)
    # Requires clinician review
    assert res.extraction_metadata.review_required is True
    assert any("retraction" in r.lower() for r in res.extraction_metadata.review_reasons)


# =========================================================================
# INVARIANT 6: SOURCE EVIDENCE REMAINS ATTACHED TO EXTRACTED CLAIMS
# =========================================================================

def test_invariant_6_source_evidence_attached():
    adapter = DeterministicMockSOAPAdapter()
    req = SOAPGenerateRequest(
        consultation_text="Patient presents with persistent cough for 3 days and denies fever.",
        language_code="en",
    )
    res = adapter.generate_soap_note(req)
    assert len(res.subjective.evidence) > 0
    for ev in res.subjective.evidence:
        assert ev.source_evidence is not None
        assert len(ev.source_evidence.strip()) > 0


# =========================================================================
# INVARIANT 7 & 8: EXECUTION STATUS METADATA (DETERMINISTIC_ONLY / MOCK)
# =========================================================================

def test_invariant_7_and_8_execution_metadata_and_fallback():
    # Mock adapter
    mock_adapter = DeterministicMockSOAPAdapter()
    res_mock = mock_adapter.generate_soap_note(
        SOAPGenerateRequest(consultation_text="Patient has mild headache since yesterday.")
    )
    assert res_mock.extraction_metadata.execution_status == ExtractionExecutionStatus.MOCK
    assert res_mock.extraction_metadata.model_id == "mock"

    # Hybrid adapter fallback when Ollama is offline
    hybrid_adapter = LocalHybridExtractionAdapter(timeout_seconds=1)
    res_hybrid = hybrid_adapter.generate_soap_note(
        SOAPGenerateRequest(consultation_text="Patient has mild headache since yesterday.")
    )
    assert res_hybrid.extraction_metadata.execution_status == ExtractionExecutionStatus.DETERMINISTIC_ONLY
    assert res_hybrid.extraction_metadata.model_inference_succeeded is False
    assert res_hybrid.extraction_metadata.fallback_reason is not None
    assert res_hybrid.extraction_metadata.review_required is True


# =========================================================================
# INVARIANT 9 & 11: UNKNOWN OR INCOMPLETE INFORMATION NEVER PRODUCES SAFE
# =========================================================================

def test_invariant_9_unrecorded_allergy_requires_review(db_session):
    # Patient with NO recorded allergies
    p = Patient(
        patient_id="SYN-PAT-SAFE-01",
        full_name="Meera Bai",
        age=40,
        gender="Female",
        is_active=True,
    )
    db_session.add(p)
    db_session.commit()

    result = evaluate_medication_safety(
        patient=p,
        proposed_medication_name="Metformin",
        db=db_session,
    )
    # Absence of allergy records must trigger REVIEW_REQUIRED, never unqualified SAFE
    assert result.overall_status in (SafetyStatus.REVIEW_REQUIRED, SafetyStatus.WARNING)
    assert any(f.rule_id == "ALLERGY-UNRECORDED-001" for f in result.findings)
    assert any("No allergy history on file" in u for u in result.unresolved_information)


def test_invariant_11_unresolved_or_ambiguous_medication_never_safe(db_session):
    p = Patient(
        patient_id="SYN-PAT-SAFE-02",
        full_name="Kiran Rao",
        age=35,
        gender="Male",
        is_active=True,
    )
    db_session.add(p)
    db_session.commit()

    # 1. Completely unknown medication
    res_unknown = evaluate_medication_safety(
        patient=p,
        proposed_medication_name="XyloFakeCompound-999",
        db=db_session,
    )
    assert res_unknown.overall_status == SafetyStatus.UNABLE_TO_VERIFY
    assert res_unknown.overall_status != SafetyStatus.SAFE

    # 2. Ambiguous multi-ingredient brand/class
    res_ambiguous = evaluate_medication_safety(
        patient=p,
        proposed_medication_name="Cough Syrup",
        db=db_session,
    )
    assert res_ambiguous.overall_status in (SafetyStatus.REVIEW_REQUIRED, SafetyStatus.UNABLE_TO_VERIFY)
    assert res_ambiguous.overall_status != SafetyStatus.SAFE


# =========================================================================
# INVARIANT 10: ACTUAL ALLERGIES AND ACTIVE MEDICATION CONTEXT USED
# =========================================================================

def test_invariant_10_actual_allergies_and_active_meds_checked(db_session):
    p = Patient(
        patient_id="SYN-PAT-SAFE-03",
        full_name="Devika Rani",
        age=48,
        gender="Female",
        is_active=True,
    )
    db_session.add(p)
    db_session.flush()

    # Add documented penicillin allergy
    al = Allergy(
        id=701,
        patient_id=p.id,
        substance="penicillin",
        reaction="anaphylaxis",
        severity="critical",
        verification_status="documented",
    )
    db_session.add(al)

    # Add ACTIVE medication (Metformin)
    med_active = Medication(
        medication_id="MED-MET-500",
        normalized_identifier="metformin",
        brand_name="Glycomet 500",
        generic_name="Metformin 500mg",
        active_ingredients=["metformin"],
    )
    db_session.add(med_active)
    db_session.flush()

    pm_active = PatientMedication(
        patient_id=p.id,
        medication_id=med_active.id,
        status="active",
        source="opd_prescription",
    )
    db_session.add(pm_active)

    # Add DISCONTINUED medication (Warfarin)
    med_disc = Medication(
        medication_id="MED-WAR-5",
        normalized_identifier="warfarin",
        brand_name="Coumadin",
        generic_name="Warfarin 5mg",
        active_ingredients=["warfarin"],
    )
    db_session.add(med_disc)
    db_session.flush()

    pm_disc = PatientMedication(
        patient_id=p.id,
        medication_id=med_disc.id,
        status="discontinued",
        source="opd_prescription",
    )
    db_session.add(pm_disc)
    db_session.commit()

    # 1. Propose Amoxicillin (Cross-reacts with documented Penicillin allergy)
    res_allergy = evaluate_medication_safety(
        patient=p,
        proposed_medication_name="Amoxicillin",
        db=db_session,
    )
    assert res_allergy.overall_status == SafetyStatus.WARNING
    assert any("penicillin" in f.explanation.lower() for f in res_allergy.findings)

    # 2. Propose Aspirin (Interacts with Warfarin ONLY if Warfarin were active, but Warfarin is discontinued!)
    res_disc = evaluate_medication_safety(
        patient=p,
        proposed_medication_name="Aspirin",
        db=db_session,
    )
    # Warfarin is discontinued, so DDI is NOT triggered!
    assert not any(f.rule_id == "DDI-001" for f in res_disc.findings)


# =========================================================================
# INVARIANT 12 & 13: DRAFT STATUS PRESERVED UNTIL CONFIRMED SIGN-OFF
# =========================================================================

def test_invariant_12_and_13_note_draft_and_review_persistence(client, db_session):
    gen_resp = client.post(
        "/api/v1/clinical-notes/generate",
        json={
            "consultation_text": "Patient reports severe migraine with nausea for past 24 hours.",
            "language_code": "en",
        },
    )
    assert gen_resp.status_code == 201
    note_data = gen_resp.json()
    note_id = note_data["note_id"]

    # Initial state is strictly DRAFT
    assert note_data["status"] == "draft"

    # Verify directly via GET endpoint
    get_resp1 = client.get(f"/api/v1/clinical-notes/{note_id}")
    assert get_resp1.status_code == 200
    assert get_resp1.json()["status"] == "draft"

    # Review sign-off
    rev_resp = client.patch(
        f"/api/v1/clinical-notes/{note_id}/review",
        json={
            "reviewing_doctor": "Dr. Anika Rao, MBBS, MD (Synthetic Demo Clinician)",
            "action": "approve",
            "doctor_comments": "Clinically reviewed and verified in OPD.",
        },
    )
    assert rev_resp.status_code == 200
    assert rev_resp.json()["status"] == "approved"
    assert rev_resp.json()["reviewing_doctor"] == "Dr. Anika Rao, MBBS, MD (Synthetic Demo Clinician)"

    # Invariant 13: Review status persists on subsequent retrieval (simulating refresh)
    get_resp2 = client.get(f"/api/v1/clinical-notes/{note_id}")
    assert get_resp2.status_code == 200
    assert get_resp2.json()["status"] == "approved"
    assert get_resp2.json()["reviewing_doctor"] == "Dr. Anika Rao, MBBS, MD (Synthetic Demo Clinician)"


# =========================================================================
# INVARIANT 14: REPORT EXTRACTION NEVER FABRICATES BIOMARKERS
# =========================================================================

def test_invariant_14_report_extraction_never_fabricates_biomarkers(client):
    # Text without any lab values
    plain_text = "Patient was advised general hydration, light meals, and follow-up in two weeks."
    file_bytes = io.BytesIO(plain_text.encode("utf-8"))

    resp = client.post(
        "/api/v1/reports/upload",
        files={"file": ("clinical_advice.txt", file_bytes, "text/plain")},
    )
    assert resp.status_code == 200
    data = resp.json()

    # Zero biomarkers extracted because none were present; safely routed to manual review
    assert len(data["biomarkers"]) == 0
    assert data["extraction_status"] == "MANUAL_REVIEW_REQUIRED"

    # Text with explicit lab value and source reference range
    lab_text = "Hemoglobin: 10.5 g/dL (Reference Range: 12.0 - 16.0 g/dL)"
    file_bytes2 = io.BytesIO(lab_text.encode("utf-8"))

    resp2 = client.post(
        "/api/v1/reports/upload",
        files={"file": ("cbc_report.txt", file_bytes2, "text/plain")},
    )
    assert resp2.status_code == 200
    data2 = resp2.json()
    assert len(data2["biomarkers"]) == 1
    bm = data2["biomarkers"][0]
    assert bm["name"] == "Hemoglobin"
    assert bm["value"] == "10.5"
    assert bm["status"] == "LOW"
    assert "(Source Document Stated)" in bm["reference_range"]
    assert "Hemoglobin: 10.5 g/dL" in bm["evidence"]


# =========================================================================
# INVARIANT 15: WORKSPACE REFRESH PERSISTENCE CONTRACT
# =========================================================================

def test_invariant_15_workspace_refresh_persistence_contract(client, db_session):
    """Verifies that reopening/refreshing the consultation workspace rehydrates
    the persisted clinical note, retaining its note ID, SOAP fields, review status,
    and reviewing doctor identity without reset.
    """
    p = Patient(
        patient_id="SYN-PAT-REFRESH-01",
        full_name="Kavitha Reddy",
        age=39,
        gender="Female",
        is_active=True,
    )
    db_session.add(p)
    db_session.commit()

    # Step 1: Doctor generates clinical note during encounter
    gen_resp = client.post(
        "/api/v1/clinical-notes/generate",
        json={
            "consultation_text": "Doctor: Any cough?\nPatient: Yes, dry cough for 4 days, no shortness of breath.",
            "patient_id": p.patient_id,
            "language_code": "en",
        },
    )
    assert gen_resp.status_code == 201
    created_note = gen_resp.json()
    note_id = created_note["note_id"]
    assert created_note["status"] == "draft"

    # Step 2: Simulate workspace mount / refresh rehydration
    rehydrate_resp = client.get(
        "/api/v1/clinical-notes",
        params={"patient_id": p.patient_id, "limit": 10},
    )
    assert rehydrate_resp.status_code == 200
    page_data = rehydrate_resp.json()
    assert isinstance(page_data, list) and len(page_data) >= 1
    rehydrated = page_data[0]
    assert rehydrated["note_id"] == note_id
    assert rehydrated["status"] == "draft"
    assert rehydrated["soap"]["subjective"]["chief_complaint"] == created_note["soap"]["subjective"]["chief_complaint"]

    # Step 3: Doctor signs and approves note
    doc_id = "Dr. Anika Rao, MBBS, MD (Synthetic Demo Clinician)"
    review_resp = client.patch(
        f"/api/v1/clinical-notes/{note_id}/review",
        json={
            "action": "approve",
            "reviewing_doctor": doc_id,
            "doctor_comments": "Verified and approved in consultation workspace.",
        },
    )
    assert review_resp.status_code == 200
    assert review_resp.json()["status"] == "approved"

    # Step 4: Re-query simulating subsequent consultation reopen
    reopen_resp = client.get(
        "/api/v1/clinical-notes",
        params={"patient_id": p.patient_id, "limit": 10},
    )
    assert reopen_resp.status_code == 200
    reopened_list = reopen_resp.json()
    assert isinstance(reopened_list, list) and len(reopened_list) >= 1
    reopened = reopened_list[0]
    assert reopened["note_id"] == note_id
    assert reopened["status"] == "approved"
    assert reopened["reviewing_doctor"] == doc_id


# =========================================================================
# INVARIANT 16: SOURCE EVIDENCE PROVENANCE PAYLOAD INTEGRITY
# =========================================================================

def test_invariant_16_source_evidence_provenance_payload_integrity(client, db_session):
    """Verifies that extracted clinical claims include verbatim source evidence
    spans and appropriate negation and uncertainty flags.
    """
    p = Patient(
        patient_id="SYN-PAT-EVID-01",
        full_name="Deepak Joshi",
        age=45,
        gender="Male",
        is_active=True,
    )
    db_session.add(p)
    db_session.commit()

    resp = client.post(
        "/api/v1/clinical-notes/generate",
        json={
            "consultation_text": "Patient has severe throat pain for 2 days. Denies difficulty swallowing.",
            "patient_id": p.patient_id,
            "language_code": "en",
        },
    )
    assert resp.status_code == 201
    data = resp.json()

    evidence_items = data["soap"]["subjective"]["evidence"]
    assert len(evidence_items) > 0

    for item in evidence_items:
        # Every evidence item must have non-empty text and source evidence quote
        assert isinstance(item["text"], str) and len(item["text"]) > 0
        assert isinstance(item["source_evidence"], str) and len(item["source_evidence"]) > 0
        assert isinstance(item["is_negated"], bool)
        # Verify verbatim presence in consultation text
        assert item["source_evidence"].lower() in "patient has severe throat pain for 2 days. denies difficulty swallowing."


# =========================================================================
# INVARIANT 17: DETERMINISTIC FALLBACK WARNING METADATA CONTRACT
# =========================================================================

def test_invariant_17_deterministic_fallback_warning_metadata_contract():
    """Verifies that fallback metadata contains valid execution status, fallback
    reason, and review requirement flags for UI warning presentation.
    """
    mock_adapter = DeterministicMockSOAPAdapter()
    req = SOAPGenerateRequest(
        consultation_text="Patient: mild cough for 2 days. Denies fever.",
        language_code="en",
    )
    mock_res = mock_adapter.generate_soap_note(req)
    assert mock_res.extraction_metadata is not None
    assert mock_res.extraction_metadata.execution_status == ExtractionExecutionStatus.MOCK
    assert isinstance(mock_res.extraction_metadata.review_required, bool)

    # Hybrid adapter offline fallback triggers DETERMINISTIC_ONLY
    hybrid_adapter = LocalHybridExtractionAdapter(timeout_seconds=1)
    hybrid_res = hybrid_adapter.generate_soap_note(req)
    assert hybrid_res.extraction_metadata is not None
    assert hybrid_res.extraction_metadata.execution_status in (
        ExtractionExecutionStatus.DETERMINISTIC_ONLY,
        ExtractionExecutionStatus.MODEL_ASSISTED,
    )
    if hybrid_res.extraction_metadata.execution_status == ExtractionExecutionStatus.DETERMINISTIC_ONLY:
        assert hybrid_res.extraction_metadata.fallback_reason is not None
        assert hybrid_res.extraction_metadata.review_required is True


# =========================================================================
# INVARIANT 18: DASHBOARD SUMMARY METRICS CONTRACT
# =========================================================================

def test_invariant_18_dashboard_summary_metrics_contract(client):
    """Verifies that GET /api/v1/dashboard/summary delivers all metrics required
    by the DashboardPage frontend, with valid integer types and breakdown fields.
    """
    resp = client.get("/api/v1/dashboard/summary")
    assert resp.status_code == 200
    data = resp.json()

    # Core metrics required by DashboardPage cards
    assert "total_patients" in data and isinstance(data["total_patients"], int)
    assert "pending_clinical_note_reviews" in data and isinstance(data["pending_clinical_note_reviews"], int)
    assert "active_alerts" in data and isinstance(data["active_alerts"], int)
    assert "today_consultations" in data and isinstance(data["today_consultations"], int)
    assert "as_of" in data
    assert "breakdown" in data
    assert data["total_patients"] >= 0
    assert data["pending_clinical_note_reviews"] >= 0
    assert data["active_alerts"] >= 0
    assert data["today_consultations"] >= 0


# =========================================================================
# INVARIANT 19: ZERO BIOMARKERS REQUIRES MANUAL REVIEW AND PREVENTS FABRICATION
# =========================================================================

def test_invariant_19_zero_biomarkers_manual_review_routing(client):
    """Verifies that diagnostic documents containing zero structured lab values
    are strictly assigned MANUAL_REVIEW_REQUIRED, contain an empty biomarker array,
    and prevent synthetic lab values from being inferred.
    """
    scanned_advice = "Patient attended clinic for routine dietary counseling. No lab tests ordered."
    file_bytes = io.BytesIO(scanned_advice.encode("utf-8"))

    resp = client.post(
        "/api/v1/reports/upload",
        files={"file": ("dietary_advice.txt", file_bytes, "text/plain")},
    )
    assert resp.status_code == 200
    data = resp.json()

    assert data["extraction_status"] == "MANUAL_REVIEW_REQUIRED"
    assert isinstance(data["biomarkers"], list)
    assert len(data["biomarkers"]) == 0
    assert "disclaimer" in data
    # Confirm zero fabrication
    assert not any(bm["name"] in ("Blood Urea Nitrogen", "Serum Electrolytes") for bm in data["biomarkers"])


