"""
Adversarial Evaluator for Phase L2.1.3 Independent Audit.
Evaluates the adversarial cases against research/local_hybrid_prototype_v2.
Outputs results to adversarial_results.json.
"""

import json
import sys
from pathlib import Path
from typing import Dict, Any, List

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from research.local_hybrid_prototype_v2.enhanced_preparser import (
    EnhancedDeterministicPreParser,
    normalize_transcript_text,
)
from research.local_hybrid_prototype_v2.semantic_validator import validate_concept_evidence
from research.local_hybrid_prototype_v2.reconciliation import ReconciliationEngine
from research.deterministic_preparser_v2.schema import (
    Polarity,
    Temporality,
    AttributionTarget,
    AssertionStatus,
    ClinicalClaim as DeterministicClaim,
)
from research.local_hybrid_prototype_v2.schemas import (
    LLMCandidateClaim,
    ReconciliationStatus,
)

AUDIT_DIR = Path(__file__).resolve().parent
with open(AUDIT_DIR / "adversarial_cases.json", "r", encoding="utf-8") as f:
    cases = json.load(f)

preparser = EnhancedDeterministicPreParser()
reconciler = ReconciliationEngine()
results = []
passed_count = 0
failed_count = 0

print("Running Phase L2.1.3 Adversarial Audit Suite...\n")

for c in cases:
    cid = c["test_id"]
    domain = c["domain"]
    name = c["name"]
    passed = True
    vulnerabilities = []
    audit_notes = {}

    if domain == "concept_evidence_validation":
        concept = c["concept"]
        quote = c["quote"]
        exp_valid = c["expected_valid"]
        is_valid, reason, conflict = validate_concept_evidence(concept, quote)
        audit_notes = {
            "concept": concept,
            "quote": quote,
            "is_valid": is_valid,
            "reason": reason,
            "conflict": conflict,
        }
        if is_valid != exp_valid:
            passed = False
            vulnerabilities.append(
                f"Validation mismatch: expected {exp_valid}, got {is_valid}. "
                f"Reason: {reason} (likely due to Indic combining mark stripping in normalize_string)"
            )

    elif domain == "offset_integrity":
        transcript = c["transcript"]
        res = preparser.parse(transcript)
        matched = False
        audit_claims = []
        for claim in res.claims:
            orig_slice = transcript[claim.evidence_start:claim.evidence_end]
            audit_claims.append({
                "concept": claim.normalized_concept,
                "original_text": claim.original_text,
                "extracted_slice": orig_slice,
                "span": [claim.evidence_start, claim.evidence_end],
            })
            if orig_slice == claim.original_text:
                matched = True
            else:
                passed = False
                vulnerabilities.append(
                    f"Offset shift detected! original_text='{claim.original_text}' but transcript[{claim.evidence_start}:{claim.evidence_end}]='{orig_slice}'"
                )

    elif domain == "self_correction_scoping":
        transcript = c["transcript"]
        res = preparser.parse(transcript)
        exp_claims = c.get("expected_claims", [])
        actual_claims = []
        for claim in res.claims:
            actual_claims.append({
                "concept": claim.normalized_concept,
                "status": claim.assertion_status.value,
                "polarity": claim.polarity.value,
            })
        audit_notes["actual_claims"] = actual_claims

        for exp in exp_claims:
            exp_concept = exp["concept"]
            exp_status = exp.get("expected_status")
            exp_pol = exp.get("expected_polarity")
            matched_claim = next((x for x in res.claims if x.normalized_concept == exp_concept), None)
            if not matched_claim:
                passed = False
                vulnerabilities.append(f"Missing claim for concept {exp_concept}")
            else:
                if exp_status and matched_claim.assertion_status.value != exp_status:
                    passed = False
                    vulnerabilities.append(
                        f"AssertionStatus mismatch for {exp_concept}: expected {exp_status}, got {matched_claim.assertion_status.value} "
                        f"(over-retraction flaw in _apply_backward_self_correction)"
                    )
                if exp_pol and matched_claim.polarity.value != exp_pol:
                    passed = False
                    vulnerabilities.append(f"Polarity mismatch for {exp_concept}: expected {exp_pol}, got {matched_claim.polarity.value}")

    elif domain == "kinship_and_uncertainty":
        transcript = c["transcript"]
        res = preparser.parse(transcript)
        fever_claims = [x for x in res.claims if x.normalized_concept == "fever"]
        audit_notes["fever_claims"] = [
            {"attribution": x.attribution_target.value, "status": x.assertion_status.value} for x in fever_claims
        ]
        # Check if second fever has PATIENT attribution
        if len(fever_claims) >= 2:
            second_fever = fever_claims[1]
            if second_fever.attribution_target != AttributionTarget.PATIENT:
                passed = False
                vulnerabilities.append(f"Subsequent patient fever was incorrectly attributed to {second_fever.attribution_target.value}")

    elif domain == "fail_closed_isolation":
        class FaultyReconciler(ReconciliationEngine):
            def _reconcile_internal(self, *args, **kwargs):
                raise RuntimeError("Fault")

        f_rec = FaultyReconciler()
        f_claims, f_act, f_iso, f_hall, f_dis, f_rev, f_reas = f_rec.reconcile(
            "Patient has headache",
            [DeterministicClaim(original_text="headache", evidence_start=12, evidence_end=20, normalized_concept="headache", polarity=Polarity.PRESENT)],
            [],
        )
        if not f_rev or len(f_act) > 0 or f_claims[0].reconciliation_status != ReconciliationStatus.FAIL_CLOSED_QUARANTINE:
            passed = False
            vulnerabilities.append("Reconciliation exception did not fail-closed")

    if passed:
        passed_count += 1
        print(f"[{cid}] {name}: PASS")
    else:
        failed_count += 1
        print(f"[{cid}] {name}: FAIL -> {vulnerabilities}")

    results.append({
        "test_id": cid,
        "domain": domain,
        "name": name,
        "passed": passed,
        "vulnerabilities": vulnerabilities,
        "audit_notes": audit_notes,
    })

print(f"\nAudit Completed: {passed_count}/{len(cases)} Passed, {failed_count}/{len(cases)} Failed")

with open(AUDIT_DIR / "adversarial_results.json", "w", encoding="utf-8") as f:
    json.dump({
        "total_adversarial_audit_tests": len(cases),
        "passed_count": passed_count,
        "failed_count": failed_count,
        "pass_rate": f"{passed_count / len(cases) * 100:.2f}%",
        "results": results,
    }, f, indent=2, ensure_ascii=False)

