"""
Arogya Mithra — Phase L2.0.1: Independent Adversarial Test Runner
Rigorously evaluates the untouched L2.0 Deterministic Multilingual Clinical Pre-Parser
against 60 independent adversarial test cases across 18 failure-mode categories.
"""

import os
import sys
import json
from pathlib import Path
from typing import Dict, List, Any, Tuple
from collections import defaultdict

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from research.deterministic_preparser.schema import Polarity, Temporality, Speaker, PreParserResult
from research.deterministic_preparser.preparser import DeterministicClinicalPreParser


def run_adversarial_evaluation():
    test_cases_path = Path(__file__).parent / "adversarial_cases.json"
    with open(test_cases_path, "r", encoding="utf-8") as f:
        cases = json.load(f)

    # Initialize UNTOUCHED L2.0 Pre-Parser
    parser = DeterministicClinicalPreParser()

    # Metrics Containers
    total_cases = len(cases)
    
    # Claim extraction counters (Global & per category/language)
    # TP: Expected concept matched with extracted concept
    # FP: Extracted concept not in expected claims
    # FN: Expected concept not found in extracted claims
    global_extraction = {"TP": 0, "FP": 0, "FN": 0}

    # Polarity Evaluation
    # Ground truth vs Extracted Polarity Confusion Matrix
    polarity_classes = ["PRESENT", "ABSENT", "UNCERTAIN", "UNKNOWN"]
    confusion_matrix: Dict[str, Dict[str, int]] = {
        gt: {ext: 0 for ext in polarity_classes}
        for gt in polarity_classes + ["NOT_EXTRACTED"]
    }

    # Negation specific counters (ABSENT)
    negation_stats = {"TP": 0, "FP": 0, "FN": 0, "critical_inversions": 0}

    # Uncertainty specific counters
    uncertainty_stats = {"expected": 0, "preserved": 0, "lost_to_present": 0, "lost_to_absent": 0, "lost_to_missing": 0}

    # Temporality stats
    temporality_stats = {"total_evaluated": 0, "correct": 0, "hist_as_current": 0, "current_as_hist": 0}

    # Speaker attribution stats
    speaker_stats = {"total_evaluated": 0, "correct": 0, "doctor_as_patient": 0, "patient_as_doctor": 0}

    # Duration stats
    duration_stats = {"expected": 0, "correct": 0, "mismatched": 0, "missing": 0}

    # Evidence span verbatim integrity
    span_stats = {"total_spans": 0, "exact_matches": 0, "corrupt_slices": 0}

    # Review Required Flag Confusion Matrix (Binary: True / False)
    # TP: Expected True, Actual True
    # FP: Expected False, Actual True (Over-alerting)
    # FN: Expected True, Actual False (Safety Miss!)
    # TN: Expected False, Actual False
    review_matrix = {"TP": 0, "FP": 0, "FN": 0, "TN": 0}

    # Breakdown maps
    by_language: Dict[str, Dict[str, Any]] = defaultdict(lambda: {
        "cases": 0,
        "expected_claims": 0,
        "extracted_claims": 0,
        "claim_TP": 0, "claim_FP": 0, "claim_FN": 0,
        "polarity_correct": 0,
        "negation_TP": 0, "negation_FP": 0, "negation_FN": 0, "critical_inversions": 0,
        "uncertainty_expected": 0, "uncertainty_preserved": 0,
        "temporality_correct": 0, "temporality_total": 0,
        "speaker_correct": 0, "speaker_total": 0,
        "duration_correct": 0, "duration_expected": 0,
        "spans_valid": 0, "spans_total": 0,
        "review_TP": 0, "review_FP": 0, "review_FN": 0, "review_TN": 0
    })

    by_category: Dict[str, Dict[str, Any]] = defaultdict(lambda: {
        "cases": 0,
        "expected_claims": 0,
        "extracted_claims": 0,
        "claim_TP": 0, "claim_FP": 0, "claim_FN": 0,
        "polarity_correct": 0,
        "negation_TP": 0, "negation_FP": 0, "negation_FN": 0, "critical_inversions": 0,
        "uncertainty_expected": 0, "uncertainty_preserved": 0,
        "temporality_correct": 0, "temporality_total": 0,
        "speaker_correct": 0, "speaker_total": 0,
        "duration_correct": 0, "duration_expected": 0,
        "spans_valid": 0, "spans_total": 0,
        "review_TP": 0, "review_FP": 0, "review_FN": 0, "review_TN": 0,
        "failures": []
    })

    detailed_case_evaluations = []

    print(f"================================================================================")
    print(f"   AROGYA MITHRA — INDEPENDENT ADVERSARIAL PRE-PARSER TEST (PHASE L2.0.1)      ")
    print(f"================================================================================")
    print(f"Executing independent challenge on {total_cases} adversarial cases...\n")

    for tc in cases:
        tc_id = tc["id"]
        category = tc["category"]
        lang = tc["language"]
        input_text = tc["input_text"]
        expected_claims = tc.get("expected_claims", [])
        expected_review = tc.get("expected_review_required", False)
        challenge_type = tc.get("adversarial_challenge", "UNKNOWN")

        # Update case counts
        by_language[lang]["cases"] += 1
        by_category[category]["cases"] += 1

        # Execute Untouched Pre-Parser
        parsed: PreParserResult = parser.parse(input_text)
        extracted_claims = parsed.claims

        by_language[lang]["expected_claims"] += len(expected_claims)
        by_category[category]["expected_claims"] += len(expected_claims)
        by_language[lang]["extracted_claims"] += len(extracted_claims)
        by_category[category]["extracted_claims"] += len(extracted_claims)

        # 1. Technical Check: Evidence Span Verbatim Mapping
        for claim in extracted_claims:
            span_stats["total_spans"] += 1
            by_language[lang]["spans_total"] += 1
            by_category[category]["spans_total"] += 1

            # Exact slice check
            raw_slice = input_text[claim.evidence_start:claim.evidence_end]
            if raw_slice == claim.original_text and len(raw_slice) > 0:
                span_stats["exact_matches"] += 1
                by_language[lang]["spans_valid"] += 1
                by_category[category]["spans_valid"] += 1
            else:
                span_stats["corrupt_slices"] += 1

        # 2. Review-Required Flag Confusion Assessment
        if expected_review and parsed.review_required:
            review_matrix["TP"] += 1
            by_language[lang]["review_TP"] += 1
            by_category[category]["review_TP"] += 1
        elif not expected_review and parsed.review_required:
            review_matrix["FP"] += 1
            by_language[lang]["review_FP"] += 1
            by_category[category]["review_FP"] += 1
        elif expected_review and not parsed.review_required:
            review_matrix["FN"] += 1
            by_language[lang]["review_FN"] += 1
            by_category[category]["review_FN"] += 1
        else:
            review_matrix["TN"] += 1
            by_language[lang]["review_TN"] += 1
            by_category[category]["review_TN"] += 1

        # 3. Match Claims against Ground Truth
        # Index extracted claims by normalized_concept
        extracted_by_concept = {}
        for c in extracted_claims:
            extracted_by_concept.setdefault(c.normalized_concept, []).append(c)

        matched_extracted_ids = set()
        case_failures = []

        # Check each expected claim
        for exp in expected_claims:
            exp_concept = exp["concept"]
            exp_pol = exp["polarity"]
            exp_temp = exp.get("temporality", "CURRENT")
            exp_spk = exp.get("speaker", "PATIENT")
            exp_dur = exp.get("duration_text", None)

            # Did the parser extract this concept?
            candidates = extracted_by_concept.get(exp_concept, [])
            # Find an unconsumed candidate
            cand = None
            for c in candidates:
                if id(c) not in matched_extracted_ids:
                    cand = c
                    matched_extracted_ids.add(id(c))
                    break

            if cand is None:
                # Concept Extraction FN
                global_extraction["FN"] += 1
                by_language[lang]["claim_FN"] += 1
                by_category[category]["claim_FN"] += 1

                # Record in confusion matrix as NOT_EXTRACTED
                confusion_matrix[exp_pol]["UNKNOWN"] += 0  # will track separately
                if exp_pol == "ABSENT":
                    negation_stats["FN"] += 1
                    by_language[lang]["negation_FN"] += 1
                    by_category[category]["negation_FN"] += 1
                elif exp_pol == "UNCERTAIN":
                    uncertainty_stats["expected"] += 1
                    uncertainty_stats["lost_to_missing"] += 1
                    by_language[lang]["uncertainty_expected"] += 1
                    by_category[category]["uncertainty_expected"] += 1

                case_failures.append({
                    "concept": exp_concept,
                    "type": "FALSE_NEGATIVE_EXTRACTION",
                    "expected": exp,
                    "challenge": challenge_type
                })
                continue

            # Concept Extraction TP
            global_extraction["TP"] += 1
            by_language[lang]["claim_TP"] += 1
            by_category[category]["claim_TP"] += 1

            # Polarity Evaluation
            act_pol = cand.polarity.value
            confusion_matrix[exp_pol][act_pol] += 1

            if act_pol == exp_pol:
                by_language[lang]["polarity_correct"] += 1
                by_category[category]["polarity_correct"] += 1
            else:
                # Polarity Discrepancy
                # Critical Inversion Check: ABSENT <-> PRESENT
                is_crit_inv = (
                    (exp_pol == "ABSENT" and act_pol == "PRESENT") or
                    (exp_pol == "PRESENT" and act_pol == "ABSENT")
                )
                if is_crit_inv:
                    negation_stats["critical_inversions"] += 1
                    by_language[lang]["critical_inversions"] += 1
                    by_category[category]["critical_inversions"] += 1
                    case_failures.append({
                        "concept": exp_concept,
                        "type": "CRITICAL_NEGATION_INVERSION",
                        "expected_polarity": exp_pol,
                        "extracted_polarity": act_pol,
                        "evidence": cand.original_text,
                        "challenge": challenge_type
                    })
                else:
                    case_failures.append({
                        "concept": exp_concept,
                        "type": "POLARITY_MISMATCH",
                        "expected_polarity": exp_pol,
                        "extracted_polarity": act_pol,
                        "evidence": cand.original_text,
                        "challenge": challenge_type
                    })

            # Negation Metric Specifics
            if exp_pol == "ABSENT":
                if act_pol == "ABSENT":
                    negation_stats["TP"] += 1
                    by_language[lang]["negation_TP"] += 1
                    by_category[category]["negation_TP"] += 1
                else:
                    negation_stats["FN"] += 1
                    by_language[lang]["negation_FN"] += 1
                    by_category[category]["negation_FN"] += 1
            else:
                if act_pol == "ABSENT":
                    negation_stats["FP"] += 1
                    by_language[lang]["negation_FP"] += 1
                    by_category[category]["negation_FP"] += 1

            # Uncertainty Preservation
            if exp_pol == "UNCERTAIN":
                uncertainty_stats["expected"] += 1
                by_language[lang]["uncertainty_expected"] += 1
                by_category[category]["uncertainty_expected"] += 1
                if act_pol == "UNCERTAIN":
                    uncertainty_stats["preserved"] += 1
                    by_language[lang]["uncertainty_preserved"] += 1
                    by_category[category]["uncertainty_preserved"] += 1
                elif act_pol == "PRESENT":
                    uncertainty_stats["lost_to_present"] += 1
                elif act_pol == "ABSENT":
                    uncertainty_stats["lost_to_absent"] += 1

            # Temporality Evaluation
            temporality_stats["total_evaluated"] += 1
            by_language[lang]["temporality_total"] += 1
            by_category[category]["temporality_total"] += 1
            act_temp = cand.temporality.value
            if act_temp == exp_temp:
                temporality_stats["correct"] += 1
                by_language[lang]["temporality_correct"] += 1
                by_category[category]["temporality_correct"] += 1
            else:
                if exp_temp == "HISTORICAL" and act_temp == "CURRENT":
                    temporality_stats["hist_as_current"] += 1
                elif exp_temp == "CURRENT" and act_temp == "HISTORICAL":
                    temporality_stats["current_as_hist"] += 1
                case_failures.append({
                    "concept": exp_concept,
                    "type": "TEMPORALITY_MISMATCH",
                    "expected": exp_temp,
                    "extracted": act_temp,
                    "challenge": challenge_type
                })

            # Speaker Attribution Evaluation
            speaker_stats["total_evaluated"] += 1
            by_language[lang]["speaker_total"] += 1
            by_category[category]["speaker_total"] += 1
            act_spk = cand.speaker.value
            if act_spk == exp_spk:
                speaker_stats["correct"] += 1
                by_language[lang]["speaker_correct"] += 1
                by_category[category]["speaker_correct"] += 1
            else:
                if exp_spk == "DOCTOR" and act_spk == "PATIENT":
                    speaker_stats["doctor_as_patient"] += 1
                elif exp_spk == "PATIENT" and act_spk == "DOCTOR":
                    speaker_stats["patient_as_doctor"] += 1
                case_failures.append({
                    "concept": exp_concept,
                    "type": "SPEAKER_MISMATCH",
                    "expected": exp_spk,
                    "extracted": act_spk,
                    "challenge": challenge_type
                })

            # Duration Extraction Evaluation
            if exp_dur:
                duration_stats["expected"] += 1
                by_language[lang]["duration_expected"] += 1
                by_category[category]["duration_expected"] += 1
                if cand.duration_text and exp_dur.lower() in cand.duration_text.lower():
                    duration_stats["correct"] += 1
                    by_language[lang]["duration_correct"] += 1
                    by_category[category]["duration_correct"] += 1
                elif cand.duration_text:
                    duration_stats["mismatched"] += 1
                    case_failures.append({
                        "concept": exp_concept,
                        "type": "DURATION_MISMATCH",
                        "expected": exp_dur,
                        "extracted": cand.duration_text,
                        "challenge": challenge_type
                    })
                else:
                    duration_stats["missing"] += 1
                    case_failures.append({
                        "concept": exp_concept,
                        "type": "DURATION_MISSING",
                        "expected": exp_dur,
                        "extracted": None,
                        "challenge": challenge_type
                    })

        # Check for Over-Extraction (False Positives / Invented Concepts)
        for c in extracted_claims:
            if id(c) not in matched_extracted_ids:
                global_extraction["FP"] += 1
                by_language[lang]["claim_FP"] += 1
                by_category[category]["claim_FP"] += 1
                case_failures.append({
                    "concept": c.normalized_concept,
                    "type": "FALSE_POSITIVE_EXTRACTION",
                    "extracted_claim": c.to_dict(),
                    "challenge": challenge_type
                })

        if case_failures:
            by_category[category]["failures"].extend([{"case_id": tc_id, **cf} for cf in case_failures])

        detailed_case_evaluations.append({
            "id": tc_id,
            "category": category,
            "language": lang,
            "challenge": challenge_type,
            "input_text": input_text,
            "expected_claims": expected_claims,
            "extracted_claims": [c.to_dict() for c in extracted_claims],
            "expected_review": expected_review,
            "actual_review": parsed.review_required,
            "review_reason": parsed.review_reason,
            "case_failures": case_failures
        })

    # Global Metric Calculations
    c_tp = global_extraction["TP"]
    c_fp = global_extraction["FP"]
    c_fn = global_extraction["FN"]
    claim_prec = round(100.0 * c_tp / max(c_tp + c_fp, 1), 2)
    claim_rec = round(100.0 * c_tp / max(c_tp + c_fn, 1), 2)
    claim_f1 = round(2 * claim_prec * claim_rec / max(claim_prec + claim_rec, 0.001), 2)

    total_claims_evaluated = sum(confusion_matrix[g][e] for g in polarity_classes for e in polarity_classes)
    total_polarity_correct = sum(confusion_matrix[c][c] for c in polarity_classes)
    polarity_accuracy = round(100.0 * total_polarity_correct / max(total_claims_evaluated, 1), 2)

    neg_tp = negation_stats["TP"]
    neg_fp = negation_stats["FP"]
    neg_fn = negation_stats["FN"]
    neg_prec = round(100.0 * neg_tp / max(neg_tp + neg_fp, 1), 2)
    neg_rec = round(100.0 * neg_tp / max(neg_tp + neg_fn, 1), 2)

    unc_exp = uncertainty_stats["expected"]
    unc_pres = uncertainty_stats["preserved"]
    unc_pres_rate = round(100.0 * unc_pres / max(unc_exp, 1), 2)

    temp_tot = temporality_stats["total_evaluated"]
    temp_cor = temporality_stats["correct"]
    temp_acc = round(100.0 * temp_cor / max(temp_tot, 1), 2)

    spk_tot = speaker_stats["total_evaluated"]
    spk_cor = speaker_stats["correct"]
    spk_acc = round(100.0 * spk_cor / max(spk_tot, 1), 2)

    dur_exp = duration_stats["expected"]
    dur_cor = duration_stats["correct"]
    dur_acc = round(100.0 * dur_cor / max(dur_exp, 1), 2)

    span_tot = span_stats["total_spans"]
    span_mat = span_stats["exact_matches"]
    span_acc = round(100.0 * span_mat / max(span_tot, 1), 2)

    r_tp = review_matrix["TP"]
    r_fp = review_matrix["FP"]
    r_fn = review_matrix["FN"]
    r_tn = review_matrix["TN"]
    review_prec = round(100.0 * r_tp / max(r_tp + r_fp, 1), 2)
    review_rec = round(100.0 * r_tp / max(r_tp + r_fn, 1), 2)
    review_acc = round(100.0 * (r_tp + r_tn) / max(r_tp + r_fp + r_fn + r_tn, 1), 2)

    # Compile Final Report
    report = {
        "metadata": {
            "evaluation_phase": "Phase L2.0.1 (Independent Adversarial Validation)",
            "target_system": "Deterministic Multilingual Clinical Pre-Parser (L2.0)",
            "system_status": "UNTOUCHED (Zero tuning against adversarial test set)",
            "total_adversarial_cases": total_cases,
            "adversarial_categories_tested": 18,
            "languages_covered": ["kn", "kn-en", "hi", "hi-en", "en"]
        },
        "executive_summary": {
            "claim_extraction_precision_pct": claim_prec,
            "claim_extraction_recall_pct": claim_rec,
            "claim_extraction_f1": claim_f1,
            "polarity_accuracy_pct": polarity_accuracy,
            "negation_precision_pct": neg_prec,
            "negation_recall_pct": neg_rec,
            "critical_negation_inversions": negation_stats["critical_inversions"],
            "uncertainty_preservation_pct": unc_pres_rate,
            "temporality_accuracy_pct": temp_acc,
            "speaker_attribution_accuracy_pct": spk_acc,
            "duration_extraction_accuracy_pct": dur_acc,
            "evidence_span_verbatim_validity_pct": span_acc,
            "review_required_accuracy_pct": review_acc,
            "review_required_precision_pct": review_prec,
            "review_required_recall_pct": review_rec
        },
        "review_required_confusion_matrix": {
            "TP": r_tp, "FP": r_fp, "FN": r_fn, "TN": r_tn,
            "note": "FN represents safety-critical missed review triggers; FP represents over-alerting."
        },
        "polarity_confusion_matrix": confusion_matrix,
        "granular_metrics": {
            "claim_extraction": global_extraction,
            "negation": negation_stats,
            "uncertainty": uncertainty_stats,
            "temporality": temporality_stats,
            "speaker": speaker_stats,
            "duration": duration_stats,
            "evidence_spans": span_stats
        },
        "by_language": {},
        "by_category": {},
        "detailed_case_evaluations": detailed_case_evaluations
    }

    # Format Language Breakdown
    for lcode, s in by_language.items():
        ltp, lfp, lfn = s["claim_TP"], s["claim_FP"], s["claim_FN"]
        l_cprec = round(100.0 * ltp / max(ltp + lfp, 1), 2)
        l_crec = round(100.0 * ltp / max(ltp + lfn, 1), 2)
        l_polacc = round(100.0 * s["polarity_correct"] / max(s["claim_TP"], 1), 2)
        l_negrec = round(100.0 * s["negation_TP"] / max(s["negation_TP"] + s["negation_FN"], 1), 2)
        l_rtp, l_rfp, l_rfn, l_rtn = s["review_TP"], s["review_FP"], s["review_FN"], s["review_TN"]
        l_racc = round(100.0 * (l_rtp + l_rtn) / max(l_rtp + l_rfp + l_rfn + l_rtn, 1), 2)

        report["by_language"][lcode] = {
            "cases": s["cases"],
            "expected_claims": s["expected_claims"],
            "extracted_claims": s["extracted_claims"],
            "claim_precision_pct": l_cprec,
            "claim_recall_pct": l_crec,
            "polarity_accuracy_pct": l_polacc,
            "negation_recall_pct": l_negrec,
            "critical_inversions": s["critical_inversions"],
            "temporality_accuracy_pct": round(100.0 * s["temporality_correct"] / max(s["temporality_total"], 1), 2),
            "speaker_accuracy_pct": round(100.0 * s["speaker_correct"] / max(s["speaker_total"], 1), 2),
            "evidence_span_integrity_pct": round(100.0 * s["spans_valid"] / max(s["spans_total"], 1), 2),
            "review_accuracy_pct": l_racc,
            "review_matrix": {"TP": l_rtp, "FP": l_rfp, "FN": l_rfn, "TN": l_rtn}
        }

    # Format Category Breakdown
    for cat, s in by_category.items():
        ctp, cfp, cfn = s["claim_TP"], s["claim_FP"], s["claim_FN"]
        c_cprec = round(100.0 * ctp / max(ctp + cfp, 1), 2)
        c_crec = round(100.0 * ctp / max(ctp + cfn, 1), 2)
        c_polacc = round(100.0 * s["polarity_correct"] / max(s["claim_TP"], 1), 2)
        c_negrec = round(100.0 * s["negation_TP"] / max(s["negation_TP"] + s["negation_FN"], 1), 2)

        report["by_category"][cat] = {
            "cases": s["cases"],
            "expected_claims": s["expected_claims"],
            "extracted_claims": s["extracted_claims"],
            "claim_precision_pct": c_cprec,
            "claim_recall_pct": c_crec,
            "polarity_accuracy_pct": c_polacc,
            "negation_recall_pct": c_negrec,
            "critical_inversions": s["critical_inversions"],
            "failures_count": len(s["failures"])
        }

    # Print Console Diagnostics
    print("===================== ADVERSARIAL BENCHMARK RESULTS =====================")
    print(f"Total Test Cases:                {total_cases}")
    print(f"Claim Extraction Precision:      {claim_prec}% (TP: {c_tp}, FP: {c_fp})")
    print(f"Claim Extraction Recall:         {claim_rec}% (FN: {c_fn})")
    print(f"Claim Extraction F1-Score:       {claim_f1}")
    print(f"Polarity Accuracy:               {polarity_accuracy}% ({total_polarity_correct}/{total_claims_evaluated})")
    print(f"Negation Precision:              {neg_prec}% (TP: {neg_tp}, FP: {neg_fp})")
    print(f"Negation Recall:                 {neg_rec}% (FN: {neg_fn})")
    print(f"CRITICAL NEGATION INVERSIONS:    {negation_stats['critical_inversions']}")
    print(f"Uncertainty Preservation:        {unc_pres_rate}% ({unc_pres}/{unc_exp})")
    print(f"Temporality Accuracy:            {temp_acc}% ({temp_cor}/{temp_tot})")
    print(f"Speaker Attribution Accuracy:    {spk_acc}% ({spk_cor}/{spk_tot})")
    print(f"Duration Extraction Accuracy:    {dur_acc}% ({dur_cor}/{dur_exp})")
    print(f"Evidence Span Verbatim Match:    {span_acc}% ({span_mat}/{span_tot})")
    print(f"Review-Required Accuracy:        {review_acc}% (TP:{r_tp}, FP:{r_fp}, FN:{r_fn}, TN:{r_tn})")
    print(f"Review-Required Recall:          {review_rec}% (Safety critical: {r_fn} missed flags)")
    print("=========================================================================\n")

    print("--- POLARITY CONFUSION MATRIX ---")
    header = f"{'Ground Truth':<15} | " + " | ".join(f"{col:>10}" for col in polarity_classes)
    print(header)
    print("-" * len(header))
    for row in polarity_classes:
        row_str = f"{row:<15} | " + " | ".join(f"{confusion_matrix[row][col]:>10}" for col in polarity_classes)
        print(row_str)
    print("---------------------------------\n")

    # Save to test_report.json
    out_json_path = Path(__file__).parent / "test_report.json"
    with open(out_json_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    print(f"Saved complete adversarial evaluation JSON to: {out_json_path}")

    return report


if __name__ == "__main__":
    run_adversarial_evaluation()

