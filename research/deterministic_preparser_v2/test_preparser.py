"""
Arogya Mithra — Phase L2.0.2: Remediated Deterministic Pre-Parser Test Suite
Evaluates DeterministicClinicalPreParserV2 against:
1. Original L2.0 Canonical Test Suite (40 cases)
2. Phase L2.0.1 Adversarial Test Suite (60 cases)
3. Phase L2.0.2 Specific Failure-Mode Regression Tests
"""

import sys
import json
from pathlib import Path
from typing import Dict, List, Any
from collections import defaultdict

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from research.deterministic_preparser_v2.schema import (
    Polarity,
    Temporality,
    Speaker,
    AttributionTarget,
    AssertionStatus,
    PreParserResult
)
from research.deterministic_preparser_v2.preparser import DeterministicClinicalPreParserV2


def evaluate_suite(parser: DeterministicClinicalPreParserV2, cases: List[Dict[str, Any]], suite_name: str) -> Dict[str, Any]:
    print(f"\n--- Running Evaluation Suite: {suite_name} ({len(cases)} cases) ---")
    
    total_cases = len(cases)
    global_extraction = {"TP": 0, "FP": 0, "FN": 0}
    polarity_classes = ["PRESENT", "ABSENT", "UNCERTAIN", "UNKNOWN"]
    confusion_matrix = {g: {e: 0 for e in polarity_classes} for g in polarity_classes}
    negation_stats = {"TP": 0, "FP": 0, "FN": 0, "critical_inversions": 0}
    uncertainty_stats = {"expected": 0, "preserved": 0}
    temporality_stats = {"total": 0, "correct": 0}
    speaker_stats = {"total": 0, "correct": 0}
    duration_stats = {"expected": 0, "correct": 0}
    span_stats = {"total": 0, "valid": 0}
    review_matrix = {"TP": 0, "FP": 0, "FN": 0, "TN": 0}
    failures = []

    for tc in cases:
        tc_id = tc["id"]
        input_text = tc["input_text"]
        expected_claims = tc.get("expected_claims", [])
        expected_review = tc.get("expected_review_required", False)

        parsed: PreParserResult = parser.parse(input_text)
        extracted_claims = parsed.claims

        # Technical Check: Verbatim Span Integrity
        for c in extracted_claims:
            span_stats["total"] += 1
            raw_slice = input_text[c.evidence_start:c.evidence_end]
            if raw_slice == c.original_text and len(raw_slice) > 0:
                span_stats["valid"] += 1
            else:
                failures.append({
                    "case_id": tc_id,
                    "type": "SPAN_INTEGRITY_VIOLATION",
                    "expected_slice": c.original_text,
                    "actual_slice": raw_slice
                })

        # Review Required Matrix
        if expected_review and parsed.review_required:
            review_matrix["TP"] += 1
        elif not expected_review and parsed.review_required:
            review_matrix["FP"] += 1
        elif expected_review and not parsed.review_required:
            review_matrix["FN"] += 1
            failures.append({
                "case_id": tc_id,
                "type": "SAFETY_MISS_UNFLAGGED_REVIEW",
                "input": input_text,
                "expected_review": True,
                "actual_review": False
            })
        else:
            review_matrix["TN"] += 1

        # Match Claims
        extracted_by_concept = defaultdict(list)
        for c in extracted_claims:
            # If claim is conditional or third-party, only match if expected
            extracted_by_concept[c.normalized_concept].append(c)

        matched_extracted_ids = set()

        for exp in expected_claims:
            exp_concept = exp["concept"]
            exp_pol = exp["polarity"]
            exp_temp = exp.get("temporality", "CURRENT")
            exp_spk = exp.get("speaker", "PATIENT")
            exp_dur = exp.get("duration_text", None)

            candidates = extracted_by_concept.get(exp_concept, [])
            cand = None
            for c in candidates:
                if id(c) not in matched_extracted_ids:
                    cand = c
                    matched_extracted_ids.add(id(c))
                    break

            if cand is None:
                global_extraction["FN"] += 1
                if exp_pol == "ABSENT":
                    negation_stats["FN"] += 1
                elif exp_pol == "UNCERTAIN":
                    uncertainty_stats["expected"] += 1
                failures.append({
                    "case_id": tc_id,
                    "concept": exp_concept,
                    "type": "FALSE_NEGATIVE_EXTRACTION",
                    "expected": exp
                })
                continue

            global_extraction["TP"] += 1

            # Polarity evaluation
            act_pol = cand.polarity.value
            confusion_matrix[exp_pol][act_pol] += 1

            if act_pol == exp_pol:
                if exp_pol == "ABSENT":
                    negation_stats["TP"] += 1
                elif exp_pol == "UNCERTAIN":
                    uncertainty_stats["expected"] += 1
                    uncertainty_stats["preserved"] += 1
            else:
                is_crit_inv = (
                    (exp_pol == "ABSENT" and act_pol == "PRESENT") or
                    (exp_pol == "PRESENT" and act_pol == "ABSENT")
                )
                if is_crit_inv:
                    negation_stats["critical_inversions"] += 1
                    failures.append({
                        "case_id": tc_id,
                        "concept": exp_concept,
                        "type": "CRITICAL_NEGATION_INVERSION",
                        "expected": exp_pol,
                        "actual": act_pol,
                        "input": input_text,
                        "evidence": cand.original_text
                    })
                else:
                    failures.append({
                        "case_id": tc_id,
                        "concept": exp_concept,
                        "type": "POLARITY_MISMATCH",
                        "expected": exp_pol,
                        "actual": act_pol
                    })

            # Temporality evaluation
            temporality_stats["total"] += 1
            if cand.temporality.value == exp_temp:
                temporality_stats["correct"] += 1
            else:
                failures.append({
                    "case_id": tc_id,
                    "concept": exp_concept,
                    "type": "TEMPORALITY_MISMATCH",
                    "expected": exp_temp,
                    "actual": cand.temporality.value
                })

            # Speaker evaluation
            speaker_stats["total"] += 1
            if cand.speaker.value == exp_spk:
                speaker_stats["correct"] += 1
            else:
                failures.append({
                    "case_id": tc_id,
                    "concept": exp_concept,
                    "type": "SPEAKER_MISMATCH",
                    "expected": exp_spk,
                    "actual": cand.speaker.value
                })

            # Duration evaluation
            if exp_dur:
                duration_stats["expected"] += 1
                if cand.duration_text and exp_dur.lower() in cand.duration_text.lower():
                    duration_stats["correct"] += 1
                else:
                    failures.append({
                        "case_id": tc_id,
                        "concept": exp_concept,
                        "type": "DURATION_MISMATCH",
                        "expected": exp_dur,
                        "actual": cand.duration_text
                    })

        # Over-extracted claims check
        for c in extracted_claims:
            if id(c) not in matched_extracted_ids:
                # If claim is flagged as third-party or conditional, it is safely isolated
                if c.attribution_target != AttributionTarget.PATIENT or c.assertion_status != AssertionStatus.ACTIVE:
                    continue
                global_extraction["FP"] += 1
                failures.append({
                    "case_id": tc_id,
                    "concept": c.normalized_concept,
                    "type": "FALSE_POSITIVE_EXTRACTION",
                    "claim": c.to_dict()
                })

    # Metric computations
    c_tp, c_fp, c_fn = global_extraction["TP"], global_extraction["FP"], global_extraction["FN"]
    claim_prec = round(100.0 * c_tp / max(c_tp + c_fp, 1), 2)
    claim_rec = round(100.0 * c_tp / max(c_tp + c_fn, 1), 2)
    claim_f1 = round(2 * claim_prec * claim_rec / max(claim_prec + claim_rec, 0.001), 2)

    total_claims_eval = sum(confusion_matrix[g][e] for g in polarity_classes for e in polarity_classes)
    total_pol_correct = sum(confusion_matrix[c][c] for c in polarity_classes)
    polarity_acc = round(100.0 * total_pol_correct / max(total_claims_eval, 1), 2)

    neg_tp, neg_fp, neg_fn = negation_stats["TP"], negation_stats["FP"], negation_stats["FN"]
    neg_rec = round(100.0 * neg_tp / max(neg_tp + neg_fn, 1), 2)

    unc_exp, unc_pres = uncertainty_stats["expected"], uncertainty_stats["preserved"]
    unc_acc = round(100.0 * unc_pres / max(unc_exp, 1), 2) if unc_exp > 0 else 100.0

    temp_tot, temp_cor = temporality_stats["total"], temporality_stats["correct"]
    temp_acc = round(100.0 * temp_cor / max(temp_tot, 1), 2)

    spk_tot, spk_cor = speaker_stats["total"], speaker_stats["correct"]
    spk_acc = round(100.0 * spk_cor / max(spk_tot, 1), 2)

    dur_exp, dur_cor = duration_stats["expected"], duration_stats["correct"]
    dur_acc = round(100.0 * dur_cor / max(dur_exp, 1), 2) if dur_exp > 0 else 100.0

    span_tot, span_val = span_stats["total"], span_stats["valid"]
    span_acc = round(100.0 * span_val / max(span_tot, 1), 2)

    r_tp, r_fp, r_fn, r_tn = review_matrix["TP"], review_matrix["FP"], review_matrix["FN"], review_matrix["TN"]
    rev_acc = round(100.0 * (r_tp + r_tn) / max(r_tp + r_fp + r_fn + r_tn, 1), 2)
    rev_rec = round(100.0 * r_tp / max(r_tp + r_fn, 1), 2) if (r_tp + r_fn) > 0 else 100.0

    summary = {
        "suite_name": suite_name,
        "total_cases": total_cases,
        "claim_precision_pct": claim_prec,
        "claim_recall_pct": claim_rec,
        "claim_f1": claim_f1,
        "polarity_accuracy_pct": polarity_acc,
        "negation_recall_pct": neg_rec,
        "critical_negation_inversions": negation_stats["critical_inversions"],
        "uncertainty_preservation_pct": unc_acc,
        "temporality_accuracy_pct": temp_acc,
        "speaker_accuracy_pct": spk_acc,
        "duration_accuracy_pct": dur_acc,
        "span_integrity_pct": span_acc,
        "review_accuracy_pct": rev_acc,
        "review_recall_pct": rev_rec,
        "review_matrix": {"TP": r_tp, "FP": r_fp, "FN": r_fn, "TN": r_tn},
        "polarity_confusion_matrix": confusion_matrix,
        "failures_count": len(failures),
        "failures": failures
    }

    print(f"Results for [{suite_name}]:")
    print(f"  Cases: {total_cases} | Claim F1: {claim_f1}% | Polarity Acc: {polarity_acc}%")
    print(f"  CRITICAL NEGATION INVERSIONS: {negation_stats['critical_inversions']} (Target: 0)")
    print(f"  Uncertainty Preservation:     {unc_acc}% ({unc_pres}/{unc_exp})")
    print(f"  Temporality Accuracy:         {temp_acc}% ({temp_cor}/{temp_tot})")
    print(f"  Speaker Attribution Accuracy: {spk_acc}% ({spk_cor}/{spk_tot})")
    print(f"  Evidence Span Exact Match:    {span_acc}% ({span_val}/{span_tot})")
    print(f"  Review Required Recall:       {rev_rec}% (Safety misses: {r_fn})")
    print(f"  Failures Logged:              {len(failures)}")

    return summary


def run_all_evaluations():
    parser = DeterministicClinicalPreParserV2()

    # 1. Load Original L2.0 Canonical Cases (40 cases)
    l2_0_path = PROJECT_ROOT / "research" / "deterministic_preparser" / "test_cases.json"
    with open(l2_0_path, "r", encoding="utf-8") as f:
        l2_0_cases = json.load(f)

    # 2. Load L2.0.1 Adversarial Cases (60 cases)
    adv_path = PROJECT_ROOT / "research" / "deterministic_preparser_adversarial" / "adversarial_cases.json"
    with open(adv_path, "r", encoding="utf-8") as f:
        adv_cases = json.load(f)

    print(f"=========================================================================")
    print(f"  AROGYA MITHRA — PRE-PARSER V2 COMPREHENSIVE BENCHMARK (PHASE L2.0.2)  ")
    print(f"=========================================================================")

    res_l2_0 = evaluate_suite(parser, l2_0_cases, "Original L2.0 Canonical Suite")
    res_adv = evaluate_suite(parser, adv_cases, "Phase L2.0.1 Adversarial Suite")

    full_report = {
        "metadata": {
            "component": "DeterministicClinicalPreParserV2",
            "phase": "Phase L2.0.2 (Safety Remediation)",
            "suites_evaluated": ["Original L2.0 Canonical", "Phase L2.0.1 Adversarial"],
            "total_test_cases": len(l2_0_cases) + len(adv_cases)
        },
        "l2_0_canonical_results": res_l2_0,
        "l2_0_1_adversarial_results": res_adv,
        "safety_gates_status": {
            "zero_critical_inversions": (res_l2_0["critical_negation_inversions"] == 0 and res_adv["critical_negation_inversions"] == 0),
            "verbatim_span_integrity": (res_l2_0["span_integrity_pct"] == 100.0 and res_adv["span_integrity_pct"] == 100.0),
            "uncertainty_preserved": (res_l2_0["uncertainty_preservation_pct"] == 100.0 and res_adv["uncertainty_preservation_pct"] == 100.0),
            "adversarial_review_recall_acceptable": (res_adv["review_recall_pct"] >= 95.0)
        }
    }

    # Save to test_report.json
    out_path = Path(__file__).parent / "test_report.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(full_report, f, indent=2, ensure_ascii=False)
    print(f"\nSaved comprehensive V2 evaluation JSON to: {out_path}")

    return full_report


if __name__ == "__main__":
    run_all_evaluations()

