# Arogya Mithra — Hybrid Clinical Architecture Assessment
**Phase L1.2 Feasibility Analysis: Deterministic Parsing + Local LLM + Clinical Safety Engines**

---

## 1. Architectural Motivation & Theoretical Framing

The empirical evaluation of small local language models (1B to 3B parameters running on edge GPU hardware) highlights inherent trade-offs:
- **Small generative models** excel at lexical recognition and entity boundary detection across code-mixed dialects, but frequently suffer from **negation inversion**, loss of temporal precision, and hallucinations when given open-ended generative autonomy.
- **Pure deterministic rule systems** are mathematically robust and provably non-hallucinatory for closed-vocabulary patterns (e.g. regular expressions for duration, known medication catalogues, bounded negation lexicons), but brittle when confronted with arbitrary spoken Indian linguistic variations, dialectal slang, and fluid code-mixing (Kanglish/Hinglish).

The recommended pipeline synthesizes the strengths of both approaches while enforcing strict safety boundaries.

---

## 2. 7-Stage Pipeline Feasibility Breakdown

```
[Raw Multilingual OPD Transcript]
           │
           ▼
┌─────────────────────────────────────────────────────────────┐
│ 1. Deterministic Lexical & Negation Boundary Tagging        │
│    (Regex & Morphological Fusions: -illa, nahi, denies)     │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│ 2. Local LLM Candidate Entity Extraction                    │
│    (Best-performing local model: e.g. LLaMA-3.2 / Gemma-2)  │
│    *Constrained decoding: Extract candidate entities only*  │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│ 3. Deterministic Evidence Provenance Verification           │
│    (Exact substring matching & speaker polarity checks)     │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│ 4. Structured SOAP Aggregator & Pydantic Schema Validation   │
│    (Type safety, non-empty constraint, schema adherence)    │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│ 5. Deterministic Medication Safety Engine                   │
│    (Drug-drug interactions, duplicate Rx, allergy check)   │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│ 6. Clinician Review & Multi-Tier Sign-Off Interface         │
│    (Human-in-the-loop: Doctor edits, validates, commits)    │
└─────────────────────────────────────────────────────────────┘
```

---

## 3. Component Responsibility Matrix: Deterministic vs. AI vs. Human

| Pipeline Task | Recommended Mechanism | Justification & Safety Risk |
|---|---|---|
| **Dialectal & Code-Mixed Candidate Symptom Identification** | **Local LLM** (Candidate Extraction) | Generative models handle flexible spoken vocabulary ("stomach pain ide", "pet kharab") better than static dictionaries. |
| **Negation Polarity Classification** | **Deterministic Symbolic Rule** (with LLM fallback) | Negation inversion is clinically catastrophic. Hard rule patterns (`ಇಲ್ಲ`, `nahi`, `-illa`, coordinate denials) must override LLM hallucinations. |
| **Duration & Onset Extraction** | **Deterministic Regex Parser** | Regular patterns ("2 days", "ನಿನ್ನೆಯಿಂದ", "1 week") are parsed with 100% precision without temporal drift. |
| **Evidence Span Attribution** | **Deterministic Substring Matcher** | Guarantees zero ungrounded evidence; quotes must exist verbatim in the source transcript. |
| **Prescription & Investigation Decoupling** | **Deterministic Catalogue Matcher** | Ensures lab tests (LFT, CBC, Ultrasound) are never routed to pharmaceutical prescription tables. |
| **Medication Safety & Contraindication Check** | **Deterministic Bounded Rules** | Drug interactions and allergy cross-reactions must follow established clinical databases, not probabilistic LLM text. |
| **Final Clinical Judgment & SOAP Approval** | **Reviewing Doctor (Mandatory)** | Legal, diagnostic, and therapeutic accountability remains strictly with the human clinician. |

---

## 4. Key Limitations & Prohibited Assumptions

1. **No Automatic Superiority of Model Ensembling:**
   Combining multiple small models does not automatically eliminate hallucinations. If both models misidentify a code-mixed boundary, ensembling merely amplifies latency without guaranteeing clinical safety.
2. **Hardware Constraints:**
   On edge devices with 4 GB dedicated VRAM (e.g. RTX 3050 Laptop), running multiple models in parallel causes memory thrashing or CPU offload. Models must run sequentially or be specialized into dedicated tasks.
3. **No Direct Unsupervised SOAP Note Generation:**
   No existing 1B-3B model is safe for unsupervised, direct end-to-end SOAP note generation. All LLM outputs must be treated as untrusted draft suggestions pending deterministic safety validation and human clinician sign-off.

