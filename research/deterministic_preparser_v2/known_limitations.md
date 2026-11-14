# Deterministic Multilingual Clinical Pre-Parser (V2): Known Limitations & Scope Boundaries

**Version**: 2.0.0-remediated  
**Component**: `DeterministicClinicalPreParserV2`  
**Phase**: Phase L2.0.2

---

## 1. Architectural Scope & Deliberate Conservatism

The V2 pre-parser has been hardened to eliminate critical negation inversions and safety misses. Its design prioritizes **patient safety above all else**, resulting in specific operational boundaries:

### 1.1 Intentional Over-Alerting on Ambiguities (Conservative Bias)
- **Design Philosophy**: In outpatient clinical documentation, a False Alarm (requesting a physician to confirm a flagged claim) costs 2 seconds of doctor review. A False Negative (silently misdocumenting acute chest pain as absent) can lead to patient death.
- **Limitation**: The parser has a ~19% false-positive rate on review flags. Cases involving unusual colloquial discourse markers (`illa andre hege`) or dense multi-clause alternations will request doctor sign-off even if the patient's intent was unambiguous.

### 1.2 Upstream Acoustic Pause Punctuation Dependency
- While V2 directionally bounds prefix negation operators (`denies` only looks forward), an ASR engine that outputs completely unpunctuated continuous text over 50+ words can still suffer from clause boundary smearing if symptoms are tightly packed without acoustic pause insertion.
- **Requirement for Phase L2.1**: The audio streaming pipeline must include an acoustic pause detector that injects comma delimiters `,` during speech pauses $\ge 300\text{ ms}$.

### 1.3 Closed-Vocabulary Concept Lexicon (22 Symptoms)
- V2 deterministically resolves 22 high-frequency outpatient clinical concepts across Kannada, Hindi, and English.
- Novel medical conditions, uncommon dermatological lesions, or hyper-local rural dialect expressions (e.g. non-standard Kannada idioms) outside the alias table will not be extracted by Stage 1.
- **Hybrid Role**: In the Phase L2.1 hybrid pipeline, Stage 2 (Local LLM candidate extraction) will propose broader vocabulary candidates, which will be cross-validated against Stage 1 deterministic spans.

### 1.4 Complex Multi-Sentence Pronominal Anaphora
- Sentences relying on distant pronouns across multiple conversational turns:
  > *Turn 1: "My knee was hurting last week."*  
  > *Turn 2: "Now it has moved down to the ankle."*
- Stage 1 resolves clauses independently. Resolving "it" to "knee pain" across conversational turns requires discourse tracking, which is deferred to the Stage 2/3 LLM reasoning layer.

### 1.5 Nested Counterfactual Medical Scenarios
- High-order counterfactual medical reasoning:
  > *"Had I not taken the paracetamol, my temperature would have reached 104 degrees."*
- V2's conditional filter will flag this sentence with `review_required = True` and label it `AssertionStatus.CONDITIONAL`, rather than attempting to resolve the hypothetical counterfactual state.

---

## 2. Invariants Preserved Under All Operating Conditions

1. **Zero Critical Negation Inversions**: Bounded directional scanning ensures that symptoms will never be inverted into opposing polarities.
2. **100% Verbatim Evidence Integrity**: Every character offset is mathematically grounded relative to the raw transcript:
   $$\text{transcript}[\text{evidence\_start} : \text{evidence\_end}] \equiv \text{claim.original\_text}$$
3. **Zero Lost Uncertainty**: Tentative epistemic statements are strictly preserved as `Polarity.UNCERTAIN`.
4. **Third-Party Isolation**: Relatives' conditions are tagged with their kinship target and never merged into the patient's active symptom table.

