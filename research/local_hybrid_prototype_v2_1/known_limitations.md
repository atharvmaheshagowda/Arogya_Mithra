# Phase L2.1.4 Known Limitations & Boundary Specifications

**System:** Arogya Mithra Clinical AI Copilot  
**Component:** Multilingual Clinical Hybrid Prototype V2.1 (`research/local_hybrid_prototype_v2_1/`)  
**Scope:** Research Prototype Safety Boundaries & Operational Limits  

---

## 1. Non-Integration Boundary (Mandatory Constraint)

> [!CAUTION]
> **STRICT INTEGRATION PROHIBITION:**
> `local_hybrid_prototype_v2_1` is an isolated research prototype developed exclusively for benchmarking, safety verification, and architectural validation.
> - **IT MUST NOT BE IMPORTED OR CALLED BY `backend/`**
> - **IT MUST NOT PROCESS LIVE PATIENT SESSIONS OR MODIFY `Arogya.db`**
> - All integration into the production clinical copilot requires independent clinical validation, end-to-end integration testing, and formal human-in-the-loop review sign-off.

---

## 2. Clinical Scope & Lexicon Coverage

1. **Outpatient Department Vocabulary Bounds:**
   - The deterministic lexicon covers core outpatient clinical presentations common in general Indian practice (fever, cough, cold, headache, chest pain, abdominal pain, vomiting, diarrhea, dizziness, fatigue, joint pain, shortness of breath, etc.) across English, Kannada, Hindi, and their respective transliterated forms (Kanglish, Hinglish).
   - Rare syndromes, highly sub-specialized oncology/neurosurgery terminology, or colloquial local slang not represented in `lexicon.py` will not trigger deterministic anchor extraction.
   - For unrecognized clinical concepts, candidate extraction relies on the local LLM. However, any ungrounded concept failing deterministic validation is automatically flagged with `review_required = True`.

2. **Indic Transliteration Variants (Kanglish / Hinglish):**
   - Transliterated text exhibits high phonetic variability (e.g., *"jwara"*, *"jwar"*, *"jwarkke"*, *"kaasa"*, *"khasi"*, *"khaansi"*, *"sardi"*, *"sheetha"*). While common variants are indexed, extreme phonetic permutations may be missed by regex patterns and fall back to LLM candidate extraction.

3. **Complex Linguistic Anaphora and Discourse:**
   - Negation markers that appear across deep multi-sentence boundaries without explicit grammatical linking (e.g., *"Patient described multiple issues yesterday. None of them persist today except fatigue."*) require discourse parsing beyond shallow regex scope. The prototype conservatively marks such complex structures for human clinical review rather than asserting false certainty.

---

## 3. Ambiguous Retraction Handling

1. **Un-targeted Retractions:**
   - In clinical dictation, when a doctor or patient states *"Actually no"* or *"Wait, cancel that"* without specifying the symptom name, the prototype deliberately refrains from guessing which preceding claim was intended.
   - It retains the preceding claims while setting `review_required = True` and recording `ambiguous_retraction_without_named_target`.
   - **Clinical Justification:** Silently deleting or flipping a symptom like *"chest pain"* or *"shortness of breath"* because of an ambiguous *"Actually no"* is a catastrophic clinical safety risk. Human doctor review is the only safe resolution.

---

## 4. Hardware, Quantization & Latency Profile

1. **Local Model Dependency:**
   - The hybrid architecture is designed to operate on local consumer-grade GPU/CPU hardware using Ollama models (`gemma2:2b`, `sarvam-1:research`, `llama3.2:latest`, `nomic-embed-text:latest`).
   - Inference latency varies depending on the host hardware (CPU vs. discrete GPU). The deterministic pre-parser executes in under 5 milliseconds per transcript, but LLM candidate extraction requires 1.5–5 seconds per case depending on model size and token length.

2. **Fail-Closed Safety Under Timeout:**
   - If the local LLM times out, crashes, or outputs invalid JSON, the prototype fails closed: deterministic pre-parser claims are preserved with `review_required = True`, ensuring zero clinical data loss while blocking unvetted hallucinations.
