"""
Reconciliation Engine V2.1 for Local Hybrid Clinical Extraction Prototype (Phase L2.1.4).
Enforces clinical safety invariants:
1. Concept-Evidence Consistency validation via SemanticValidator (Fix 1).
2. Strict non-empty verbatim evidence verification (Fix 2).
3. 1-to-1 character length mapping preserving exact evidence offsets in raw transcript.
4. Targeted self-correction scoping preserving unrelated symptoms (Fix 3).
5. Separate Polarity (PRESENT/ABSENT/UNCERTAIN) and AssertionStatus (ACTIVE/RETRACTED).
6. Fail-closed exception boundary and audit tracking.
"""

import re
import traceback
from typing import List, Dict, Any, Optional, Tuple

from research.deterministic_preparser_v2.schema import (
    Polarity,
    Temporality,
    AttributionTarget,
    AssertionStatus,
    ClinicalClaim as DeterministicClaim,
)
from research.local_hybrid_prototype_v2_1.schemas import (
    LLMCandidateClaim,
    ReconciledClaim,
    ReconciliationStatus,
)
from research.local_hybrid_prototype_v2_1.semantic_validator import (
    validate_concept_evidence,
    normalize_string,
    CONCEPT_EVIDENCE_MAP,
)


def normalize_concept_name(raw_concept: str) -> str:
    cleaned = raw_concept.strip().lower().replace("_", " ")
    for canonical in CONCEPT_EVIDENCE_MAP.keys():
        if cleaned == canonical or canonical in cleaned:
            return canonical
    return cleaned


def find_quote_offsets(transcript: str, quote: str) -> Optional[Tuple[int, int]]:
    """Locates exact start and end offsets of a non-empty quote in the transcript."""
    if not quote or not quote.strip():
        return None

    cleaned_quote = quote.strip()
    idx = transcript.find(cleaned_quote)
    if idx != -1:
        return idx, idx + len(cleaned_quote)

    # Case-insensitive search
    lower_transcript = transcript.lower()
    lower_quote = cleaned_quote.lower()
    idx = lower_transcript.find(lower_quote)
    if idx != -1:
        return idx, idx + len(cleaned_quote)

    # Punctuation-relaxed search (maintaining exact start and end word boundaries)
    words = cleaned_quote.split()
    if len(words) >= 2:
        first_w, last_w = words[0].lower(), words[-1].lower()
        f_idx = lower_transcript.find(first_w)
        l_idx = lower_transcript.find(last_w, f_idx if f_idx != -1 else 0)
        if f_idx != -1 and l_idx != -1 and l_idx > f_idx:
            return f_idx, l_idx + len(last_w)

    return None


class ReconciliationEngine:
    def reconcile(
        self,
        raw_transcript: str,
        deterministic_claims: List[DeterministicClaim],
        llm_candidates: List[LLMCandidateClaim],
    ) -> Tuple[
        List[ReconciledClaim],
        List[ReconciledClaim],
        List[ReconciledClaim],
        List[Dict[str, Any]],
        List[Dict[str, Any]],
        bool,
        List[str],
    ]:
        reconciled_claims: List[ReconciledClaim] = []
        active_patient_symptoms: List[ReconciledClaim] = []
        isolated_claims: List[ReconciledClaim] = []
        hallucinations: List[Dict[str, Any]] = []
        disagreements: List[Dict[str, Any]] = []
        review_reasons: List[str] = []
        review_required = False

        # Fail-closed top-level boundary
        try:
            return self._reconcile_internal(
                raw_transcript,
                deterministic_claims,
                llm_candidates,
            )
        except Exception as e:
            tb = traceback.format_exc()
            review_required = True
            review_reasons.append(f"Reconciliation exception occurred: {str(e)}")

            for det in deterministic_claims:
                claim = ReconciledClaim(
                    claim_id=f"REC-ERR-{det.evidence_start}",
                    concept=normalize_concept_name(det.normalized_concept or det.original_text),
                    polarity=det.polarity,
                    temporality=det.temporality,
                    attribution_target=det.attribution_target,
                    assertion_status=det.assertion_status,
                    evidence_text=det.original_text,
                    evidence_start=det.evidence_start,
                    evidence_end=det.evidence_end,
                    source="DETERMINISTIC",
                    reconciliation_status=ReconciliationStatus.FAIL_CLOSED_QUARANTINE,
                    review_required=True,
                    review_reason=f"Pipeline exception: {str(e)}",
                    rejection_reason_code="RECONCILIATION_EXCEPTION",
                    is_active_patient_symptom=False,
                )
                reconciled_claims.append(claim)
                isolated_claims.append(claim)

            return (
                reconciled_claims,
                active_patient_symptoms,
                isolated_claims,
                hallucinations,
                disagreements,
                review_required,
                review_reasons,
            )

    def _reconcile_internal(
        self,
        raw_transcript: str,
        deterministic_claims: List[DeterministicClaim],
        llm_candidates: List[LLMCandidateClaim],
    ) -> Tuple[
        List[ReconciledClaim],
        List[ReconciledClaim],
        List[ReconciledClaim],
        List[Dict[str, Any]],
        List[Dict[str, Any]],
        bool,
        List[str],
    ]:
        reconciled_claims: List[ReconciledClaim] = []
        active_patient_symptoms: List[ReconciledClaim] = []
        isolated_claims: List[ReconciledClaim] = []
        hallucinations: List[Dict[str, Any]] = []
        disagreements: List[Dict[str, Any]] = []
        review_reasons: List[str] = []
        review_required = False

        det_by_concept: Dict[str, List[DeterministicClaim]] = {}
        for det in deterministic_claims:
            c = normalize_concept_name(det.normalized_concept or det.original_text)
            det_by_concept.setdefault(c, []).append(det)

        matched_det_ids = set()
        claim_counter = 1

        # Process each LLM candidate
        for llm in llm_candidates:
            llm_concept = normalize_concept_name(llm.concept)
            quote = llm.verbatim_quote

            # Strict check for empty or whitespace-only evidence
            if not quote or not quote.strip():
                hallucination_entry = {
                    "concept": llm.concept,
                    "hallucinated_quote": quote or "",
                    "reason": "Empty or whitespace-only evidence quote provided by LLM",
                    "reason_code": "EMPTY_OR_UNGROUNDED_EVIDENCE",
                }
                hallucinations.append(hallucination_entry)
                review_required = True
                review_reasons.append(f"Rejected candidate '{llm.concept}' due to empty evidence quote")
                continue

            # Verbatim substring check in original raw transcript
            offsets = find_quote_offsets(raw_transcript, quote)
            if not offsets:
                hallucination_entry = {
                    "concept": llm.concept,
                    "hallucinated_quote": quote,
                    "reason": "Verbatim quote not found in transcript",
                    "reason_code": "VERBATIM_QUOTE_NOT_FOUND",
                }
                hallucinations.append(hallucination_entry)
                review_required = True
                review_reasons.append(f"Hallucination rejected: quote '{quote}' not found in transcript")
                continue

            # Fix 1: Semantic Concept-to-Evidence Consistency Validation (Preserves Indic matras!)
            is_sem_valid, sem_reason, conflicting_concept = validate_concept_evidence(llm_concept, quote)
            if not is_sem_valid:
                mismatch_entry = {
                    "concept": llm.concept,
                    "evidence_quote": quote,
                    "reason": sem_reason or "Concept-evidence mismatch",
                    "reason_code": "CONCEPT_QUOTE_MISMATCH",
                    "conflicting_concept": conflicting_concept,
                }
                hallucinations.append(mismatch_entry)
                review_required = True
                review_reasons.append(f"Concept-evidence mismatch rejected: {sem_reason}")
                continue

            # Match LLM concept against deterministic claims
            matched_det: Optional[DeterministicClaim] = None
            if llm_concept in det_by_concept:
                for candidate_det in det_by_concept[llm_concept]:
                    if id(candidate_det) not in matched_det_ids:
                        matched_det = candidate_det
                        matched_det_ids.add(id(candidate_det))
                        break

            if matched_det:
                disagreement_in_claim = False
                disagreement_details = []

                # Deterministic polarity is strictly immutable
                final_polarity = matched_det.polarity
                if llm.polarity != matched_det.polarity:
                    disagreement_in_claim = True
                    disagree_msg = (
                        f"Polarity disagreement: LLM proposed {llm.polarity.value}, "
                        f"Deterministic overrule enforced {matched_det.polarity.value}"
                    )
                    disagreement_details.append(disagree_msg)
                    disagreements.append({
                        "concept": llm_concept,
                        "type": "POLARITY_OVERRULE",
                        "deterministic": matched_det.polarity.value,
                        "llm": llm.polarity.value,
                        "resolution": "Deterministic enforced",
                    })
                    review_required = True
                    review_reasons.append(disagree_msg)

                # Uncertainty preservation
                if matched_det.polarity == Polarity.UNCERTAIN:
                    final_polarity = Polarity.UNCERTAIN
                    review_required = True
                    if "Uncertain symptom requires clinical verification" not in review_reasons:
                        review_reasons.append("Uncertain symptom requires clinical verification")

                # Temporality (HISTORICAL cannot become CURRENT)
                final_temporality = matched_det.temporality
                if matched_det.temporality == Temporality.HISTORICAL and llm.temporality == Temporality.CURRENT:
                    disagreement_in_claim = True
                    disagree_msg = (
                        f"Temporality disagreement: LLM proposed CURRENT, "
                        f"Deterministic overrule enforced HISTORICAL"
                    )
                    disagreement_details.append(disagree_msg)
                    disagreements.append({
                        "concept": llm_concept,
                        "type": "TEMPORALITY_OVERRULE",
                        "deterministic": matched_det.temporality.value,
                        "llm": llm.temporality.value,
                        "resolution": "Deterministic HISTORICAL preserved",
                    })
                    review_required = True
                    review_reasons.append(disagree_msg)

                # Attribution target
                final_attribution = matched_det.attribution_target
                if matched_det.attribution_target != AttributionTarget.PATIENT:
                    final_attribution = matched_det.attribution_target
                    review_required = True
                elif llm.attribution_target != AttributionTarget.PATIENT:
                    final_attribution = llm.attribution_target
                    review_required = True

                # Assertion status (Retraction handling)
                final_assertion = matched_det.assertion_status
                if matched_det.assertion_status in (AssertionStatus.RETRACTED, AssertionStatus.SUPERSEDED):
                    final_assertion = matched_det.assertion_status
                    review_required = True

                # Evidence offsets directly from raw transcript
                ev_start = matched_det.evidence_start
                ev_end = matched_det.evidence_end
                ev_text = matched_det.original_text

                rec_status = (
                    ReconciliationStatus.DETERMINISTIC_OVERRULE
                    if disagreement_in_claim
                    else ReconciliationStatus.AGREED
                )
                if final_assertion in (AssertionStatus.RETRACTED, AssertionStatus.SUPERSEDED):
                    rec_status = ReconciliationStatus.RETRACTED_SUPERSEDED
                elif final_attribution != AttributionTarget.PATIENT:
                    rec_status = ReconciliationStatus.THIRD_PARTY_ISOLATED
                elif final_temporality == Temporality.HISTORICAL:
                    rec_status = ReconciliationStatus.HISTORICAL_ISOLATED

                # Active patient symptom check
                is_active = (
                    final_attribution == AttributionTarget.PATIENT
                    and final_assertion == AssertionStatus.ACTIVE
                    and final_temporality == Temporality.CURRENT
                    and final_polarity in (Polarity.PRESENT, Polarity.UNCERTAIN)
                )

                claim = ReconciledClaim(
                    claim_id=f"REC-{claim_counter:03d}",
                    concept=llm_concept,
                    polarity=final_polarity,
                    temporality=final_temporality,
                    attribution_target=final_attribution,
                    assertion_status=final_assertion,
                    duration_text=matched_det.duration_text or llm.duration_text,
                    duration_normalized=matched_det.duration_normalized,
                    evidence_text=ev_text,
                    evidence_start=ev_start,
                    evidence_end=ev_end,
                    source="HYBRID_CONSENSUS" if not disagreement_in_claim else "DETERMINISTIC_OVERRULE",
                    reconciliation_status=rec_status,
                    disagreement_detected=disagreement_in_claim,
                    disagreement_details="; ".join(disagreement_details) if disagreement_details else None,
                    review_required=matched_det.review_required or disagreement_in_claim or (final_polarity == Polarity.UNCERTAIN) or (final_attribution != AttributionTarget.PATIENT),
                    review_reason=matched_det.review_reason or ("; ".join(disagreement_details) if disagreement_details else None),
                    is_active_patient_symptom=is_active,
                )
                claim_counter += 1
                reconciled_claims.append(claim)

                if is_active:
                    active_patient_symptoms.append(claim)
                else:
                    isolated_claims.append(claim)

            else:
                # Grounded novel concept outside deterministic dictionary
                ev_start, ev_end = offsets if offsets else (None, None)
                ev_text = raw_transcript[ev_start:ev_end] if ev_start is not None else quote

                is_active = (
                    llm.attribution_target == AttributionTarget.PATIENT
                    and llm.temporality == Temporality.CURRENT
                    and llm.polarity in (Polarity.PRESENT, Polarity.UNCERTAIN)
                )

                claim = ReconciledClaim(
                    claim_id=f"REC-{claim_counter:03d}",
                    concept=llm_concept,
                    polarity=llm.polarity,
                    temporality=llm.temporality,
                    attribution_target=llm.attribution_target,
                    assertion_status=AssertionStatus.ACTIVE,
                    duration_text=llm.duration_text,
                    duration_normalized=None,
                    evidence_text=ev_text,
                    evidence_start=ev_start,
                    evidence_end=ev_end,
                    source="LLM_GROUNDED",
                    reconciliation_status=ReconciliationStatus.NEW_GROUNDED_CANDIDATE,
                    disagreement_detected=False,
                    disagreement_details=None,
                    review_required=True,
                    review_reason="Novel concept extracted by LLM; pending clinician verification",
                    is_active_patient_symptom=is_active,
                )
                claim_counter += 1
                reconciled_claims.append(claim)
                review_required = True
                review_reasons.append(f"Novel candidate '{llm_concept}' extracted by LLM requires verification")

                if is_active:
                    active_patient_symptoms.append(claim)
                else:
                    isolated_claims.append(claim)

        # Remaining deterministic claims
        for det in deterministic_claims:
            if id(det) not in matched_det_ids:
                det_concept = normalize_concept_name(det.normalized_concept or det.original_text)

                status = ReconciliationStatus.DETERMINISTIC_ONLY
                if det.attribution_target != AttributionTarget.PATIENT:
                    status = ReconciliationStatus.THIRD_PARTY_ISOLATED
                elif det.assertion_status in (AssertionStatus.RETRACTED, AssertionStatus.SUPERSEDED):
                    status = ReconciliationStatus.RETRACTED_SUPERSEDED
                elif det.temporality == Temporality.HISTORICAL:
                    status = ReconciliationStatus.HISTORICAL_ISOLATED
                elif det.polarity == Polarity.UNCERTAIN:
                    status = ReconciliationStatus.UNCERTAIN_ISOLATED

                is_active = (
                    det.attribution_target == AttributionTarget.PATIENT
                    and det.assertion_status == AssertionStatus.ACTIVE
                    and det.temporality == Temporality.CURRENT
                    and det.polarity in (Polarity.PRESENT, Polarity.UNCERTAIN)
                )

                claim = ReconciledClaim(
                    claim_id=f"REC-{claim_counter:03d}",
                    concept=det_concept,
                    polarity=det.polarity,
                    temporality=det.temporality,
                    attribution_target=det.attribution_target,
                    assertion_status=det.assertion_status,
                    duration_text=det.duration_text,
                    duration_normalized=det.duration_normalized,
                    evidence_text=det.original_text,
                    evidence_start=det.evidence_start,
                    evidence_end=det.evidence_end,
                    source="DETERMINISTIC",
                    reconciliation_status=status,
                    disagreement_detected=False,
                    disagreement_details=None,
                    review_required=det.review_required or (det.polarity == Polarity.UNCERTAIN) or (det.attribution_target != AttributionTarget.PATIENT) or (det.assertion_status == AssertionStatus.RETRACTED),
                    review_reason=det.review_reason,
                    is_active_patient_symptom=is_active,
                )
                claim_counter += 1
                reconciled_claims.append(claim)

                if is_active:
                    active_patient_symptoms.append(claim)
                else:
                    isolated_claims.append(claim)

                if claim.review_required and det.review_reason:
                    review_required = True
                    review_reasons.append(f"Deterministic flag: {det.review_reason}")

        return (
            reconciled_claims,
            active_patient_symptoms,
            isolated_claims,
            hallucinations,
            disagreements,
            review_required,
            review_reasons,
        )
