# Arogya Mithra — Phase L2.0.1: Clinical NLP Known Risks & Safety Matrix

This document provides a clinical risk assessment of the deterministic pre-parser based on empirical adversarial failure modes observed during Phase L2.0.1 evaluation.

---

## 1. Clinical Risk Severity Matrix

| Risk ID | Hazard Description | Likelihood | Clinical Severity | Risk Level | Direct Adversarial Evidence |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **RSK-01** | **Idiomatic Negation Inversion**<br>Phrases like *"no doubt chest pain"* or *"koi shak nahi sirdard"* inverted to `ABSENT`. | Medium | **Catastrophic** | **CRITICAL** | Cases `ADV-48`, `ADV-50`, `ADV-59`. Patient with acute chest pain documented as denying chest pain. |
| **RSK-02** | **Third-Party Kinship Contamination**<br>Symptoms belonging to a mother, father, or child attributed to the patient. | High | **Critical** | **CRITICAL** | Cases `ADV-24`, `ADV-25`, `ADV-26`, `ADV-57`. Adult documented as having pediatric gastroenteritis. |
| **RSK-03** | **Conditional Triage Conversion**<br>Doctor's conditional advice (*"If fever returns..."*) recorded as an active patient symptom. | High | Moderate | **HIGH** | Cases `ADV-45`, `ADV-46`, `ADV-47`, `ADV-58`. Erroneous active fever documented in chart. |
| **RSK-04** | **Unpunctuated Backward Negation Leakage**<br>Prefix negation (`denies`) leaking backward into preceding symptom in raw ASR. | Medium | **Catastrophic** | **CRITICAL** | Case `ADV-37`. *"chest pain denies shortness of breath"* converted `chest_pain` to `ABSENT`. |
| **RSK-05** | **Lost Epistemic Uncertainty**<br>Hedged statements (*"I suspect I might have fever"*) converted to definite `PRESENT` or dropped. | High | Moderate | **HIGH** | Cases `ADV-18`, `ADV-20`. Only 33.33% of uncertainties preserved. |
| **RSK-06** | **Low Review-Required Recall**<br>76% of high-risk ambiguous cases passed without triggering clinician review. | High | **Catastrophic** | **CRITICAL** | Review recall was only 23.81% (16 safety-critical misses out of 21 cases). |
| **RSK-07** | **ASR Whitespace Token Splitting**<br>Speech recognizers inserting space in Kannada bound fusions (`ಮಂದ ವಾಗಿಲ್ಲ`). | High | Severe | **HIGH** | Case `ADV-60`. Negated blurred vision inverted to affirmative `PRESENT`. |

---

## 2. Detailed Clinical Impact Scenarios

### 2.1 Scenario A: Emergency Department Misrouting (RSK-01)
- **Clinical Presentation**: A 54-year-old diabetic male presents to the outpatient clinic stating: *"Doctor, there is no doubt that I have severe retrosternal chest pain since morning."*
- **Parser Output**: `chest_pain: ABSENT`, `review_required: False`.
- **Clinical Harm**: The patient's chief complaint of acute retrosternal chest pain is stripped from the summary SOAP draft. The physician glancing at the pre-generated note sees "Chest pain: absent", leading to delayed ECG and missed Acute Myocardial Infarction.

### 2.2 Scenario B: Erroneous Pediatric Proxy Documentation (RSK-02)
- **Clinical Presentation**: A mother brings her 3-year-old child to the clinic and states: *"My child has severe vomiting and fever for 2 days, I only have a mild headache."*
- **Parser Output**: `vomiting: PRESENT`, `fever: PRESENT`, `headache: PRESENT`, `review_required: False`.
- **Clinical Harm**: The mother's outpatient medical record is populated with pediatric gastroenteritis. She is mistakenly prescribed anti-emetics and oral rehydration salts under her own medical ID.

### 2.3 Scenario C: Run-on ASR Negation Inversion (RSK-04)
- **Clinical Presentation**: Continuous audio streaming produces: *"patient reports severe chest pain denies shortness of breath denies nausea vomiting"*.
- **Parser Output**: `chest_pain: ABSENT`, `breathlessness: ABSENT`, `vomiting: ABSENT`.
- **Clinical Harm**: Because the pre-parser allowed the English prefix operator `denies` to scan backward, `severe chest pain` was negated by the subsequent `denies`. The active life-threatening complaint is completely erased from the record.

---

## 3. Mandatory Safety Requirements for Phase L2.1 Integration

No integration into the application backend or clinic trial may proceed until the following 5 requirements are met and verified:

1. **Directional Negation Constraint**:
   Prefix negation operators (`no`, `not`, `denies`, `without`, `bina`) must NEVER look backward across token boundaries.
2. **Third-Party Entity Suppression**:
   Clauses governed by kinship entities (`mother`, `father`, `child`, `husband`, `wife`, `ammage`, `thandege`, `pitaji`) must either be tagged with `subject: THIRD_PARTY` or stripped from the patient's active symptom table.
3. **Affirmative Idiom Masking**:
   Phrases matching `no doubt`, `without doubt`, `koi shak nahi`, `not more than` must be protected from triggering negation.
4. **Mandatory Conservative Fallback on Review Trigger**:
   The default for `review_required` in any utterance containing numbers, negation particles, or unknown tokens must be flipped from conservative acceptance (`False`) to cautious review (`True`).
5. **Speech Recognition Pause Boundary Insertion**:
   All upstream audio feeds must insert explicit comma or pause delimiter tokens based on acoustic silence before passing text to the pre-parser.

