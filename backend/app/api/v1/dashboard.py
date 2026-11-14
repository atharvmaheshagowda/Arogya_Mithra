from datetime import date, datetime, time
from typing import Dict
from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.allergy import Allergy
from app.models.clinical_note import ClinicalSOAPNote
from app.models.encounter import Encounter
from app.models.patient import Patient
from app.models.patient_medication import PatientMedication
from app.schemas.clinical_note import ClinicalNoteStatus
from app.schemas.dashboard import DashboardMetricsResponse

router = APIRouter(prefix="/dashboard", tags=["Clinic Dashboard & Analytics"])


@router.get(
    "/summary",
    response_model=DashboardMetricsResponse,
    summary="Get OPD clinic summary metrics",
    description=(
        "Aggregates live operational and clinical metrics directly from existing database records: "
        "total registered patients, pending SOAP drafts awaiting review, verified active alerts, "
        "and today's consultations."
    ),
)
def get_dashboard_summary(db: Session = Depends(get_db)):
    # 1. Total registered patients (is_active == True)
    total_patients = db.execute(
        select(func.count(Patient.id)).where(Patient.is_active.is_(True))
    ).scalar_one()

    # 2. Pending clinical note reviews (status == ClinicalNoteStatus.DRAFT.value)
    pending_notes = db.execute(
        select(func.count(ClinicalSOAPNote.id)).where(
            ClinicalSOAPNote.status == ClinicalNoteStatus.DRAFT.value
        )
    ).scalar_one()

    # Granular notes breakdown
    note_status_counts = dict(
        db.execute(
            select(ClinicalSOAPNote.status, func.count(ClinicalSOAPNote.id)).group_by(
                ClinicalSOAPNote.status
            )
        ).all()
    )

    # 3. Active alerts: Documented severe/high hypersensitivity allergies only
    # Active medications are regular therapies and must NOT be counted as safety alerts.
    high_sev_allergies = db.execute(
        select(func.count(Allergy.id)).where(
            func.lower(Allergy.severity).in_(["high", "severe", "life-threatening", "critical"])
        )
    ).scalar_one()

    active_medications = db.execute(
        select(func.count(PatientMedication.id)).where(
            PatientMedication.status == "active"
        )
    ).scalar_one()

    # Genuine safety alerts supported by database
    active_alerts = high_sev_allergies

    # 4. Today's consultations / encounters
    today_start = datetime.combine(date.today(), time.min)
    today_end = datetime.combine(date.today(), time.max)
    today_consultations = db.execute(
        select(func.count(Encounter.id)).where(
            Encounter.consultation_date >= today_start,
            Encounter.consultation_date <= today_end,
        )
    ).scalar_one()

    # Total encounters count for fallback / context
    total_encounters = db.execute(select(func.count(Encounter.id))).scalar_one()

    breakdown = {
        "notes_draft": note_status_counts.get(ClinicalNoteStatus.DRAFT.value, 0),
        "notes_approved": note_status_counts.get(ClinicalNoteStatus.APPROVED.value, 0),
        "notes_reviewed_with_edits": note_status_counts.get(
            ClinicalNoteStatus.REVIEWED_WITH_EDITS.value, 0
        ),
        "notes_rejected": note_status_counts.get(ClinicalNoteStatus.REJECTED.value, 0),
        "high_severity_allergies": high_sev_allergies,
        "active_prescriptions": active_medications,
        "today_consultations": today_consultations,
        "total_encounters_all_time": total_encounters,
    }

    methodology = {
        "total_patients": "COUNT(patients.id) WHERE is_active = True",
        "pending_clinical_note_reviews": "COUNT(clinical_soap_notes.id) WHERE status = 'draft'",
        "active_alerts": "Documented high/severe allergies in SQLite (active medications excluded per safety policy)",
        "today_consultations": "COUNT(encounters.id) WHERE consultation_date BETWEEN today 00:00:00 and 23:59:59",
    }

    return DashboardMetricsResponse(
        total_patients=total_patients,
        pending_clinical_note_reviews=pending_notes,
        active_alerts=active_alerts,
        today_consultations=today_consultations,
        breakdown=breakdown,
        as_of=datetime.now(),
        methodology=methodology,
    )

