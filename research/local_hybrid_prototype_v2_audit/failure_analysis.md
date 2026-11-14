# Phase L2.1.3: Deep Failure & Defect Analysis of Prototype V2

## Executive Summary

While Phase L2.1.2 successfully established structural barriers against empty quotes and polarity inversions, this independent audit revealed **three technical defects** in the V2 implementation that prevent production deployment:
1. **Defect 1**: Indic vowel matras and consonant viramas are stripped by `semantic_validator.py`, causing valid native Kannada and Hindi quotes to be falsely rejected.
2. **Defect 2**: Deletion of zero-width space characters in `enhanced_preparser.py` shifts downstream character offsets, corrupting evidence slice integrity in the original transcript.
3. **Defect 3**: An unconstrained distance threshold in `_apply_backward_self_correction` unconditionally retracts unrelated symptoms occurring within 30 characters of a retraction marker.

---

## 1. Defect 1: Indic Matra Stripping in Semantic Validation (Audit B)

### The Defect
In `research/local_hybrid_prototype_v2/semantic_validator.py`, line 117:
```python
def normalize_string(text: str) -> str:
    """Removes non-alphanumeric punctuation and lowercases."""
    return re.sub(r"[^\w\s]", " ", text).lower().strip()
```

### Technical Root Cause
In Python's standard `re` module, `\w` matches ASCII alphanumeric characters and Unicode letter categories (`Ll`, `Lu`, `Lt`, `Lo`, `Lm`), but **excludes** Unicode non-spacing combining marks (`Mn`) and spacing combining marks (`Mc`).
In Indian scripts:
- Devanagari vowel signs (`ु`, `े`, `ा`, `ै`) are category `Mn` / `Mc`.
- Kannada vowel signs (`ೀ`, `ು`, `ೆ`) and viramas (`್`) are category `Mn` / `Mc`.

When `re.sub(r"[^\w\s]", " ", text)` executes:
- `"ತೀವ್ರ ಜ್ವರ ಬಂದಿದೆ"` becomes `"ತ ವ ರ ಜ ವರ ಬ ದ ದ"`.
- `"बहुत तेज बुखार आ रहा है"` becomes `"बह त त ज ब ख र आ रह  ह"`.

### Clinical Impact
When an LLM extracts a completely valid, verbatim native Kannada quote (`"ತೀವ್ರ ಜ್ವರ"`) or Hindi quote (`"बहुत तेज बुखार"`), `validate_concept_evidence` fails because the matras were stripped out of the quote. The system falsely classifies genuine patient evidence as lacking lexical roots and rejects it with `CONCEPT_QUOTE_MISMATCH`.

### Required Fix
Replace the regex with a Unicode category-aware filter that preserves marks (`M` category):
```python
import unicodedata

def normalize_string(text: str) -> str:
    # Preserve letters, numbers, spaces, and combining marks (matras/viramas)
    cleaned = "".join(
        ch if unicodedata.category(ch)[0] in ("L", "N", "M") or ch.isspace() else " "
        for ch in text
    )
    return " ".join(cleaned.split()).lower()
```

---

## 2. Defect 2: Offset Shifting via Zero-Width Space Deletion (Audit C)

### The Defect
In `research/local_hybrid_prototype_v2/enhanced_preparser.py`, line 65:
```python
def normalize_transcript_text(text: str) -> str:
    cleaned = text.replace("\u00a0", " ").replace("\u200b", "").replace("\u202f", " ")
    return cleaned
```

### Technical Root Cause
- Replacing `\u00a0` (NBSP) with `' '` maintains a 1-to-1 character length: `len("\u00a0") == len(" ") == 1`.
- Replacing `\u200b` (Zero-Width Space) with `""` **deletes** the character, reducing string length by 1 for every occurrence.
- The base pre-parser parses `cleaned` and emits start/end offsets calibrated to `cleaned`.
- When these offsets are used to slice the patient's `raw_transcript`:
  `raw_transcript[evidence_start : evidence_end]` is shifted leftward by the count of preceding deleted characters!

### Demonstrated Audit Failure
- Transcript: `"Patient has\u200b severe fever since yesterday."`
- Claim: `original_text = "fever"`, span = `[19:24]`.
- Slice in `raw_transcript[19:24]`: `" feve"`! (Mismatched!).

### Required Fix
Never delete zero-width characters in text preprocessing if offsets must map to the original transcript. Replace `\u200b` with a single space or maintain an explicit index mapping table:
```python
def normalize_transcript_text(text: str) -> str:
    # Maintain strict 1-to-1 length mapping
    return text.replace("\u00a0", " ").replace("\u200b", " ").replace("\u202f", " ")
```

---

## 3. Defect 3: Unconstrained Over-Retraction of Preceding Symptoms (Audit D)

### The Defect
In `research/local_hybrid_prototype_v2/enhanced_preparser.py`, lines 174-180:
```python
for prec in preceding_claims:
    concept_name = (prec.normalized_concept or prec.original_text).lower()
    if concept_name in retraction_clause_text or (r_start - prec.evidence_end) < 30:
        prec.assertion_status = AssertionStatus.RETRACTED
        prec.review_required = True
```

### Technical Root Cause
The fallback condition `or (r_start - prec.evidence_end) < 30` was intended to catch retractions where the symptom was referred to by a pronoun. However, this condition executes unconditionally even when:
1. The patient explicitly retracts a **different** symptom.
2. Multiple symptoms occurred in the preceding clause.

### Demonstrated Audit Failures
1. **Case AUDIT-D01**: `"Fever is present. Actually no, headache is absent."`
   - Patient stated that `headache` is absent.
   - Because `fever` occurred 13 characters before `"Actually no"`, `fever` was retracted!
2. **Case AUDIT-D02**: `"Fever and cough are present. Actually no, fever is absent."`
   - Patient explicitly retracted `fever`.
   - Because `cough` was within 30 characters of `"Actually no"`, `cough` was also retracted!

### Required Fix
Retraction across clause boundaries must require semantic binding:
1. If the retraction clause names a specific symptom, ONLY retract preceding assertions matching that concept.
2. If the retraction clause does NOT name a symptom (e.g. `"I had fever, actually no, wait"`), only then retract the immediate preceding symptom, or quarantine both as ambiguous.
3. Never retract an unrelated symptom when the retraction clause explicitly names another concept!

