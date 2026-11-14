"""
Enhanced PreParser for Local Hybrid Clinical Extraction Prototype V2.1 (Phase L2.1.4).
Wraps DeterministicClinicalPreParserV2 without modifying research/deterministic_preparser_v2/.

Remediations in V2.1:
- Fix 2: 1-to-1 character length normalization (replaces \u00a0, \u200b, \u202f with single space ' ')
         guaranteeing exact character offset integrity with the original transcript.
- Fix 3: Targeted self-correction scoping. Removes blanket distance fallback. Retracts only
         explicitly named target concepts. Ambiguous targets are marked REVIEW_REQUIRED without blind retraction.
- Kinship attribution with dative suffix tolerance and subsequent clause reset.
- Multilingual and Kanglish uncertainty triggers.
"""

import re
import unicodedata
from typing import List, Optional, Tuple, Dict, Any, Set

from research.deterministic_preparser_v2.preparser import DeterministicClinicalPreParserV2
from research.deterministic_preparser_v2.schema import (
    Polarity,
    Temporality,
    AttributionTarget,
    AssertionStatus,
    ClinicalClaim as DeterministicClaim,
    PreParserResult,
)
from research.local_hybrid_prototype_v2_1.semantic_validator import (
    CONCEPT_EVIDENCE_MAP,
    normalize_string,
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


def normalize_concept_name(concept: str) -> str:
    cleaned = concept.strip().lower().replace("_", " ")
    for canonical in CONCEPT_EVIDENCE_MAP.keys():
        if cleaned == canonical or canonical in cleaned:
            return canonical
    return cleaned


def normalize_transcript_text(text: str) -> str:
    """
    Fix 2: Strict 1-to-1 character length normalization.
    Replaces non-breaking spaces (\u00a0), zero-width spaces (\u200b),
    and narrow non-breaking spaces (\u202f) with a single regular space ' '.
    Never deletes characters, ensuring len(cleaned) == len(text) exactly.
    """
    if not text:
        return ""
    # Each replacement is exactly 1 character for 1 character
    cleaned = text.replace("\u00a0", " ").replace("\u200b", " ").replace("\u202f", " ")
    return cleaned


class EnhancedDeterministicPreParser:
    def __init__(self):
        self.base_preparser = DeterministicClinicalPreParserV2()

    def parse(self, raw_transcript: str) -> PreParserResult:
        if not raw_transcript:
            return PreParserResult(raw_transcript="")

        # Fix 2: 1-to-1 length preserving normalization
        normalized_transcript = normalize_transcript_text(raw_transcript)
        base_result: PreParserResult = self.base_preparser.parse(normalized_transcript)

        enhanced_claims: List[DeterministicClaim] = []
        for claim in base_result.claims:
            # Fix 2 Verification: Verify that the claim's evidence span maps accurately
            # to the original transcript.
            c_start = claim.evidence_start
            c_end = claim.evidence_end
            if c_start is not None and c_end is not None and c_end <= len(raw_transcript):
                slice_text = raw_transcript[c_start:c_end]
                # If slice contains non-breaking or zero-width space in place of regular space,
                # claim.original_text is preserved verbatim from raw transcript slice
                claim.original_text = slice_text
            enhanced_claims.append(claim)

        # Apply enhancements on claims
        self._find_repeated_occurrences(raw_transcript, normalized_transcript, enhanced_claims)
        self._apply_kinship_attribution(normalized_transcript, enhanced_claims)
        self._apply_uncertainty_scoping(normalized_transcript, enhanced_claims)
        self._apply_backward_self_correction(normalized_transcript, enhanced_claims)

        # Aggregate review requirements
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

    def _find_repeated_occurrences(
        self,
        raw_transcript: str,
        normalized_transcript: str,
        claims: List[DeterministicClaim],
    ) -> None:
        """Finds repeated occurrences of recognized symptoms across clauses."""
        existing_spans = {(c.evidence_start, c.evidence_end) for c in claims}
        for claim in list(claims):
            concept = normalize_concept_name(claim.normalized_concept or claim.original_text)
            concept_terms = CONCEPT_EVIDENCE_MAP.get(concept, set())
            for term in concept_terms:
                if len(term) >= 3:
                    for m in re.finditer(r"\b" + re.escape(term) + r"\b", normalized_transcript, re.IGNORECASE):
                        m_span = (m.start(), m.end())
                        if m_span not in existing_spans:
                            existing_spans.add(m_span)
                            new_claim = DeterministicClaim(
                                original_text=raw_transcript[m.start():m.end()],
                                evidence_start=m.start(),
                                evidence_end=m.end(),
                                normalized_concept=claim.normalized_concept,
                                polarity=claim.polarity,
                                temporality=claim.temporality,
                                duration_text=claim.duration_text,
                                attribution_target=claim.attribution_target,
                                assertion_status=claim.assertion_status,
                            )
                            claims.append(new_claim)

    def _apply_kinship_attribution(self, text: str, claims: List[DeterministicClaim]) -> None:
        """Applies whitespace and suffix-tolerant kinship attribution across clauses."""
        kinship_spans = []
        for pattern, target in KINSHIP_REGEX_PATTERNS:
            for m in pattern.finditer(text):
                kinship_spans.append((m.start(), m.end(), target))

        patient_resets = []
        for pattern in PATIENT_RESET_PATTERNS:
            for m in pattern.finditer(text):
                patient_resets.append((m.start(), m.end()))

        kinship_spans.sort(key=lambda x: x[0])
        patient_resets.sort(key=lambda x: x[0])

        for claim in claims:
            c_start = claim.evidence_start
            preceding_kinship = None
            for k_start, k_end, k_target in kinship_spans:
                if k_start < c_start:
                    preceding_kinship = (k_start, k_end, k_target)

            if preceding_kinship:
                k_start, k_end, k_target = preceding_kinship
                reset_intervened = False
                for r_start, r_end in patient_resets:
                    if k_end <= r_start < c_start:
                        reset_intervened = True
                        break

                if not reset_intervened:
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
            win_start = max(0, claim.evidence_start - 60)
            win_end = min(len(text), claim.evidence_end + 60)

            for u_start, u_end, u_word in uncertainty_spans:
                if win_start <= u_start <= win_end:
                    claim.polarity = Polarity.UNCERTAIN
                    claim.review_required = True
                    claim.review_reason = f"Uncertainty trigger '{u_word}' detected near symptom"
                    break

    def _apply_backward_self_correction(self, text: str, claims: List[DeterministicClaim]) -> None:
        """
        Fix 3: Targeted self-correction scoping.
        Binds retraction strictly to the intended concept.
        Removes the blanket distance fallback. Unrelated symptoms are never retracted.
        Ambiguous targets are escalated to clinician review without guessing.
        """
        retraction_spans = []
        for pat in RETRACTION_TRIGGERS:
            for m in pat.finditer(text):
                retraction_spans.append((m.start(), m.end(), m.group(0)))

        if not retraction_spans:
            return

        for r_start, r_end, r_phrase in retraction_spans:
            # Inspection window following the retraction trigger (up to 80 chars)
            window_text = text[r_start:min(len(text), r_end + 80)].lower()

            # Find which clinical concepts are explicitly mentioned in the retraction clause
            retracted_concepts: Set[str] = set()
            for c_name, terms in CONCEPT_EVIDENCE_MAP.items():
                for term in terms:
                    if len(term) >= 3 and term in window_text:
                        retracted_concepts.add(c_name)
                        break

            # Preceding claims within 120 characters before this retraction
            preceding_claims = [c for c in claims if c.evidence_end <= r_start and (r_start - c.evidence_end) < 120]

            if retracted_concepts:
                # Targeted retraction: ONLY retract preceding claims whose concept matches retracted_concepts!
                for prec in preceding_claims:
                    prec_concept = normalize_concept_name(prec.normalized_concept or prec.original_text)
                    if prec_concept in retracted_concepts:
                        prec.assertion_status = AssertionStatus.RETRACTED
                        prec.review_required = True
                        prec.review_reason = f"Targeted retraction by '{r_phrase}' for concept '{prec_concept}'"
            else:
                # Ambiguous retraction target (e.g. "Fever is present. Actually no.")
                # No specific concept was named in the retraction clause!
                # Do NOT blindly retract preceding symptoms! Mark for clinician review!
                for prec in preceding_claims:
                    if (r_start - prec.evidence_end) < 40:
                        prec.review_required = True
                        prec.review_reason = f"Ambiguous retraction target following '{r_phrase}'; requires physician verification"
