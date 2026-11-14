from datetime import datetime
from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field


class ReportExtractionStatus(str, Enum):
    STRUCTURED_EXTRACTED = "STRUCTURED_EXTRACTED"
    MANUAL_REVIEW_REQUIRED = "MANUAL_REVIEW_REQUIRED"
    UNREADABLE = "UNREADABLE"


class BiomarkerStatus(str, Enum):
    NORMAL = "NORMAL"
    HIGH = "HIGH"
    LOW = "LOW"
    UNCERTAIN = "UNCERTAIN"
    MANUAL_REVIEW = "MANUAL_REVIEW"


class BiomarkerFinding(BaseModel):
    name: str = Field(..., description="Biomarker or lab test name (e.g., HbA1c, Fasting Blood Glucose, Serum Creatinine)")
    value: str = Field(..., description="Extracted numerical or qualitative test result")
    unit: Optional[str] = Field(default=None, description="Reported measurement unit (e.g., mg/dL, %, U/L)")
    reference_range: Optional[str] = Field(default=None, description="Reference normal range if present in source text")
    status: BiomarkerStatus = Field(default=BiomarkerStatus.UNCERTAIN, description="Flag indicating interpretation relative to standard thresholds")
    evidence: str = Field(..., description="Verbatim or near-verbatim quote from the report text providing provenance")


class ExtractedPrescriptionItem(BaseModel):
    medication_name: str = Field(..., description="Prescribed medication name")
    dosage: Optional[str] = Field(default=None, description="Dosage and strength (e.g., 500mg)")
    frequency: Optional[str] = Field(default=None, description="Administration frequency (e.g., once daily, BD, TDS)")
    duration: Optional[str] = Field(default=None, description="Prescribed duration (e.g., 5 days, 1 month)")
    instructions: Optional[str] = Field(default=None, description="Administration instructions (e.g., after meals, with water)")
    evidence: str = Field(..., description="Source evidence line from document")


class ReportUploadResponse(BaseModel):
    report_id: str = Field(..., description="Unique report tracking identifier")
    filename: str = Field(..., description="Sanitized original filename")
    content_type: str = Field(..., description="Detected or declared MIME content type")
    file_size_bytes: int = Field(..., description="File size in bytes")
    extraction_status: ReportExtractionStatus = Field(
        ...,
        description="Overall extraction status: STRUCTURED_EXTRACTED, MANUAL_REVIEW_REQUIRED, or UNREADABLE",
    )
    processing_method: str = Field(
        ...,
        description="Explicit description of the extraction pipeline utilized (e.g. rule-based regex text parsing vs manual-review fallback)",
    )
    biomarkers: List[BiomarkerFinding] = Field(
        default_factory=list,
        description="Structured biomarker values with source evidence",
    )
    prescriptions: List[ExtractedPrescriptionItem] = Field(
        default_factory=list,
        description="Prescribed medications extracted with evidence",
    )
    unextracted_or_uncertain: List[str] = Field(
        default_factory=list,
        description="Explicit record of missing, uncertain, or unparsed sections",
    )
    disclaimer: str = Field(
        ...,
        description="Mandatory disclaimer stating extraction is an unverified clinical aid requiring physician verification",
    )
    timestamp: datetime = Field(
        default_factory=datetime.now,
        description="Extraction processing timestamp",
    )

