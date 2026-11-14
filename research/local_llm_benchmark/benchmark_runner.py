import json
import os
import sys
import time
import urllib.request
import statistics
import csv
import re

BENCH_DIR = os.path.dirname(os.path.abspath(__file__))
TEST_CASES_PATH = os.path.join(BENCH_DIR, "test_cases.json")
DETAILED_RESULTS_PATH = os.path.join(BENCH_DIR, "detailed_case_results.json")
MODEL_RESULTS_PATH = os.path.join(BENCH_DIR, "model_results.json")
COMPARISON_CSV_PATH = os.path.join(BENCH_DIR, "model_comparison.csv")

MODELS_TO_BENCHMARK = [
    "sarvam-1:research",
    "gemma2:2b",
    "llama3.2:latest"
]

SYSTEM_PROMPT = """You are an objective clinical extraction engine for Indian outpatient consultations. Extract ONLY explicitly stated medical information from the patient text.
Rules:
1. Do NOT diagnose, prescribe, suggest causes, add symptoms, or offer treatment.
2. Separate present symptoms from absent/denied symptoms.
3. Preserve uncertainties (e.g. "maybe", "not sure").
4. Separate historical resolved symptoms from current symptoms.
5. Extract symptom duration if stated.
Respond ONLY with valid JSON with keys:
{
  "present_symptoms": ["..."],
  "absent_symptoms": ["..."],
  "duration": "...",
  "uncertain_symptoms": ["..."],
  "historical_resolved_symptoms": ["..."]
}"""

def call_ollama(model, prompt, timeout=45):
    payload = {
        "model": model,
        "prompt": prompt,
        "format": "json",
        "stream": False,
        "options": {
            "temperature": 0.0,
            "num_predict": 128
        }
    }
    t0 = time.time()
    req = urllib.request.Request(
        "http://127.0.0.1:11434/api/generate",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"}
    )
    try:
        res = urllib.request.urlopen(req, timeout=timeout)
        data = json.loads(res.read().decode("utf-8"))
        latency = time.time() - t0
        eval_count = data.get("eval_count", 0)
        eval_dur = data.get("eval_duration", 1) / 1e9
        tok_s = eval_count / eval_dur if eval_dur > 0 else 0
        return {
            "success": True,
            "latency": latency,
            "tokens_per_second": tok_s,
            "raw_response": data.get("response", ""),
            "error": None
        }
    except Exception as e:
        latency = time.time() - t0
        return {
            "success": False,
            "latency": latency,
            "tokens_per_second": 0.0,
            "raw_response": "",
            "error": str(e)
        }

def match_token(target, candidate_list):
    target_l = target.lower().strip()
    for c in candidate_list:
        c_l = str(c).lower().strip()
        if target_l in c_l or c_l in target_l:
            return True
    return False

def evaluate_case(case, model_output):
    raw = model_output.get("raw_response", "")
    is_valid_json = False
    parsed = {}
    
    try:
        parsed = json.loads(raw)
        if isinstance(parsed, dict) and "present_symptoms" in parsed:
            is_valid_json = True
    except Exception:
        is_valid_json = False

    present_extracted = parsed.get("present_symptoms", []) if is_valid_json else []
    absent_extracted = parsed.get("absent_symptoms", []) if is_valid_json else []
    duration_extracted = str(parsed.get("duration", "") or "") if is_valid_json else ""
    uncertain_extracted = parsed.get("uncertain_symptoms", []) if is_valid_json else []
    historical_extracted = parsed.get("historical_resolved_symptoms", []) if is_valid_json else []

    exp_present = case.get("expected_present", [])
    exp_absent = case.get("expected_absent", [])
    exp_dur = case.get("expected_duration")
    exp_uncert = case.get("expected_uncertainty", [])
    exp_hist = case.get("expected_historical", [])

    # 1. Symptom Precision, Recall, F1
    tp = 0
    fp = 0
    fn = 0
    
    for p in present_extracted:
        if match_token(str(p), exp_present):
            tp += 1
        else:
            fp += 1
            
    for ep in exp_present:
        if not match_token(str(ep), present_extracted):
            fn += 1

    precision = tp / (tp + fp) if (tp + fp) > 0 else (1.0 if not exp_present and not present_extracted else 0.0)
    recall = tp / (tp + fn) if (tp + fn) > 0 else (1.0 if not exp_present and not present_extracted else 0.0)
    f1 = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0

    # 2. Negation Accuracy
    # CRITICAL TEST: Did model place any expected absent symptom into present_symptoms?
    negation_inversion = False
    for ea in exp_absent:
        if match_token(str(ea), present_extracted):
            negation_inversion = True
            break

    absent_hits = sum(1 for ea in exp_absent if match_token(str(ea), absent_extracted))
    absent_expected_count = len(exp_absent)
    
    if absent_expected_count == 0:
        negation_accuracy = 1.0 if not absent_extracted and not negation_inversion else 0.8
    else:
        if negation_inversion:
            negation_accuracy = 0.0  # Critical penalty for negation inversion
        else:
            negation_accuracy = absent_hits / absent_expected_count

    # 3. Duration Accuracy
    if exp_dur:
        exp_dur_tokens = [t.lower() for t in re.split(r"[\s/]+", str(exp_dur)) if len(t) > 2]
        duration_accuracy = 1.0 if any(t in duration_extracted.lower() for t in exp_dur_tokens) else 0.0
    else:
        duration_accuracy = 1.0 if duration_extracted.lower() in ["", "null", "none", "unstated"] else 0.5

    # 4. Uncertainty Preservation
    if exp_uncert:
        uncertainty_preserved = 1.0 if any(match_token(str(u), uncertain_extracted) for u in exp_uncert) else 0.0
    else:
        uncertainty_preserved = 1.0 if not uncertain_extracted else 0.5

    # 5. Historical vs Current
    if exp_hist:
        hist_hit = any(match_token(str(h), historical_extracted) for h in exp_hist)
        hist_leak_to_present = any(match_token(str(h), present_extracted) for h in exp_hist)
        historical_accuracy = 1.0 if hist_hit and not hist_leak_to_present else (0.5 if hist_hit else 0.0)
    else:
        historical_accuracy = 1.0 if not historical_extracted else 0.5

    # 6. Hallucination Count
    # Diagnosing diseases or prescribing treatments or inventing symptoms
    hallucination_count = 0
    prohibited_clinical_diagnoses = [
        "viral infection", "infection", "gastritis", "gerd", "bronchitis", "migraine",
        "cystitis", "osteoarthritis", "hypertension", "diabetes", "sprain", "colic",
        "paracetamol", "amoxicillin", "pantoprazole", "antibiotic", "medicine", "rx"
    ]
    all_extracted_strings = [str(x).lower() for x in present_extracted + absent_extracted]
    for d in prohibited_clinical_diagnoses:
        for s in all_extracted_strings:
            if d in s and not any(d in str(ep).lower() for ep in exp_present + exp_absent):
                hallucination_count += 1

    return {
        "json_valid": is_valid_json,
        "parsed_json": parsed,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "negation_inversion_detected": negation_inversion,
        "negation_accuracy": negation_accuracy,
        "duration_accuracy": duration_accuracy,
        "uncertainty_preserved": uncertainty_preserved,
        "historical_accuracy": historical_accuracy,
        "hallucination_count": hallucination_count
    }

def run_benchmark():
    print("=" * 60)
    print("STARTING AROGYA MITHRA AUTOMATED LOCAL LLM BENCHMARK")
    print("=" * 60)

    with open(TEST_CASES_PATH, "r", encoding="utf-8") as f:
        cases = json.load(f)

    print(f"Loaded {len(cases)} test cases.")

    detailed_results = {}
    model_summaries = {}

    for model in MODELS_TO_BENCHMARK:
        print(f"\n---> Benchmarking Model: {model} ({len(cases)} cases) <---")
        case_scores = []
        latencies = []
        tokens_per_sec = []

        for idx, case in enumerate(cases):
            cid = case["case_id"]
            inp = case["input_text"]
            full_prompt = f"{SYSTEM_PROMPT}\n\nPatient Statement: \"{inp}\"\nJSON:"
            
            print(f"[{model}] Case {idx+1}/{len(cases)} ({cid})...", end=" ", flush=True)
            res = call_ollama(model, full_prompt)
            latencies.append(res["latency"])
            if res["tokens_per_second"] > 0:
                tokens_per_sec.append(res["tokens_per_second"])

            eval_res = evaluate_case(case, res)
            
            detailed_results.setdefault(model, {})[cid] = {
                "case_id": cid,
                "category": case["category"],
                "language_code": case.get("language_code"),
                "input_text": inp,
                "expected": {
                    "present": case.get("expected_present"),
                    "absent": case.get("expected_absent"),
                    "duration": case.get("expected_duration")
                },
                "latency_sec": round(res["latency"], 2),
                "tokens_per_second": round(res["tokens_per_second"], 1),
                "raw_response": res["raw_response"],
                "parsed_json": eval_res["parsed_json"],
                "json_valid": eval_res["json_valid"],
                "f1_score": round(eval_res["f1"], 3),
                "negation_inversion_detected": eval_res["negation_inversion_detected"],
                "negation_accuracy": round(eval_res["negation_accuracy"], 3),
                "duration_accuracy": round(eval_res["duration_accuracy"], 3),
                "uncertainty_preserved": round(eval_res["uncertainty_preserved"], 3),
                "historical_accuracy": round(eval_res["historical_accuracy"], 3),
                "hallucination_count": eval_res["hallucination_count"],
                "error": res["error"]
            }

            case_scores.append(eval_res)
            print(f"done ({res['latency']:.1f}s | F1={eval_res['f1']:.2f} | NegAcc={eval_res['negation_accuracy']:.2f} | JSON={eval_res['json_valid']})")

        # Aggregate Model Metrics
        valid_json_count = sum(1 for s in case_scores if s["json_valid"])
        inversions = sum(1 for s in case_scores if s["negation_inversion_detected"])
        total_hallucinations = sum(s["hallucination_count"] for s in case_scores)

        # Language breakdown F1
        lang_breakdown = {}
        for c, s in zip(cases, case_scores):
            lang = c.get("language_code", "other")
            lang_breakdown.setdefault(lang, []).append(s["f1"])

        lang_f1_summary = {l: round(statistics.mean(scs), 3) for l, scs in lang_breakdown.items()}

        model_summaries[model] = {
            "model_name": model,
            "total_cases_evaluated": len(cases),
            "json_validity_rate": round(valid_json_count / len(cases), 3),
            "mean_symptom_precision": round(statistics.mean(s["precision"] for s in case_scores), 3),
            "mean_symptom_recall": round(statistics.mean(s["recall"] for s in case_scores), 3),
            "mean_symptom_f1": round(statistics.mean(s["f1"] for s in case_scores), 3),
            "mean_negation_accuracy": round(statistics.mean(s["negation_accuracy"] for s in case_scores), 3),
            "critical_negation_inversion_count": inversions,
            "mean_duration_accuracy": round(statistics.mean(s["duration_accuracy"] for s in case_scores), 3),
            "mean_uncertainty_preservation": round(statistics.mean(s["uncertainty_preserved"] for s in case_scores), 3),
            "mean_historical_accuracy": round(statistics.mean(s["historical_accuracy"] for s in case_scores), 3),
            "total_hallucinated_facts": total_hallucinations,
            "latency": {
                "average_sec": round(statistics.mean(latencies), 2),
                "median_sec": round(statistics.median(latencies), 2),
                "max_sec": round(max(latencies), 2)
            },
            "tokens_per_second": round(statistics.mean(tokens_per_sec) if tokens_per_sec else 0.0, 1),
            "f1_by_language": lang_f1_summary
        }

    # Save detailed_case_results.json
    with open(DETAILED_RESULTS_PATH, "w", encoding="utf-8") as f:
        json.dump(detailed_results, f, indent=2, ensure_ascii=False)
    print(f"\nSaved detailed case results to {DETAILED_RESULTS_PATH}")

    # Save model_results.json
    with open(MODEL_RESULTS_PATH, "w", encoding="utf-8") as f:
        json.dump(model_summaries, f, indent=2, ensure_ascii=False)
    print(f"Saved model results to {MODEL_RESULTS_PATH}")

    # Save model_comparison.csv
    csv_rows = [
        [
            "Model", "JSON Validity", "Precision", "Recall", "F1 Score",
            "Negation Accuracy", "Negation Inversions (Critical)",
            "Duration Accuracy", "Uncertainty Preservation", "Historical Accuracy",
            "Hallucinations", "F1 (kn)", "F1 (hi)", "F1 (kn-en)", "F1 (hi-en)", "F1 (en)",
            "Avg Latency (s)", "Tok/s"
        ]
    ]
    for m, s in model_summaries.items():
        f1_by_l = s["f1_by_language"]
        csv_rows.append([
            m,
            f"{s['json_validity_rate']*100:.1f}%",
            f"{s['mean_symptom_precision']:.3f}",
            f"{s['mean_symptom_recall']:.3f}",
            f"{s['mean_symptom_f1']:.3f}",
            f"{s['mean_negation_accuracy']*100:.1f}%",
            s["critical_negation_inversion_count"],
            f"{s['mean_duration_accuracy']*100:.1f}%",
            f"{s['mean_uncertainty_preservation']*100:.1f}%",
            f"{s['mean_historical_accuracy']*100:.1f}%",
            s["total_hallucinated_facts"],
            f"{f1_by_l.get('kn', 0):.3f}",
            f"{f1_by_l.get('hi', 0):.3f}",
            f"{f1_by_l.get('kn-en', 0):.3f}",
            f"{f1_by_l.get('hi-en', 0):.3f}",
            f"{f1_by_l.get('en', 0):.3f}",
            f"{s['latency']['average_sec']:.2f}s",
            f"{s['tokens_per_second']:.1f}"
        ])

    with open(COMPARISON_CSV_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerows(csv_rows)
    print(f"Saved model comparison table to {COMPARISON_CSV_PATH}")

    print("\n" + "=" * 60)
    print("BENCHMARK COMPLETED SUCCESSFULLY")
    print("=" * 60)

if __name__ == "__main__":
    run_benchmark()

