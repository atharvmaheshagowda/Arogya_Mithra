from datetime import datetime
from typing import Dict
from pydantic import BaseModel, Field


class DashboardMetricsResponse(BaseModel):
    total_patients: int = Field(..., description="Total count of active registered patients")
    pending_clinical_note_reviews: int = Field(
        ...,
        description="Number of clinical SOAP notes in 'draft' status awaiting physician review",
    )
    active_alerts: int = Field(
        ...,
        description="Count of active safety signals: severe allergies and active medications requiring caution",
    )
    today_consultations: int = Field(
        ...,
        description="Encounters scheduled or conducted on the current calendar day",
    )
    breakdown: Dict[str, int] = Field(
        default_factory=dict,
        description="Granular metric breakdowns: notes by status, high severity allergies, active prescriptions",
    )
    as_of: datetime = Field(
        ...,
        description="Timestamp when the dashboard summary was generated",
    )
    methodology: Dict[str, str] = Field(
        default_factory=dict,
        description="Explicit documentation of how each metric was computed from SQLite models",
    )

