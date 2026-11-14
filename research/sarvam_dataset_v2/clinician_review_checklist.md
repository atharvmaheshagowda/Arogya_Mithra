# Arogya Mithra — Clinician Review Protocol & Checklist (v2.0)
**Synthetic Multilingual OPD Clinical Dataset for Sarvam-1 Fine-Tuning**

---

## 1. Overview for Reviewing Clinicians

This checklist guides the clinical evaluation of the 100 synthetic multilingual outpatient consultations in `research/sarvam_dataset_v2/`.

Every record in this dataset is tagged as:
`"clinician_review_status": "pending_clinician_review"`

The purpose of this review is to evaluate medical accuracy, clinical plausibility, linguistic naturalness in Indian clinical practice, and safety before supervised fine-tuning.

---

## 2. Multi-Tier Review Criteria

### A. Clinical Realism & History Completeness (Weight: 25%)
- [ ] Is the presentation consistent with Indian OPD epidemiology?
- [ ] Are symptom onset, progression, and severity clinically coherent?
- [ ] Are red-flag symptoms appropriately questioned by the clinician?
- [ ] Are routine review presentations (Hypertension, Type 2 Diabetes) representative of standard Indian clinic workflows?

### B. Pertinent Negatives & Polarity Integrity (Weight: 25%)
- [ ] Are pertinent negatives clinically meaningful to rule out critical differential diagnoses?
- [ ] Are negative assertions correctly documented (e.g. `is_negated: true`)?
- [ ] Are fused verbal negations in Kannada (e.g., `ಮಂದವಾಗಿಲ್ಲ`, `ತೀವ್ರವಾಗಿಲ್ಲ`, `ಮರಗಟ್ಟಿಲ್ಲ`) and transliterated Kanglish (`fever illa`, `vomiting illa`) clinically accurate?
- [ ] Is there absolute zero contradiction between reported positive symptoms and pertinent negatives?

### C. Medication Intent & Diagnostic Ordering (Weight: 25%)
- [ ] Are diagnostic investigations (ultrasound, LFT, CBC) strictly ordered in `diagnostic_workup` and NOT prescribed as medications?
- [ ] Are pharmacological dosages, dosage forms, frequencies, and durations aligned with Indian Pharmacopoeia / standard OPD protocols (e.g., Amoxicillin 500mg TDS for 5 days, Pantoprazole 40mg OD before breakfast, Paracetamol 650mg SOS)?
- [ ] Are medication intents accurately categorized:
  - `new_proposed_medication`
  - `existing_therapy_continuation`
  - `discontinuation`
  - `conditional_recommendation`
  - `non_pharmacological_advice`
  - `diagnostic_investigation_order`

### D. Linguistic Authenticity & Natural Code-Mixing (Weight: 25%)
- [ ] Do Native Kannada dialogues represent natural spoken dialects (e.g. South Karnataka / Bengaluru outpatient parlance)?
- [ ] Do Native Hindi dialogues reflect colloquial patient language rather than rigid formal Sanskritized registers?
- [ ] Are code-mixed sentences (Kanglish and Hinglish) natural as spoken in bilingual semi-urban and urban Indian clinics?
- [ ] Are doctor turns professional, reassuring, and culturally appropriate?

---

## 3. Reviewer Sign-Off Sheet

| Case ID | Language | Scenario Family | Medical Realism (1-5) | Negation Accuracy (1-5) | Treatment Safety (1-5) | Language Authenticity (1-5) | Overall Decision (Accept / Revise / Reject) | Reviewer Comments |
|---|---|---|---|---|---|---|---|---|
| `SYN-KN-001` | kn | FAM-01 | | | | | | |
| `SYN-KN-002` | kn | FAM-02 | | | | | | |
| `SYN-KN-011` | kn | FAM-09 | | | | | | |
| `SYN-HI-011` | hi | FAM-09 | | | | | | |
| `SYN-KNEN-012` | kn-en | FAM-10 | | | | | | |
| `SYN-HIEN-015` | hi-en | FAM-13 | | | | | | |
| `SYN-EN-018` | en | FAM-16 | | | | | | |

---

## 4. Clinician Formal Certification

```
Reviewing Clinician Name   : __________________________________________________
Medical Registration Number: __________________________________________________
Specialty / Department     : __________________________________________________
Institution / Clinic Name  : __________________________________________________
Date of Review             : __________________________________________________
Review Outcome             : [  ] APPROVED FOR SFT RESEARCH
                             [  ] REVISIONS REQUIRED PRIOR TO SFT
                             [  ] REJECTED

Signature: ____________________________________________________________________
```

