# Arogya Mithra — Local Hybrid Clinical Extraction Prototype (Phase L2.1)

## Overview

The **Local Hybrid Clinical Extraction Prototype** is an isolated research pipeline designed to solve the critical reliability challenges of local Small Language Models (SLMs) in outpatient clinical documentation.

In benchmark evaluations (Phases L1.2 and L2.0.1), standalone SLMs (`llama3.2`, `gemma2`, `sarvam-1`) consistently produced dangerous clinical errors:
- Critical negation inversions in regional Indian languages (e.g., classifying `vomiting illa` as active vomiting).
- Distorting comparative measurements (e.g., classifying `fever is not more than 101` as absent fever).
- Fabricating verbatim evidence quotes that do not exist in consultation transcripts.
- Attributing third-party family medical history to the patient.

This prototype demonstrates a **hybrid architecture** that anchors every extraction to an immutable deterministic engine (**DeterministicClinicalPreParserV2**), using local LLMs solely as candidate generators while an automated **Reconciliation Engine** enforces clinical safety invariants.

---

## Architecture Flow

```
                      ┌──────────────────────────────────────┐
                      │    Patient Consultation Transcript    │
                      └──────────────────┬───────────────────┘
                                         │
                 ┌───────────────────────┴───────────────────────┐
                 │                                               │
                 ▼                                               ▼
   ┌───────────────────────────┐                   ┌───────────────────────────┐
   │ DeterministicPreParserV2  │                   │    Local Ollama Model     │
   │  (Directional Scoping,    │                   │   (Llama 3.2 / Gemma 2)   │
   │   Morphological Fusion,   │                   │ Candidate JSON Generator  │
   │   Kinship, Retractions)   │                   │                           │
   └─────────────┬─────────────┘                   └─────────────┬─────────────┘
                 │ (Verified Anchors & Spans)                    │ (Candidate Claims)
                 │                                               │
                 └───────────────────────┬───────────────────────┘
                                         │
                                         ▼
                        ┌─────────────────────────────────┐
                        │      Reconciliation Engine      │
                        │                                 │
                        │ 1. Verbatim Grounding Check     │
                        │ 2. Polarity Immutability Rule   │
                        │ 3. Temporality Locking          │
                        │ 4. Third-Party Isolation        │
                        │ 5. Retraction Quarantining      │
                        │ 6. Disagreement Audit Logging   │
                        └────────────────┬────────────────┘
                                         │
                 ┌───────────────────────┴───────────────────────┐
                 ▼                                               ▼
   ┌───────────────────────────┐                   ┌───────────────────────────┐
   │  Active Patient Symptoms  │                   │     Isolated Claims       │
   │ (Present / Active / Self) │                   │  (Absent / 3rd Party /    │
   │                           │                   │   Past / Hallucinations)  │
   └───────────────────────────┘                   └───────────────────────────┘
```

---

## File Structure

```
research/local_hybrid_prototype/
├── README.md               # Architecture documentation and usage guide
├── schemas.py              # Data structures for candidates, reconciled claims, and results
├── ollama_adapter.py       # Local Ollama client (HTTP POST to /api/generate)
├── reconciliation.py       # Safety reconciliation engine enforcing clinical invariants
├── prototype.py            # LocalHybridClinicalExtractor end-to-end interface
├── synthetic_cases.json    # Curated test suite covering 20 multi-lingual & adversarial cases
├── test_runner.py          # Benchmark runner evaluating Llama 3.2, Gemma 2, and Sarvam-1
├── test_report.json        # Raw execution outputs, latency timings, and audit records
├── test_report.md          # Comprehensive comparative performance report
├── failure_analysis.md     # Detailed breakdown of LLM failures neutralized by reconciliation
└── known_limitations.md    # Known linguistic, model, and operational boundaries
```

---

## Non-Negotiable Safety Rules Enforced

1. **Deterministic Polarity Immutability**:
   If a deterministic claim exists for a concept, its polarity is immutable. Any contradictory LLM proposal is overruled and recorded in the audit log.
2. **Strict Verbatim Grounding**:
   Every LLM candidate must supply a `verbatim_quote`. If the quote cannot be located inside the transcript, the claim is rejected as a hallucination.
3. **Kinship & Third-Party Isolation**:
   Symptoms attributed to family members (`FATHER`, `MOTHER`, `SPOUSE`, `CHILD`) are strictly quarantined into `isolated_claims` and never enter the patient's active symptom table.
4. **Retraction Quarantine**:
   Self-corrected or retracted complaints remain traceable in `isolated_claims` but are excluded from active symptoms.
5. **Mandatory Review Flagging**:
   Any disagreement between deterministic and LLM interpretations, or any novel unverified concept, automatically triggers `review_required = True`.

---

## Benchmark Results Across Local Models

Evaluated on an NVIDIA RTX 3050 Laptop GPU (4 GB VRAM) across 20 synthetic consultations:

| Metric | `llama3.2:latest` | `gemma2:2b` | `sarvam-1:research` |
| :--- | :---: | :---: | :---: |
| **JSON Validity** | 100.0% | 100.0% | 95.0% |
| **Total Pipeline Latency** | **4,051.96 ms** | **2,421.64 ms** | **1,623.58 ms** |
| — Deterministic PreParser | 7.46 ms | 2.89 ms | 2.71 ms |
| — Local LLM Inference | 4,044.22 ms | 2,418.54 ms | 1,620.55 ms |
| — Reconciliation Engine | 0.09 ms | 0.06 ms | 0.06 ms |
| **Disagreements Overruled** | 10 | 6 | 0 |
| **Hallucinations Quarantined** | 2 | 1 | 20 |
| **Novel Grounded Concepts** | 6 | 5 | 0 |
| **Critical Inversions in Output** | **0** | **0** | **0** |
| **Safety Invariant Violations** | **0** | **0** | **0** |
| **Safety Invariant Pass** | **PASSED** | **PASSED** | **PASSED** |

---

## Usage Instructions

### Running the End-to-End Extractor in Python

```python
from research.local_hybrid_prototype.prototype import LocalHybridClinicalExtractor

extractor = LocalHybridClinicalExtractor(
    ollama_base_url="http://127.0.0.1:11434",
    default_model="llama3.2:latest"
)

transcript = "Doctor, I have had high fever and cough for 3 days. No chest pain."
result = extractor.extract(transcript, case_id="CASE-001")

print(f"Review Required: {result.review_required}")
print(f"Active Patient Symptoms:")
for symptom in result.active_patient_symptoms:
    print(f" - {symptom.concept}: {symptom.polarity} ({symptom.evidence_text})")

print(f"Isolated Symptoms:")
for isolated in result.isolated_claims:
    print(f" - {isolated.concept}: {isolated.polarity} [{isolated.reconciliation_status}]")
```

### Running the Benchmark Suite

```powershell
.\.venv\Scripts\python.exe research/local_hybrid_prototype/test_runner.py
```

