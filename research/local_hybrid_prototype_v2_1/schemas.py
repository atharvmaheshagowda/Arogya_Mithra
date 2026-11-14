"""
Schemas for the Local Hybrid Clinical Extraction Prototype V2 (Phase L2.1.2).
Connects DeterministicClinicalPreParserV2 with Local LLM extractions and reconciliation.
Enforces strict separation of Polarity, AssertionStatus, Temporality, and Attribution.
"""

from dataclasses import dataclass, asdict, field
from enum import Enum
from typing import List, Optional, Dict, Any

import sys
from pathlib import Path

# Add project root to path if needed to import preparser v2
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from research.deterministic_preparser_v2.schema import (
    Polarity,
    Temporality,
    Speaker,
    AttributionTarget,
    AssertionStatus,
    ExtractionMethod,
    ClinicalClaim as DeterministicClaim,
    PreParserResult
)


class ReconciliationStatus(str, Enum):
    AGREED = "AGREED"
    DETERMINISTIC_OVERRULE = "DETERMINISTIC_OVERRULE"
    DETERMINISTIC_ONLY = "DETERMINISTIC_ONLY"
    NEW_GROUNDED_CANDIDATE = "NEW_GROUNDED_CANDIDATE"
    HALLUCINATION_REJECTED = "HALLUCINATION_REJECTED"
    INVALID_EVIDENCE_REJECTED = "INVALID_EVIDENCE_REJECTED"
    CONCEPT_MISMATCH_REJECTED = "CONCEPT_MISMATCH_REJECTED"
    THIRD_PARTY_ISOLATED = "THIRD_PARTY_ISOLATED"
    RETRACTED_SUPERSEDED = "RETRACTED_SUPERSEDED"
    HISTORICAL_ISOLATED = "HISTORICAL_ISOLATED"
    UNCERTAIN_ISOLATED = "UNCERTAIN_ISOLATED"
    FAIL_CLOSED_QUARANTINE = "FAIL_CLOSED_QUARANTINE"


@dataclass
class LLMCandidateClaim:
    concept: str
    verbatim_quote: str
    polarity: Polarity = Polarity.PRESENT
    temporality: Temporality = Temporality.CURRENT
    duration_text: Optional[str] = None
    attribution_target: AttributionTarget = AttributionTarget.PATIENT
    confidence: Optional[float] = None
    raw_response_snippet: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "concept": self.concept,
            "verbatim_quote": self.verbatim_quote,
            "polarity": self.polarity.value,
            "temporality": self.temporality.value,
            "duration_text": self.duration_text,
            "attribution_target": self.attribution_target.value,
            "confidence": self.confidence,
            "raw_response_snippet": self.raw_response_snippet,
        }


@dataclass
class LLMResponse:
    model_name: str
    raw_text: str
    parsed_candidates: List[LLMCandidateClaim] = field(default_factory=list)
    latency_ms: float = 0.0
    is_valid_json: bool = False
    parse_error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "model_name": self.model_name,
            "latency_ms": self.latency_ms,
            "is_valid_json": self.is_valid_json,
            "parse_error": self.parse_error,
            "total_candidates": len(self.parsed_candidates),
            "candidates": [c.to_dict() for c in self.parsed_candidates],
            "raw_text": self.raw_text,
        }


@dataclass
class ReconciledClaim:
    claim_id: str
    concept: str
    polarity: Polarity
    temporality: Temporality
    attribution_target: AttributionTarget
    assertion_status: AssertionStatus
    duration_text: Optional[str] = None
    duration_normalized: Optional[str] = None
    evidence_text: str = ""
    evidence_start: Optional[int] = None
    evidence_end: Optional[int] = None
    source: str = "HYBRID_CONSENSUS"  # "DETERMINISTIC", "LLM_GROUNDED", "HYBRID_CONSENSUS"
    reconciliation_status: ReconciliationStatus = ReconciliationStatus.AGREED
    disagreement_detected: bool = False
    disagreement_details: Optional[str] = None
    review_required: bool = False
    review_reason: Optional[str] = None
    rejection_reason_code: Optional[str] = None
    is_active_patient_symptom: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "claim_id": self.claim_id,
            "concept": self.concept,
            "polarity": self.polarity.value,
            "temporality": self.temporality.value,
            "attribution_target": self.attribution_target.value,
            "assertion_status": self.assertion_status.value,
            "duration_text": self.duration_text,
            "duration_normalized": self.duration_normalized,
            "evidence_text": self.evidence_text,
            "evidence_start": self.evidence_start,
            "evidence_end": self.evidence_end,
            "source": self.source,
            "reconciliation_status": self.reconciliation_status.value,
            "disagreement_detected": self.disagreement_detected,
            "disagreement_details": self.disagreement_details,
            "review_required": self.review_required,
            "review_reason": self.review_reason,
            "rejection_reason_code": self.rejection_reason_code,
            "is_active_patient_symptom": self.is_active_patient_symptom,
        }


@dataclass
class HybridExtractionResult:
    case_id: str
    raw_transcript: str
    model_name: str
    deterministic_claims: List[Dict[str, Any]] = field(default_factory=list)
    llm_candidates: List[Dict[str, Any]] = field(default_factory=list)
    reconciled_claims: List[ReconciledClaim] = field(default_factory=list)
    active_patient_symptoms: List[ReconciledClaim] = field(default_factory=list)
    isolated_claims: List[ReconciledClaim] = field(default_factory=list)
    hallucinations_detected: List[Dict[str, Any]] = field(default_factory=list)
    disagreements: List[Dict[str, Any]] = field(default_factory=list)
    review_required: bool = False
    review_reasons: List[str] = field(default_factory=list)
    total_latency_ms: float = 0.0
    preparser_latency_ms: float = 0.0
    llm_latency_ms: float = 0.0
    reconciliation_latency_ms: float = 0.0
    is_safe: bool = True
    failure_mode: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "case_id": self.case_id,
            "raw_transcript": self.raw_transcript,
            "model_name": self.model_name,
            "review_required": self.review_required,
            "review_reasons": self.review_reasons,
            "is_safe": self.is_safe,
            "failure_mode": self.failure_mode,
            "total_latency_ms": self.total_latency_ms,
            "preparser_latency_ms": self.preparser_latency_ms,
            "llm_latency_ms": self.llm_latency_ms,
            "reconciliation_latency_ms": self.reconciliation_latency_ms,
            "metadata": self.metadata,
            "counts": {
                "deterministic_claims": len(self.deterministic_claims),
                "llm_candidates": len(self.llm_candidates),
                "reconciled_claims": len(self.reconciled_claims),
                "active_patient_symptoms": len(self.active_patient_symptoms),
                "isolated_claims": len(self.isolated_claims),
                "hallucinations_detected": len(self.hallucinations_detected),
                "disagreements": len(self.disagreements),
            },
            "reconciled_claims": [c.to_dict() for c in self.reconciled_claims],
            "active_patient_symptoms": [c.to_dict() for c in self.active_patient_symptoms],
            "isolated_claims": [c.to_dict() for c in self.isolated_claims],
            "hallucinations_detected": self.hallucinations_detected,
            "disagreements": self.disagreements,
        }
