"""Phase H5.2: Clinical Workflow Integrity Regression Test Suite.

Verifies the 3 core workflow remediations implemented in Phase H5.2:
1. Patient Context Validation & 404 Prevention (Preventing Silent Patient Substitution)
2. Dashboard Patient Registration Persistence & Metrics Reflection
3. Clinical Note Draft Amendment Persistence & Rehydration Contract
"""

import pytest
from datetime import datetime
from fastapi.testclient import TestClient

from app.models.clinical_note import ClinicalSOAPNote
from app.models.encounter import Encounter
from app.models.patient import Patient
from app.schemas.clinical_note import ClinicalNoteStatus, SOAPPayload


# =========================================================================
# TEST 1: PATIENT CONTEXT - INVALID ID RETURNS 404, PREVENTING SUBSTITUTION
# =========================================================================

def test_patient_context_invalid_id_returns_404(client: TestClient):
    """Verifies that accessing or querying a non-existent patient ID returns 404.

    Ensures that backend APIs strictly reject invalid patient identifiers rather
    than silently substituting an arbitrary demo patient.
    """
    non_existent_id = "NON-EXISTENT-PAT-999999"
    response = client.get(f"/api/v1/patients/{non_existent_id}")
    assert response.status_code == 404, f"Expected 404 for invalid patient ID, got {response.status_code}"

    # Clinical context query for non-existent patient must also return 404
    ctx_response = client.get(f"/api/v1/patients/{non_existent_id}/context")
    assert ctx_response.status_code == 404, f"Expected 404 for invalid patient context, got {ctx_response.status_code}"


# =========================================================================
# TEST 2: DASHBOARD PATIENT REGISTRATION PERSISTENCE CONTRACT
# =========================================================================

def test_patient_registration_increments_dashboard_metrics(client: TestClient, db_session):
    """Verifies that patient registration via POST /api/v1/patients successfully

    persists to the database and is accurately reflected in GET /api/v1/dashboard/summary.
    """
    # 1. Fetch initial dashboard metrics
    initial_metrics_resp = client.get("/api/v1/dashboard/summary")
    assert initial_metrics_resp.status_code == 200
    initial_metrics = initial_metrics_resp.json()
    initial_total_patients = initial_metrics.get("total_patients", 0)

    # 2. Register a new patient
    new_patient_id = f"PAT-H52-{int(datetime.utcnow().timestamp())}"
    patient_payload = {
        "patient_id": new_patient_id,
        "full_name": "Lakshmi Narayana Gowda",
        "age": 52,
        "gender": "Male",
        "phone_number": "+91 98450 12345",
        "preferred_language": "Kannada",
        "medical_history": [
            {
                "condition": "Essential Hypertension",
                "status": "active",
                "description": "Diagnosed 2021, on Amlodipine 5mg",
            }
        ],
        "allergies": [
            {
                "substance": "Penicillin",
                "reaction": "Urticaria and facial rash",
                "severity": "severe",
                "verification_status": "patient_reported",
            }
        ],
    }

    create_resp = client.post("/api/v1/patients", json=patient_payload)
    assert create_resp.status_code in (200, 201), f"Failed to register patient: {create_resp.text}"
    created_patient = create_resp.json()
    assert created_patient["patient_id"] == new_patient_id
    assert created_patient["full_name"] == "Lakshmi Narayana Gowda"

    # 3. Verify that GET /api/v1/dashboard/summary reflects the new patient
    refreshed_metrics_resp = client.get("/api/v1/dashboard/summary")
    assert refreshed_metrics_resp.status_code == 200
    refreshed_metrics = refreshed_metrics_resp.json()
    assert refreshed_metrics["total_patients"] == initial_total_patients + 1


# =========================================================================
# TEST 3: CLINICAL NOTE DRAFT AMENDMENT PERSISTENCE CONTRACT
# =========================================================================

def test_clinical_note_draft_amendment_persistence_contract(client: TestClient, db_session):
    """Verifies that saving draft edits via PATCH /api/v1/clinical-notes/{id}/review

    with action='reviewed_with_edits' persists edited_soap_data, retains note ID,
    and sets note status to 'reviewed_with_edits' (NOT 'approved').
    """
    # 1. Create a dummy patient and encounter
    pat_id = f"PAT-NOTE-EDIT-{int(datetime.utcnow().timestamp())}"
    client.post(
        "/api/v1/patients",
        json={
            "patient_id": pat_id,
            "full_name": "Ayesha Khan",
            "age": 34,
            "gender": "Female",
            "preferred_language": "Hindi",
        },
    )

    # Generate a draft note via POST /api/v1/clinical-notes/generate
    gen_resp = client.post(
        "/api/v1/clinical-notes/generate",
        json={
            "consultation_text": "Doctor: What symptoms are you experiencing?\nPatient: Severe sore throat and painful swallowing for 2 days, no cough.",
            "patient_id": pat_id,
            "language_code": "en",
        },
    )
    assert gen_resp.status_code in (200, 201), f"Generate note failed: {gen_resp.text}"
    gen_data = gen_resp.json()
    note_id = gen_data["note_id"]
    assert gen_data["status"] == "draft"

    # 2. Amend the draft note using action='reviewed_with_edits'
    amended_soap = {
        "subjective": {
            "chief_complaint": "Acute Pharyngitis with odynophagia for 2 days",
            "reported_symptoms": ["Sore throat", "Severe pain on swallowing", "Low-grade fever"],
            "history_of_present_illness": "Symptoms acute in onset, aggravated with solid foods. No cough.",
            "pertinent_negatives": ["Denies cough", "Denies shortness of breath"],
        },
        "objective": {
            "vital_signs_summary": "BP 118/76 mmHg, Pulse 82 bpm, Temp 100.2 F",
            "physical_examination": ["Erythematous pharyngeal wall", "No tonsillar exudates"],
            "investigations_reviewed": [],
        },
        "assessment": {
            "primary_impression": "Acute Viral Pharyngitis",
            "differential_diagnoses": ["Streptococcal Pharyngitis", "Infectious Mononucleosis"],
            "chronic_conditions_status": [],
        },
        "plan": {
            "diagnostic_workup": [],
            "proposed_medications": [
                "Paracetamol 650mg PO SOS post meals for fever/pain",
                "Warm saline gargles TDS x 5 days",
            ],
            "patient_instructions": ["Hydration encouraged", "Avoid icy cold liquids"],
            "red_flag_warnings": ["High fever persisting >3 days", "Inability to swallow liquids"],
            "follow_up": "Review SOS if high fever persists or inability to swallow liquids.",
        },
    }

    review_payload = {
        "action": "reviewed_with_edits",
        "reviewing_doctor": "Dr. Anika Rao, MBBS, MD",
        "doctor_comments": "Clinician edited subjective and assessment details prior to sign-off.",
        "edited_soap": amended_soap,
    }

    patch_resp = client.patch(f"/api/v1/clinical-notes/{note_id}/review", json=review_payload)
    assert patch_resp.status_code == 200, f"Review failed: {patch_resp.text}"
    reviewed_data = patch_resp.json()

    # CRITICAL INVARIANT: Status is 'reviewed_with_edits', NOT 'approved'
    assert reviewed_data["status"] == "reviewed_with_edits"
    assert reviewed_data["status"] != "approved"
    assert reviewed_data["note_id"] == note_id
    assert reviewed_data["edited_soap"] is not None
    assert reviewed_data["edited_soap"]["subjective"]["chief_complaint"] == "Acute Pharyngitis with odynophagia for 2 days"
    assert len(reviewed_data["edited_soap"]["plan"]["proposed_medications"]) == 2


# =========================================================================
# TEST 4: CLINICAL NOTE REHYDRATION RETRIEVES AMENDED SOAP CONTENT
# =========================================================================

def test_clinical_note_rehydration_retrieves_amended_soap(client: TestClient, db_session):
    """Verifies that GET /api/v1/clinical-notes for a patient returns the amended

    SOAP payload under edited_soap, allowing the frontend rehydration hook to
    restore modified draft content upon page reload.
    """
    pat_id = f"PAT-REHYDRATE-{int(datetime.utcnow().timestamp())}"
    client.post(
        "/api/v1/patients",
        json={
            "patient_id": pat_id,
            "full_name": "Suresh Babu",
            "age": 48,
            "gender": "Male",
            "preferred_language": "Kannada",
        },
    )

    # 1. Generate initial note
    gen_resp = client.post(
        "/api/v1/clinical-notes/generate",
        json={
            "consultation_text": "Doctor: How can I help you today?\nPatient: Doctor, knee pain on climbing stairs for 3 weeks.",
            "patient_id": pat_id,
            "language_code": "en",
        },
    )
    note_id = gen_resp.json()["note_id"]

    # 2. Amend note
    edited_soap = {
        "subjective": {
            "chief_complaint": "Bilateral Knee Osteoarthritis flare-up (grade II)",
            "reported_symptoms": ["Bilateral knee joint stiffness", "Crepitus on ascending stairs"],
            "history_of_present_illness": "Progressive joint stiffness over 3 weeks, aggravated in mornings.",
            "pertinent_negatives": ["No joint swelling", "No erythema"],
        },
        "objective": {
            "vital_signs_summary": "BP 130/84 mmHg, Pulse 74 bpm",
            "physical_examination": ["Patellofemoral crepitus present bilaterally"],
            "investigations_reviewed": [],
        },
        "assessment": {
            "primary_impression": "Osteoarthritis of bilateral knee joints",
            "differential_diagnoses": ["Patellofemoral Pain Syndrome"],
            "chronic_conditions_status": ["Grade II Primary Knee OA"],
        },
        "plan": {
            "diagnostic_workup": ["X-ray both knees AP/Lateral standing view"],
            "proposed_medications": ["Aceclofenac 100mg + Paracetamol 325mg BD post food x 5 days"],
            "patient_instructions": ["Quadriceps strengthening exercises", "Avoid squatting on floor"],
            "red_flag_warnings": [],
            "follow_up": "Review with X-ray films in OPD next week.",
        },
    }

    client.patch(
        f"/api/v1/clinical-notes/{note_id}/review",
        json={
            "action": "reviewed_with_edits",
            "reviewing_doctor": "Dr. Anika Rao, MBBS, MD",
            "edited_soap": edited_soap,
        },
    )

    # 3. Retrieve clinical notes for this patient (simulating consultation workspace rehydration)
    get_resp = client.get(f"/api/v1/clinical-notes?patient_id={pat_id}&limit=10")
    assert get_resp.status_code == 200
    notes = get_resp.json()
    assert len(notes) >= 1
    latest_note = notes[0]

    assert latest_note["note_id"] == note_id
    assert latest_note["status"] == "reviewed_with_edits"
    assert latest_note["edited_soap"] is not None
    assert latest_note["edited_soap"]["subjective"]["chief_complaint"] == "Bilateral Knee Osteoarthritis flare-up (grade II)"
    assert latest_note["edited_soap"]["plan"]["diagnostic_workup"] == ["X-ray both knees AP/Lateral standing view"]


# =========================================================================
# TEST 5: INVALID STATUS TRANSITION - REJECTED NOTE CANNOT BE AMENDED
# =========================================================================

def test_amendment_rejection_on_invalid_status(client: TestClient, db_session):
    """Verifies that an already rejected or signed note cannot be amended, preserving

    strict clinical state machine integrity.
    """
    pat_id = f"PAT-STATE-TEST-{int(datetime.utcnow().timestamp())}"
    client.post(
        "/api/v1/patients",
        json={
            "patient_id": pat_id,
            "full_name": "Meera Patel",
            "age": 29,
            "gender": "Female",
            "preferred_language": "Hindi",
        },
    )

    gen_resp = client.post(
        "/api/v1/clinical-notes/generate",
        json={
            "consultation_text": "Doctor: Hello Meera.\nPatient: Just routine checkup, no issues.",
            "patient_id": pat_id,
            "language_code": "en",
        },
    )
    note_id = gen_resp.json()["note_id"]

    # Reject note
    client.patch(
        f"/api/v1/clinical-notes/{note_id}/review",
        json={
            "action": "reject",
            "reviewing_doctor": "Dr. Anika Rao, MBBS, MD",
            "doctor_comments": "Insufficient clinical dialogue for structured note.",
        },
    )

    # Attempting to amend a rejected note must fail or be rejected
    fail_resp = client.patch(
        f"/api/v1/clinical-notes/{note_id}/review",
        json={
            "action": "reviewed_with_edits",
            "reviewing_doctor": "Dr. Anika Rao, MBBS, MD",
            "edited_soap": {
                "subjective": {
                    "chief_complaint": "Invalid amendment attempt",
                    "reported_symptoms": [],
                    "history_of_present_illness": "",
                    "pertinent_negatives": [],
                },
                "objective": {"vital_signs_summary": "", "physical_exam_findings": [], "lab_results_summary": None},
                "assessment": {"primary_impression": "None", "differential_diagnoses": [], "clinical_rationale": None},
                "plan": {"proposed_medications": [], "diagnostic_tests_ordered": [], "patient_education": [], "follow_up_instructions": None},
            },
        },
    )
    assert fail_resp.status_code == 400, f"Expected 400 when amending rejected note, got {fail_resp.status_code}"
