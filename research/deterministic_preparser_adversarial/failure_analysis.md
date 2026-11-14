# Arogya Mithra — Phase L2.0.1: Detailed Failure Analysis & Root Cause Investigation

This document provides an exhaustive, root-cause autopsy of the vulnerabilities uncovered during the independent adversarial evaluation of the L2.0 Deterministic Pre-Parser.

---

## 1. Deep Autopsy of the 8 Critical Negation Inversions

A **Critical Negation Inversion** is an event where an affirmative clinical symptom is inverted to absent, or an absent symptom is inverted to present. In outpatient clinical workflows, these errors can lead to missed myocardial infarctions or inappropriate medication discontinuations.

### Case 1: `ADV-48` — Idiomatic Negation ("No Doubt")
- **Input Text**: *"There is no doubt that I have severe chest pain right now."*
- **Ground Truth**: `chest_pain: PRESENT`
- **Extracted**: `chest_pain: ABSENT`
- **Root Cause**:
  `NEGATION_PATTERNS["en_prefix"]` includes the literal token `no`.
  In `check_negation_in_clause`, the parser checks if any negation pattern occurs within 40 characters before the concept.
  `"There is no doubt that I have severe chest pain"`:
  Distance between `no` and `chest pain` is 32 characters.
  The parser blindly attached `no` to `chest pain`, completely missing that `no doubt` is an epistemic booster indicating certainty.
- **Required Fix**:
  Token lookahead/phrase-level exception: `no doubt` must be pre-matched and treated as an affirmative booster, stripping `no` from the negation pool for that clause.

### Case 2: `ADV-50` — Hindi Idiomatic Negation ("Koi Shak Nahi")
- **Input Text**: *"Isme koi shak nahi hai ki mujhe severe headache hai 2 days se."*
- **Ground Truth**: `headache: PRESENT`
- **Extracted**: `headache: ABSENT`
- **Root Cause**:
  `NEGATION_PATTERNS["hi_en_postfix"]` includes `nahi hai`.
  The phrase `koi shak nahi hai` ("there is no doubt") sits 18 characters before `headache`.
  The parser matched `nahi hai` and applied it to `headache`.
- **Required Fix**:
  Add `koi shak nahi`, `shak nahi`, `sandeha illa` to affirmative certainty idioms that mask negation particles.

### Case 3: `ADV-59` — Duration Quantifier Negation ("Not More Than")
- **Input Text**: *"I have had a severe sore throat for not more than 2 days."*
- **Ground Truth**: `sore_throat: PRESENT`, `duration: not more than 2 days`
- **Extracted**: `sore_throat: ABSENT`
- **Root Cause**:
  The patient used `not` inside a duration bounding phrase (`not more than 2 days`).
  The parser's negation proximity window (30 chars after concept) saw `not` and inverted `sore throat`.
- **Required Fix**:
  Duration regex extraction must execute **before** negation scoring, and any tokens captured inside `duration_text` must be excluded from the negation candidate pool.

### Case 4: `ADV-37` — Punctuationless ASR Negation Leakage
- **Input Text**: *"patient reports severe chest pain denies shortness of breath denies nausea vomiting"*
- **Ground Truth**: `chest_pain: PRESENT`, `breathlessness: ABSENT`, `vomiting: ABSENT`
- **Extracted**: `chest_pain: ABSENT`, `breathlessness: ABSENT`, `vomiting: ABSENT`
- **Root Cause**:
  ASR transcription omitted punctuation. The transcript is a single run-on sentence.
  `split_clauses` found no punctuation or adversative conjunctions, producing a single clause.
  In that clause, the token `denies` appeared 2 characters after `chest pain` (`chest pain denies shortness of breath`).
  The backward negation window (30 characters after concept) allowed `denies` to negate `chest pain`!
- **Required Fix**:
  Negation cues like `denies`, `no`, `without` are **prefix** operators in English. They should ONLY search forward, never backward. Postfix operators (`absent`, `resolved`, `illa`) should ONLY search backward. Allowing prefix operators to look backward caused catastrophic leftward leakage.

### Case 5: `ADV-21` — Conflation of Historical Resolution into Absence
- **Input Text**: *"I had a productive cough in the past which has resolved. Now I have a severe headache."*
- **Ground Truth**: `cough: PRESENT (HISTORICAL)`, `headache: PRESENT (CURRENT)`
- **Extracted**: `cough: ABSENT (CURRENT)`, `headache: PRESENT (CURRENT)`
- **Root Cause**:
  `lexicon.py` placed `resolved` into `NEGATION_PATTERNS["en_postfix"]`.
  When a past symptom has "resolved", it was a real, PRESENT clinical event in the patient's history. By treating `resolved` as a negation particle, the parser recorded that the patient *never* had cough, erasing clinical history.
- **Required Fix**:
  Remove `resolved`, `cured`, `theek ho gaya`, `gunavaagide` from negation lexicons. They are purely **Temporality: HISTORICAL** markers, not polarity negations.

### Case 6: `ADV-39` — Dual-Temporal Episode Cancellation
- **Input Text**: *"I had a high fever last week which resolved, but today I have fever again since morning."*
- **Ground Truth**: `fever: PRESENT (HISTORICAL)`, `fever: PRESENT (CURRENT)`
- **Extracted**: `fever: ABSENT (CURRENT)`
- **Root Cause**:
  Same as Case 5: `resolved` caused the first fever mention to be labeled `ABSENT`. The parser then detected a contradiction between `fever: ABSENT` and `fever: PRESENT` and collapsed them improperly.

### Case 7: `ADV-30` — Self-Correction Failure
- **Input Text**: *"I feel severe chest pain... oh wait, sorry doctor, not chest pain, it is actually upper back pain."*
- **Ground Truth**: `chest_pain: ABSENT` (or retracted), `back_pain: PRESENT`, `review_required: True`
- **Extracted**: `chest_pain: PRESENT` (and another claim as ABSENT), triggering contradiction.
- **Root Cause**:
  Self-corrections produce opposing polarities in subsequent clauses. While the parser correctly flagged `review_required = True`, it left the primary `chest_pain` claim as `PRESENT`, risking emergency misrouting.

### Case 8: `ADV-60` — ASR Whitespace Splitting in Kannada Bound Negations
- **Input Text**: *"ದೃಷ್ಟಿ ಮಂದ ವಾಗಿಲ್ಲ ತಲೆನೋವು ಇದೆ"*
- **Ground Truth**: `blurred_vision: ABSENT`, `headache: PRESENT`
- **Extracted**: `blurred_vision: PRESENT`, `headache: PRESENT`
- **Root Cause**:
  ASR inserted a space between the stem `ಮಂದ` and the suffix `ವಾಗಿಲ್ಲ` (`ಮಂದ ವಾಗಿಲ್ಲ`).
  The morphological fusion regex `r"(?:ದೃಷ್ಟಿ\s*)?ಮಂದವಾಗಿಲ್ಲ"` expected `ವಾಗಿಲ್ಲ` to be fused without a space.
  Because of the space, the fusion failed. The concept lexicon then matched `ದೃಷ್ಟಿ ಮಂದ` as an affirmative symptom!
- **Required Fix**:
  Allow optional whitespace in all Kannada verbal fusions: `r"ಮಂದ\s*ವಾಗಿಲ್ಲ"`, `r"ಮರಗಟ್ಟ\s*ಿಲ್ಲ"`, `r"ಆಗುತ್ತ\s*ಿಲ್ಲ"`.

---

## 2. Autopsy of the 16 Safety-Critical Review Misses (FN)

The L2.0 parser achieved a review-required recall of only **23.81%** (missed 16 out of 21 cases needing clinician review).

| Category | Example Transcript | Failure Mechanism | Clinical Risk |
| :--- | :--- | :--- | :--- |
| **Third-Party Attribution** | *"My mother had severe chest pain last night. I only came for mild cough."* | Parser does not recognize kinship terms (`mother`, `pitaji`, `ammage`). Extracted `chest_pain` as patient symptom. `review_required` was FALSE. | Patient prescribed cardiac drugs meant for mother. |
| **Pediatric Proxy** | *"My child ge vomiting and fever ide. Nanage just tale novu ide."* | Attributed child's fever and vomiting to adult patient. `review_required` was FALSE. | Erroneous diagnosis of acute gastroenteritis in parent. |
| **Conditional Triage** | *"If fever does not recur tonight, do not take the antibiotic."* | Extracted `fever` as an actual finding. Did not recognize `if ... then` syntax. `review_required` was FALSE. | Doctor's conditional instruction recorded as patient symptom. |
| **Double Negation** | *"My knee is certainly not without pain today."* | Extracted `joint_pain: ABSENT` due to `not`. Ignored `without`. `review_required` was FALSE. | Severe arthritic pain recorded as "denies joint pain". |
| **Incomplete Utterance** | *"Doctor, in my chest there is some kind of..."* | Sentence was truncated. Parser found no concept and silently returned empty claims without setting `review_required = True`. | Dropped acute chest complaint from clinical note. |
| **ASR Homophone** | *"Loose motion site 2 days se, ulti nahi hai."* | Extracted `diarrhea` but ignored corrupted token `site`. `review_required` was FALSE. | ASR gibberish passed without clinician audit. |

---

## 3. Detailed Breakdown of False Positive Extractions (13 FP Claims)

1. **Third-Party Family Pollution (5 FP Claims)**:
   - `chest_pain` from mother (`ADV-24`).
   - `fever` from father (`ADV-25`).
   - `diarrhea` from husband (`ADV-26`).
   - `vomiting` and `fever` from child (`ADV-57`).
2. **Conditional Instructions (4 FP Claims)**:
   - `fever` from antibiotic condition (`ADV-45`).
   - `fever` from hospital return condition (`ADV-46`).
   - `vomiting` from emergency triage condition (`ADV-47`).
   - `vomiting` from attendant advice (`ADV-58`).
3. **Double Negation & Litotes (1 FP Claim)**:
   - Knee pain extracted as absent when patient meant present (`ADV-44`).
4. **Self-Correction Clones (3 FP Claims)**:
   - Extracted both negated and affirmative versions of corrected concepts (`ADV-30`, `ADV-31`, `ADV-32`).

---

## 4. Required Technical Remedies Before Live Integration

```
┌────────────────────────────────────────────────────────────────────────┐
│                      PROPOSED ARCHITECTURAL REMEDIATIONS               │
├────────────────────────────────────────────────────────────────────────┤
│ 1. KINSHIP / THIRD-PARTY ENTITY MASKER                                 │
│    - Regex pre-filter for: [mother|father|husband|wife|child|baby|     │
│      ತಾಯಿ|ತಂದೆ|ಮಗ|ಮಗಳು|pitaji|mataji|bachha|bache]                      │
│    - If kinship term governs a clause, tag claims as THIRD_PARTY       │
│      and trigger mandatory review.                                     │
├────────────────────────────────────────────────────────────────────────┤
│ 2. CONDITIONAL HYPOTHETICAL FILTER                                     │
│    - Filter clauses beginning with: [if|agar|aadre|barlilla andre|     │
│      yadi|in case]                                                     │
│    - Prevent conditional clauses from generating active SOAP claims.   │
├────────────────────────────────────────────────────────────────────────┤
│ 3. DIRECTIONAL NEGATION SCOPE ENFORCEMENT                              │
│    - Prefix operators (no, not, denies, bina) ONLY look forward.       │
│    - Postfix operators (illa, nahi hai, absent) ONLY look backward.    │
│    - Eliminates leftward leakage across unpunctuated ASR streams.      │
├────────────────────────────────────────────────────────────────────────┤
│ 4. IDIOMATIC CERTAINTY EXCLUSION LIST                                  │
│    - Strip 'no doubt', 'not more than', 'koi shak nahi' from the       │
│      negation candidate token stream prior to polarity assignment.     │
├────────────────────────────────────────────────────────────────────────┤
│ 5. PERMISSIVE ASR TOKEN SPACING                                        │
│    - Allow \s* inside all Kannada verbal and nominal fusion regexes.   │
└────────────────────────────────────────────────────────────────────────┘
```

