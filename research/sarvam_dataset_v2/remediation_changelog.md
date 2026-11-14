# Arogya Mithra — Phase 5C.5.2 Remediation Changelog
**Sarvam-1 Multilingual Synthetic OPD Clinical Dataset (v1.0 -> v2.0)**

---

## 1. Overview of Remediated Blockers

This document provides an exhaustive record of all modifications implemented between `sarvam_dataset` (v1.0) and `sarvam_dataset_v2` (v2.0) to resolve the five critical audit blockers identified during Phase 5C.5.1.

| Audit Blocker | Severity | Resolution Summary | Status |
|---|---|---|---|
| **B1: Backend Source Schema Desynchronization** | High | Explicitly documented as pending upstream branch synchronization; v2 records carry self-describing Draft-07 JSON schema and decoupled clinical investigation entities without asserting unverified local Pydantic compatibility. | **Documented as Pending** |
| **B2: Diagnostic Investigations Classified as Medications** | High | Diagnostic imaging studies and laboratory orders decoupled from `medications_mentioned` and `plan.proposed_medications`. Created dedicated `diagnostic_investigations` array and mapped to `plan.diagnostic_workup`. | **Resolved** |
| **B3: Evidence Polarity & Compound Quote Conflation** | Critical | Atomic evidence claims established; compound negative statements in routine follow-ups split into atomic assertions with verified `is_negated: true`/`false` tags and exact transcript provenance. | **Resolved** |
| **B4: Scenario-Family Cross-Partition Leakage** | High | Dataset partitioned by 20 distinct Scenario Families rather than language slice indices. Zero scenario-family overlap achieved across Train (14 families), Validation (3 unseen families), and Test (3 unseen families). | **Resolved** |
| **B5: Unsupported Clinical Details & Generic Exam Strings** | Medium | Removed ungrounded durations (e.g. "3 months" in SYN-KN-013) and unstated anatomical jargon. Replaced generic physical exam placeholders with doctor examination findings grounded in transcript. | **Resolved** |

---

## 2. Itemized Remediation Details

### A. Medication vs. Diagnostic Investigation Decoupling (Blocker B2)
In v1.0, radiological examinations and laboratory blood orders were categorized as `new_proposed_medication`. In v2.0, these items are mapped to a dedicated `diagnostic_investigations` list with intent `diagnostic_investigation_order`, and placed into `structured_soap.plan.diagnostic_workup`:
- `SYN-KN-011`: `ಹೊಟ್ಟೆಯ ಅಲ್ಟ್ರಾಸೌಂಡ್ ಸ್ಕ್ಯಾನ್` moved from `medications_mentioned` to `diagnostic_investigations` and `plan.diagnostic_workup`.
- `SYN-KN-015`: `ಲಿವರ್ ಫಂಕ್ಷನ್ ಟೆಸ್ಟ್ (LFT) ರಕ್ತ ಪರೀಕ್ಷೆ` moved from `medications_mentioned` to `diagnostic_investigations` and `plan.diagnostic_workup`.
- `SYN-KN-018`: `ಅಲ್ಟ್ರಾಸೌಂಡ್ ಸ್ಕ್ಯಾನ್` moved from `medications_mentioned` to `diagnostic_investigations` and `plan.diagnostic_workup`.
- `SYN-HI-011`: `अल्ट्रासाउंड KUB` moved to `diagnostic_investigations` and `plan.diagnostic_workup`.
- `SYN-HI-015`: `लिवर फंक्शन टेस्ट (LFT)` moved to `diagnostic_investigations` and `plan.diagnostic_workup`.
- `SYN-HI-018`: `अल्ट्रासाउंड` moved to `diagnostic_investigations` and `plan.diagnostic_workup`.
- `SYN-KNEN-011`: `Urgent renal ultrasound KUB scan` moved to `diagnostic_investigations` and `plan.diagnostic_workup`.
- `SYN-KNEN-015`: `Liver Function Test` moved to `diagnostic_investigations` and `plan.diagnostic_workup`.
- `SYN-KNEN-018`: `ultrasound scan abdomen` moved to `diagnostic_investigations` and `plan.diagnostic_workup`.
- `SYN-HIEN-011`: `Urgent ultrasound KUB` moved to `diagnostic_investigations` and `plan.diagnostic_workup`.
- `SYN-HIEN-015`: `LFT टेस्ट` moved to `diagnostic_investigations` and `plan.diagnostic_workup`.
- `SYN-HIEN-018`: `ultrasound KUB` moved to `diagnostic_investigations` and `plan.diagnostic_workup`.
- `SYN-EN-011`: `urgent renal ultrasound` moved to `diagnostic_investigations` and `plan.diagnostic_workup`.
- `SYN-EN-015`: `liver function test panel` moved to `diagnostic_investigations` and `plan.diagnostic_workup`.
- `SYN-EN-018`: `ultrasound KUB` moved to `diagnostic_investigations` and `plan.diagnostic_workup`.

### B. Atomic Evidence & Negation Polarity (Blocker B3)
In v1.0, routine reviews extracted compound phrases where patients denied red-flag symptoms (e.g., "No headache, no palpitations") and marked them with `is_negated: false`. In v2.0, these have been split into discrete atomic claims:
- `SYN-KN-012`:
  - `Denies headache`: `"ತಲೆನೋವು ಇಲ್ಲ"` (`is_negated: true`)
  - `Denies palpitations`: `"ಎದೆಬಡಿತ ಇಲ್ಲ"` (`is_negated: true`)
  - `Regular Amlodipine therapy`: `"ನಿಯಮಿತವಾಗಿ ಆಮ್ಲೋಡಿಪಿನ್ 5mg ತಗೊಳ್ತಿದ್ದೀನಿ"` (`is_negated: false`)
- `SYN-HI-012`:
  - `Denies headache`: `"सिरदर्द नहीं है"` (`is_negated: true`)
  - `Denies dizziness`: `"चक्कर नहीं आ रहे"` (`is_negated: true`)
  - `Regular Amlodipine therapy`: `"अपनी नियमित एम्लोडिपिन 5mg रोज ले रहा हूं"` (`is_negated: false`)
- `SYN-KNEN-012`:
  - `Denies headache`: `"Headache illa"` (`is_negated: true`)
  - `Denies chest pain`: `"chest pain illa"` (`is_negated: true`)
  - `Regular Amlodipine therapy`: `"Daily Amlodipine 5mg regular aagi togolthidini"` (`is_negated: false`)
- `SYN-HIEN-012`:
  - `Denies headache`: `"Headache nahi hai"` (`is_negated: true`)
  - `Denies chest tightness`: `"chest tightness nahi hai"` (`is_negated: true`)
  - `Regular Amlodipine therapy`: `"Regular Amlodipine 5mg le raha hoon daily"` (`is_negated: false`)
- `SYN-EN-012`:
  - `Denies headache`: `"No headaches"` (`is_negated: true`)
  - `Denies chest pain`: `"no chest pain"` (`is_negated: true`)
  - `Denies palpitations`: `"no palpitations"` (`is_negated: true`)
  - `Regular Amlodipine therapy`: `"Taking regular Amlodipine 5mg once daily"` (`is_negated: false`)
- `SYN-HI-002`:
  - `Abdominal cramps & diarrhea`: `"2 दिनों से पेट में मरोड़ और दस्त हो रहे हैं"` (`is_negated: false`)
  - `Denies vomiting`: `"उल्टी नहीं हुई"` (`is_negated: true`)
  - `Denies hematochezia`: `"मल में खून नहीं है"` (`is_negated: true`)
- `SYN-KN-015`:
  - `Jaundice / icteric eyes`: `"ಕಣ್ಣು ಸ್ವಲ್ಪ ಹಳದಿಯಾಗಿದೆ"` (`is_negated: false`)
  - `Loss of appetite`: `"4 ದಿನಗಳಿಂದ ಹಸಿವು ಇಲ್ಲ"` (`is_negated: true`)
  - `Denies severe abdominal pain`: `"ಹೊಟ್ಟೆ ನೋವು ತೀವ್ರವಾಗಿಲ್ಲ"` (`is_negated: true`)
- `SYN-HI-015`:
  - `Jaundice / yellowish discoloration`: `"हल्का पीलिया जैसा लग रहा है"` (`is_negated: false`)
  - `Loss of appetite`: `"भूख बिल्कुल नहीं लग रही"` (`is_negated: true`)
  - `Denies severe abdominal pain`: `"तेज पेट दर्द नहीं है"` (`is_negated: true`)

### C. Morphological Negation Handling in Kannada (Blocker B3)
Pertinent negatives in native Kannada and Kanglish records now include an explicit `morphological_feature` attribute distinguishing fused verbal negation from standalone particles:
- `"ದೃಷ್ಟಿ ಮಂದವಾಗಿಲ್ಲ"`: `verbal_fusion_-illa (ಮಂದವಾಗಿಲ್ಲ)`
- `"ಕೈ ಮರಗಟ್ಟಿಲ್ಲ"`: `verbal_fusion_-illa (ಮರಗಟ್ಟಿಲ್ಲ)`
- `"ಹೊಟ್ಟೆ ನೋವು ತೀವ್ರವಾಗಿಲ್ಲ"`: `verbal_fusion_-illa (ತೀವ್ರವಾಗಿಲ್ಲ)`
- `"ಮೂಳೆ ಮುರಿತದ ಲಕ್ಷಣಗಳಿಲ್ಲ"`: `nominal_fusion_-illa (ಲಕ್ಷಣಗಳಿಲ್ಲ)`
- `"ವಾಂತಿ ಆಗುತ್ತಿಲ್ಲ"` / `"aagthilla"`: `continuous_negation`
- `"ಕೆಮ್ಮು ಇಲ್ಲ"` / `"fever illa"`: `isolated_particle`

### D. Grounded Clinical Details & Physical Examination (Blocker B5)
- `SYN-KN-013`: Removed ungrounded `"3 ತಿಂಗಳು"` duration; duration recorded as `null` (stated as routine diabetes review).
- `SYN-KN-001`: Replaced inferred `"ಸಂಪೂರ್ಣ ದೇಹ"` with `"ಸಾಮಾನ್ಯ (ದೇಹ)"`.
- `SYN-KN-002`: Replaced technical term `"ಎಪಿಗ್ಯಾಸ್ಟ್ರಿಯಮ್ / ಎದೆ"` with `"ಎದೆ"`.
- Replaced generic strings (`"Physical examination completed"`, `"नैदानिक जांच पूर्ण"`, `"ಕ್ಲಿನಿಕಲ್ ಪರೀಕ್ಷೆ ಪೂರ್ಣಗೊಂಡಿದೆ"`) across all cases with the specific objective examination findings documented in the dialogue (e.g. crepitus, paraspinal spasm, tonsillar congestion, maxillary sinus tenderness, icteric sclera, ATFL ligament edema, etc.).

---

## 3. Scenario-Family Split Architecture (Blocker B4)

The dataset was reconstructed into 20 scenario families with zero cross-partition leakage:

```
Scenario Families: 20
├── Train Split      : 14 families (70 cases) -> 14 kn, 14 hi, 14 kn-en, 14 hi-en, 14 en
├── Validation Split :  3 unseen families (15 cases) -> FAM-13 (Hepatitis), FAM-14 (Ankle Sprain), FAM-15 (Rotator Cuff)
└── Test Split       :  3 unseen families (15 cases) -> FAM-09 (Ureteric Colic), FAM-16 (BPH), FAM-18 (Post-Viral Fatigue)
```

- **Scenario Family Overlap:**
  $$\text{Train Families} \cap \text{Val Families} = \emptyset$$
  $$\text{Train Families} \cap \text{Test Families} = \emptyset$$
  $$\text{Val Families} \cap \text{Test Families} = \emptyset$$
- **Case ID Overlap:**
  $$\text{Train Cases} \cap \text{Val Cases} = \emptyset$$
  $$\text{Train Cases} \cap \text{Test Cases} = \emptyset$$
  $$\text{Val Cases} \cap \text{Test Cases} = \emptyset$$

---

## 4. Dataset Preservation Confirmation
- The original v1 dataset (`research/sarvam_dataset/`) was **NOT modified** and remains in its original state.
- All remediated files reside strictly within `research/sarvam_dataset_v2/`.

