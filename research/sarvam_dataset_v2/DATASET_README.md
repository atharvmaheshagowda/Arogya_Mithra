# Arogya Mithra — Multilingual Synthetic OPD Clinical Dataset (v2.0 Remediated)
**Phase 5C.5.2 Research Documentation & Dataset Specifications**

---

## 1. Overview & Research License Restrictions

This repository contains the remediated synthetic dataset (v2.0) designed for the supervised fine-tuning (SFT) and evaluation of **Sarvam-1 (Q4_K_M)** within the Arogya Mithra outpatient clinical documentation pipeline.

> [!IMPORTANT]
> **Non-Commercial Academic Research Only**:
> The model checkpoint and this synthetic fine-tuning dataset are strictly authorized for non-commercial academic research under the terms of the **Sarvam AI Non-Commercial Research License**.
> 
> **No Clinical Validation Claimed**:
> All records in this dataset are synthetic and currently marked with `clinician_review_status: "pending_clinician_review"`. They must not be deployed in real-world clinical care without prior institutional ethics approval and formal clinician sign-off.

---

## 2. Taxonomy Decoupling: Specialties vs. Domains vs. Scenario Families

To resolve the discrepancy highlighted in the Phase 5C.5.1 audit, three distinct clinical concepts are explicitly decoupled:

### A. Broad Clinical Specialties (6 Specialties)
High-level medical branches grouping the outpatient presentation families:
1. **Infectious & Acute Respiratory (25 cases)**: Upper respiratory viral infections, pharyngitis, sinusitis, bronchitis, post-viral cough.
2. **Gastroenteritis & Hepatobiliary (20 cases)**: Acute watery diarrhea, GERD/acid peptic disease, functional dyspepsia, suspected viral hepatitis.
3. **Musculoskeletal & Orthopedic (20 cases)**: Lumbar strain, cervical spondylosis, knee osteoarthritis, rotator cuff tendinopathy, acute ankle sprain.
4. **Genitourinary & Renal (15 cases)**: Acute cystitis/dysuria, suspected ureteric colic, benign prostatic hyperplasia.
5. **Dermatology & Allergy (5 cases)**: Acute drug hypersensitivity rash and urticaria.
6. **Cardiometabolic & Endocrine (15 cases)**: Routine hypertension follow-up, routine Type 2 diabetes checkup, post-viral fatigue syndrome.

### B. Distinct Clinical Domain Labels (22 Domain Strings)
Granular clinical diagnostic strings appearing in the `clinical_domain` field:
- `Acid Peptic Disease / GERD`
- `Acute Ankle Sprain`
- `Acute Lumbar Muscle Strain`
- `Acute Otitis Media`
- `Acute Pharyngotonsillitis`
- `Acute Productive Bronchitis`
- `Acute Sinusitis`
- `Acute Uncomplicated Cystitis`
- `Acute Urticaria / Drug Rash`
- `Acute Viral URI`
- `Acute Watery Gastroenteritis`
- `Benign Prostatic Hyperplasia Symptoms`
- `Bilateral Knee Osteoarthritis`
- `Cervical Spondylosis`
- `Essential Hypertension Routine Follow-up`
- `Functional Dyspepsia`
- `Post-Viral Cough`
- `Post-Viral Fatigue Syndrome`
- `Rotator Cuff Tendinopathy`
- `Suspected Ureteric Colic`
- `Suspected Viral Hepatitis`
- `Type 2 Diabetes Routine Checkup`

### C. Scenario Families (20 Scenario Families)
Stable clinical scenario presentation templates across the 5 language variants. Each family has exactly 5 cases (1 Kannada, 1 Hindi, 1 Kanglish, 1 Hinglish, 1 English):
- `FAM-01`: Acute Febrile Illness & Viral Upper Respiratory Infection (5 cases)
- `FAM-02`: Acid Peptic Disease / Gastroesophageal Reflux (5 cases)
- `FAM-03`: Acute Watery Gastroenteritis & Mild Dehydration (5 cases)
- `FAM-04`: Bilateral Knee Osteoarthritis (5 cases)
- `FAM-05`: Acute Lumbar Muscular Strain (5 cases)
- `FAM-06`: Acute Pharyngotonsillitis (5 cases)
- `FAM-07`: Acute Maxillary Sinusitis (5 cases)
- `FAM-08`: Acute Urticaria & Drug Hypersensitivity Rash (5 cases)
- `FAM-09`: Suspected Ureteric Colic & Nephrolithiasis (5 cases) — *Test Partition*
- `FAM-10`: Essential Hypertension Routine Follow-up (5 cases)
- `FAM-11`: Type 2 Diabetes Routine Checkup (5 cases)
- `FAM-12`: Cervical Spondylosis & Neck Strain (5 cases)
- `FAM-13`: Suspected Acute Viral Hepatitis (5 cases) — *Validation Partition*
- `FAM-14`: Acute Lateral Ankle Sprain (5 cases) — *Validation Partition*
- `FAM-15`: Rotator Cuff Tendinopathy (5 cases) — *Validation Partition*
- `FAM-16`: Benign Prostatic Hyperplasia Symptoms (5 cases) — *Test Partition*
- `FAM-17`: Functional Dyspepsia (5 cases)
- `FAM-18`: Post-Viral Fatigue Syndrome (5 cases) — *Test Partition*
- `FAM-19`: Acute Lower Urinary Tract Infection / Cystitis (5 cases)
- `FAM-20`: Acute Airway & Bronchial Infections (5 cases)

---

## 3. Partition Architecture & Zero-Leakage Split

In contrast to v1.0 (which partitioned by random index across language blocks, leaking 92% of clinical scenarios across partitions), **v2.0 partitions strictly by Scenario Family**:

$$\text{Train (14 Families)} \cap \text{Val (3 Families)} = \emptyset$$
$$\text{Train (14 Families)} \cap \text{Test (3 Families)} = \emptyset$$
$$\text{Val (3 Families)} \cap \text{Test (3 Families)} = \emptyset$$

```
Dataset Partition Breakdown:
-----------------------------------------------------------------------------------------
Split        Families    Cases   kn   hi   kn-en  hi-en  en   Leakage Status
-----------------------------------------------------------------------------------------
Train           14        70     14   14    14     14    14   Zero cross-partition overlap
Validation       3        15      3    3     3      3     3   100% unseen presentation families
Test             3        15      3    3     3      3     3   100% unseen presentation families
-----------------------------------------------------------------------------------------
Total           20       100     20   20    20     20    20   Fully balanced & isolated
-----------------------------------------------------------------------------------------
```

- **Validation Partition (Unseen Families):** `FAM-13` (Viral Hepatitis), `FAM-14` (Ankle Sprain), `FAM-15` (Rotator Cuff Tendinopathy).
- **Test Partition (Unseen Families):** `FAM-09` (Ureteric Colic), `FAM-16` (BPH Symptoms), `FAM-18` (Post-Viral Fatigue Syndrome).

---

## 4. Remediation Highlights (v1.0 -> v2.0)

1. **Decoupled Diagnostic Investigations**: Laboratory blood panels (LFT) and ultrasound imaging orders (Ultrasound KUB) are removed from `medications_mentioned` and mapped into `diagnostic_investigations` with intent `diagnostic_investigation_order`. In the SOAP note, they are placed in `plan.diagnostic_workup`.
2. **Atomic Evidence Spans**: In routine checkup cases (e.g. `SYN-KN-012`, `SYN-HI-012`), compound negative sentences ("No headache, no chest pain") are broken down into discrete atomic assertions with verified `is_negated: true` polarity.
3. **Kannada Morphological Negation Handling**: Inflected verb fusions (`-illa` suffix: `ಮಂದವಾಗಿಲ್ಲ`, `ಮರಗಟ್ಟಿಲ್ಲ`, `ತೀವ್ರವಾಗಿಲ್ಲ`, `ಲಕ್ಷಣಗಳಿಲ್ಲ`) are explicitly tagged with `morphological_feature` annotations.
4. **Grounded Objective Findings**: Removed generic placeholders (`"Physical exam findings noted"`), replacing them with dialogue-grounded doctor findings (e.g., crepitus, paraspinal spasm, tonsillar congestion, icteric sclera).
5. **Elimination of Invented Precision**: Removed ungrounded durations (e.g., "3 months" in `SYN-KN-013` changed to `null`).

---

## 5. Backend Pydantic Compatibility Status

> [!NOTE]
> **Pending Status**: The local repository working tree (`main` at commit `7480df7`) predates the clinical note implementation branches and does not contain `app/schemas/clinical_note.py` or `clinical_context.py`. In strict compliance with research guidelines, we do not substitute remote schemas or claim local Pydantic compatibility until the relevant backend source files are synchronized on disk.

---

## 6. Directory Files

1. `dataset_all.jsonl`: 100 complete remediated records.
2. `train.jsonl`: 70 records (14 scenario families).
3. `validation.jsonl`: 15 records (3 unseen scenario families).
4. `test.jsonl`: 15 records (3 unseen scenario families).
5. `scenario_family_mapping.json`: Machine-readable mapping of families, cases, and splits.
6. `dataset_schema.json`: Formal Draft-07 JSON Schema.
7. `validate_dataset.py`: Automated validation script checking schema, evidence, polarity, and split isolation.
8. `validation_report.json`: Machine-readable validation report confirming 0 errors and 0 warnings.
9. `remediation_changelog.md`: Itemized changelog of all fixes.
10. `clinician_review_checklist.md`: Clinical review protocol and sign-off template.

