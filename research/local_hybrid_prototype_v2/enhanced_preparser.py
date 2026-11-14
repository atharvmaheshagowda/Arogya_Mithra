"""
Enhanced PreParser for Local Hybrid Clinical Extraction Prototype V2 (Phase L2.1.2).
Wraps DeterministicClinicalPreParserV2 without modifying research/deterministic_preparser_v2/.
Implements:
- Remediation 3: Unicode & whitespace-tolerant Kannada kinship attribution.
- Remediation 4: Kanglish and multilingual uncertainty triggers (irabahudu ansuthe, lagta hai, etc.).
- Remediation 5 & 6: Backward self-correction and explicit separation of UNCERTAIN and RETRACTED.
"""

import re
import unicodedata
from typing import List, Optional, Tuple, Dict, Any

from research.deterministic_preparser_v2.preparser import DeterministicClinicalPreParserV2
from research.deterministic_preparser_v2.schema import (
    Polarity,
    Temporality,
    AttributionTarget,
    AssertionStatus,
    ClinicalClaim as DeterministicClaim,
    PreParserResult,
)


# Kinship regex patterns with whitespace and dative suffix tolerance
KINSHIP_REGEX_PATTERNS: List[Tuple[re.Pattern, AttributionTarget]] = [
    # Mother
    (re.compile(r"\b(?:namma\s+)?amma\s*(?:ge|nige)?\b", re.IGNORECASE), AttributionTarget.MOTHER),
    (re.compile(r"\b(?:namma\s+)?thaayi\s*(?:ge|nige)?\b", re.IGNORECASE), AttributionTarget.MOTHER),
    (re.compile(r"\b(?:ಅಮ್ಮ|ತಾಯಿ)\s*(?:ಗೆ|ನಿಗೆ)?\b"), AttributionTarget.MOTHER),
    (re.compile(r"\b(?:meri\s+)?(?:mummy|maa|mataji)\s*(?:ko)?\b", re.IGNORECASE), AttributionTarget.MOTHER),
    (re.compile(r"\b(?:my\s+)?(?:mother|mom|mummy)\b", re.IGNORECASE), AttributionTarget.MOTHER),

    # Father
    (re.compile(r"\b(?:namma\s+)?appa\s*(?:ge|nige)?\b", re.IGNORECASE), AttributionTarget.FATHER),
    (re.compile(r"\b(?:namma\s+)?thande\s*(?:ge|nige)?\b", re.IGNORECASE), AttributionTarget.FATHER),
    (re.compile(r"\b(?:ಅಪ್ಪ|ತಂದೆ)\s*(?:ಗೆ|ನಿಗೆ)?\b"), AttributionTarget.FATHER),
    (re.compile(r"\b(?:mere\s+)?(?:papa|pitaji|baap)\s*(?:ko)?\b", re.IGNORECASE), AttributionTarget.FATHER),
    (re.compile(r"\b(?:my\s+)?(?:father|dad|papa)\b", re.IGNORECASE), AttributionTarget.FATHER),

    # Spouse
    (re.compile(r"\b(?:husband|wife|spouse|hendathi|ganda|pathi|patni)\b", re.IGNORECASE), AttributionTarget.SPOUSE),

    # Child
    (re.compile(r"\b(?:son|daughter|child|kid|maga|magalu|bachha|bachhi|beta|beti)\b", re.IGNORECASE), AttributionTarget.CHILD),
]

PATIENT_RESET_PATTERNS = [
    re.compile(r"\b(?:nanage|namage|ನನಗೆ|ನಮಗೆ)\b", re.IGNORECASE),
    re.compile(r"\b(?:mujhe|mera|humein|मुझे|हमे)\b", re.IGNORECASE),
    re.compile(r"\b(?:i\s+have|i\s+am|i\s+only|patient|my)\b", re.IGNORECASE),
]

# Multilingual uncertainty patterns
UNCERTAINTY_PATTERNS: List[re.Pattern] = [
    # Kanglish
    re.compile(r"\b(?:irabahudu|ansuthe|ansuththe|kanuthe|kanutte)\b", re.IGNORECASE),
    re.compile(r"\b(?:doubt\s+ide|maybe\s+ide|ide\s+ansuthe)\b", re.IGNORECASE),
    re.compile(r"\b(?:gothilla|gottilla)\b", re.IGNORECASE),
    # Native Kannada
    re.compile(r"\b(?:ಇರಬಹುದು|ಅನಿಸುತ್ತೆ|ಅನಿಸುತ್ತದೆ|ಕಾಣುತ್ತೆ|ಗೊತ್ತಿಲ್ಲ|ಸಂಶಯ)\b"),
    # Hinglish
    re.compile(r"\b(?:lagta\s+hai|shayad|ho\s+sakta\s+hai|doubt\s+hai|lag\s+raha\s+hai)\b", re.IGNORECASE),
    # Native Hindi
    re.compile(r"\b(?:लगता\s+है|शायद|हो\s+सकता\s+है|संदेह)\b"),
    # English
    re.compile(r"\b(?:not\s+sure\s+if|maybe|could\s+be|might\s+be|doubt\s+if|wondering\s+if)\b", re.IGNORECASE),
]

# Backward self-correction triggers
RETRACTION_TRIGGERS: List[re.Pattern] = [
    re.compile(r"\b(?:actually\s+no|actually\s+not|wait\s+no|sorry\s+no)\b", re.IGNORECASE),
    re.compile(r"\b(?:actually\s+illa|illa\s+alla|alla\s+alla)\b", re.IGNORECASE),
    re.compile(r"\b(?:actually\s+nahi|nahi\s+nahi)\b", re.IGNORECASE),
    re.compile(r"\b(?:thermometer\s+(?:is\s+)?normal|thermometer\s+says\s+normal)\b", re.IGNORECASE),
    re.compile(r"\b(?:not\s+there\s+now|gone\s+now)\b", re.IGNORECASE),
]


def normalize_transcript_text(text: str) -> str:
    """Normalizes Unicode non-breaking spaces and zero-width spaces to regular space."""
    # Replace non-breaking space and other unicode space variations
    cleaned = text.replace("\u00a0", " ").replace("\u200b", "").replace("\u202f", " ")
    return cleaned


class EnhancedDeterministicPreParser:
    def __init__(self):
        self.base_preparser = DeterministicClinicalPreParserV2()

    def parse(self, raw_transcript: str) -> PreParserResult:
        normalized_transcript = normalize_transcript_text(raw_transcript)
        base_result: PreParserResult = self.base_preparser.parse(normalized_transcript)

        enhanced_claims: List[DeterministicClaim] = []
        for claim in base_result.claims:
            enhanced_claims.append(claim)

        # Apply enhancements on claims
        self._apply_kinship_attribution(normalized_transcript, enhanced_claims)
        self._apply_uncertainty_scoping(normalized_transcript, enhanced_claims)
        self._apply_backward_self_correction(normalized_transcript, enhanced_claims)

        # Check if review required
        review_required = base_result.review_required
        review_reasons = []
        if base_result.review_reason:
            review_reasons.append(base_result.review_reason)

        for c in enhanced_claims:
            if c.review_required and c.review_reason and c.review_reason not in review_reasons:
                review_required = True
                review_reasons.append(c.review_reason)
            if c.polarity == Polarity.UNCERTAIN:
                review_required = True
                if "Uncertain claim requires clinician confirmation" not in review_reasons:
                    review_reasons.append("Uncertain claim requires clinician confirmation")
            if c.attribution_target != AttributionTarget.PATIENT:
                # Third party symptoms require review
                review_required = True
                reason = f"Third-party attribution ({c.attribution_target.value}) requires confirmation"
                if reason not in review_reasons:
                    review_reasons.append(reason)
            if c.assertion_status == AssertionStatus.RETRACTED:
                review_required = True
                reason = f"Retracted symptom ({c.normalized_concept}) requires physician review"
                if reason not in review_reasons:
                    review_reasons.append(reason)

        return PreParserResult(
            raw_transcript=raw_transcript,
            claims=enhanced_claims,
            unparsed_segments=base_result.unparsed_segments,
            has_ambiguities=base_result.has_ambiguities or len(review_reasons) > 0,
            review_required=review_required,
            review_reason="; ".join(review_reasons) if review_reasons else None,
            ambiguity_codes=base_result.ambiguity_codes,
        )

    def _apply_kinship_attribution(self, text: str, claims: List[DeterministicClaim]) -> None:
        """Applies whitespace and suffix-tolerant kinship attribution across clauses."""
        # Find all kinship mentions with start and end offsets
        kinship_spans = []
        for pattern, target in KINSHIP_REGEX_PATTERNS:
            for m in pattern.finditer(text):
                kinship_spans.append((m.start(), m.end(), target))

        # Find patient reset positions (e.g. "nanage", "mujhe", "I have")
        patient_resets = []
        for pattern in PATIENT_RESET_PATTERNS:
            for m in pattern.finditer(text):
                patient_resets.append((m.start(), m.end()))

        # Sort spans
        kinship_spans.sort(key=lambda x: x[0])
        patient_resets.sort(key=lambda x: x[0])

        for claim in claims:
            c_start = claim.evidence_start
            # Find closest preceding kinship span before this claim
            preceding_kinship = None
            for k_start, k_end, k_target in kinship_spans:
                if k_start < c_start:
                    preceding_kinship = (k_start, k_end, k_target)

            if preceding_kinship:
                k_start, k_end, k_target = preceding_kinship
                # Check if a patient reset intervened between kinship and claim
                reset_intervened = False
                for r_start, r_end in patient_resets:
                    if k_end <= r_start < c_start:
                        reset_intervened = True
                        break

                if not reset_intervened:
                    # Claim belongs to kinship target!
                    claim.attribution_target = k_target
                    claim.review_required = True
                    claim.review_reason = f"Attributed to {k_target.value} based on preceding kinship marker"

    def _apply_uncertainty_scoping(self, text: str, claims: List[DeterministicClaim]) -> None:
        """Detects Kanglish/multilingual uncertainty particles near claims."""
        uncertainty_spans = []
        for pat in UNCERTAINTY_PATTERNS:
            for m in pat.finditer(text):
                uncertainty_spans.append((m.start(), m.end(), m.group(0)))

        for claim in claims:
            # Check window within 60 characters before or after claim evidence
            win_start = max(0, claim.evidence_start - 60)
            win_end = min(len(text), claim.evidence_end + 60)
            target_span = text[win_start:win_end]

            for u_start, u_end, u_word in uncertainty_spans:
                if win_start <= u_start <= win_end:
                    # Uncertainty applies to this claim!
                    claim.polarity = Polarity.UNCERTAIN
                    claim.review_required = True
                    claim.review_reason = f"Uncertainty trigger '{u_word}' detected near symptom"
                    break

    def _apply_backward_self_correction(self, text: str, claims: List[DeterministicClaim]) -> None:
        """Detects retraction triggers and retracts the targeted preceding claim."""
        retraction_spans = []
        for pat in RETRACTION_TRIGGERS:
            for m in pat.finditer(text):
                retraction_spans.append((m.start(), m.end(), m.group(0)))

        if not retraction_spans:
            return

        for r_start, r_end, r_phrase in retraction_spans:
            # Look for claims preceding this retraction within 80 characters
            preceding_claims = [c for c in claims if c.evidence_end <= r_end and (r_start - c.evidence_end) < 80]
            # Also check if the retraction clause itself mentions the retracted symptom name
            # e.g., "actually no, fever is not there now" -> mentions 'fever'
            retraction_clause_text = text[r_start:min(len(text), r_end + 50)].lower()

            for prec in preceding_claims:
                concept_name = (prec.normalized_concept or prec.original_text).lower()
                if concept_name in retraction_clause_text or (r_start - prec.evidence_end) < 30:
                    # Retract this preceding assertion!
                    prec.assertion_status = AssertionStatus.RETRACTED
                    prec.review_required = True
                    prec.review_reason = f"Retracted by subsequent correction '{r_phrase}'"

