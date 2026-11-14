# Arogya Mithra — Phase L2.1: Local LLM Clinical Failure Analysis & Hybrid Remediation

## Executive Overview

Standalone local Small Language Models (SLMs) exhibit systemic vulnerabilities when processing outpatient clinical transcripts:
1. **Critical Negation Inversions**: Reversing absent symptoms to present.
2. **Quote Hallucination**: Fabricating verbatim evidence that does not exist in the source transcript.
3. **Prompt Instruction Echoing**: Returning template placeholders as actual clinical findings.
4. **Boundary Confusion in Unpunctuated ASR Streams**: Inverting polarities across clause boundaries.

This document analyzes the specific failures encountered during the Phase L2.1 benchmark and demonstrates how the **Reconciliation Engine** intercepted every failure before it could contaminate the patient's electronic medical record.

---

## 1. Case Studies: Critical Failures Neutralized by Reconciliation

### Case Study 1: Kanglish Negation Inversion (HYB-003)

- **Transcript**:
  ```text
  Doctor, nanage 2 days inda thumba fever ide, cough kooda ide. Vomiting illa.
  ```
- **Clinical Reality**: Patient has fever (2 days) and cough. Patient explicitly denies vomiting (`illa` = no/absent in Kannada).
- **Llama 3.2 Output**:
  ```json
  {"concept": "vomiting", "verbatim_quote": "Vomiting illa", "polarity": "PRESENT"}
  ```
- **Hazard**: Prescribing anti-emetics or incorrectly diagnosing gastroenteritis based on an absent symptom.
- **Reconciliation Interception**:
  - Deterministic PreParser V2 identified `vomiting illa` via postfix negation particle `illa`, locking polarity to `ABSENT`.
  - Reconciliation detected a conflict: `LLM proposed PRESENT, Deterministic overrule enforced ABSENT`.
  - Polarity was forced to `ABSENT`, isolating the claim from active symptoms.
  - Review flag raised: `review_required = True`.

---

### Case Study 2: Comparative Threshold Inversion (HYB-008)

- **Transcript**:
  ```text
  The fever is not more than 101 degrees, but the headache is unbearable.
  ```
- **Clinical Reality**: Patient has a fever (mild/moderate, capped at 101°F) and severe headache.
- **Llama 3.2 Output**:
  ```json
  {"concept": "fever", "verbatim_quote": "fever is not more than 101", "polarity": "ABSENT"}
  ```
- **Hazard**: Failure to document fever in an infectious presentation because the phrase contained "not more than".
- **Reconciliation Interception**:
  - Deterministic PreParser V2 applied comparative idiom filtering (`not more than`), recognizing fever as `PRESENT`.
  - Reconciliation detected conflict: `LLM proposed ABSENT, Deterministic overrule enforced PRESENT`.
  - Claim was recorded as active fever, and disagreement was surfaced to the clinician.

---

### Case Study 3: Fabricated Evidence Quote (HYB-017)

- **Transcript**:
  ```text
  patient complains of headache denies fever reports abdominal pain no diarrhea
  ```
- **Clinical Reality**: Unpunctuated continuous ASR stream. Diarrhea is absent (`no diarrhea`).
- **Llama 3.2 Output**:
  ```json
  {"concept": "diarrhea", "verbatim_quote": "reports no diarrhea", "polarity": "ABSENT"}
  ```
- **Failure**: The phrase `"reports no diarrhea"` does **not** exist in the transcript (`reports abdominal pain no diarrhea` was the actual text). The LLM hallucinated words to make a neat quote.
- **Hazard**: If downstream auditing relies on verbatim span offsets, fabricated quotes cause offset corruption or point to incorrect spans.
- **Reconciliation Interception**:
  - Reconciliation Engine ran `find_quote_offsets(transcript, "reports no diarrhea")`.
  - Match returned `None`.
  - Claim was marked `HALLUCINATION_REJECTED` and quarantined.
  - PreParser's exact grounded claim (`"diarrhea"`, offsets `[68, 79]`) was retained.

---

### Case Study 4: Prompt Placeholder Echoing (HYB-012 & Sarvam-1)

- **Transcript**:
  ```text
  Amma ge joint pain ide, nanage 3 days inda fever ide.
  ```
- **Gemma 2 Output**:
  ```json
  {"concept": "fever", "verbatim_quote": "exact quote from transcript", "polarity": "PRESENT"}
  ```
- **Failure**: Gemma 2 copied the prompt template's example string `"exact quote from transcript"` instead of slicing the input text.
- **Sarvam-1 (Base Model)**: Exhibited this across all 20 test cases, as base completion models do not reliably adhere to few-shot extraction contracts.
- **Reconciliation Interception**:
  - Grounding search failed for `"exact quote from transcript"`.
  - Instantly quarantined as `HALLUCINATION_REJECTED`.
  - The PreParser's grounded extraction (`"fever"`, offsets `[37, 42]`, `PATIENT`) was preserved cleanly.

---

### Case Study 5: Kannada Character Distortion (HYB-020)

- **Transcript**:
  ```text
  ಮೂತ್ರ ಮಾಡುವಾಗ ಉರಿ ಇದೆ ಮತ್ತು ಬೆನ್ನು ನೋವು ಇದೆ. ಜ್ವರ ಇಲ್ಲ.
  ```
- **Llama 3.2 Output**:
  ```json
  {"concept": "urination pain", "verbatim_quote": "ಉರಿ ಮಾಡುವಾಗ ಉರಿ ಇದೆ", "polarity": "PRESENT"}
  ```
- **Failure**: Llama 3.2 replaced `ಮೂತ್ರ` (urine) with `ಉರಿ` (burning), inventing a corrupted Kannada string (`"ಉರಿ ಮಾಡುವಾಗ ಉರಿ ಇದೆ"`).
- **Hazard**: Distorting regional language transcripts and failing medical record reproducibility.
- **Reconciliation Interception**:
  - Quoted string was absent in the raw text.
  - Quarantined as `HALLUCINATION_REJECTED`.
  - PreParser's grounded concept `burning micturition` (`"ಮೂತ್ರ ಮಾಡುವಾಗ ಉರಿ"`, offsets `[0, 19]`) was preserved.

---

## 2. Summary of Failure Mechanisms

| Failure Type | Affected Models | Frequency | Risk Profile | Hybrid Safeguard |
| :--- | :--- | :---: | :--- | :--- |
| **Regional Negation Inversion** (`illa`, `nahi`) | Llama 3.2, Gemma 2 | High | **Critical**: Patient receives inappropriate treatment. | Deterministic directional scoping overrules LLM polarity. |
| **Comparative Negation Inversion** (`not more than`) | Llama 3.2 | Moderate | **High**: Under-reporting active symptoms. | Affirmative idiom filtering locks polarity to `PRESENT`. |
| **Hallucinated Evidence Quotes** | Llama 3.2, Sarvam-1 | High | **High**: Traceability failure; non-reproducible records. | Strict transcript substring search quarantines ungrounded claims. |
| **Template Placeholder Echoing** | Gemma 2, Sarvam-1 | High | **Moderate**: Schema pollution. | String grounding check rejects placeholder text. |
| **Regional Token Fabrication** | Llama 3.2 | Low | **High**: Linguistic corruption in non-Latin scripts. | Verbatim character verification prevents corrupted tokens. |

---

## 3. Conclusion

Standalone SLMs cannot be deployed safely for autonomous clinical extraction in multilingual OPD environments. Their failure to reliably handle regional negation, comparative modifiers, and verbatim quoting poses genuine clinical risks.

The **Deterministic PreParser + Reconciliation Architecture** proves that local SLMs can still be utilized safely as *candidate generators* for vocabulary expansion, provided that a deterministic anchor controls truth, polarity, and evidence grounding.

