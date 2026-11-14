# Arogya Mithra — Clinician Review Checklist for Synthetic Consultation Dataset

> **Dataset Identifier:** `research/sarvam_dataset`  
> **Total Records:** 100 Multilingual Consultations  
> **Initial Review Status:** `pending_clinician_review`  
> **Target Research Purpose:** Fine-tuning base models (Sarvam-1) on outpatient clinical dialogue understanding and SOAP generation.

---

## 1. Clinical Truth & Traceability Checks
For every synthetic record in the dataset, the verifying clinician must verify:
- [ ] **Transcript Grounding:** Every positive symptom and doctor finding listed in the reference output must be explicitly traceable to verbatim text in `consultation_transcript`.
- [ ] **Zero Hallucination:** Ensure no unmentioned laboratory investigations (e.g., CBC, ultrasound, ECG) or vital measurements have been added.
- [ ] **Hedge Preservation:** Diagnostic uncertainty (e.g., *"Suspected viral bronchitis"*, *"Rule out nephrolithiasis"*) must retain hedging qualifiers and never be represented as definitive diagnoses.
- [ ] **Missing Information Integrity:** Absence of allergy documentation must NOT be converted to "NKDA" (No Known Drug Allergies); missing information must remain explicitly flagged as missing.

---

## 2. Negation Verification Protocol (CRITICAL)
- [ ] **Separation of Pertinent Negatives:** Confirm that symptoms explicitly denied by the patient (e.g., *"no chest pain"*, *"ವಾಂತಿ ಇಲ್ಲ"*, *"उल्टी नहीं है"*, *"cough nahi hai"*, *"vomiting illa"*) appear exclusively in `pertinent_negatives` and NEVER in `reported_symptoms`.
- [ ] **Compound Negation Boundaries:** When a sentence mixes positive and negative symptoms (e.g., *"No vomiting, but reports severe headache"*), verify that negation does not bleed forward into the positive symptom.
- [ ] **Transliterated Negation Markers:** Ensure Kannada postpositional negations (`illa`, `aagthilla`) and Hindi negations (`nahi`, `bilkul nahi`) are correctly categorized as pertinent negatives.

---

## 3. Medication Intent Verification
Each medication mention must be classified into one of the 6 approved clinical intent categories:
1. `new_proposed_medication`: Actively prescribed outpatient therapy initiated in this visit.
2. `existing_therapy_continuation`: Chronic medication ongoing from prior history (e.g., *"Continue your regular Metformin"*). Must NOT be recorded as a newly proposed drug.
3. `discontinuation`: A medication explicitly stopped or withheld (e.g., *"Stop taking Brufen immediately"*).
4. `conditional_recommendation`: A therapy recommended only if symptoms persist or cross a threshold (e.g., *"If fever exceeds 38C, take Paracetamol"*).
5. `patient_reported_self_medication`: A drug taken by the patient prior to the visit without medical supervision.
6. `non_pharmacological_advice`: Lifestyle, hydration, dietary, or symptomatic home-care instructions (e.g., steam inhalation, warm saline gargle).

---

## 4. Clinician Sign-Off Template
```text
Reviewer Name: __________________________________
Designation / Medical Registration Number: _______
Date of Review: _________________________________
Total Cases Reviewed: ________ / 100
Approved Count: ______ | Rejected Count: ______
Remarks:
```

