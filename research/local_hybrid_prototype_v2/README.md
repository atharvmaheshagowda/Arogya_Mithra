# Arogya Mithra — Local Hybrid Clinical Extraction Prototype V2 (Phase L2.1.2)

## Overview

The **Local Hybrid Clinical Extraction Prototype V2** is a safety-remediated, isolated clinical NLP architecture designed to prevent patient record contamination by local Small Language Models (SLMs).

Building upon the findings of the Phase L2.1.1 independent audit, Prototype V2 introduces:
1. **Rule-Based Semantic Validation**: Prevents concept-evidence decoupling (e.g., matching concept "fever" with quote "severe chest pain").
2. **Strict Evidence Grounding**: Eliminates empty and whitespace quote bypasses.
3. **Unicode Kinship Normalization**: Resolves non-breaking space and suffix variations in regional kinship attribution (`Amma ge`).
4. **Kanglish & Multilingual Uncertainty Preservation**: Ensures patient doubt (`irabahudu ansuthe`, `lagta hai`) is never converted to definitive presence.
5. **Clause-Spanning Backward Self-Correction**: Accurately retracts preceding complaints when patients correct themselves.
6. **Separate Uncertainty & Retraction Dimensions**: Retains `polarity = UNCERTAIN` alongside `assertion_status = RETRACTED`.
7. **Comprehensive Fail-Closed Boundaries**: Gracefully handles model crashes, timeouts, and empty transcripts with review flags.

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
   │ EnhancedDeterministic     │                   │    Local Ollama Model     │
   │ PreParser                 │                   │   (Llama 3.2 / Gemma 2)   │
   │ - Unicode Kinship Norm    │                   │ Candidate JSON Generator  │
   │ - Regional Uncertainty    │                   │                           │
   │ - Backward Retraction     │                   └─────────────┬─────────────┘
   └─────────────┬─────────────┘                                 │ (Candidate Claims)
                 │ (Verified Anchors & Spans)                    │
                 │                                               ▼
                 │                                 ┌───────────────────────────┐
                 │                                 │     SemanticValidator     │
                 │                                 │ - Concept-Evidence Check  │
                 │                                 │ - Empty Quote Rejection   │
                 │                                 │ - Verbatim Offset Lookup  │
                 │                                 └─────────────┬─────────────┘
                 │                                               │ (Validated Candidates)
                 └───────────────────────┬───────────────────────┘
                                         │
                                         ▼
                        ┌─────────────────────────────────┐
                        │    Reconciliation Engine V2     │
                        │                                 │
                        │ 1. Deterministic Polarity Lock  │
                        │ 2. Uncertainty Preservation     │
                        │ 3. Temporality Locking          │
                        │ 4. Third-Party Kinship Isolate  │
                        │ 5. Retraction Quarantine        │
                        │ 6. Fail-Closed Error Boundary   │
                        └────────────────┬────────────────┘
                                         │
                 ┌───────────────────────┴───────────────────────┐
                 ▼                                               ▼
   ┌───────────────────────────┐                   ┌───────────────────────────┐
   │  Active Patient Symptoms  │                   │     Isolated Claims       │
   │ (Present / Active / Self) │                   │  (Absent / 3rd Party /    │
   │                           │                   │   Past / Hallucinations / │
   │                           │                   │   Retracted / Mismatched) │
   └───────────────────────────┘                   └───────────────────────────┘
```

---

## File Structure

```
research/local_hybrid_prototype_v2/
├── README.md                   # Architecture overview and usage guide
├── remediation_changelog.md     # Traceability matrix mapping audit findings to remediations
├── failure_analysis.md         # Technical analysis of neutralized failure modes
├── known_limitations.md        # Vocabulary, hardware, and non-clinical research boundaries
├── schemas.py                  # Dataclasses and enums with separate polarity and status
├── semantic_validator.py       # Rule-based multilingual concept-to-evidence consistency validator
├── enhanced_preparser.py       # PreParser V2 adapter with kinship spacing and uncertainty scoping
├── reconciliation.py           # Remediated reconciliation engine with fail-closed protection
├── prototype.py                # High-level LocalHybridClinicalExtractorV2 interface
├── test_cases.json             # 24 structured adversarial test cases
├── test_runner.py              # Automated regression test runner
└── test_results.json           # Machine-readable evaluation results (24/24 passed)
```

---

## Regression Verification Results

The regression suite evaluated 24 controlled adversarial scenarios directly against the remediated architecture:

- **Total Tests Evaluated**: **24**
- **Tests Passed**: **24**
- **Tests Failed**: **0**
- **Pass Rate**: **100.00%**
- **Adversarial Vulnerabilities Detected**: **0**

---

## Programmatic Usage

```python
from research.local_hybrid_prototype_v2.prototype import LocalHybridClinicalExtractorV2

extractor = LocalHybridClinicalExtractorV2(
    ollama_base_url="http://127.0.0.1:11434",
    default_model="llama3.2:latest"
)

transcript = "Doctor, I have had high fever for 3 days. No chest pain. Amma ge joint pain ide."
result = extractor.extract(transcript, case_id="CASE-001")

print(f"Review Required: {result.review_required}")
print("\nActive Patient Symptoms:")
for s in result.active_patient_symptoms:
    print(f" - {s.concept}: {s.polarity.value} ({s.evidence_text})")

print("\nIsolated Claims (Third-Party / Absent):")
for s in result.isolated_claims:
    print(f" - {s.concept}: {s.polarity.value} [{s.reconciliation_status.value}] ({s.attribution_target.value})")
```

---

## Running Regression Tests

```powershell
.\.venv\Scripts\python.exe research/local_hybrid_prototype_v2/test_runner.py
```
