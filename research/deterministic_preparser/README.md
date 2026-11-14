# Arogya Mithra — Deterministic Multilingual Clinical Pre-Parser (Phase L2.0)

A lightweight, rule-grounded, zero-hallucination clinical NLP engine for outpatient consultations in Indian clinics.

Supports **5 language modalities**:
- **Native Kannada (`kn`)**
- **Kannada-English code-mixed (`kn-en` / Kanglish)**
- **Native Hindi (`hi`)**
- **Hindi-English code-mixed (`hi-en` / Hinglish)**
- **English (`en`)**

---

## 1. Motivation and Problem Context

In Phase L1.2 and L1.3 benchmarks of local LLMs (`sarvam-1:research`, `gemma2:2b`, and `llama3.2:latest`), all generation models exhibited **critical negation inversions** in multilingual contexts:
- Native Kannada fused negations (`ಮಂದವಾಗಿಲ್ಲ`, `ಮರಗಟ್ಟಿಲ್ಲ`) were inverted into active symptoms.
- Kanglish post-positional negations (`vomiting illa`) were extracted as positive complaints.
- Small models hallucinated character offsets and converted uncertain statements ("not sure if I had fever") into definite symptoms.

Because clinical documentation errors in outpatient settings pose immediate clinical safety risks, **no small local LLM can be permitted autonomous extraction without deterministic guardrails**.

The **Deterministic Pre-Parser** provides this bedrock:
1. It intercepts the transcript before any LLM processing.
2. It segments text into isolated clauses, bounding negation scope.
3. It resolves morphological fusions and particles deterministically.
4. It extracts verbatim character spans for undeniable provenance.
5. It flags contradictions, ambiguities, and uncertainties for mandatory physician review.

---

## 2. Directory Structure

```
research/deterministic_preparser/
├── schema.py                 # Structured dataclasses (Polarity, Temporality, ClinicalClaim, PreParserResult)
├── lexicon.py                # Curated multilingual concepts, boundary regexes, negation/uncertainty patterns
├── preparser.py              # Core parser: clause segmentation, negation scoping, contradiction detection
├── __init__.py               # Package exports
├── test_cases.json           # 40 synthetic test cases spanning 5 language modalities + clinical edge cases
├── test_preparser.py         # Automated evaluation suite
├── test_report.json          # Machine-readable evaluation report
├── test_report.md            # Detailed human-readable benchmark report
├── known_limitations.md      # Linguistic boundaries and technical scope limits
└── README.md                 # Architecture, usage, and integration guide
```

---

## 3. Data Schema

### `ClinicalClaim`
| Field | Type | Description |
| :--- | :--- | :--- |
| `original_text` | `str` | Exact verbatim substring from original transcript |
| `evidence_start` | `int` | Start character index in transcript |
| `evidence_end` | `int` | End character index in transcript |
| `normalized_concept` | `str` | Canonical concept identifier (e.g. `headache`, `fever`, `vomiting`) |
| `polarity` | `Polarity` | `PRESENT`, `ABSENT`, `UNCERTAIN`, `UNKNOWN` |
| `temporality` | `Temporality`| `CURRENT`, `HISTORICAL`, `FUTURE`, `UNKNOWN` |
| `duration_text` | `Optional[str]` | Verbatim extracted duration span (e.g. `2 days inda`, `कल से`) |
| `duration_normalized` | `Optional[str]` | Normalized duration string |
| `language` | `str` | Detected modality (`kn`, `kn-en`, `hi`, `hi-en`, `en`) |
| `speaker` | `Speaker` | `PATIENT`, `DOCTOR`, `UNKNOWN` |
| `extraction_method` | `ExtractionMethod` | `EXPLICIT_PARTICLE`, `MORPHOLOGICAL_FUSION`, `LEXICAL_TRIGGER`, etc. |
| `review_required` | `bool` | Flag set if clinical uncertainty, ambiguity, or contradiction is detected |
| `review_reason` | `Optional[str]` | Specific rationale triggering mandatory review |

### `PreParserResult`
Contains:
- `raw_transcript`: Original untouched input string.
- `claims`: List of extracted `ClinicalClaim` objects.
- `has_ambiguities`: Boolean indicating contradiction or epistemic hedge.
- `review_required`: Global review flag.
- `review_reason`: Summary of review triggers.

---

## 4. Usage Example

```python
from research.deterministic_preparser import DeterministicClinicalPreParser

parser = DeterministicClinicalPreParser()

# Example: Coordinate Kanglish consultation with mixed polarities
transcript = "Doctor, 3 days inda high fever ide, vomiting illa, cough illa, but severe headache ide."

result = parser.parse(transcript)

print(f"Total claims extracted: {len(result.claims)}")
for claim in result.claims:
    print(f"  Concept: {claim.normalized_concept:<15} Polarity: {claim.polarity.value:<10} Evidence: '{claim.original_text}' [{claim.evidence_start}:{claim.evidence_end}]")

# Verify verbatim integrity
for claim in result.claims:
    assert transcript[claim.evidence_start:claim.evidence_end] == claim.original_text
print("All evidence spans verified verbatim against transcript!")
```

---

## 5. Automated Evaluation Results

Run evaluation:
```powershell
.\.venv\Scripts\python.exe research/deterministic_preparser/test_preparser.py
```

### Verified Benchmark Performance
- **Total Test Cases**: 40
- **Total Claims**: 79
- **Polarity Accuracy**: **100.0%**
- **Negation Recall**: **100.0%**
- **Critical Negation Inversions**: **0**
- **Uncertainty Preservation**: **100.0%**
- **Temporality Accuracy**: **100.0%**
- **Duration Extraction Accuracy**: **100.0%**
- **Evidence Span Verbatim Validity**: **100.0%**
- **Review-Required Flag Accuracy**: **100.0%**

---

## 6. Hybrid Integration Blueprint (Phase L2.1)

In the upcoming Phase L2.1, this deterministic pre-parser will form **Stage 1** of the Arogya Mithra hybrid pipeline:

```
[Raw Outpatient Audio / Transcript]
                 │
                 ▼
┌────────────────────────────────────────────────────────┐
│ Stage 1: Deterministic Multilingual Pre-Parser         │
│ - Bounded clause segmentation                          │
│ - Zero-inversion polarity & morphological grounding    │
│ - Verbatim evidence offsets locked                     │
└────────────────────────────────────────────────────────┘
                 │
        ┌────────┴──────────────────────────┐
        ▼                                   ▼
 [Deterministic Core Claims]        [Unparsed Segments]
        │                                   │
        │                                   ▼
        │                     ┌──────────────────────────┐
        │                     │ Stage 2: Local LLM       │
        │                     │ Candidate Extraction     │
        │                     │ (Broader vocabulary)     │
        │                     └──────────────────────────┘
        │                                   │
        └─────────────────┬─────────────────┘
                          ▼
┌────────────────────────────────────────────────────────┐
│ Stage 3: Consistency & Arbitration Layer               │
│ - Deterministic claims OVERRIDE any LLM candidate       │
│ - No LLM polarity inversion permitted                  │
│ - Evidence offset provenance validated                 │
└────────────────────────────────────────────────────────┘
                 │
                 ▼
┌────────────────────────────────────────────────────────┐
│ Stage 4: Doctor-Reviewed Structured SOAP Presentation  │
│ - Doctor accepts, rejects, or edits                    │
│ - Final clinical responsibility remains with physician │
└────────────────────────────────────────────────────────┘
```

