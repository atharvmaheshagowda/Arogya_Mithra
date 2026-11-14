# Arogya Mithra — Dataset Generation & Clinical Domain Notes

## 1. Clinical Domain Distribution
The 100 cases cover common presentations encountered in Indian primary and secondary outpatient departments (OPDs):

1. **Infectious & Acute Respiratory (25 cases)**:
   - Acute productive bronchitis, viral upper respiratory tract infections, acute pharyngitis, tonsillitis, seasonal influenza, acute sinusitis.
2. **Gastroenteritis & Hepatobiliary (20 cases)**:
   - Acute watery gastroenteritis, acid peptic disease / GERD, acute gastritis, suspected viral hepatitis with scleral icterus, functional dyspepsia.
3. **Musculoskeletal & Orthopedic (15 cases)**:
   - Bilateral knee osteoarthritis, acute lumbar muscle strain, cervical spondylosis, rotator cuff tendinopathy, post-traumatic ankle sprain.
4. **Genitourinary & Renal (15 cases)**:
   - Acute uncomplicated cystitis, suspected ureteric colic / nephrolithiasis, benign prostatic hyperplasia symptoms, dysuria.
5. **Dermatology & Allergy (10 cases)**:
   - Urticaria, tinea corporis, allergic dermatitis, scabies, acute hypersensitivity rash.
6. **Cardiometabolic & Endocrine (15 cases)**:
   - Essential hypertension follow-up, Type 2 diabetes routine checkup, suspected iron deficiency anemia, post-viral fatigue syndrome.

---

## 2. Negation Taxonomy & Coverage
A core motivation for this dataset is eliminating model hallucinations caused by negation blindness. The dataset explicitly incorporates 7 patterns of clinical negation:

1. **Native Kannada Particles**:
   - `ಇಲ್ಲ` (illa — not present): e.g., *"ಕೆಮ್ಮು ಇಲ್ಲ"* (no cough), *"ಜ್ವರ ಇಲ್ಲ"* (no fever).
   - `ಆಗುತ್ತಿಲ್ಲ` (aaguthilla — not occurring): e.g., *"ವಾಂತಿ ಆಗುತ್ತಿಲ್ಲ"* (no vomiting).
   - `ಕಡಿಮೆ ಆಗಿದೆ` (has reduced/resolved).
2. **Kannada Transliterations (Kanglish)**:
   - `illa` postpositions: *"fever illa"*, *"vomiting illa"*, *"chest pain illa"*, *"hearing problem illa"*.
3. **Native Hindi Markers**:
   - `नहीं है` (nahi hai — not present): e.g., *"उल्टी नहीं है"* (no vomiting), *"खांसी नहीं है"* (no cough).
   - `बिल्कुल नहीं` (bilkul nahi — absolutely not): e.g., *"सांस लेने में तकलीफ बिल्कुल नहीं है"*.
   - `नहीं हुई` (did not happen).
4. **Hindi Transliterations (Hinglish)**:
   - `nahi hai`: *"cough nahi hai"*, *"blood nahi aa raha"*, *"weight loss nahi hai"*.
5. **English Compound Coordinate Denials**:
   - *"Denies fever, chills, nausea, or vomiting."*
   - *"No chest pain, palpitations, or lightheadedness."*
6. **Mixed Affirmative-Negative Clauses**:
   - *"No vomiting, but reports severe headache for 2 days."*
   - *"ಕೆಮ್ಮು ಇಲ್ಲ, ಆದರೆ ಮೈ ಕೈ ನೋವು ತುಂಬಾ ಇದೆ."*
7. **Medication Instruction Negations**:
   - *"Do not take Aspirin."*
   - *"Stop taking Brufen immediately."*

---

## 3. Medication Intent Taxonomy
The dataset enforces explicit disambiguation across 6 intent labels:
- `new_proposed_medication`: Actively prescribed for current episode.
- `existing_therapy_continuation`: Ongoing baseline therapy that clinician asks patient to maintain.
- `discontinuation`: Medication withheld due to adverse reaction or completion of course.
- `conditional_recommendation`: As-needed or threshold-based recommendation (*"if fever exceeds 38C"*).
- `patient_reported_self_medication`: Over-the-counter or unprescribed home medication reported by patient.
- `non_pharmacological_advice`: Hydration, dietary, physical therapy, saline gargles.

