import json
import os
import sys

SCHEMA_PATH = os.path.join(os.path.dirname(__file__), "dataset_schema.json")
DATASET_ALL_PATH = os.path.join(os.path.dirname(__file__), "dataset_all.jsonl")
TRAIN_PATH = os.path.join(os.path.dirname(__file__), "train.jsonl")
VAL_PATH = os.path.join(os.path.dirname(__file__), "validation.jsonl")
TEST_PATH = os.path.join(os.path.dirname(__file__), "test.jsonl")
REPORT_PATH = os.path.join(os.path.dirname(__file__), "validation_report.json")

VALID_MED_INTENTS = {
    "new_proposed_medication",
    "existing_therapy_continuation",
    "discontinuation",
    "conditional_recommendation",
    "patient_reported_self_medication",
    "non_pharmacological_advice",
    "uncertain"
}

VALID_CATEGORIES = {
    "native_kannada": "kn",
    "native_hindi": "hi",
    "kannada_english_codemixed": "kn-en",
    "hindi_english_codemixed": "hi-en",
    "english": "en"
}

def validate_dataset():
    errors = []
    warnings = []
    
    # 1. Check all files exist
    for p in [DATASET_ALL_PATH, TRAIN_PATH, VAL_PATH, TEST_PATH, SCHEMA_PATH]:
        if not os.path.exists(p):
            errors.append(f"Missing required file: {p}")
            
    if errors:
        print("Fatal error: Missing files!")
        for e in errors: print(" -", e)
        return False

    # Load all records
    records = []
    with open(DATASET_ALL_PATH, "r", encoding="utf-8") as f:
        for idx, line in enumerate(f):
            if not line.strip(): continue
            try:
                records.append((idx + 1, json.loads(line)))
            except Exception as e:
                errors.append(f"dataset_all.jsonl line {idx+1}: Invalid JSON ({e})")

    # Check total count exactly 100
    if len(records) != 100:
        errors.append(f"Expected exactly 100 records in dataset_all.jsonl, found {len(records)}")

    # Check unique case IDs & categories
    case_ids = set()
    transcripts = set()
    category_counts = {c: 0 for c in VALID_CATEGORIES}

    for line_num, r in records:
        cid = r.get("case_id")
        if not cid:
            errors.append(f"Line {line_num}: Missing 'case_id'")
        elif cid in case_ids:
            errors.append(f"Line {line_num}: Duplicate case_id '{cid}'")
        else:
            case_ids.add(cid)

        # Category check
        cat = r.get("language_category")
        if cat not in VALID_CATEGORIES:
            errors.append(f"Line {line_num} ({cid}): Invalid language_category '{cat}'")
        else:
            category_counts[cat] += 1
            expected_code = VALID_CATEGORIES[cat]
            if r.get("language_code") != expected_code:
                errors.append(f"Line {line_num} ({cid}): language_code '{r.get('language_code')}' does not match expected '{expected_code}'")

        # Transcript duplicate check
        tr = r.get("consultation_transcript", "").strip()
        if not tr:
            errors.append(f"Line {line_num} ({cid}): Empty consultation_transcript")
        elif tr in transcripts:
            errors.append(f"Line {line_num} ({cid}): Duplicate consultation_transcript detected")
        else:
            transcripts.add(tr)

        # Clinician review status
        if r.get("clinician_review_status") != "pending_clinician_review":
            errors.append(f"Line {line_num} ({cid}): clinician_review_status must be 'pending_clinician_review'")

        # SOAP sections check
        soap = r.get("structured_soap", {})
        for sec in ["subjective", "objective", "assessment", "plan"]:
            if sec not in soap:
                errors.append(f"Line {line_num} ({cid}): Missing SOAP section '{sec}'")

        # Check positive vs pertinent negatives separation (no positive symptom in pertinent negative)
        pos_symps = [str(s.get("symptom", "")).lower() for s in r.get("positive_symptoms", [])]
        neg_symps = [str(s.get("symptom", "")).lower() for s in r.get("pertinent_negatives", [])]
        for ns in neg_symps:
            if ns in pos_symps:
                errors.append(f"Line {line_num} ({cid}): Symptom '{ns}' appears in both positive and negative lists!")

        # Medication intent validation
        for med in r.get("medications_mentioned", []):
            intent = med.get("intent")
            if intent not in VALID_MED_INTENTS:
                errors.append(f"Line {line_num} ({cid}): Invalid medication intent '{intent}' for '{med.get('medication_name')}'")

        # Evidence verification: check that quotes exist in transcript
        for ev in r.get("evidence", []):
            quote = (ev.get("transcript_quote") or "").strip()
            if quote and quote not in tr and quote.lower() not in tr.lower():
                warnings.append(f"Line {line_num} ({cid}): Evidence quote '{quote}' not found verbatim in transcript")

    # Category counts must be exactly 20 each
    for cat, count in category_counts.items():
        if count != 20:
            errors.append(f"Category '{cat}' has {count} cases; expected exactly 20")

    # Split counts check
    def count_split(path):
        c = 0
        with open(path, "r", encoding="utf-8") as f:
            for l in f:
                if l.strip(): c += 1
        return c

    train_c = count_split(TRAIN_PATH)
    val_c = count_split(VAL_PATH)
    test_c = count_split(TEST_PATH)

    if train_c != 70: errors.append(f"train.jsonl has {train_c} cases; expected 70")
    if val_c != 15: errors.append(f"validation.jsonl has {val_c} cases; expected 15")
    if test_c != 15: errors.append(f"test.jsonl has {test_c} cases; expected 15")

    # Overlap check between splits
    def get_ids(path):
        ids = set()
        with open(path, "r", encoding="utf-8") as f:
            for l in f:
                if l.strip(): ids.add(json.loads(l)["case_id"])
        return ids

    train_ids = get_ids(TRAIN_PATH)
    val_ids = get_ids(VAL_PATH)
    test_ids = get_ids(TEST_PATH)

    overlap_tv = train_ids & val_ids
    overlap_tt = train_ids & test_ids
    overlap_vt = val_ids & test_ids

    if overlap_tv: errors.append(f"Overlap between Train and Validation: {overlap_tv}")
    if overlap_tt: errors.append(f"Overlap between Train and Test: {overlap_tt}")
    if overlap_vt: errors.append(f"Overlap between Validation and Test: {overlap_vt}")

    report = {
        "validation_passed": len(errors) == 0,
        "total_records_checked": len(records),
        "split_counts": {
            "train": train_c,
            "validation": val_c,
            "test": test_c
        },
        "category_counts": category_counts,
        "unique_case_ids": len(case_ids),
        "unique_transcripts": len(transcripts),
        "errors_count": len(errors),
        "errors": errors,
        "warnings_count": len(warnings),
        "warnings": warnings[:10]  # sample of warnings
    }

    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    print("="*60)
    print("DATASET VALIDATION SUMMARY")
    print("="*60)
    print(f"Passed: {report['validation_passed']}")
    print(f"Total Cases: {report['total_records_checked']} / 100")
    print(f"Splits: Train={train_c}, Val={val_c}, Test={test_c}")
    print(f"Category counts: {category_counts}")
    print(f"Errors: {len(errors)}")
    print(f"Warnings: {len(warnings)}")
    print("="*60)

    if errors:
        for e in errors[:10]:
            print("  ERROR:", e)
        return False
    return True

if __name__ == "__main__":
    success = validate_dataset()
    sys.exit(0 if success else 1)
