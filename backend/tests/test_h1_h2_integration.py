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
from app.schemas.clinical_note import ClinicalNoteStatus, SOAPPayload


# =========================================================================
# H1: CONTRACT ALIGNMENT TESTS
# =========================================================================

def test_soap_generate_contract_aliases(client, db_session):
    """Verifies that both canonical patient_id/encounter_id and legacy aliases work identically."""
    # Seed patients in the isolated test database (distinct from lifespan-seeded SYN-PAT-* IDs)
    p1 = Patient(
        patient_id="H1-PAT-001",
        full_name="Ramesh Kumar",
        age=45,
        gender="Male",
        is_active=True,
    )
    p2 = Patient(
        patient_id="H1-PAT-002",
        full_name="Sunita Sharma",
        age=38,
        gender="Female",
        is_active=True,
    )
    db_session.add_all([p1, p2])
    db_session.commit()

    # Test with canonical names
    resp1 = client.post(
        "/api/v1/clinical-notes/generate",
        json={
            "consultation_text": "Patient has acute dry cough and throat irritation for 3 days.",
            "patient_id": "H1-PAT-001",
            "language_code": "en",
        },
    )
    assert resp1.status_code == 201
    data1 = resp1.json()
    assert data1["patient_id"] == "H1-PAT-001"
    assert data1["status"] == "draft"

    # Test with legacy aliases (patient_identifier, encounter_identifier)
    resp2 = client.post(
        "/api/v1/clinical-notes/generate",
        json={
            "consultation_text": "Patient has mild chest tightness and wheezing for 2 days.",
            "patient_identifier": "H1-PAT-002",
            "language_code": "en",
        },
    )
    assert resp2.status_code == 201
    data2 = resp2.json()
    assert data2["patient_id"] == "H1-PAT-002"
    assert data2["status"] == "draft"


def test_note_review_action_normalization(client, db_session):
    """Verifies that frontend actions 'approve', 'amend', 'reject' map to ClinicalNoteStatus values."""
    gen_resp = client.post(
        "/api/v1/clinical-notes/generate",
        json={
            "consultation_text": "Patient reports severe migraine with nausea for past 24 hours.",
            "language_code": "en",
        },
    )
    assert gen_resp.status_code == 201
    note_id = gen_resp.json()["note_id"]

    # 1. Action: "approve" -> APPROVED
    rev_resp1 = client.patch(
        f"/api/v1/clinical-notes/{note_id}/review",
        json={
            "reviewing_doctor": "Dr. Ananya Sharma",
            "action": "approve",
            "doctor_comments": "Verified and clinically sound.",
        },
    )
    assert rev_resp1.status_code == 200
    assert rev_resp1.json()["status"] == "approved"
    assert rev_resp1.json()["reviewing_doctor"] == "Dr. Ananya Sharma"

    # Generate another note for amend test
    gen_resp2 = client.post(
        "/api/v1/clinical-notes/generate",
        json={
            "consultation_text": "Patient reports fever and chills for 2 days with body ache.",
            "language_code": "en",
        },
    )
    note_id2 = gen_resp2.json()["note_id"]
    draft_soap = gen_resp2.json()["soap"]

    # 2. Action: "amend" -> REVIEWED_WITH_EDITS
    draft_soap["plan"]["follow_up"] = "Return in 48 hours if fever does not subside"
    rev_resp2 = client.patch(
        f"/api/v1/clinical-notes/{note_id2}/review",
        json={
            "reviewing_doctor": "Dr. Suresh Kumar",
            "action": "amend",
            "edited_soap": draft_soap,
            "doctor_comments": "Updated follow up schedule.",
        },
    )
    assert rev_resp2.status_code == 200
    assert rev_resp2.json()["status"] == "reviewed_with_edits"
    assert rev_resp2.json()["edited_soap"]["plan"]["follow_up"] == "Return in 48 hours if fever does not subside"

    # Generate third note for reject test
    gen_resp3 = client.post(
        "/api/v1/clinical-notes/generate",
        json={
            "consultation_text": "Patient has left knee pain after slipping on stairs yesterday.",
            "language_code": "en",
        },
    )
    note_id3 = gen_resp3.json()["note_id"]

    # 3. Action: "reject" -> REJECTED
    rev_resp3 = client.patch(
        f"/api/v1/clinical-notes/{note_id3}/review",
        json={
            "reviewing_doctor": "Dr. Ramesh Patil",
            "action": "reject",
            "doctor_comments": "Incomplete consultation text recorded.",
        },
    )
    assert rev_resp3.status_code == 200
    assert rev_resp3.json()["status"] == "rejected"


# =========================================================================
# H2.A: CLINICAL NOTES LISTING & FILTERING
# =========================================================================

def test_clinical_notes_listing_and_filtering(client, db_session):
    """Tests GET /api/v1/clinical-notes with pagination and filtering."""
    # Initially empty
    resp = client.get("/api/v1/clinical-notes")
    assert resp.status_code == 200
    assert resp.json() == []

    # Create 3 notes with different patients and statuses
    n1 = ClinicalSOAPNote(
        note_id="NOTE-TEST-001",
        patient_identifier="PAT-A",
        status="draft",
        is_ai_generated=True,
        disclaimer="AI draft",
        language_code="en",
        consultation_text="Consultation 1",
        soap_data={
            "subjective": {"chief_complaint": "Cough", "history_of_present_illness": "3d", "reported_symptoms": [], "pertinent_negatives": [], "evidence": []},
            "objective": {"physical_examination": [], "investigations_reviewed": [], "evidence": []},
            "assessment": {"primary_impression": "URTI", "differential_diagnoses": [], "chronic_conditions_status": [], "evidence": []},
            "plan": {"diagnostic_workup": [], "proposed_medications": [], "patient_instructions": [], "red_flag_warnings": [], "follow_up": "1w", "evidence": []},
        },
        unextracted_or_missing=[],
    )
    n2 = ClinicalSOAPNote(
        note_id="NOTE-TEST-002",
        patient_identifier="PAT-A",
        status="approved",
        is_ai_generated=True,
        disclaimer="AI draft",
        language_code="en",
        consultation_text="Consultation 2",
        soap_data={
            "subjective": {"chief_complaint": "Fever", "history_of_present_illness": "1d", "reported_symptoms": [], "pertinent_negatives": [], "evidence": []},
            "objective": {"physical_examination": [], "investigations_reviewed": [], "evidence": []},
            "assessment": {"primary_impression": "Viral fever", "differential_diagnoses": [], "chronic_conditions_status": [], "evidence": []},
            "plan": {"diagnostic_workup": [], "proposed_medications": [], "patient_instructions": [], "red_flag_warnings": [], "follow_up": "3d", "evidence": []},
        },
        unextracted_or_missing=[],
    )
    n3 = ClinicalSOAPNote(
        note_id="NOTE-TEST-003",
        patient_identifier="PAT-B",
        status="draft",
        is_ai_generated=True,
        disclaimer="AI draft",
        language_code="en",
        consultation_text="Consultation 3",
        soap_data={
            "subjective": {"chief_complaint": "Headache", "history_of_present_illness": "4d", "reported_symptoms": [], "pertinent_negatives": [], "evidence": []},
            "objective": {"physical_examination": [], "investigations_reviewed": [], "evidence": []},
            "assessment": {"primary_impression": "Tension headache", "differential_diagnoses": [], "chronic_conditions_status": [], "evidence": []},
            "plan": {"diagnostic_workup": [], "proposed_medications": [], "patient_instructions": [], "red_flag_warnings": [], "follow_up": "PRN", "evidence": []},
        },
        unextracted_or_missing=[],
    )
    db_session.add_all([n1, n2, n3])
    db_session.commit()

    # List all notes (ordered by created_at desc)
    resp = client.get("/api/v1/clinical-notes")
    assert resp.status_code == 200
    notes = resp.json()
    assert len(notes) == 3

    # Filter by patient_id
    resp_pat = client.get("/api/v1/clinical-notes?patient_id=PAT-A")
    assert resp_pat.status_code == 200
    assert len(resp_pat.json()) == 2
    assert all(n["patient_id"] == "PAT-A" for n in resp_pat.json())

    # Filter by status
    resp_status = client.get("/api/v1/clinical-notes?status=approved")
    assert resp_status.status_code == 200
    assert len(resp_status.json()) == 1
    assert resp_status.json()[0]["note_id"] == "NOTE-TEST-002"

    # Filter by both patient and status
    resp_both = client.get("/api/v1/clinical-notes?patient_id=PAT-A&status=draft")
    assert resp_both.status_code == 200
    assert len(resp_both.json()) == 1
    assert resp_both.json()[0]["note_id"] == "NOTE-TEST-001"

    # Pagination: skip=1, limit=1
    resp_page = client.get("/api/v1/clinical-notes?skip=1&limit=1")
    assert resp_page.status_code == 200
    assert len(resp_page.json()) == 1

    # Invalid status filter rejects with 400
    resp_invalid = client.get("/api/v1/clinical-notes?status=non_existent_status")
    assert resp_invalid.status_code == 400
    assert "Invalid status filter" in resp_invalid.json()["detail"]


# =========================================================================
# H2.B: DASHBOARD SUMMARY METRICS
# =========================================================================

def test_dashboard_summary_metrics(client, db_session):
    """Tests GET /api/v1/dashboard/summary calculation and schema adherence."""
    baseline_resp = client.get("/api/v1/dashboard/summary")
    assert baseline_resp.status_code == 200
    baseline = baseline_resp.json()

    # 1. Add Patients
    p1 = Patient(
        patient_id="SYN-PAT-D1",
        full_name="Patient One",
        age=45,
        gender="Female",
        preferred_language="English",
        is_active=True,
    )
    p2 = Patient(
        patient_id="SYN-PAT-D2",
        full_name="Patient Two",
        age=60,
        gender="Male",
        preferred_language="Kannada",
        is_active=False,  # Inactive
    )
    db_session.add_all([p1, p2])
    db_session.commit()

    # 2. Add Clinical Notes
    cn1 = ClinicalSOAPNote(
        note_id="NOTE-D1",
        patient_id=p1.id,
        patient_identifier="SYN-PAT-D1",
        status="draft",
        is_ai_generated=True,
        disclaimer="Draft",
        language_code="en",
        consultation_text="Text 1",
        soap_data={
            "subjective": {"chief_complaint": "Joint Pain", "history_of_present_illness": "1w", "reported_symptoms": [], "pertinent_negatives": [], "evidence": []},
            "objective": {"physical_examination": [], "investigations_reviewed": [], "evidence": []},
            "assessment": {"primary_impression": "Arthritis", "differential_diagnoses": [], "chronic_conditions_status": [], "evidence": []},
            "plan": {"diagnostic_workup": [], "proposed_medications": [], "patient_instructions": [], "red_flag_warnings": [], "follow_up": "2w", "evidence": []},
        },
        unextracted_or_missing=[],
    )
    cn2 = ClinicalSOAPNote(
        note_id="NOTE-D2",
        patient_id=p1.id,
        patient_identifier="SYN-PAT-D1",
        status="approved",
        is_ai_generated=True,
        disclaimer="Draft",
        language_code="en",
        consultation_text="Text 2",
        soap_data={
            "subjective": {"chief_complaint": "Fever", "history_of_present_illness": "1d", "reported_symptoms": [], "pertinent_negatives": [], "evidence": []},
            "objective": {"physical_examination": [], "investigations_reviewed": [], "evidence": []},
            "assessment": {"primary_impression": "Viral fever", "differential_diagnoses": [], "chronic_conditions_status": [], "evidence": []},
            "plan": {"diagnostic_workup": [], "proposed_medications": [], "patient_instructions": [], "red_flag_warnings": [], "follow_up": "1w", "evidence": []},
        },
        unextracted_or_missing=[],
    )
    db_session.add_all([cn1, cn2])

    # 3. Add High Severity Allergy & Medication
    al = Allergy(
        patient_id=p1.id,
        substance="Penicillin",
        reaction="Anaphylaxis",
        severity="High",
        verification_status="documented",
    )
    med = Medication(
        medication_id="MED-MET-500",
        normalized_identifier="metformin",
        brand_name="Glycomet 500",
        generic_name="Metformin",
        active_ingredients=["metformin"],
        is_active=True,
    )
    db_session.add_all([al, med])
    db_session.commit()

    pm = PatientMedication(
        patient_id=p1.id,
        medication_id=med.id,
        status="active",
    )
    db_session.add(pm)

    # 4. Add Today Encounter
    enc = Encounter(
        encounter_id="ENC-D1",
        patient_id=p1.id,
        consultation_date=datetime.now(),
        status="completed",
    )
    db_session.add(enc)
    db_session.commit()

    # Call endpoint
    resp = client.get("/api/v1/dashboard/summary")
    assert resp.status_code == 200
    data = resp.json()

    assert data["total_patients"] == baseline["total_patients"] + 1  # Only active patient p1
    assert data["pending_clinical_note_reviews"] == baseline["pending_clinical_note_reviews"] + 1  # cn1 is draft
    # Active alerts: Documented severe/high allergy only (+1). Active medications (+1) are tracked separately.
    assert data["active_alerts"] == baseline["active_alerts"] + 1
    assert data["today_consultations"] == baseline["today_consultations"] + 1
    assert data["breakdown"]["notes_draft"] == baseline["breakdown"]["notes_draft"] + 1
    assert data["breakdown"]["notes_approved"] == baseline["breakdown"]["notes_approved"] + 1
    assert data["breakdown"]["high_severity_allergies"] == baseline["breakdown"]["high_severity_allergies"] + 1
    assert data["breakdown"]["active_prescriptions"] == baseline["breakdown"]["active_prescriptions"] + 1
    assert "total_patients" in data["methodology"]


# =========================================================================
# H2.C: DIAGNOSTIC REPORT UPLOAD & EXTRACTION
# =========================================================================

def test_report_upload_structured_text(client):
    """Tests plain text lab report upload with regex extraction of biomarkers and Rx."""
    sample_lab = (
        "OUTPATIENT DIAGNOSTIC LAB REPORT\n"
        "Patient: Ramesh Kumar\n"
        "HbA1c: 7.8 %\n"
        "Fasting Blood Glucose: 145 mg/dL\n"
        "Serum Creatinine: 1.1 mg/dL\n"
        "Total Cholesterol: 210 mg/dL\n"
        "\n"
        "CURRENT MEDICATIONS / PRESCRIPTIONS:\n"
        "Rx Tab Metformin 500 mg BD for 30 days\n"
        "Rx Tab Atorvastatin 10 mg once daily for 1 month\n"
    )

    file_obj = io.BytesIO(sample_lab.encode("utf-8"))
    resp = client.post(
        "/api/v1/reports/upload",
        files={"file": ("lab_report.txt", file_obj, "text/plain")},
    )
    assert resp.status_code == 200
    data = resp.json()

    assert data["extraction_status"] == "STRUCTURED_EXTRACTED"
    assert data["processing_method"] == "rule_based_regex_text_extraction"
    assert len(data["biomarkers"]) == 4

    # Check HbA1c (7.8 > 5.6 -> HIGH)
    hba1c = next(b for b in data["biomarkers"] if b["name"] == "HbA1c")
    assert hba1c["value"] == "7.8"
    assert hba1c["status"] == "HIGH"
    assert "HbA1c: 7.8 %" in hba1c["evidence"]

    # Check Creatinine (1.1 in [0.6, 1.2] -> NORMAL)
    creat = next(b for b in data["biomarkers"] if b["name"] == "Serum Creatinine")
    assert creat["value"] == "1.1"
    assert creat["status"] == "NORMAL"

    # Check Prescriptions
    assert len(data["prescriptions"]) >= 2
    met = next(p for p in data["prescriptions"] if "Metformin" in p["medication_name"])
    assert met["dosage"] == "500 mg"


def test_report_upload_scanned_pdf_image_routes_to_manual_review(client):
    """Verifies that PDF and image uploads safely engage MANUAL_REVIEW_REQUIRED with zero invented data."""
    dummy_pdf = b"%PDF-1.4\n%Fake PDF binary bytes for test"
    file_obj = io.BytesIO(dummy_pdf)
    resp = client.post(
        "/api/v1/reports/upload",
        files={"file": ("scanned_lab.pdf", file_obj, "application/pdf")},
    )
    assert resp.status_code == 200
    data = resp.json()

    assert data["extraction_status"] == "MANUAL_REVIEW_REQUIRED"
    assert "offline_manual_review_fallback" in data["processing_method"]
    assert data["biomarkers"] == []
    assert data["prescriptions"] == []
    assert any("OCR" in msg for msg in data["unextracted_or_uncertain"])

    # Test Image upload (JPEG)
    dummy_jpg = b"\xFF\xD8\xFF\xE0\x00\x10JFIF"
    file_obj_jpg = io.BytesIO(dummy_jpg)
    resp_jpg = client.post(
        "/api/v1/reports/upload",
        files={"file": ("scan.jpg", file_obj_jpg, "image/jpeg")},
    )
    assert resp_jpg.status_code == 200
    assert resp_jpg.json()["extraction_status"] == "MANUAL_REVIEW_REQUIRED"


def test_report_upload_unsupported_format(client):
    """Verifies that unsupported file extensions or mime types are rejected with 415."""
    dummy_exe = b"MZ\x90\x00\x03\x00\x00\x00"
    file_obj = io.BytesIO(dummy_exe)
    resp = client.post(
        "/api/v1/reports/upload",
        files={"file": ("malware.exe", file_obj, "application/x-msdownload")},
    )
    assert resp.status_code == 415
    assert "Unsupported document format" in resp.json()["detail"]


def test_report_upload_empty_file(client):
    """Verifies that empty (0-byte) files are rejected with 400."""
    empty_file = io.BytesIO(b"")
    resp = client.post(
        "/api/v1/reports/upload",
        files={"file": ("empty.txt", empty_file, "text/plain")},
    )
    assert resp.status_code == 400
    assert "empty" in resp.json()["detail"].lower()


def test_report_upload_size_limit(client):
    """Verifies that files > 5MB are rejected with 413."""
    oversized = io.BytesIO(b"A" * (6 * 1024 * 1024))
    resp = client.post(
        "/api/v1/reports/upload",
        files={"file": ("huge.txt", oversized, "text/plain")},
    )
    assert resp.status_code == 413
    assert "exceeds maximum allowable limit" in resp.json()["detail"]
