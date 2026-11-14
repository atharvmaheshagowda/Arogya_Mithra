# Arogya Mithra — Synthetic Multilingual OPD Consultation Dataset

## 1. Overview & Purpose
This dataset consists of **100 independently authored synthetic outpatient clinical consultations** paired with structured SOAP reference targets and fine-grained clinical extraction annotations.

The primary research objective is to provide high-quality supervision for fine-tuning compact foundation models (such as **Sarvam-1 2B**) on Indic and code-mixed outpatient dialogue understanding, addressing critical failure modes identified during pre-flight feasibility tests:
- Native Kannada script symptom and duration understanding.
- Native Hindi script dialogue parsing.
- Resolving **Kanglish negation inversion** (e.g., teaching models that `vomiting illa` means *no vomiting*).
- Preserving diagnostic uncertainty markers (*suspected*, *rule out*).
- Distinguishing medication intent (chronic continuation vs. new prescription vs. discontinuation).

---

## 2. Dataset Architecture & Composition
The 100 cases are evenly balanced across 5 linguistic modalities (20 cases each):

| Category | Code | Count | Focus |
| :--- | :--- | :--- | :--- |
| **Native Kannada** | `kn` | 20 | Outpatient consultations in Kannada script (`\u0C80–\u0CFF`). Explores colloquial Kannada OPD terminology and negation markers (*ಇಲ್ಲ*, *ಆಗುತ್ತಿಲ್ಲ*, *ಕಡಿಮೆ ಆಗಿದೆ*). |
| **Native Hindi** | `hi` | 20 | Outpatient consultations in Devanagari script (`\u0900–\u097F`). Explores Hindi symptom terms and negation markers (*नहीं है*, *बिल्कुल नहीं*). |
| **Kannada-English Code-Mixed** | `kn-en` | 20 | Colloquial Karnataka OPD dialogues (*Kanglish*) mixing English clinical terms with Kannada postpositions (*-inda*, *-ge*) and negation (*illa*). |
| **Hindi-English Code-Mixed** | `hi-en` | 20 | Urban Indian OPD dialogues (*Hinglish*) mixing Hindi grammatical markers with English medical terminology. |
| **English** | `en` | 20 | Standard English OPD consultations covering acute, subacute, and chronic outpatient presentations. |

---

## 3. Train / Validation / Test Splits

The dataset is partitioned into **70 Train / 15 Validation / 15 Test** records:
- **Partition Methodology**: Grouped by **clinical scenario family** (e.g., acute respiratory, gastrointestinal, musculoskeletal, genitourinary, dermatology, cardiovascular, metabolic) across all 5 language modalities to prevent near-duplicate leakage across splits.
- **Random Seed**: `42` (deterministic split).
- **Split Distribution**:
  - `train.jsonl`: 70 cases (14 Native Kannada, 14 Native Hindi, 14 Kanglish, 14 Hinglish, 14 English).
  - `validation.jsonl`: 15 cases (3 Native Kannada, 3 Native Hindi, 3 Kanglish, 3 Hinglish, 3 English).
  - `test.jsonl`: 15 cases (3 Native Kannada, 3 Native Hindi, 3 Kanglish, 3 Hinglish, 3 English).

---

## 4. Licensing & Provenance Disclaimer

> [!IMPORTANT]
> - **Non-Commercial Academic Research Only**: This dataset was authored for research into clinical NLP and local AI adaptation for Indian outpatient clinics.
> - **Sarvam AI Research License Compliance**: Sarvam-1 is subject to the Sarvam AI Research License, which permits non-commercial research and academic experimentation while strictly prohibiting commercial revenue generation or hosted commercial distribution without written consent.
> - **Synthetic Provenance**: All consultation dialogues, physician names, and patient IDs are 100% synthetically generated. No real patient data, medical records, or personally identifiable information (PII) were used.
> - **Review Status**: Initial status of all records is `pending_clinician_review`. This dataset does NOT claim formal clinical validation or production medical certification.

---

## 5. File Inventory in `research/sarvam_dataset/`

1. `dataset_all.jsonl`: Complete 100 synthetic consultation records.
2. `train.jsonl`: 70 training instances for supervised fine-tuning.
3. `validation.jsonl`: 15 validation instances for hyperparameter selection and early stopping.
4. `test.jsonl`: 15 held-out test instances strictly reserved for final zero-shot evaluation.
5. `dataset_schema.json`: Formal JSON Schema defining all required fields, enums, and types.
6. `validation_report.json`: Automated QA verification report validating schema conformance, negation separation, and evidence traceability.
7. `clinician_review_checklist.md`: Structured protocol for medical verifying officers.
8. `dataset_generation_notes.md`: Detailed notes on clinical domain coverage and negation taxonomy.
9. `validate_dataset.py`: Python validation script used to verify the dataset integrity.

