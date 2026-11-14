from dataclasses import dataclass, asdict, field
from enum import Enum
from typing import List, Optional, Dict, Any

class Polarity(str, Enum):
    PRESENT = "PRESENT"
    ABSENT = "ABSENT"
    UNCERTAIN = "UNCERTAIN"
    UNKNOWN = "UNKNOWN"

class Temporality(str, Enum):
    CURRENT = "CURRENT"
    HISTORICAL = "HISTORICAL"
    FUTURE = "FUTURE"
    UNKNOWN = "UNKNOWN"

class Speaker(str, Enum):
    PATIENT = "PATIENT"
    DOCTOR = "DOCTOR"
    ATTENDANT = "ATTENDANT"
    UNKNOWN = "UNKNOWN"

class AttributionTarget(str, Enum):
    PATIENT = "PATIENT"
    MOTHER = "MOTHER"
    FATHER = "FATHER"
    SPOUSE = "SPOUSE"
    CHILD = "CHILD"
    THIRD_PARTY = "THIRD_PARTY"
    DOCTOR = "DOCTOR"
    UNKNOWN = "UNKNOWN"

class AssertionStatus(str, Enum):
    ACTIVE = "ACTIVE"
    RETRACTED = "RETRACTED"
    SUPERSEDED = "SUPERSEDED"
    CONDITIONAL = "CONDITIONAL"
    UNKNOWN = "UNKNOWN"

class ExtractionMethod(str, Enum):
    EXPLICIT_PARTICLE = "EXPLICIT_PARTICLE"
    MORPHOLOGICAL_FUSION = "MORPHOLOGICAL_FUSION"
    UNCERTAINTY_TRIGGER = "UNCERTAINTY_TRIGGER"
    HISTORICAL_TRIGGER = "HISTORICAL_TRIGGER"
    LEXICAL_TRIGGER = "LEXICAL_TRIGGER"
    COMPOUND_SPLIT = "COMPOUND_SPLIT"
    UNKNOWN = "UNKNOWN"

@dataclass
class ClinicalClaim:
    original_text: str
    evidence_start: int
    evidence_end: int
    normalized_concept: Optional[str] = None
    polarity: Polarity = Polarity.UNKNOWN
    temporality: Temporality = Temporality.UNKNOWN
    duration_text: Optional[str] = None
    duration_normalized: Optional[str] = None
    language: str = "unknown"
    speaker: Speaker = Speaker.UNKNOWN
    attribution_target: AttributionTarget = AttributionTarget.PATIENT
    assertion_status: AssertionStatus = AssertionStatus.ACTIVE
    resolved_status: bool = False
    source_clause: Optional[str] = None
    extraction_method: ExtractionMethod = ExtractionMethod.UNKNOWN
    ambiguity_codes: List[str] = field(default_factory=list)
    review_required: bool = False
    review_reason: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["polarity"] = self.polarity.value
        d["temporality"] = self.temporality.value
        d["speaker"] = self.speaker.value
        d["attribution_target"] = self.attribution_target.value
        d["assertion_status"] = self.assertion_status.value
        d["extraction_method"] = self.extraction_method.value
        return d

@dataclass
class PreParserResult:
    raw_transcript: str
    claims: List[ClinicalClaim] = field(default_factory=list)
    unparsed_segments: List[str] = field(default_factory=list)
    has_ambiguities: bool = False
    review_required: bool = False
    review_reason: Optional[str] = None
    ambiguity_codes: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "raw_transcript": self.raw_transcript,
            "claims": [c.to_dict() for c in self.claims],
            "unparsed_segments": self.unparsed_segments,
            "has_ambiguities": self.has_ambiguities,
            "review_required": self.review_required,
            "review_reason": self.review_reason,
            "ambiguity_codes": self.ambiguity_codes,
            "total_claims": len(self.claims)
        }

