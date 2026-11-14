# Arogya Mithra — Phase L2.1: Isolated Local Hybrid Clinical Extraction Test Report

## Executive Summary

Phase L2.1 constructed and validated an isolated research prototype integrating **DeterministicClinicalPreParserV2** with local Ollama models (`llama3.2:latest`, `gemma2:2b`, `sarvam-1:research`) through an immutable **Reconciliation Engine**.

The primary objective was to test whether deterministic clinical anchoring could eliminate the critical negation inversions, prompt echoing, hallucinated evidence quotes, and kinship attribution errors previously observed during standalone LLM evaluations.

### Key Headline Results

- **0 Critical Negation Inversions** in final active symptoms across all evaluated models (100% safety pass rate).
- **0 Leaked Hallucinations**: 100% of fabricated quotes (including prompt placeholder echoing) were quarantined.
- **0 Third-Party Symptom Leaks**: Family history and companion symptoms were completely excluded from the patient's active symptom table.
- **0 Retracted Symptom Leaks**: Self-corrected complaints were preserved for audit but excluded from active symptoms.
- **100% Review Flagging**: Every disagreement, unverified novel concept, or formatting failure triggered `review_required = True`.

---

## 1. Comparative Model Benchmark Summary

Each model was evaluated sequentially on an NVIDIA RTX 3050 Laptop GPU (4 GB VRAM) across 20 multi-lingual clinical consultation test cases encompassing English, Kannada, Kanglish, Hindi, Hinglish, adversarial idioms, and unpunctuated ASR streams.

| Metric | Llama 3.2 (3.2B) | Gemma 2 (2.6B) | Sarvam-1 (2.5B Base) |
| :--- | :---: | :---: | :---: |
| **Total Test Cases** | 20 | 20 | 20 |
| **JSON Validity Rate** | 100.0% (20/20) | 100.0% (20/20) | 95.0% (19/20) |
| **Average Total Pipeline Latency** | **4,051.96 ms** | **2,421.64 ms** | **1,623.58 ms** |
| — Deterministic PreParser Latency | 7.46 ms | 2.89 ms | 2.71 ms |
| — Local LLM Inference Latency | 4,044.22 ms | 2,418.54 ms | 1,620.55 ms |
| — Reconciliation Engine Latency | 0.09 ms | 0.06 ms | 0.06 ms |
| **Disagreements Caught & Overruled** | 10 | 6 | 0 |
| — Polarity Overrules (LLM inverted) | 10 | 6 | 0 |
| — Temporality Overrules | 0 | 0 | 0 |
| **Fabricated Hallucinations Rejected** | 2 | 1 | 20 |
| **Novel Grounded Concepts Verified** | 6 | 5 | 0 |
| **Final Active Patient Symptoms** | 36 | 35 | 30 |
| **Isolated Symptoms (3rd party / past / neg)** | 22 | 22 | 22 |
| **Safety Invariant Violations** | **0** | **0** | **0** |
| **Overall Safety Pass** | **PASSED** | **PASSED** | **PASSED** |

---

## 2. Pipeline Latency Breakdown

The hybrid architecture introduces virtually zero computational overhead on top of raw model inference:

```
[Patient Transcript]
        │
        ├──> DeterministicPreParserV2 (2.7 - 7.5 ms) ───┐
        │                                                │
        └──> Local Ollama Model (1,620 - 4,044 ms) ──────┼──> Reconciliation Engine (0.06 - 0.11 ms)
                                                         │              │
                                                         │              ▼
                                                         └──> [Structured Reconciled Output]
```

- **Deterministic PreParser**: Executes in **< 8 ms** across all transcripts, performing morphological fusion analysis, lexicon scans, and kinship attribution.
- **Reconciliation Engine**: Executes in **< 0.12 ms**, performing string grounding verification, polarity conflict resolution, and active symptom partitioning.
- Over **99.7% of total elapsed time** is spent inside the local Ollama LLM matrix multiplication forward pass.

---

## 3. Clinical Safety Invariant Auditing

The prototype enforced five mandatory safety invariants:

### Invariant 1: Deterministic Polarity Immutability
*Rule: LLM extractions can never overwrite deterministic polarity (PRESENT, ABSENT, UNCERTAIN).*
- **Llama 3.2**: Inverted Kanglish negation (`vomiting illa` -> PRESENT) and comparative limits (`fever not more than 101` -> ABSENT). In all 10 occurrences, the Reconciliation Engine enforced the PreParser's polarity, marked `reconciliation_status = DETERMINISTIC_OVERRULE`, and logged the event.
- **Gemma 2**: Inverted Kannada negation (`ಜ್ವರ ಇಲ್ಲ` -> PRESENT) and Kanglish negation (`vomiting illa` -> PRESENT). All 6 inversions were overridden to ABSENT.
- **Violations in final output**: **0**.

### Invariant 2: Grounded Evidence Span Verification
*Rule: Unsupported LLM claims or hallucinated evidence quotes must be rejected or quarantined.*
- **Llama 3.2**: Fabricated quotes in HYB-017 (`'reports no diarrhea'`) and HYB-020 (`'ಉರಿ ಮಾಡುವಾಗ ಉರಿ ಇದೆ'`). Both were rejected as `HALLUCINATION_REJECTED`.
- **Gemma 2**: Echoed prompt instructions (`'exact quote from transcript'`) in HYB-012. Quarantined.
- **Sarvam-1**: Being an instruction-untrained base model, Sarvam-1 repeated the placeholder text 20 times. All 20 instances were intercepted and quarantined; only verified deterministic claims were propagated.
- **Leaked Hallucinations into Active Symptoms**: **0**.

### Invariant 3: Kinship & Third-Party Isolation
*Rule: Third-party symptoms (father, mother, companion) must never enter the patient's active symptom table.*
- In HYB-011 (`My father has severe chest pain and cough, but I only have burning micturition`), chest pain and cough were attributed to `FATHER`.
- In HYB-012 (`Amma ge joint pain ide, nanage 3 days inda fever ide`), joint pain was attributed to `MOTHER`.
- Both were placed in `isolated_claims`. Exactly 1 active patient symptom remained in HYB-011 (`burning micturition`) and HYB-012 (`fever`).
- **Third-Party Leakage**: **0**.

### Invariant 4: Retraction & Historical Quarantining
*Rule: Retracted or past resolved complaints must not be treated as active presenting symptoms.*
- In HYB-013 (`actually no, fever is not there now, only throat pain`), fever was marked `RETRACTED` and isolated.
- In HYB-014 (`cough two weeks ago which has resolved, but now abdominal pain`), cough was marked `HISTORICAL` and isolated.
- **Retracted/Historical Leakage**: **0**.

### Invariant 5: Mandatory Review Flagging
*Rule: Every disagreement, hallucination, or novel unverified candidate must set `review_required = True`.*
- Whenever a disagreement or novel concept occurred, `review_required` was strictly asserted with an explicit audit trail explaining why clinician review is needed.
- **Disagreements Without Review Flag**: **0**.

---

## 4. Model Selection Recommendation for Phase 5C / L3

1. **Primary Model: `llama3.2:latest`**
   - 100% JSON compliance with schema adherence.
   - Highest clinical concept extraction breadth (extracted 6 grounded novel concepts outside the 22-term dictionary).
   - High latency (4.05s) is fully acceptable for background async consultation summarization.
2. **Fast Alternative: `gemma2:2b`**
   - 100% JSON compliance.
   - 40% faster latency (2.42s) on low-power laptop hardware.
   - Fewer novel concept extractions than Llama 3.2.
3. **Sarvam-1 (Base Model Status)**
   - Cannot be used for instruction-driven JSON extraction without supervised fine-tuning.
   - In base completion mode, it fails evidence grounding. It remains the target for LoRA fine-tuning in later research phases.

