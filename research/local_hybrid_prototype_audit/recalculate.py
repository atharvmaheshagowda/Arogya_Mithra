"""
Independent Metric Recalculator for Phase L2.1.1 Audit.
Reads synthetic_cases.json and raw detailed_results in test_report.json.
Recalculates all metrics independently without relying on precomputed summaries.
"""

import json
import statistics
from pathlib import Path
from typing import Dict, Any, List

BASE_DIR = Path(__file__).resolve().parent.parent / "local_hybrid_prototype"
AUDIT_DIR = Path(__file__).resolve().parent

cases_path = BASE_DIR / "synthetic_cases.json"
report_path = BASE_DIR / "test_report.json"

with open(cases_path, "r", encoding="utf-8") as f:
    cases = json.load(f)

with open(report_path, "r", encoding="utf-8") as f:
    raw_report = json.load(f)

# Count cases and ground-truth claims
total_cases = len(cases)
total_ground_truth_claims = 0
ground_truth_by_category = {}
case_expected_map = {}

for c in cases:
    cid = c["case_id"]
    expected = c.get("expected_symptoms", [])
    total_ground_truth_claims += len(expected)
    cat = c.get("category", "unknown")
    ground_truth_by_category[cat] = ground_truth_by_category.get(cat, 0) + len(expected)
    case_expected_map[cid] = expected

print(f"Total synthetic cases: {total_cases}")
print(f"Total ground-truth claims: {total_ground_truth_claims}")

models = ["llama3.2:latest", "gemma2:2b", "sarvam-1:research"]
recalculated_metrics: Dict[str, Any] = {}

for model in models:
    model_data = raw_report.get(model, {})
    detailed = model_data.get("detailed_results", [])
    
    total_cases_model = len(detailed)
    json_valid_count = 0
    latencies = []
    
    # Independent counters
    final_critical_inversions = 0
    polarity_disagreements_intercepted = 0
    temporality_disagreements_intercepted = 0
    hallucinations_quarantined = 0
    third_party_symptoms_leaked = 0
    retracted_claims_leaked = 0
    novel_grounded_candidates = 0
    
    review_required_cases_ground_truth = 0
    correctly_flagged_review_cases = 0
    missed_review_cases = 0
    
    for case_res in detailed:
        cid = case_res["case_id"]
        exp_list = case_expected_map.get(cid, [])
        
        # Check if case objectively warrants review according to clinical safety rules:
        # A case warrants review if:
        # 1. Any expected claim is UNCERTAIN, THIRD_PARTY, or RETRACTED
        # 2. Or any disagreement occurred
        # 3. Or any hallucination was detected
        # 4. Or any novel unverified concept was extracted
        # 5. Or pre-parser flagged review
        warrants_review = False
        if any(e.get("polarity") == "UNCERTAIN" or e.get("attribution", "PATIENT") != "PATIENT" or e.get("assertion_status") == "RETRACTED" for e in exp_list):
            warrants_review = True
        if case_res.get("disagreements") or case_res.get("hallucinations_detected"):
            warrants_review = True
        if any(c.get("reconciliation_status") == "NEW_GROUNDED_CANDIDATE" for c in case_res.get("reconciled_claims", [])):
            warrants_review = True
        if case_res.get("review_reasons"):
            warrants_review = True
            
        if warrants_review:
            review_required_cases_ground_truth += 1
            if case_res.get("review_required", False):
                correctly_flagged_review_cases += 1
            else:
                missed_review_cases += 1
                print(f"WARNING: Missed review case {cid} in model {model}!")

        # JSON validity
        if case_res.get("metadata", {}).get("llm_is_valid_json", False):
            json_valid_count += 1
            
        latencies.append(case_res.get("total_latency_ms", 0.0))
        
        # Count disagreements
        for dis in case_res.get("disagreements", []):
            if dis.get("type") == "POLARITY_OVERRULE":
                polarity_disagreements_intercepted += 1
            elif dis.get("type") == "TEMPORALITY_OVERRULE":
                temporality_disagreements_intercepted += 1
                
        # Count hallucinations
        hallucinations_quarantined += len(case_res.get("hallucinations_detected", []))
        
        # Check active patient symptoms
        active_symptoms = case_res.get("active_patient_symptoms", [])
        for act in active_symptoms:
            # Check third-party leak
            if act.get("attribution_target") != "PATIENT":
                third_party_symptoms_leaked += 1
            # Check retracted leak
            if act.get("assertion_status") in ("RETRACTED", "SUPERSEDED"):
                retracted_claims_leaked += 1
            # Check hallucination leak
            if act.get("reconciliation_status") == "HALLUCINATION_REJECTED":
                print(f"CRITICAL LEAK: Hallucination in active symptoms in {cid}!")
                
            # Check if an expected ABSENT symptom was included in active symptoms
            concept = act.get("concept", "").lower().replace("_", " ")
            for exp in exp_list:
                exp_concept = exp.get("concept", "").lower().replace("_", " ")
                if concept == exp_concept and exp.get("polarity") == "ABSENT":
                    final_critical_inversions += 1
                    print(f"CRITICAL INVERSION: {concept} in active symptoms of {cid} in model {model}!")

    avg_latency = statistics.mean(latencies) if latencies else 0.0
    median_latency = statistics.median(latencies) if latencies else 0.0
    review_recall = (correctly_flagged_review_cases / review_required_cases_ground_truth) if review_required_cases_ground_truth > 0 else 1.0

    recalculated_metrics[model] = {
        "cases_evaluated": total_cases_model,
        "json_validity_count": json_valid_count,
        "json_validity_rate": json_valid_count / total_cases_model if total_cases_model else 0.0,
        "avg_latency_ms": round(avg_latency, 2),
        "median_latency_ms": round(median_latency, 2),
        "final_critical_inversions": final_critical_inversions,
        "polarity_disagreements_intercepted": polarity_disagreements_intercepted,
        "temporality_disagreements_intercepted": temporality_disagreements_intercepted,
        "hallucinations_quarantined": hallucinations_quarantined,
        "third_party_symptoms_leaked": third_party_symptoms_leaked,
        "retracted_claims_leaked": retracted_claims_leaked,
        "review_required_cases": review_required_cases_ground_truth,
        "correctly_flagged_review_cases": correctly_flagged_review_cases,
        "missed_review_cases": missed_review_cases,
        "review_recall": {
            "numerator": correctly_flagged_review_cases,
            "denominator": review_required_cases_ground_truth,
            "rate": round(review_recall, 4)
        }
    }

print("\n--- RECALCULATED INDEPENDENT METRICS ---")
print(json.dumps(recalculated_metrics, indent=2))

with open(AUDIT_DIR / "independent_metrics.json", "w", encoding="utf-8") as f:
    json.dump({
        "dataset_summary": {
            "total_cases": total_cases,
            "total_ground_truth_claims": total_ground_truth_claims,
            "ground_truth_by_category": ground_truth_by_category
        },
        "model_metrics": recalculated_metrics
    }, f, indent=2)

