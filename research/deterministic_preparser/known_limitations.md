# Deterministic Multilingual Clinical Pre-Parser: Known Limitations and Scope Boundaries

**Status**: Academic Research Prototype  
**Phase**: L2.0 Deterministic Pre-Parser  
**Target Languages**: Kannada (`kn`), Kanglish (`kn-en`), Hindi (`hi`), Hinglish (`hi-en`), English (`en`)

---

## 1. Architectural Scope and Boundaries

The deterministic pre-parser is designed to provide a **conservative, rule-grounded foundation** for outpatient clinical transcripts. It is **not** a complete language understanding system and does **not** replace doctor review. Its deliberate conservatism introduces specific operational boundaries:

### 1.1 Fixed Closed-World Lexicon
- The parser matches concepts against curated aliases in `CLINICAL_CONCEPTS` (22 core outpatient symptoms).
- Novel slang, highly localized rural Kannada or Hindi dialect idioms (e.g., regional colloquialisms for malaise or dizziness not in the dictionary), or rare medical conditions will not trigger concept extraction.
- **Mitigation in Hybrid Architecture (Phase L2.1)**: The second layer (local LLM candidate extraction) will extract broader vocabulary candidates, which will be validated against deterministic evidence spans.

### 1.2 Unpunctuated Run-On Transcripts
- Clause segmentation relies on standard punctuation (`,`, `;`, `.`, `।`, `?`, `!`) or adversative conjunctions (`but`, `ಆದರೆ`, `लेकिन`, etc.).
- In raw Speech-to-Text (STT) streams where an Automatic Speech Recognition (ASR) engine produces unpunctuated run-on text without pauses or commas (e.g., `"fever illa cough ide headache ide vomiting illa"`), negation particles might leak across boundaries if the ASR omits comma delimiters.
- **Mitigation**: ASR post-processing must include acoustic pause punctuation insertion before feeding transcripts to the pre-parser.

### 1.3 Nested Epistemic Conditionals and Counterfactuals
- Sentences involving complex nested counterfactual reasoning:
  > *"If I had taken the paracetamol my fever would not have returned."*
  > *"ನಾನು ಮಾತ್ರೆ ತಗೊಂಡಿದ್ರೆ ಜ್ವರ ಬರ್ತಿರ್ಲಿಲ್ಲ."*
- The deterministic pre-parser may extract `"fever"` and detect `not` / `ಬರ್ತಿರ್ಲಿಲ್ಲ`, potentially interpreting it as a direct active complaint without resolving the counterfactual hypothesis.
- **Mitigation**: Whenever conditional markers (`if`, `ಆಗಿದ್ದರೆ`, `agar`) are detected, the pre-parser must flag `review_required = True`.

### 1.4 Polysemy of Particles Across Dialects
- In Kannada transliteration (Kanglish), the word `"illa"` almost always denotes negation (`no`, `not`, `absent`). However, in certain phonetic transcriptions of Hindi in Latin script, `"ila"` might be a typo for `"mila"` or part of another word.
- In Hindi, `"था"` (tha) indicates past tense, but in certain colloquial Hinglish phrases it can be used for emphasis rather than historical resolution.
- **Mitigation**: Language detection (`detect_language`) isolates Kannada rules from Hindi rules, preventing cross-language collisions.

### 1.5 Family History vs. Patient Presentation
- Statements describing third parties:
  > *"My mother had diabetes and chest pain, but I only have cough."*
  > *"ನಮ್ಮ ತಾಯಿಗೆ ಎದೆ ನೋವು ಇತ್ತು, ನನಗೆ ಕೆಮ್ಮು ಇದೆ."*
- If family relation prefixes (`my mother`, `ತಾಯಿಗೆ`, `पिताजी को`) are not separated into distinct clauses from patient complaints, third-party conditions may be extracted as patient claims.
- **Mitigation**: Multi-turn speaker segmentation and family-history entity markers must be expanded in Phase L2.1.

### 1.6 Compound and Co-occurring Symptoms
- Complex clinical compound expressions like `"fever with chills"` or `"cough with expectoration"`:
  Currently mapped to primary concepts (`fever`, `cough`). Secondary qualifiers (`chills`, `sputum`) are captured as aliases or attributes rather than hierarchical ontology trees.

---

## 2. Safety Invariants Preserved Under All Conditions

Despite the above limitations, the pre-parser strictly enforces three absolute safety invariants:
1. **Never Invert Negation**: If a clause contains a negation particle or morphological fusion, the associated concept will **never** be labeled as `PRESENT`.
2. **Never Fabricate Evidence**: All character offsets `(evidence_start, evidence_end)` are strictly bounded and verified against the transcript. If an offset cannot be proven verbatim, no claim is emitted.
3. **Never Discard Uncertainty**: Epistemic hedges ("maybe", "not sure", "ಇರಬಹುದು", "शायद") are strictly preserved as `Polarity.UNCERTAIN` and routed to mandatory doctor review.

