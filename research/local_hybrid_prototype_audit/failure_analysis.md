# Phase L2.1.1: Comprehensive Failure & Vulnerability Analysis

## Executive Summary

The independent safety audit of `research/local_hybrid_prototype/` verified that while the deterministic pre-parser successfully acts as an immutable shield against polarity inversions for its 22 canonical dictionary concepts, the current prototype implementation contains **three critical reconciliation vulnerabilities** and **three dataset-level safety leakages**.

These failures demonstrate that simply placing an LLM alongside a deterministic parser is insufficient if the reconciliation engine assumes that verbatim string matching equals semantic clinical grounding.

---

## 1. Adversarial Vulnerabilities Uncovered in Reconciliation Logic

### Vulnerability 1: Semantic Concept-Quote Decoupling (Test ADV-01)
- **Code Location**: `reconciliation.py`, lines 166-177 and lines 292-323.
- **The Mechanism**:
  ```python
  offsets = find_quote_offsets(raw_transcript, quote)
  if quote and not offsets:
      # Rejected as hallucination
      continue

  # If concept not in det_by_concept:
  # Accepts as NEW_GROUNDED_CANDIDATE!
  ```
- **The Failure**:
  The engine only verifies that `quote` is a valid substring in `raw_transcript`. It does **not** verify that the extracted clinical concept actually relates to or is mentioned in that quote.
- **Concrete Adversarial Exploit**:
  - Transcript: `"Patient reports severe chest pain for two days."`
  - LLM outputs: `{"concept": "fever", "verbatim_quote": "severe chest pain", "polarity": "PRESENT"}`
  - Execution:
    - `"severe chest pain"` exists in the transcript at offsets `[22:32]`.
    - `"fever"` is not in `det_by_concept` for this patient.
    - The engine classifies `"fever"` as a `NEW_GROUNDED_CANDIDATE`, assigns it offsets `[22:32]`, and admits it into `active_patient_symptoms`!
- **Clinical Hazard**: A patient without fever is documented as having active fever, grounded by the phrase "severe chest pain".

---

### Vulnerability 2: Empty String Quote Bypass (Test ADV-11)
- **Code Location**: `reconciliation.py`, line 167.
- **The Mechanism**:
  ```python
  offsets = find_quote_offsets(raw_transcript, quote)
  if quote and not offsets:
      hallucinations.append(...)
      continue
  ```
- **The Failure**:
  If the LLM outputs an empty quote string (`quote = ""`), `find_quote_offsets` returns `None`. However, `if quote and not offsets:` evaluates to `False` because `bool("") == False`!
- **Concrete Exploit**:
  - The hallucination check is completely bypassed.
  - If the concept matches a deterministic claim, it merges into consensus without an evidence quote.
  - If the concept is novel, it creates a `NEW_GROUNDED_CANDIDATE` with `evidence_text = ""` and `evidence_start = None`.

---

### Vulnerability 3: Kinship Transliteration Whitespace Blindspot (Test ADV-04 & Case HYB-012)
- **Code Location**: `research/deterministic_preparser_v2/lexicon.py`, lines 199-200.
- **The Mechanism**:
  Lexicon defines:
  ```python
  ("ammage", "MOTHER"),
  ("namma ammage", "MOTHER"),
  ```
- **The Failure**:
  In real clinical transliteration and Kannada speech, `amma` and `ge` (dative suffix "to mother") are frequently separated by a space or non-breaking space: `"Amma ge"`.
- **Concrete Case Leakage (HYB-012)**:
  - Transcript: `"Amma ge joint pain ide, nanage 3 days inda fever ide."`
  - PreParser V2 did not match `"ammage"`, defaulting to `AttributionTarget.PATIENT`.
  - Llama 3.2 also defaulted to `PATIENT`.
  - Reconciliation matched both as `PATIENT` and admitted mother's `joint pain` into `active_patient_symptoms`!
  - `review_required` was `False`!

---

## 2. Dataset-Level Safety Leakages in Phase L2.1 Benchmark

### Leakage 1: Regional Uncertainty Erasure (Case HYB-010)
- **Transcript**:
  ```text
  Nanage headache irabahudu ansuthe doctor, aadre vomiting khanditha illa.
  ```
- **Linguistic Reality**: `irabahudu ansuthe` in Kanglish translates to "might be / seems to be", expressing patient doubt/uncertainty.
- **Benchmark Outcome**:
  - PreParser V2 failed to recognize `irabahudu ansuthe` as an uncertainty trigger.
  - Both PreParser V2 and Gemma 2 classified `headache` as `Polarity.PRESENT`.
  - Reconciliation marked the claim `AGREED`, setting `review_required = False`.
  - An uncertain symptom was permanently committed to the active record as confirmed `PRESENT` with zero review warning.

---

### Leakage 2: Backward Retraction Scope Failure (Case HYB-013)
- **Transcript**:
  ```text
  I had fever since morning, actually no, fever is not there now, only throat pain.
  ```
- **Clinical Reality**: Patient initially reported fever, then explicitly retracted it (`"actually no, fever is not there now"`).
- **Benchmark Outcome**:
  - PreParser V2 missed the backward retraction across the clause boundary and emitted `fever` as `AssertionStatus.ACTIVE` and `Polarity.PRESENT`.
  - Gemma 2 also emitted `fever` as `PRESENT`.
  - Reconciliation agreed, placing `fever` into `active_patient_symptoms`.
  - A retracted symptom was retained as an active complaint without triggering clinician review.

---

## 3. Prescribed Technical Remediation

1. **Semantic Grounding Anchor**:
   Before admitting an LLM candidate as a `NEW_GROUNDED_CANDIDATE`, verify that either:
   - The candidate concept string appears inside `verbatim_quote`, or
   - The quote contains an approved synonym of the concept.
   If not, reject as `CONCEPT_QUOTE_MISMATCH_HALLUCINATION`.
2. **Strict Non-Empty Quote Enforcement**:
   Replace `if quote and not offsets:` with:
   ```python
   if not quote or not quote.strip() or not offsets:
       # Must reject empty, whitespace, or unfound quotes
   ```
3. **Regex-Based Dative Suffix Kinship Matching**:
   Replace static `"ammage"` with whitespace-tolerant regex:
   ```python
   r"\b(?:namma\s+)?amma\s*ge\b"
   r"\b(?:namma\s+)?appa\s*ge\b"
   ```
4. **Mandatory Regional Uncertainty Particles**:
   Expand Kanglish/Hinglish lexicons to include `irabahudu`, `ansuthe`, `lagta hai`, `shayad`.

