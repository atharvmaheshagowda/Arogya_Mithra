import os
import re
import uuid
from typing import List, Tuple
from fastapi import APIRouter, File, HTTPException, UploadFile, status

from app.schemas.report import (
    BiomarkerFinding,
    BiomarkerStatus,
    ExtractedPrescriptionItem,
    ReportExtractionStatus,
    ReportUploadResponse,
)

router = APIRouter(prefix="/reports", tags=["Diagnostic Reports & Documents"])

MAX_FILE_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB
SUPPORTED_TEXT_TYPES = {
    "text/plain",
    "text/csv",
    "text/markdown",
    "application/json",
}
SUPPORTED_IMAGE_PDF_TYPES = {
    "application/pdf",
    "image/jpeg",
    "image/jpg",
    "image/png",
    "image/webp",
}
ALL_SUPPORTED_TYPES = SUPPORTED_TEXT_TYPES | SUPPORTED_IMAGE_PDF_TYPES

REPORT_DISCLAIMER = (
    "DOCUMENT EXTRACTION ASSISTANT. Unverified clinical extraction aid. "
    "All extracted laboratory biomarkers, numerical measurements, and prescriptions must be "
    "independently verified against the original paper or source document by a licensed clinician before clinical use."
)

# Standard clinical biomarker extraction rules with regex patterns
BIOMARKER_PATTERNS = [
    {
        "name": "HbA1c",
        "pattern": r"(?:HbA1c|Glycated\s+Hemoglobin|A1C)\s*[:=\-]?\s*(\d+(?:\.\d+)?)\s*(%?)",
        "unit": "%",
        "normal_min": 4.0,
        "normal_max": 5.6,
    },
    {
        "name": "Fasting Blood Glucose",
        "pattern": r"(?:Fasting\s+(?:Blood\s+)?Glucose|FBS|Fasting\s+Sugar)\s*[:=\-]?\s*(\d+(?:\.\d+)?)\s*(mg/dL|mmol/L)?",
        "unit": "mg/dL",
        "normal_min": 70.0,
        "normal_max": 99.0,
    },
    {
        "name": "Postprandial Blood Glucose",
        "pattern": r"(?:Postprandial\s+(?:Blood\s+)?Glucose|PPBS|Post-Prandial\s+Sugar|PP\s+Glucose)\s*[:=\-]?\s*(\d+(?:\.\d+)?)\s*(mg/dL|mmol/L)?",
        "unit": "mg/dL",
        "normal_min": 70.0,
        "normal_max": 140.0,
    },
    {
        "name": "Serum Creatinine",
        "pattern": r"(?:Serum\s+Creatinine|Creatinine)\s*[:=\-]?\s*(\d+(?:\.\d+)?)\s*(mg/dL|umol/L)?",
        "unit": "mg/dL",
        "normal_min": 0.6,
        "normal_max": 1.2,
    },
    {
        "name": "Total Cholesterol",
        "pattern": r"(?:Total\s+Cholesterol|Cholesterol\s+Total)\s*[:=\-]?\s*(\d+(?:\.\d+)?)\s*(mg/dL)?",
        "unit": "mg/dL",
        "normal_min": 100.0,
        "normal_max": 200.0,
    },
    {
        "name": "Hemoglobin",
        "pattern": r"(?:Hemoglobin|Hb)\s*[:=\-]?\s*(\d+(?:\.\d+)?)\s*(g/dL|gm/dL)?",
        "unit": "g/dL",
        "normal_min": 12.0,
        "normal_max": 17.5,
    },
    {
        "name": "Blood Urea Nitrogen",
        "pattern": r"(?:BUN|Blood\s+Urea\s+Nitrogen|Urea)\s*[:=\-]?\s*(\d+(?:\.\d+)?)\s*(mg/dL)?",
        "unit": "mg/dL",
        "normal_min": 7.0,
        "normal_max": 20.0,
    },
    {
        "name": "TSH (Thyroid Stimulating Hormone)",
        "pattern": r"(?:TSH|Thyroid\s+Stimulating\s+Hormone)\s*[:=\-]?\s*(\d+(?:\.\d+)?)\s*(uIU/mL|mIU/L)?",
        "unit": "uIU/mL",
        "normal_min": 0.4,
        "normal_max": 4.5,
    },
]

PRESCRIPTION_PATTERN = re.compile(
    r"(?:Rx|Tab\.?|Cap\.?|Tablet|Capsule|Syrup|Inj\.?)\s+([A-Za-z0-9\s\-]+?)\s+(\d+\s*(?:mg|mcg|ml|g)?)\s*(?:([0-9\-]+|once daily|twice daily|thrice daily|BD|TDS|OD|PRN))?\s*(?:for\s+([0-9]+\s*(?:days|weeks|months)))?",
    re.IGNORECASE,
)


def _sanitize_filename(filename: str) -> str:
    """Strips directory traversal sequences and special characters."""
    base = os.path.basename(filename)
    sanitized = re.sub(r"[^\w\.\-]", "_", base)
    return sanitized or "uploaded_report"


def _extract_biomarkers_from_text(text: str) -> Tuple[List[BiomarkerFinding], List[str]]:
    findings: List[BiomarkerFinding] = []
    unextracted: List[str] = []

    lines = [line.strip() for line in text.splitlines() if line.strip()]

    # Pattern to check if source line explicitly documents its own reference range
    # e.g., "HbA1c: 7.8 % (Ref: 4.0 - 5.6 %)" or "Normal: 70-99"
    src_ref_pattern = re.compile(
        r"(?:ref(?:erence)?(?:\s*range)?|normal(?:\s*range)?|biological\s*ref)\s*[:=\(]?\s*(\d+(?:\.\d+)?)\s*(?:-|to)\s*(\d+(?:\.\d+)?)\s*([A-Za-z/%]+)?\)?",
        re.IGNORECASE,
    )

    for rule in BIOMARKER_PATTERNS:
        matched = False
        for line in lines:
            m = re.search(rule["pattern"], line, re.IGNORECASE)
            if m:
                matched = True
                val_str = m.group(1)
                unit_str = m.group(2) if len(m.groups()) >= 2 and m.group(2) else rule["unit"]
                
                # Check if the document itself provided a reference range
                src_ref_match = src_ref_pattern.search(line)
                if src_ref_match:
                    ref_min = float(src_ref_match.group(1))
                    ref_max = float(src_ref_match.group(2))
                    ref_unit = src_ref_match.group(3) or unit_str
                    ref_display = f"{ref_min} - {ref_max} {ref_unit} (Source Document Stated)"
                else:
                    ref_min = rule["normal_min"]
                    ref_max = rule["normal_max"]
                    ref_display = f"{ref_min} - {ref_max} {rule['unit']} (Configured Demo Range - Review Required)"

                # Clinical threshold interpretation
                try:
                    val_float = float(val_str)
                    if val_float < ref_min:
                        b_status = BiomarkerStatus.LOW
                    elif val_float > ref_max:
                        b_status = BiomarkerStatus.HIGH
                    else:
                        b_status = BiomarkerStatus.NORMAL
                except ValueError:
                    b_status = BiomarkerStatus.UNCERTAIN

                findings.append(
                    BiomarkerFinding(
                        name=rule["name"],
                        value=val_str,
                        unit=unit_str,
                        reference_range=ref_display,
                        status=b_status,
                        evidence=line,
                    )
                )
                break
        if not matched:
            pass  # Do not invent biomarkers that do not appear

    if not findings:
        unextracted.append("No standard outpatient laboratory biomarkers matched regular expression rules in the provided text.")

    return findings, unextracted


def _extract_prescriptions_from_text(text: str) -> List[ExtractedPrescriptionItem]:
    prescriptions: List[ExtractedPrescriptionItem] = []
    for line in text.splitlines():
        line_clean = line.strip()
        m = PRESCRIPTION_PATTERN.search(line_clean)
        if m:
            med_name = m.group(1).strip()
            dosage = m.group(2).strip() if m.group(2) else None
            freq = m.group(3).strip() if m.group(3) else None
            duration = m.group(4).strip() if m.group(4) else None
            prescriptions.append(
                ExtractedPrescriptionItem(
                    medication_name=med_name,
                    dosage=dosage,
                    frequency=freq,
                    duration=duration,
                    evidence=line_clean,
                )
            )
    return prescriptions


@router.post(
    "/upload",
    response_model=ReportUploadResponse,
    status_code=status.HTTP_200_OK,
    summary="Upload diagnostic report or prescription document",
    description=(
        "Processes multipart file uploads. Validates file size (up to 5MB) and type. "
        "Extracts laboratory biomarkers and prescription items from supported plain-text and structured records. "
        "For scanned documents (PDF / images) where OCR is not installed, explicitly returns MANUAL_REVIEW_REQUIRED "
        "without inventing clinical data or making external API calls."
    ),
)
async def upload_diagnostic_report(file: UploadFile = File(...)):
    # 1. Validate file presence
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No filename provided in upload payload.",
        )

    sanitized_name = _sanitize_filename(file.filename)
    report_id = f"REP-{uuid.uuid4().hex[:8].upper()}"

    # Determine extension and MIME type
    ext = os.path.splitext(sanitized_name)[1].lower()
    content_type = file.content_type or "application/octet-stream"

    # Map extension to mime type if generic
    if content_type == "application/octet-stream":
        if ext in (".txt", ".log"):
            content_type = "text/plain"
        elif ext == ".csv":
            content_type = "text/csv"
        elif ext == ".json":
            content_type = "application/json"
        elif ext == ".pdf":
            content_type = "application/pdf"
        elif ext in (".jpg", ".jpeg"):
            content_type = "image/jpeg"
        elif ext == ".png":
            content_type = "image/png"
        elif ext == ".webp":
            content_type = "image/webp"

    # 2. Check supported types
    if content_type not in ALL_SUPPORTED_TYPES and ext not in (
        ".txt", ".csv", ".json", ".pdf", ".jpg", ".jpeg", ".png", ".webp"
    ):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=(
                f"Unsupported document format '{content_type}' (extension '{ext}'). "
                "Supported formats: Plain Text (.txt, .csv, .json) and Scanned Records (.pdf, .jpg, .png, .webp)."
            ),
        )

    # 3. Read file content safely with size limit
    try:
        content = await file.read()
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to read uploaded file: {str(exc)}",
        )

    file_size = len(content)
    if file_size > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=f"File size ({file_size} bytes) exceeds maximum allowable limit of 5 MB ({MAX_FILE_SIZE_BYTES} bytes).",
        )

    if file_size == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty (0 bytes).",
        )

    # 4. Process based on content type
    # A. Scanned images and binary PDFs: Offline OCR is not installed in the standard environment.
    # Return explicit MANUAL_REVIEW_REQUIRED with zero invented data.
    if content_type in SUPPORTED_IMAGE_PDF_TYPES or ext in (".pdf", ".jpg", ".jpeg", ".png", ".webp"):
        return ReportUploadResponse(
            report_id=report_id,
            filename=sanitized_name,
            content_type=content_type,
            file_size_bytes=file_size,
            extraction_status=ReportExtractionStatus.MANUAL_REVIEW_REQUIRED,
            processing_method="offline_manual_review_fallback (No local OCR engine installed; scanned records routed to physician manual verification queue)",
            biomarkers=[],
            prescriptions=[],
            unextracted_or_uncertain=[
                "Automated OCR extraction is unavailable in offline environment.",
                "Scanned document requires direct visual inspection by clinician.",
                "Zero numerical biomarkers or medications were hallucinated or inferred.",
            ],
            disclaimer=REPORT_DISCLAIMER,
        )

    # B. Text-based files (txt, csv, json)
    try:
        text_content = content.decode("utf-8")
    except UnicodeDecodeError:
        try:
            text_content = content.decode("latin-1")
        except Exception:
            return ReportUploadResponse(
                report_id=report_id,
                filename=sanitized_name,
                content_type=content_type,
                file_size_bytes=file_size,
                extraction_status=ReportExtractionStatus.UNREADABLE,
                processing_method="text_decoder_failure",
                biomarkers=[],
                prescriptions=[],
                unextracted_or_uncertain=[
                    "File could not be decoded as UTF-8 or Latin-1 text.",
                    "Binary corruption or unsupported character encoding encountered.",
                ],
                disclaimer=REPORT_DISCLAIMER,
            )

    biomarkers, unextracted = _extract_biomarkers_from_text(text_content)
    prescriptions = _extract_prescriptions_from_text(text_content)

    extraction_status = (
        ReportExtractionStatus.STRUCTURED_EXTRACTED
        if (biomarkers or prescriptions)
        else ReportExtractionStatus.MANUAL_REVIEW_REQUIRED
    )

    return ReportUploadResponse(
        report_id=report_id,
        filename=sanitized_name,
        content_type=content_type,
        file_size_bytes=file_size,
        extraction_status=extraction_status,
        processing_method="rule_based_regex_text_extraction",
        biomarkers=biomarkers,
        prescriptions=prescriptions,
        unextracted_or_uncertain=unextracted,
        disclaimer=REPORT_DISCLAIMER,
    )
