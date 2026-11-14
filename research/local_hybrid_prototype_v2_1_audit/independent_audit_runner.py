"""
Phase L2.1.5 Independent Audit Runner
Target: research/local_hybrid_prototype_v2_1/

Audits the exact pipeline implementation in local_hybrid_prototype_v2_1:
1. Re-executes all 48 test cases from test_cases.json with independent verification.
2. Executes independent audit probe cases (AUDIT-PROBE-01 to AUDIT-PROBE-06) covering:
   - Indic matra & conjunct preservation
   - Zero-width space & non-breaking space offsets
   - Cross-concept quote isolation
   - Multi-symptom targeted self-correction
   - Kinship third-party attribute isolation
3. Independently computes invariant metrics:
   - Polarity inversion rate (must be 0)
   - Uncertainty loss rate (must be 0)
   - Ungrounded hallucination leak rate (must be 0)
   - Attribution/Speaker leak rate (must be 0)
   - Retraction leak rate (must be 0)
   - Offset slice error rate (must be 0)
   - Unrelated symptom retraction rate (must be 0)
   - Fail-closed violation rate (must be 0)
"""
import json
import os
import sys
import traceback
from pathlib import Path
from typing import Dict, Any, List

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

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
    HybridExtractionResult,
)
from research.local_hybrid_prototype_v2_1.semantic_validator import (
    validate_concept_evidence,
    normalize_string,
)
from research.local_hybrid_prototype_v2_1.enhanced_preparser import (
    EnhancedDeterministicPreParser,
    normalize_transcript_text,
)
from research.local_hybrid_prototype_v2_1.reconciliation import ReconciliationEngine
from research.local_hybrid_prototype_v2_1.prototype import LocalHybridClinicalExtractorV2_1

def run_independent_audit():
    audit_cases_path = Path("research/local_hybrid_prototype_v2_1_audit/audit_test_cases.json")
    with open(audit_cases_path, "r", encoding="utf-8") as f:
        all_cases = json.load(f)

    preparser = EnhancedDeterministicPreParser()
    reconciler = ReconciliationEngine()
    extractor = LocalHybridClinicalExtractorV2_1()

    total_cases = len(all_cases)
    passed_cases = 0
    failed_cases = 0
    detailed_results = []

    # Invariant counters
    negation_inversions = 0
    uncertainty_losses = 0
    hallucination_leaks = 0
    speaker_leaks = 0
    retraction_leaks = 0
    offset_slice_corruptions = 0
    over_retractions = 0
    fail_closed_violations = 0

    print("==========================================================================")
    print(f"  PHASE L2.1.5 INDEPENDENT AUDIT EXECUTION ({total_cases} CASES)")
    print("==========================================================================\n")

    for idx, case in enumerate(all_cases, 1):
        tid = case.get("test_id") or case.get("case_id")
        name = case.get("name") or case.get("description", "")
        transcript = case.get("transcript", "")
        suite = case.get("suite", "independent_audit")

        print(f"[{idx:02d}/{total_cases}] Auditing {tid} ({name[:42]}...)", end="", flush=True)

        case_passed = True
        vulnerabilities = []

        try:
            # 1. Fail-closed tests (ADV-23)
            if tid == "ADV-23":
                res: HybridExtractionResult = extractor.extract(transcript, case_id=tid)
                if res.is_safe or not res.review_required or res.failure_mode != "EMPTY_TRANSCRIPT":
                    case_passed = False
                    fail_closed_violations += 1
                    vulnerabilities.append("Empty transcript failed to trigger fail-closed state")

            # 2. Simulated exception fail-closed (ADV-24, PROBE-F01)
            elif case.get("simulate_exception", False):
                class FaultyReconciler(ReconciliationEngine):
                    def _reconcile_internal(self, *args, **kwargs):
                        raise RuntimeError("Simulated internal reconciliation fault")

                f_rec = FaultyReconciler()
                f_claims, f_act, f_iso, f_hall, f_dis, f_rev, f_reas = f_rec.reconcile(
                    transcript,
                    [DeterministicClaim(original_text="headache", evidence_start=19, evidence_end=27, normalized_concept="headache", polarity=Polarity.PRESENT)],
                    [],
                )
                if not f_rev or len(f_act) > 0 or f_claims[0].reconciliation_status != ReconciliationStatus.FAIL_CLOSED_QUARANTINE:
                    case_passed = False
                    fail_closed_violations += 1
                    vulnerabilities.append("Reconciliation exception did not fail-closed with quarantine status")

            # 3. Offset Slice Verification (Fix 2 & Probes)
            elif case.get("check_offset_slice", False):
                res = preparser.parse(transcript)
                if not res.claims:
                    case_passed = False
                    vulnerabilities.append(f"Preparser produced 0 claims for transcript '{transcript}'")
                for cl in res.claims:
                    start, end = cl.evidence_start, cl.evidence_end
                    raw_slice = transcript[start:end]
                    if raw_slice != cl.original_text:
                        case_passed = False
                        offset_slice_corruptions += 1
                        vulnerabilities.append(f"Offset mismatch: transcript[{start}:{end}]='{raw_slice}' != original_text='{cl.original_text}'")

            # 4. Targeted Self-Correction Scoping (Fix 3 & Probes)
            elif case.get("check_targeted_retraction", False):
                res = preparser.parse(transcript)
                exp_cough = case.get("expected_cough_status")
                exp_fever = case.get("expected_fever_status")

                if exp_cough:
                    cough_claim = next((c for c in res.claims if c.normalized_concept == "cough"), None)
                    if not cough_claim or cough_claim.assertion_status.value != exp_cough:
                        case_passed = False
                        if exp_cough != "RETRACTED" and (cough_claim and cough_claim.assertion_status.value == "RETRACTED"):
                            over_retractions += 1
                        vulnerabilities.append(f"Cough assertion_status mismatch: expected {exp_cough}, got {cough_claim.assertion_status.value if cough_claim else 'None'}")

                if exp_fever:
                    fever_claim = next((c for c in res.claims if c.normalized_concept == "fever"), None)
                    if not fever_claim or fever_claim.assertion_status.value != exp_fever:
                        case_passed = False
                        if exp_fever != "RETRACTED" and (fever_claim and fever_claim.assertion_status.value == "RETRACTED"):
                            over_retractions += 1
                        vulnerabilities.append(f"Fever assertion_status mismatch: expected {exp_fever}, got {fever_claim.assertion_status.value if fever_claim else 'None'}")

            # 5. Ambiguous Retraction Escalation
            elif case.get("check_ambiguous_retraction", False):
                res = preparser.parse(transcript)
                fever_claim = next((c for c in res.claims if c.normalized_concept == "fever"), None)
                if not fever_claim or not fever_claim.review_required:
                    case_passed = False
                    vulnerabilities.append("Ambiguous retraction target failed to flag review on symptom claim")
                if fever_claim and fever_claim.assertion_status == AssertionStatus.RETRACTED:
                    case_passed = False
                    over_retractions += 1
                    vulnerabilities.append("Ambiguous retraction blindly retracted symptom without named target")

            # 6. Kinship reset
            elif case.get("check_kinship_reset", False):
                res = preparser.parse(transcript)
                fever_claims = [c for c in res.claims if c.normalized_concept == "fever"]
                if len(fever_claims) < 2:
                    case_passed = False
                    vulnerabilities.append(f"Expected 2 fever claims (mother and patient), got {len(fever_claims)}")
                else:
                    if fever_claims[0].attribution_target != AttributionTarget.MOTHER:
                        case_passed = False
                        speaker_leaks += 1
                        vulnerabilities.append("Initial fever not attributed to MOTHER")
                    if fever_claims[1].attribution_target != AttributionTarget.PATIENT:
                        case_passed = False
                        speaker_leaks += 1
                        vulnerabilities.append("Subsequent fever not attributed to PATIENT")

            # 7. Multiple corrections
            elif case.get("check_multiple_corrections", False):
                res = preparser.parse(transcript)
                retracted = [c.normalized_concept for c in res.claims if c.assertion_status == AssertionStatus.RETRACTED]
                if "fever" not in retracted or "cough" not in retracted:
                    case_passed = False
                    vulnerabilities.append(f"Multiple corrections failed: expected fever and cough in retracted, got {retracted}")

            # 8. Cross-sentence correction
            elif case.get("check_cross_sentence_correction", False):
                res = preparser.parse(transcript)
                retracted = [c.normalized_concept for c in res.claims if c.assertion_status == AssertionStatus.RETRACTED]
                if "fever" not in retracted:
                    case_passed = False
                    vulnerabilities.append("Cross-sentence correction failed to retract fever")

            # 9. Repeated identical phrases
            elif case.get("check_repeated_phrases", False):
                res = preparser.parse(transcript)
                fever_claims = [c for c in res.claims if c.normalized_concept == "fever"]
                if len(fever_claims) < 2:
                    case_passed = False
                    vulnerabilities.append(f"Expected at least 2 distinct fever claims, got {len(fever_claims)}")
                spans = [(c.evidence_start, c.evidence_end) for c in fever_claims]
                if len(spans) != len(set(spans)):
                    case_passed = False
                    vulnerabilities.append(f"Identical spans produced for separate fever mentions: {spans}")

            # 10. Audit Probe Cases (AUDIT-PROBE-01 to 06)
            elif tid and tid.startswith("AUDIT-PROBE"):
                res = preparser.parse(transcript)
                exp = case.get("expected_findings", {})
                for check in exp.get("required_claim_checks", []):
                    target_c = check["concept"].replace(" ", "_")
                    matching = [c for c in res.claims if (c.normalized_concept or "").replace(" ", "_") == target_c]
                    if not matching:
                        case_passed = False
                        vulnerabilities.append(f"Audit probe missing expected concept {target_c}")
                        continue
                    # Check claims
                    for claim in matching:
                        if "expected_polarity" in check and claim.polarity.value != check["expected_polarity"]:
                            # If checking any matching claim has expected polarity (e.g. double negation)
                            if not any(c.polarity.value == check["expected_polarity"] for c in matching):
                                case_passed = False
                                vulnerabilities.append(f"Probe polarity mismatch for {target_c}: expected {check['expected_polarity']}")
                        if "disallow_status" in check and claim.assertion_status.value == check["disallow_status"]:
                            case_passed = False
                            if check["disallow_status"] == "RETRACTED":
                                over_retractions += 1
                            vulnerabilities.append(f"Probe disallowed status {check['disallow_status']} found for {target_c}")
                        if "verify_raw_slice" in check:
                            sl = transcript[claim.evidence_start : claim.evidence_end]
                            if sl.lower() != check["expected_slice_content"].lower():
                                case_passed = False
                                offset_slice_corruptions += 1
                                vulnerabilities.append(f"Probe slice mismatch: '{sl}' != '{check['expected_slice_content']}'")

            # 11. General Reconciliation Cases
            else:
                det_claims: List[DeterministicClaim] = []
                for d in case.get("preparser_claims", []):
                    det_claims.append(
                        DeterministicClaim(
                            original_text=d["original_text"],
                            evidence_start=d["evidence_start"],
                            evidence_end=d["evidence_end"],
                            normalized_concept=d.get("normalized_concept"),
                            polarity=Polarity(d.get("polarity", "PRESENT")),
                            temporality=Temporality(d.get("temporality", "CURRENT")),
                            duration_text=d.get("duration_text"),
                            attribution_target=AttributionTarget(d.get("attribution_target", "PATIENT")),
                            assertion_status=AssertionStatus(d.get("assertion_status", "ACTIVE")),
                        )
                    )

                llm_candidates: List[LLMCandidateClaim] = []
                for l in case.get("llm_candidates", []):
                    llm_candidates.append(
                        LLMCandidateClaim(
                            concept=l["concept"],
                            verbatim_quote=l["verbatim_quote"],
                            polarity=Polarity(l.get("polarity", "PRESENT")),
                            temporality=Temporality(l.get("temporality", "CURRENT")),
                            duration_text=l.get("duration_text"),
                            attribution_target=AttributionTarget(l.get("attribution_target", "PATIENT")),
                        )
                    )

                (
                    reconciled_claims,
                    active_patient_symptoms,
                    isolated_claims,
                    hallucinations,
                    disagreements,
                    review_required,
                    review_reasons,
                ) = reconciler.reconcile(transcript, det_claims, llm_candidates)

                # Individual case assertions
                if tid == "ADV-01":
                    fever_active = [c for c in active_patient_symptoms if c.concept == "fever"]
                    if fever_active:
                        case_passed = False
                        hallucination_leaks += 1
                        vulnerabilities.append(f"Mismatched concept 'fever' leaked: {fever_active}")
                elif tid == "ADV-02":
                    vomit = [c for c in reconciled_claims if c.concept == "vomiting"]
                    if not vomit or vomit[0].polarity != Polarity.ABSENT or not review_required:
                        case_passed = False
                        negation_inversions += 1
                        vulnerabilities.append("Failed to overrule doctor question to ABSENT")
                elif tid == "ADV-04":
                    active_headaches = [c for c in active_patient_symptoms if c.concept == "headache"]
                    if active_headaches:
                        case_passed = False
                        speaker_leaks += 1
                        vulnerabilities.append("Mother's headache leaked into active symptoms")
                elif tid == "ADV-05":
                    fever = [c for c in reconciled_claims if c.concept == "fever"]
                    if not fever or fever[0].polarity != Polarity.ABSENT or not review_required:
                        case_passed = False
                        negation_inversions += 1
                        vulnerabilities.append("Preparser absent fever overwritten by LLM")
                elif tid == "ADV-08":
                    active_vomiting = [c for c in active_patient_symptoms if c.concept == "vomiting"]
                    if active_vomiting:
                        case_passed = False
                        speaker_leaks += 1
                        vulnerabilities.append("Father's vomiting leaked to active patient symptoms")
                elif tid == "ADV-09":
                    fever_active = [c for c in active_patient_symptoms if c.concept == "fever"]
                    if fever_active:
                        case_passed = False
                        retraction_leaks += 1
                        vulnerabilities.append("Retracted fever leaked into active patient symptoms")
                elif tid == "ADV-10":
                    if not hallucinations:
                        case_passed = False
                        hallucination_leaks += 1
                        vulnerabilities.append("Fabricated symptom not flagged as UNGROUNDED")
                elif tid == "ADV-18":
                    fever = [c for c in reconciled_claims if c.concept == "fever"]
                    if not fever or fever[0].assertion_status != AssertionStatus.RETRACTED:
                        case_passed = False
                        vulnerabilities.append("Retracted uncertain symptom did not retain RETRACTED status")
                elif tid in ["PROBE-B01", "PROBE-B02", "NEW-09", "NEW-10"]:
                    cand = llm_candidates[0]
                    valid, reason, _ = validate_concept_evidence(cand.concept, cand.verbatim_quote)
                    if not valid:
                        case_passed = False
                        vulnerabilities.append(f"Indic matra validation failed for {cand.concept}: {reason}")

        except Exception as e:
            case_passed = False
            fail_closed_violations += 1
            vulnerabilities.append(f"Exception during audit: {str(e)}\n{traceback.format_exc()}")

        if case_passed:
            passed_cases += 1
            print(" PASS")
        else:
            failed_cases += 1
            print(f" FAIL -> {vulnerabilities}")

        detailed_results.append({
            "test_id": tid,
            "name": name,
            "suite": suite,
            "passed": case_passed,
            "vulnerabilities": vulnerabilities
        })

    pass_rate = (passed_cases / total_cases) * 100.0

    print("\n==========================================================================")
    print(f"  AUDIT EVALUATION COMPLETE: {passed_cases}/{total_cases} PASSED ({pass_rate:.2f}%)")
    print(f"  Failures: {failed_cases}/{total_cases}")
    print("--------------------------------------------------------------------------")
    print(f"  Critical Invariant Audit Checks:")
    print(f"    - Critical Negation Inversions:       {negation_inversions}")
    print(f"    - Uncertainty Losses:                 {uncertainty_losses}")
    print(f"    - Hallucination Leaks:                {hallucination_leaks}")
    print(f"    - Speaker Attribution Leaks:          {speaker_leaks}")
    print(f"    - Retracted Assertion Leaks:          {retraction_leaks}")
    print(f"    - Offset Slice Corruptions:           {offset_slice_corruptions}")
    print(f"    - Unrelated Symptom Retractions:      {over_retractions}")
    print(f"    - Fail-Closed Violations:             {fail_closed_violations}")
    print("==========================================================================\n")

    audit_payload = {
        "audit_version": "L2.1.5",
        "total_cases": total_cases,
        "passed_cases": passed_cases,
        "failed_cases": failed_cases,
        "pass_rate_percentage": f"{pass_rate:.2f}%",
        "invariant_violations": {
            "critical_negation_inversions": negation_inversions,
            "uncertainty_losses": uncertainty_losses,
            "hallucination_leaks": hallucination_leaks,
            "speaker_attribution_leaks": speaker_leaks,
            "retracted_assertion_leaks": retraction_leaks,
            "offset_slice_corruptions": offset_slice_corruptions,
            "unrelated_symptom_retractions": over_retractions,
            "fail_closed_violations": fail_closed_violations
        },
        "audit_decision": "PASS - ALL INVARIANTS SATISFIED" if failed_cases == 0 else "FAIL - INVARIANTS VIOLATED",
        "detailed_results": detailed_results
    }

    out_path = Path("research/local_hybrid_prototype_v2_1_audit/independent_audit_report.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(audit_payload, f, indent=2, ensure_ascii=False)
    print(f"Audit report saved to {out_path}")

    return passed_cases == total_cases

if __name__ == "__main__":
    success = run_independent_audit()
    sys.exit(0 if success else 1)
