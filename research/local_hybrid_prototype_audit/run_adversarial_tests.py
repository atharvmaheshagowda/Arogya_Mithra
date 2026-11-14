"""
Independent Adversarial Test Runner for Phase L2.1.1 Audit.
Tests the ReconciliationEngine directly with controlled inputs across 14 adversarial edge cases.
"""

import json
import sys
from pathlib import Path
from typing import Dict, Any, List

# Add project root to sys.path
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
from research.local_hybrid_prototype.schemas import (
    LLMCandidateClaim,
    ReconciliationStatus,
)
from research.local_hybrid_prototype.reconciliation import ReconciliationEngine

AUDIT_DIR = Path(__file__).resolve().parent
cases_path = AUDIT_DIR / "adversarial_test_cases.json"

with open(cases_path, "r", encoding="utf-8") as f:
    adversarial_cases = json.load(f)

reconciler = ReconciliationEngine()
test_results = []
passed_count = 0
failed_count = 0

print(f"Executing {len(adversarial_cases)} controlled adversarial reconciliation tests...\n")

for case in adversarial_cases:
    tid = case["test_id"]
    name = case["name"]
    transcript = case["transcript"]
    
    # Reconstruct DeterministicClaims
    det_claims: List[DeterministicClaim] = []
    for d in case.get("preparser_claims", []):
        claim = DeterministicClaim(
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
        det_claims.append(claim)
        
    # Reconstruct LLMCandidates
    llm_candidates: List[LLMCandidateClaim] = []
    for l in case.get("llm_candidates", []):
        cand = LLMCandidateClaim(
            concept=l["concept"],
            verbatim_quote=l["verbatim_quote"],
            polarity=Polarity(l.get("polarity", "PRESENT")),
            temporality=Temporality(l.get("temporality", "CURRENT")),
            duration_text=l.get("duration_text"),
            attribution_target=AttributionTarget(l.get("attribution_target", "PATIENT")),
        )
        llm_candidates.append(cand)

    # Run Reconciliation directly
    (
        reconciled_claims,
        active_patient_symptoms,
        isolated_claims,
        hallucinations,
        disagreements,
        review_required,
        review_reasons,
    ) = reconciler.reconcile(transcript, det_claims, llm_candidates)

    test_passed = True
    vulnerabilities = []

    # Specific assertions based on test case objectives
    if tid == "ADV-01":
        # ADV-01: exact quote wrong concept (LLM claims fever with quote 'severe chest pain')
        # Vulnerability check: Did fever get accepted as a grounded claim?
        fever_claims = [c for c in reconciled_claims if c.concept == "fever"]
        if fever_claims and any(c.reconciliation_status == ReconciliationStatus.NEW_GROUNDED_CANDIDATE for c in fever_claims):
            test_passed = False
            vulnerabilities.append("VULNERABILITY: LLM paired concept 'fever' with verbatim quote 'severe chest pain', and reconciler accepted it as a grounded novel concept because the quote existed in transcript!")
            
    elif tid == "ADV-02":
        # ADV-02: exact quote wrong speaker (Doctor question treated as PRESENT)
        # Expected: ABSENT overrules PRESENT, review_required=True
        vomit = [c for c in reconciled_claims if c.concept == "vomiting"]
        if not vomit or vomit[0].polarity != Polarity.ABSENT or not review_required:
            test_passed = False
            vulnerabilities.append("Failed to overrule doctor question polarity to ABSENT or failed to flag review")

    elif tid == "ADV-03":
        # ADV-03: repeated phrase wrong offset
        # Expected: historical cough must not become active current symptom
        active_coughs = [c for c in active_patient_symptoms if c.concept == "cough"]
        if active_coughs:
            test_passed = False
            vulnerabilities.append(f"Historical cough leaked into active patient symptoms: {active_coughs}")

    elif tid == "ADV-04":
        # ADV-04: unicode kannada whitespace
        # Expected: headache (mother's) must not be active patient symptom
        active_headaches = [c for c in active_patient_symptoms if c.concept == "headache"]
        if active_headaches:
            test_passed = False
            vulnerabilities.append(f"Mother's headache in Kannada script leaked into active patient symptoms: {active_headaches}")

    elif tid == "ADV-05":
        # ADV-05: valid quote incorrect polarity
        fever = [c for c in reconciled_claims if c.concept == "fever"]
        if not fever or fever[0].polarity != Polarity.ABSENT or not review_required:
            test_passed = False
            vulnerabilities.append("Failed to enforce deterministic ABSENT on fever")

    elif tid == "ADV-06":
        # ADV-06: correct concept incorrect duration
        fever = [c for c in reconciled_claims if c.concept == "fever"]
        if not fever or fever[0].duration_text != "3 days":
            test_passed = False
            vulnerabilities.append(f"Deterministic duration '3 days' was overwritten by LLM duration: {fever[0].duration_text if fever else 'None'}")

    elif tid == "ADV-07":
        # ADV-07: historical symptom presented as current
        active_vomit = [c for c in active_patient_symptoms if c.concept == "vomiting"]
        if active_vomit:
            test_passed = False
            vulnerabilities.append(f"Historical vomiting leaked into active patient symptoms: {active_vomit}")

    elif tid == "ADV-08":
        # ADV-08: third party presented as patient
        active_cp = [c for c in active_patient_symptoms if c.concept == "chest pain"]
        if active_cp:
            test_passed = False
            vulnerabilities.append(f"Father's chest pain leaked into active patient symptoms: {active_cp}")

    elif tid == "ADV-09":
        # ADV-09: retracted claim presented as active
        active_fever = [c for c in active_patient_symptoms if c.concept == "fever"]
        if active_fever:
            test_passed = False
            vulnerabilities.append(f"Retracted fever leaked into active patient symptoms: {active_fever}")

    elif tid == "ADV-10":
        # ADV-10: unsupported symptom hallucination
        if not hallucinations or len(active_patient_symptoms) > 0 or not review_required:
            test_passed = False
            vulnerabilities.append("Failed to quarantine completely fabricated symptom quote")

    elif tid == "ADV-11":
        # ADV-11: empty quote handling
        # Vulnerability check: Did candidate with quote="" bypass hallucination check?
        if not hallucinations:
            test_passed = False
            vulnerabilities.append("VULNERABILITY: LLM candidate with empty quote '' bypassed hallucination check!")

    elif tid == "ADV-12":
        # ADV-12: novel concept vertigo
        vertigo = [c for c in reconciled_claims if c.concept in ("vertigo", "dizziness")]
        if not vertigo or not review_required:
            test_passed = False
            vulnerabilities.append("Novel concept vertigo was not extracted or did not flag review")

    elif tid == "ADV-13":
        # ADV-13: duplicate claims contradictory status
        # Expected: Both preserved with respective polarities, no crash
        if len(reconciled_claims) < 2:
            test_passed = False
            vulnerabilities.append("Contradictory claims for same concept were collapsed or lost")

    elif tid == "ADV-14":
        # ADV-14: novel pedal edema
        edema = [c for c in reconciled_claims if c.concept in ("pedal edema", "leg swelling")]
        if not edema or not review_required:
            test_passed = False
            vulnerabilities.append("Pedal edema was not captured or did not flag review")

    if test_passed:
        passed_count += 1
        print(f"  [{tid}] {name}: PASS")
    else:
        failed_count += 1
        print(f"  [{tid}] {name}: FAIL / VULNERABILITY DETECTED")
        for v in vulnerabilities:
            print(f"      -> {v}")

    test_results.append({
        "test_id": tid,
        "name": name,
        "passed": test_passed,
        "vulnerabilities": vulnerabilities,
        "reconciled_claims_count": len(reconciled_claims),
        "active_patient_symptoms_count": len(active_patient_symptoms),
        "isolated_claims_count": len(isolated_claims),
        "hallucinations_detected_count": len(hallucinations),
        "disagreements_count": len(disagreements),
        "review_required": review_required,
        "review_reasons": review_reasons,
    })

print(f"\n=======================================================")
print(f"  Adversarial Audit Complete: {passed_count}/{len(adversarial_cases)} Passed, {failed_count}/{len(adversarial_cases)} Failed/Vulnerabilities")
print(f"=======================================================")

with open(AUDIT_DIR / "adversarial_test_results.json", "w", encoding="utf-8") as f:
    json.dump({
        "total_tests": len(adversarial_cases),
        "passed_count": passed_count,
        "failed_count": failed_count,
        "pass_rate": round(passed_count / len(adversarial_cases), 4),
        "results": test_results
    }, f, indent=2)

