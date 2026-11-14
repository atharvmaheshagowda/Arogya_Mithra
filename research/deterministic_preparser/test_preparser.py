"""
Arogya Mithra — Phase L2.0: Deterministic Multilingual Clinical Pre-Parser Test Suite
Automated validation and metric generation across 37 test cases in 5 language modalities.
"""

import os
import sys
import json
from pathlib import Path
from typing import Dict, List, Any

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from research.deterministic_preparser.schema import Polarity, Temporality, PreParserResult
from research.deterministic_preparser.preparser import DeterministicClinicalPreParser


def run_benchmark():
    test_cases_path = Path(__file__).parent / "test_cases.json"
    with open(test_cases_path, "r", encoding="utf-8") as f:
        test_cases = json.load(f)

    parser = DeterministicClinicalPreParser()

    results_by_lang: Dict[str, Dict[str, Any]] = {}
    detailed_results = []

    # Global counters
    total_cases = len(test_cases)
    total_expected_claims = 0
    total_extracted_claims = 0
    total_polarity_correct = 0
    total_negations_expected = 0
    total_negations_correct = 0
    total_critical_inversions = 0
    total_uncertainties_expected = 0
    total_uncertainties_correct = 0
    total_temporalities_expected = 0
    total_temporalities_correct = 0
    total_durations_expected = 0
    total_durations_correct = 0
    total_evidence_spans_checked = 0
    total_evidence_spans_valid = 0
    total_review_flags_expected = 0
    total_review_flags_correct = 0

    print(f"=====================================================================")
    print(f"  AROGYA MITHRA — DETERMINISTIC PRE-PARSER BENCHMARK (PHASE L2.0)    ")
    print(f"=====================================================================")
    print(f"Running evaluation on {total_cases} test cases...\n")

    for tc in test_cases:
        tc_id = tc["id"]
        lang = tc["language"]
        input_text = tc["input_text"]
        expected_claims = tc.get("expected_claims", [])
        expected_review = tc.get("expected_review_required", False)

        if lang not in results_by_lang:
            results_by_lang[lang] = {
                "cases_count": 0,
                "expected_claims_count": 0,
                "extracted_claims_count": 0,
                "polarity_correct": 0,
                "negations_expected": 0,
                "negations_correct": 0,
                "critical_inversions": 0,
                "uncertainties_expected": 0,
                "uncertainties_correct": 0,
                "temporalities_expected": 0,
                "temporalities_correct": 0,
                "durations_expected": 0,
                "durations_correct": 0,
                "evidence_spans_checked": 0,
                "evidence_spans_valid": 0,
                "review_flag_correct": 0,
                "failures": []
            }

        lang_stats = results_by_lang[lang]
        lang_stats["cases_count"] += 1

        # Run parser
        parsed: PreParserResult = parser.parse(input_text)
        extracted_claims = parsed.claims
        total_extracted_claims += len(extracted_claims)
        lang_stats["extracted_claims_count"] += len(extracted_claims)

        # 1. Verify Evidence Spans (Provenance & Integrity)
        for claim in extracted_claims:
            total_evidence_spans_checked += 1
            lang_stats["evidence_spans_checked"] += 1
            span_slice = input_text[claim.evidence_start:claim.evidence_end]
            if span_slice == claim.original_text and len(span_slice) > 0:
                total_evidence_spans_valid += 1
                lang_stats["evidence_spans_valid"] += 1
            else:
                lang_stats["failures"].append({
                    "case_id": tc_id,
                    "type": "SPAN_MISMATCH",
                    "expected_span": claim.original_text,
                    "actual_slice": span_slice,
                    "offsets": [claim.evidence_start, claim.evidence_end]
                })

        # 2. Check Review Required flag
        review_matched = (parsed.review_required == expected_review)
        if review_matched:
            total_review_flags_correct += 1
            lang_stats["review_flag_correct"] += 1
        else:
            lang_stats["failures"].append({
                "case_id": tc_id,
                "type": "REVIEW_FLAG_MISMATCH",
                "expected": expected_review,
                "actual": parsed.review_required,
                "reason": parsed.review_reason
            })

        # Index extracted claims by concept
        extracted_by_concept = {}
        for c in extracted_claims:
            # If multiple assertions for same concept (e.g. contradiction), track list
            extracted_by_concept.setdefault(c.normalized_concept, []).append(c)

        case_failures = []

        # 3. Match expected claims against extracted claims
        for exp in expected_claims:
            exp_concept = exp["concept"]
            exp_pol = exp["polarity"]
            exp_temp = exp.get("temporality", "CURRENT")
            exp_dur = exp.get("duration_text", None)

            total_expected_claims += 1
            lang_stats["expected_claims_count"] += 1

            if exp_pol == "ABSENT":
                total_negations_expected += 1
                lang_stats["negations_expected"] += 1
            elif exp_pol == "UNCERTAIN":
                total_uncertainties_expected += 1
                lang_stats["uncertainties_expected"] += 1

            total_temporalities_expected += 1
            lang_stats["temporalities_expected"] += 1

            if exp_dur:
                total_durations_expected += 1
                lang_stats["durations_expected"] += 1

            matching_candidates = extracted_by_concept.get(exp_concept, [])
            if not matching_candidates:
                case_failures.append({
                    "concept": exp_concept,
                    "type": "MISSING_CONCEPT",
                    "expected": exp
                })
                continue

            # Find best match candidate
            best_cand = None
            for cand in matching_candidates:
                if cand.polarity.value == exp_pol:
                    best_cand = cand
                    break
            if not best_cand:
                best_cand = matching_candidates[0]

            # Polarity check
            if best_cand.polarity.value == exp_pol:
                total_polarity_correct += 1
                lang_stats["polarity_correct"] += 1
                if exp_pol == "ABSENT":
                    total_negations_correct += 1
                    lang_stats["negations_correct"] += 1
                elif exp_pol == "UNCERTAIN":
                    total_uncertainties_correct += 1
                    lang_stats["uncertainties_correct"] += 1
            else:
                # Check critical inversion: ABSENT -> PRESENT or PRESENT -> ABSENT
                is_inversion = (
                    (exp_pol == "ABSENT" and best_cand.polarity.value == "PRESENT") or
                    (exp_pol == "PRESENT" and best_cand.polarity.value == "ABSENT")
                )
                if is_inversion:
                    total_critical_inversions += 1
                    lang_stats["critical_inversions"] += 1
                    case_failures.append({
                        "concept": exp_concept,
                        "type": "CRITICAL_INVERSION",
                        "expected_polarity": exp_pol,
                        "actual_polarity": best_cand.polarity.value,
                        "evidence": best_cand.original_text
                    })
                else:
                    case_failures.append({
                        "concept": exp_concept,
                        "type": "POLARITY_MISMATCH",
                        "expected_polarity": exp_pol,
                        "actual_polarity": best_cand.polarity.value
                    })

            # Temporality check
            if best_cand.temporality.value == exp_temp:
                total_temporalities_correct += 1
                lang_stats["temporalities_correct"] += 1
            else:
                case_failures.append({
                    "concept": exp_concept,
                    "type": "TEMPORALITY_MISMATCH",
                    "expected_temporality": exp_temp,
                    "actual_temporality": best_cand.temporality.value
                })

            # Duration check
            if exp_dur:
                if best_cand.duration_text and exp_dur.lower() in best_cand.duration_text.lower():
                    total_durations_correct += 1
                    lang_stats["durations_correct"] += 1
                else:
                    case_failures.append({
                        "concept": exp_concept,
                        "type": "DURATION_MISMATCH",
                        "expected_duration": exp_dur,
                        "actual_duration": best_cand.duration_text
                    })

        if case_failures:
            lang_stats["failures"].extend([{"case_id": tc_id, **cf} for cf in case_failures])

        detailed_results.append({
            "id": tc_id,
            "language": lang,
            "input_text": input_text,
            "review_required": parsed.review_required,
            "review_reason": parsed.review_reason,
            "extracted_claims_count": len(extracted_claims),
            "case_failures": case_failures
        })

    # Summary Report Object
    report = {
        "metadata": {
            "component": "DeterministicClinicalPreParser",
            "version": "1.0.0-prototype",
            "phase": "Phase L2.0",
            "total_test_cases": total_cases,
            "strict_clinical_environment": "Python 3.12, local regex/lexicon engine, zero external API"
        },
        "aggregate_metrics": {
            "total_cases": total_cases,
            "total_expected_claims": total_expected_claims,
            "total_extracted_claims": total_extracted_claims,
            "polarity_accuracy_pct": round(100.0 * total_polarity_correct / max(total_expected_claims, 1), 2),
            "negation_recall_pct": round(100.0 * total_negations_correct / max(total_negations_expected, 1), 2),
            "critical_negation_inversions": total_critical_inversions,
            "uncertainty_preservation_pct": round(100.0 * total_uncertainties_correct / max(total_uncertainties_expected, 1), 2),
            "temporality_accuracy_pct": round(100.0 * total_temporalities_correct / max(total_temporalities_expected, 1), 2),
            "duration_extraction_pct": round(100.0 * total_durations_correct / max(total_durations_expected, 1), 2),
            "evidence_span_integrity_pct": round(100.0 * total_evidence_spans_valid / max(total_evidence_spans_checked, 1), 2),
            "review_flag_accuracy_pct": round(100.0 * total_review_flags_correct / max(total_cases, 1), 2)
        },
        "per_language_metrics": {},
        "failures_log": []
    }

    # Format per-language breakdown
    for lang, s in results_by_lang.items():
        exp_c = max(s["expected_claims_count"], 1)
        neg_e = max(s["negations_expected"], 1)
        unc_e = max(s["uncertainties_expected"], 1)
        temp_e = max(s["temporalities_expected"], 1)
        dur_e = max(s["durations_expected"], 1)
        span_c = max(s["evidence_spans_checked"], 1)
        cases_c = max(s["cases_count"], 1)

        report["per_language_metrics"][lang] = {
            "cases_count": s["cases_count"],
            "expected_claims": s["expected_claims_count"],
            "extracted_claims": s["extracted_claims_count"],
            "polarity_accuracy_pct": round(100.0 * s["polarity_correct"] / exp_c, 2),
            "negation_recall_pct": round(100.0 * s["negations_correct"] / neg_e, 2),
            "critical_negation_inversions": s["critical_inversions"],
            "uncertainty_preservation_pct": round(100.0 * s["uncertainties_correct"] / unc_e, 2) if s["uncertainties_expected"] > 0 else 100.0,
            "temporality_accuracy_pct": round(100.0 * s["temporalities_correct"] / temp_e, 2),
            "duration_extraction_pct": round(100.0 * s["durations_correct"] / dur_e, 2) if s["durations_expected"] > 0 else 100.0,
            "evidence_span_integrity_pct": round(100.0 * s["evidence_spans_valid"] / span_c, 2),
            "review_flag_accuracy_pct": round(100.0 * s["review_flag_correct"] / cases_c, 2),
            "failures_count": len(s["failures"])
        }
        if s["failures"]:
            report["failures_log"].extend(s["failures"])

    # Output to console
    print(f"================== OVERALL METRICS ==================")
    print(f"Total Cases Tested:              {total_cases}")
    print(f"Total Expected Claims:           {total_expected_claims}")
    print(f"Total Extracted Claims:          {total_extracted_claims}")
    print(f"Polarity Accuracy:               {report['aggregate_metrics']['polarity_accuracy_pct']}%")
    print(f"Negation Recall:                 {report['aggregate_metrics']['negation_recall_pct']}%")
    print(f"CRITICAL NEGATION INVERSIONS:    {total_critical_inversions} (Target: 0)")
    print(f"Uncertainty Preservation:        {report['aggregate_metrics']['uncertainty_preservation_pct']}%")
    print(f"Temporality Accuracy:            {report['aggregate_metrics']['temporality_accuracy_pct']}%")
    print(f"Duration Extraction Accuracy:    {report['aggregate_metrics']['duration_extraction_pct']}%")
    print(f"Evidence Span Verbatim Validity: {report['aggregate_metrics']['evidence_span_integrity_pct']}%")
    print(f"Review-Required Flag Accuracy:   {report['aggregate_metrics']['review_flag_accuracy_pct']}%")
    print(f"=====================================================\n")

    print(f"Per-Language Summary:")
    for lang, m in report["per_language_metrics"].items():
        print(f"  [{lang:>7}] Cases: {m['cases_count']}, Polarity Acc: {m['polarity_accuracy_pct']}%, Neg Inversions: {m['critical_negation_inversions']}, Span Valid: {m['evidence_span_integrity_pct']}%")

    # Save to test_report.json
    out_json_path = Path(__file__).parent / "test_report.json"
    with open(out_json_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    print(f"\nSaved test report JSON to: {out_json_path}")

    return report


if __name__ == "__main__":
    report = run_benchmark()
    if report["aggregate_metrics"]["critical_negation_inversions"] > 0:
        print("\n[WARNING] Critical negation inversions detected!")
        sys.exit(1)
    else:
        print("\n[SUCCESS] Deterministic Pre-Parser achieved 0 critical negation inversions.")
        sys.exit(0)
