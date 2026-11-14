from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.clinical_note import ClinicalSOAPNote
from app.schemas.clinical_note import (
    ClinicalSOAPNoteResponse,
    NoteReviewRequest,
    SOAPGenerateRequest,
    SOAPPayload,
)
from app.services.soap_service import default_soap_service

router = APIRouter(prefix="/clinical-notes", tags=["Clinical SOAP Notes & Documentation"])


def _format_note_response(note: ClinicalSOAPNote) -> ClinicalSOAPNoteResponse:
    soap = SOAPPayload.model_validate(note.soap_data)
    edited_soap = SOAPPayload.model_validate(note.edited_soap_data) if note.edited_soap_data else None
    active_safety = edited_soap.medication_safety if edited_soap is not None else soap.medication_safety
    active_metadata = (
        edited_soap.extraction_metadata
        if (edited_soap is not None and edited_soap.extraction_metadata is not None)
        else soap.extraction_metadata
    )
    return ClinicalSOAPNoteResponse(
        id=note.id,
        note_id=note.note_id,
        status=note.status,
        is_ai_generated=note.is_ai_generated,
        disclaimer=note.disclaimer,
        patient_id=note.patient_identifier,
        encounter_id=note.encounter_identifier,
        language_code=note.language_code,
        consultation_text=note.consultation_text,
        soap=soap,
        unextracted_or_missing=note.unextracted_or_missing or [],
        confidence_notes=note.confidence_notes,
        created_at=note.created_at,
        reviewed_at=note.reviewed_at,
        reviewing_doctor=note.reviewing_doctor,
        doctor_comments=note.doctor_comments,
        edited_soap=edited_soap,
        patient_context=soap.patient_context,
        medication_safety=active_safety,
        extraction_metadata=active_metadata,
    )


@router.post(
    "/generate",
    response_model=ClinicalSOAPNoteResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Generate a clinical SOAP note draft",
    description=(
        "Parses consultation text and optional encounter/patient context into a structured SOAP draft. "
        "Preserves patient negations and diagnostic uncertainty. "
        "Generated notes are unverified DRAFTS requiring physician review before being authoritative. "
        "NOTE: The current deterministic offline adapter processes English and Latin-script transliterations. "
        "Native Indic script (Kannada / Devanagari) comprehension is explicitly reserved for the upcoming LLM adapter."
    ),
)
def generate_clinical_note(
    request: SOAPGenerateRequest,
    db: Session = Depends(get_db),
):
    note = default_soap_service.generate_draft(db, request)
    return _format_note_response(note)


@router.get(
    "",
    response_model=list[ClinicalSOAPNoteResponse],
    summary="List clinical SOAP notes",
    description=(
        "Retrieves a paginated list of clinical SOAP notes. "
        "Allows optional filtering by patient identifier and clinical note status."
    ),
)
def list_clinical_notes(
    skip: int = Query(0, ge=0, description="Records to skip for pagination"),
    limit: int = Query(20, ge=1, le=100, description="Max records to return (up to 100)"),
    patient_id: Optional[str] = Query(None, description="Filter by patient identifier"),
    status: Optional[str] = Query(None, description="Filter by note status (draft, reviewed_with_edits, approved, rejected)"),
    db: Session = Depends(get_db),
):
    notes = default_soap_service.list_notes(
        db=db,
        skip=skip,
        limit=limit,
        patient_identifier=patient_id,
        status_filter=status,
    )
    return [_format_note_response(note) for note in notes]


@router.get(
    "/{note_id}",
    response_model=ClinicalSOAPNoteResponse,
    summary="Retrieve a clinical SOAP note by ID",
    description="Fetches an existing clinical SOAP note draft or approved record.",
)
def get_clinical_note(
    note_id: str,
    db: Session = Depends(get_db),
):
    note = default_soap_service.get_by_note_id(db, note_id)
    return _format_note_response(note)


@router.patch(
    "/{note_id}/review",
    response_model=ClinicalSOAPNoteResponse,
    summary="Physician review and sign-off on clinical SOAP note",
    description=(
        "Enables a clinician to review, amend, approve, or reject a generated SOAP note draft. "
        "Enforces status transition rules and preserves both original draft and clinician edits."
    ),
)
def review_clinical_note(
    note_id: str,
    review_req: NoteReviewRequest,
    db: Session = Depends(get_db),
):
    note = default_soap_service.review_note(db, note_id, review_req)
    return _format_note_response(note)

