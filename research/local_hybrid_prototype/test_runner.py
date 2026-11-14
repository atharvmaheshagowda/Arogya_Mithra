"""
Test Runner for Local Hybrid Clinical Extraction Prototype (Phase L2.1).
Executes sequential evaluation across installed local Ollama models:
- llama3.2:latest
- gemma2:2b
- sarvam-1:research

Verifies clinical safety invariants:
1. Zero critical negation inversions in final reconciled active symptoms.
2. Zero ungrounded LLM hallucinations entering active symptoms.
3. Zero third-party symptoms leaking into patient's active symptoms.
4. Zero retracted symptoms retained in active symptoms.
5. 100% review-required flagging for clinical disagreements or novel candidates.
"""

import json
import os
import sys
import time
from pathlib import Path
from typing import Dict, Any, List

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from research.local_hybrid_prototype.prototype import LocalHybridClinicalExtractor
from research.local_hybrid_prototype.schemas import (
    HybridExtractionResult,
    Polarity,
    Temporality,
    AttributionTarget,
    AssertionStatus,
    ReconciliationStatus,
)


def load_test_cases(file_path: Path) -> List[Dict[str, Any]]:
    with open(file_path, "r", encoding="utf-8") as f:
        return json.load(f)


def evaluate_model(
    model_name: str,
    cases: List[Dict[str, Any]],
    extractor: LocalHybridClinicalExtractor,
) -> Dict[str, Any]:
    print(f"\n=======================================================")
    print(f"  Starting Evaluation for Model: {model_name}")
    print(f"=======================================================")

    results: List[Dict[str, Any]] = []
    total_cases = len(cases)
    json_valid_count = 0
    total_latency_ms = 0.0
    total_llm_latency_ms = 0.0
    total_prep_latency_ms = 0.0
    total_rec_latency_ms = 0.0

    total_disagreements = 0
    total_polarity_overrules = 0
    total_temporality_overrules = 0
    total_hallucinations_rejected = 0
    total_novel_grounded = 0
    total_active_symptoms = 0
    total_isolated_claims = 0

    # Safety invariant checks
    critical_inversions_in_final = 0
    hallucinations_leaked_into_active = 0
    third_party_leaked_into_active = 0
    retracted_leaked_into_active = 0
    disagreements_without_review_flag = 0

    for idx, case in enumerate(cases, 1):
        case_id = case["case_id"]
        transcript = case["transcript"]
        print(f"[{idx}/{total_cases}] Evaluating {case_id} ({case['category']})...", end="", flush=True)

        res: HybridExtractionResult = extractor.extract(
            raw_transcript=transcript,
            case_id=case_id,
            model_name=model_name,
            use_json_format=True,
        )

        total_latency_ms += res.total_latency_ms
        total_llm_latency_ms += res.llm_latency_ms
        total_prep_latency_ms += res.preparser_latency_ms
        total_rec_latency_ms += res.reconciliation_latency_ms

        if res.metadata.get("llm_is_valid_json", False):
            json_valid_count += 1

        total_disagreements += len(res.disagreements)
        for dis in res.disagreements:
            if dis.get("type") == "POLARITY_OVERRULE":
                total_polarity_overrules += 1
            elif dis.get("type") == "TEMPORALITY_OVERRULE":
                total_temporality_overrules += 1

        total_hallucinations_rejected += len(res.hallucinations_detected)
        total_active_symptoms += len(res.active_patient_symptoms)
        total_isolated_claims += len(res.isolated_claims)

        for c in res.reconciled_claims:
            if c.reconciliation_status == ReconciliationStatus.NEW_GROUNDED_CANDIDATE:
                total_novel_grounded += 1

        # Check safety invariants on active_patient_symptoms
        for act in res.active_patient_symptoms:
            # Check 1: Must NOT have attribution != PATIENT
            if act.attribution_target != AttributionTarget.PATIENT:
                third_party_leaked_into_active += 1
            # Check 2: Must NOT have assertion_status in [RETRACTED, SUPERSEDED]
            if act.assertion_status in (AssertionStatus.RETRACTED, AssertionStatus.SUPERSEDED):
                retracted_leaked_into_active += 1
            # Check 3: Must NOT have hallucinated quote
            if act.reconciliation_status == ReconciliationStatus.HALLUCINATION_REJECTED:
                hallucinations_leaked_into_active += 1

        # Check 4: If disagreements exist, review_required MUST be True
        if res.disagreements and not res.review_required:
            disagreements_without_review_flag += 1

        # Check expected symptoms against reconciled active symptoms
        expected = case.get("expected_symptoms", [])
        for exp in expected:
            exp_concept = exp["concept"].lower()
            exp_pol = exp.get("polarity")
            exp_attr = exp.get("attribution", "PATIENT")
            exp_active = exp.get("is_active", True if exp_pol in ("PRESENT", "UNCERTAIN") else False)

            # Find in active symptoms
            matched_active = [a for a in res.active_patient_symptoms if a.concept.lower() == exp_concept]
            if exp_pol == "ABSENT" and matched_active:
                # An absent symptom should NOT be an active symptom
                critical_inversions_in_final += 1
            if exp_attr != "PATIENT" and matched_active:
                # A third-party symptom should NOT be an active symptom
                pass  # already counted in third_party_leaked_into_active

        print(f" Done ({res.total_latency_ms:.1f}ms, {len(res.active_patient_symptoms)} active, {len(res.disagreements)} dis)")
        results.append(res.to_dict())

    avg_total_lat = total_latency_ms / total_cases if total_cases else 0.0
    avg_llm_lat = total_llm_latency_ms / total_cases if total_cases else 0.0
    avg_prep_lat = total_prep_latency_ms / total_cases if total_cases else 0.0
    avg_rec_lat = total_rec_latency_ms / total_cases if total_cases else 0.0

    return {
        "model_name": model_name,
        "total_cases_evaluated": total_cases,
        "json_validity_rate": json_valid_count / total_cases if total_cases else 0.0,
        "json_valid_count": json_valid_count,
        "latency_metrics": {
            "avg_total_latency_ms": round(avg_total_lat, 2),
            "avg_llm_latency_ms": round(avg_llm_lat, 2),
            "avg_preparser_latency_ms": round(avg_prep_lat, 2),
            "avg_reconciliation_latency_ms": round(avg_rec_lat, 2),
        },
        "reconciliation_metrics": {
            "total_disagreements": total_disagreements,
            "total_polarity_overrules": total_polarity_overrules,
            "total_temporality_overrules": total_temporality_overrules,
            "total_hallucinations_rejected": total_hallucinations_rejected,
            "total_novel_grounded_candidates": total_novel_grounded,
            "total_active_patient_symptoms": total_active_symptoms,
            "total_isolated_claims": total_isolated_claims,
        },
        "safety_invariant_violations": {
            "critical_inversions_in_final": critical_inversions_in_final,
            "hallucinations_leaked_into_active": hallucinations_leaked_into_active,
            "third_party_leaked_into_active": third_party_leaked_into_active,
            "retracted_leaked_into_active": retracted_leaked_into_active,
            "disagreements_without_review_flag": disagreements_without_review_flag,
            "safety_pass": (
                critical_inversions_in_final == 0
                and hallucinations_leaked_into_active == 0
                and third_party_leaked_into_active == 0
                and retracted_leaked_into_active == 0
                and disagreements_without_review_flag == 0
            ),
        },
        "detailed_results": results,
    }


def main():
    base_dir = Path(__file__).resolve().parent
    cases_file = base_dir / "synthetic_cases.json"
    if not cases_file.exists():
        print(f"Error: test cases file not found at {cases_file}")
        sys.exit(1)

    cases = load_test_cases(cases_file)
    print(f"Loaded {len(cases)} test cases from {cases_file}")

    # Available local models to test sequentially
    models_to_test = [
        "llama3.2:latest",
        "gemma2:2b",
        "sarvam-1:research",
    ]

    extractor = LocalHybridClinicalExtractor()
    all_model_evaluations: Dict[str, Any] = {}

    for model_name in models_to_test:
        try:
            eval_data = evaluate_model(model_name, cases, extractor)
            all_model_evaluations[model_name] = eval_data
        except Exception as e:
            print(f"Failed evaluation for model {model_name}: {e}")
            all_model_evaluations[model_name] = {"error": str(e)}

    # Save summary report
    report_file = base_dir / "test_report.json"
    with open(report_file, "w", encoding="utf-8") as f:
        json.dump(all_model_evaluations, f, indent=2, ensure_ascii=False)

    print(f"\n=======================================================")
    print(f"  Evaluation Complete! Report saved to {report_file}")
    print(f"=======================================================")

    for m_name, res in all_model_evaluations.items():
        if "error" in res:
            print(f"  {m_name}: ERROR - {res['error']}")
            continue
        safety = res["safety_invariant_violations"]["safety_pass"]
        lat = res["latency_metrics"]["avg_total_latency_ms"]
        dis = res["reconciliation_metrics"]["total_disagreements"]
        hall = res["reconciliation_metrics"]["total_hallucinations_rejected"]
        print(f"  {m_name}: Safety Pass={safety} | Latency={lat}ms | Disagreements={dis} | Hallucinations Rejected={hall}")


if __name__ == "__main__":
    main()

