import json
import os
import sys

DATA_DIR = os.path.dirname(__file__)
ALL_PATH = os.path.join(DATA_DIR, "dataset_all.jsonl")
TRAIN_PATH = os.path.join(DATA_DIR, "train.jsonl")
VAL_PATH = os.path.join(DATA_DIR, "validation.jsonl")
TEST_PATH = os.path.join(DATA_DIR, "test.jsonl")
MAPPING_PATH = os.path.join(DATA_DIR, "scenario_family_mapping.json")
SCHEMA_PATH = os.path.join(DATA_DIR, "dataset_schema.json")
REPORT_PATH = os.path.join(DATA_DIR, "validation_report.json")

VALID_MED_INTENTS = {
    "new_proposed_medication",
    "existing_therapy_continuation",
    "discontinuation",
    "conditional_recommendation",
    "patient_reported_self_medication",
    "non_pharmacological_advice"
}

VALID_CATEGORIES = {
    "native_kannada": "kn",
    "native_hindi": "hi",
    "kannada_english_codemixed": "kn-en",
    "hindi_english_codemixed": "hi-en",
    "english": "en"
}

INVESTIGATION_KEYWORDS = [
    "ultrasound", "lft", "blood test", "रक्त", "खून", "अल्ट्रासाउंड", "ಅಲ್ಟ್ರಾಸೌಂಡ್", "ಸ್ಕ್ಯಾನ್", "scan", "test"
]

def validate_dataset_v2():
    errors = []
    warnings = []

    # 1. File existence
    for req_path in [ALL_PATH, TRAIN_PATH, VAL_PATH, TEST_PATH, MAPPING_PATH, SCHEMA_PATH]:
        if not os.path.exists(req_path):
            errors.append(f"Missing required file: {req_path}")
    if errors:
        print("Fatal Error: Missing files!")
        for e in errors: print(" -", e)
        return False

    with open(MAPPING_PATH, "r", encoding="utf-8") as f:
        family_map = json.load(f)

    # 2. Parse JSONL
    records = []
    with open(ALL_PATH, "r", encoding="utf-8") as f:
        for idx, line in enumerate(f):
            if not line.strip(): continue
            try:
                records.append((idx + 1, json.loads(line)))
            except Exception as e:
                errors.append(f"dataset_all.jsonl line {idx+1}: Invalid JSON ({e})")

    if len(records) != 100:
        errors.append(f"Expected exactly 100 records in dataset_all.jsonl, found {len(records)}")

    # 3. Case ID and Language checks
    case_ids = set()
    transcripts = set()
    category_counts = {c: 0 for c in VALID_CATEGORIES}
    family_case_counts = {}

    for line_num, r in records:
        cid = r.get("case_id")
        if not cid:
            errors.append(f"Line {line_num}: Missing 'case_id'")
        elif cid in case_ids:
            errors.append(f"Line {line_num}: Duplicate case_id '{cid}'")
        else:
            case_ids.add(cid)

        # Language check
        cat = r.get("language_category")
        if cat not in VALID_CATEGORIES:
            errors.append(f"Line {line_num} ({cid}): Invalid language_category '{cat}'")
        else:
            category_counts[cat] += 1
            expected_code = VALID_CATEGORIES[cat]
            if r.get("language_code") != expected_code:
                errors.append(f"Line {line_num} ({cid}): language_code '{r.get('language_code')}' != '{expected_code}'")

        # Transcript non-empty & unique
        tr = (r.get("consultation_transcript") or "").strip()
        if not tr:
            errors.append(f"Line {line_num} ({cid}): Empty consultation_transcript")
        elif tr in transcripts:
            errors.append(f"Line {line_num} ({cid}): Duplicate consultation_transcript")
        else:
            transcripts.add(tr)

        # Scenario family check
        fid = r.get("scenario_family_id")
        if not fid or fid not in family_map:
            errors.append(f"Line {line_num} ({cid}): Invalid scenario_family_id '{fid}'")
        else:
            family_case_counts[fid] = family_case_counts.get(fid, 0) + 1

        # Review status
        if r.get("clinician_review_status") != "pending_clinician_review":
            errors.append(f"Line {line_num} ({cid}): clinician_review_status must be 'pending_clinician_review'")

        # 4. Medication vs Investigation Classification check
        for m in r.get("medications_mentioned", []):
            mname = m.get("medication_name", "")
            intent = m.get("intent", "")
            if intent not in VALID_MED_INTENTS:
                errors.append(f"Line {line_num} ({cid}): Invalid medication intent '{intent}' for '{mname}'")
            # Ensure investigations are not inside medications_mentioned
            if any(k in mname.lower() for k in INVESTIGATION_KEYWORDS):
                errors.append(f"Line {line_num} ({cid}): Diagnostic investigation '{mname}' incorrectly placed in medications_mentioned!")

        for inv in r.get("diagnostic_investigations", []):
            iname = inv.get("investigation_name", "")
            intent = inv.get("intent", "")
            if intent != "diagnostic_investigation_order":
                errors.append(f"Line {line_num} ({cid}): Invalid investigation intent '{intent}' for '{iname}'")

        # Ensure proposed_medications in SOAP does not contain investigations
        soap_plan_pm = r.get("structured_soap", {}).get("plan", {}).get("proposed_medications", [])
        for pm in soap_plan_pm:
            if any(k in pm.lower() for k in INVESTIGATION_KEYWORDS):
                errors.append(f"Line {line_num} ({cid}): Investigation '{pm}' found in SOAP plan.proposed_medications!")

        # 5. Evidence Span and Polarity Verification
        for ev in r.get("evidence", []):
            quote = (ev.get("transcript_quote") or "").strip()
            speaker = ev.get("speaker")
            is_neg = ev.get("is_negated")

            if not quote:
                errors.append(f"Line {line_num} ({cid}): Empty transcript_quote in evidence")
            elif quote not in tr and quote.lower() not in tr.lower():
                errors.append(f"Line {line_num} ({cid}): Evidence quote '{quote}' not found in transcript")

            # Check that affirmative evidence does not contain un-split compound negation
            if is_neg is False:
                # If affirmative quote contains explicit isolated negation particles
                if any(f" {cue} " in f" {quote.lower()} " for cue in ["illa", "no", "denies", "ಇಲ್ಲ", "नहीं"]):
                    warnings.append(f"Line {line_num} ({cid}): Affirmative quote contains negation particle: '{quote}'")

    # 6. Check Scenario Family Count (exactly 20 families with 5 cases each)
    if len(family_case_counts) != 20:
        errors.append(f"Expected 20 distinct scenario families, found {len(family_case_counts)}")
    for fid, count in family_case_counts.items():
        if count != 5:
            errors.append(f"Scenario family '{fid}' has {count} cases; expected exactly 5 (1 per language)")

    # 7. Partition Split Checks
    def load_split_ids_and_families(p):
        ids = set()
        fams = set()
        count = 0
        with open(p, "r", encoding="utf-8") as f:
            for l in f:
                if l.strip():
                    item = json.loads(l)
                    ids.add(item["case_id"])
                    fams.add(item["scenario_family_id"])
                    count += 1
        return count, ids, fams

    train_c, train_ids, train_fams = load_split_ids_and_families(TRAIN_PATH)
    val_c, val_ids, val_fams = load_split_ids_and_families(VAL_PATH)
    test_c, test_ids, test_fams = load_split_ids_and_families(TEST_PATH)

    if train_c != 70: errors.append(f"train.jsonl count is {train_c}; expected 70")
    if val_c != 15: errors.append(f"validation.jsonl count is {val_c}; expected 15")
    if test_c != 15: errors.append(f"test.jsonl count is {test_c}; expected 15")

    # Overlaps at case ID level
    if train_ids & val_ids: errors.append(f"Case ID overlap between Train and Val: {train_ids & val_ids}")
    if train_ids & test_ids: errors.append(f"Case ID overlap between Train and Test: {train_ids & test_ids}")
    if val_ids & test_ids: errors.append(f"Case ID overlap between Val and Test: {val_ids & test_ids}")

    # SCENARIO FAMILY LEVEL OVERLAPS (Strict Zero-Leakage)
    if train_fams & val_fams: errors.append(f"Scenario family LEAKAGE between Train and Val: {train_fams & val_fams}")
    if train_fams & test_fams: errors.append(f"Scenario family LEAKAGE between Train and Test: {train_fams & test_fams}")
    if val_fams & test_fams: errors.append(f"Scenario family LEAKAGE between Val and Test: {val_fams & test_fams}")

    report = {
        "validation_passed": len(errors) == 0,
        "dataset_version": "v2.0_remediated",
        "total_records_checked": len(records),
        "split_counts": {
            "train": train_c,
            "validation": val_c,
            "test": test_c
        },
        "scenario_family_counts": {
            "total_families": len(family_case_counts),
            "train_families": len(train_fams),
            "validation_families": len(val_fams),
            "test_families": len(test_fams),
            "zero_scenario_leakage": len(train_fams & val_fams) == 0 and len(train_fams & test_fams) == 0 and len(val_fams & test_fams) == 0
        },
        "category_counts": category_counts,
        "unique_case_ids": len(case_ids),
        "unique_transcripts": len(transcripts),
        "errors_count": len(errors),
        "errors": errors,
        "warnings_count": len(warnings),
        "warnings": warnings
    }

    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    print("=" * 60)
    print("SARVAM CLINICAL DATASET V2 VALIDATION SUMMARY")
    print("=" * 60)
    print(f"Passed: {report['validation_passed']}")
    print(f"Total Records: {report['total_records_checked']} / 100")
    print(f"Splits: Train={train_c}, Val={val_c}, Test={test_c}")
    print(f"Scenario Families: Total={len(family_case_counts)}, Train={len(train_fams)}, Val={len(val_fams)}, Test={len(test_fams)}")
    print(f"Zero Scenario Family Leakage: {report['scenario_family_counts']['zero_scenario_leakage']}")
    print(f"Category counts: {category_counts}")
    print(f"Errors: {len(errors)}")
    print(f"Warnings: {len(warnings)}")
    print("=" * 60)

    if errors:
        for e in errors[:10]: print("  ERROR:", e)
        return False
    return True

if __name__ == "__main__":
    success = validate_dataset_v2()
    sys.exit(0 if success else 1)

