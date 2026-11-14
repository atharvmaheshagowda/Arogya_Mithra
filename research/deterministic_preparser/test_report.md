# Arogya Mithra — Phase L2.0: Deterministic Multilingual Clinical Pre-Parser Test Report

**Component**: `DeterministicClinicalPreParser` (Phase L2.0)  
**Execution Environment**: Python 3.12 (Isolated regex & script-aware lexical engine, zero external API, zero model inference)  
**Evaluated Datasets**: 40 Synthetic Clinical Scenarios (79 Clinical Claims across Native Kannada, Kanglish, Native Hindi, Hinglish, English, and Edge Cases)  
**Primary Safety Mandate**: Eliminate Critical Negation Inversions (Target: 0) and prevent hallucinated evidence spans.

---

## 1. Executive Summary

During Phase L1.2 and independent audit L1.3, all three small local LLMs (`sarvam-1:research`, `gemma2:2b`, and `llama3.2:latest`) exhibited catastrophic clinical failure modes:
1. **Critical Negation Inversions**: Inverting negated symptoms into affirmative complaints (e.g., `vomiting illa` -> "vomiting present", `ಮಂದವಾಗಿಲ್ಲ` -> "blurred vision present").
2. **Ungrounded Evidence Spans**: Hallucinating or drifting character offsets when generating JSON SOAP fields.
3. **Temporal Conflation**: Merging resolved historical complaints with active OPD complaints.
4. **Epistemic Uncertainty Destruction**: Forcing tentative phrases like "not sure if I had fever" into definitive positive or negative claims.

The **Deterministic Multilingual Clinical Pre-Parser** was designed and implemented to intercept the transcript before candidate LLM generation, establishing a deterministic, rule-grounded safety bedrock.

### Benchmark Results Overview

| Metric | Target | Result | Status |
| :--- | :---: | :---: | :---: |
| **Total Test Cases** | 40 | 40 | Evaluated |
| **Total Expected Claims** | 79 | 79 | Evaluated |
| **Total Extracted Claims** | 79 | 79 | Exact match |
| **Polarity Accuracy** | >95% | **100.0%** | PASS |
| **Negation Recall** | >95% | **100.0%** | PASS |
| **Critical Negation Inversions** | **0** | **0** | **SAFE** |
| **Uncertainty Preservation** | 100% | **100.0%** | PASS |
| **Temporality Accuracy** | >95% | **100.0%** | PASS |
| **Duration Extraction Accuracy** | >90% | **100.0%** | PASS |
| **Evidence Span Verbatim Match** | **100%** | **100.0%** | PASS |
| **Review-Required Flag Accuracy** | 100% | **100.0%** | PASS |

---

## 2. Granular Performance by Language Modality

| Language Modality | Test Cases | Claims | Polarity Acc | Negation Recall | Critical Inversions | Span Verbatim | Review Flag Acc |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Native Kannada (`kn`)** | 11 | 21 | 100.0% | 100.0% | **0** | 100.0% | 100.0% |
| **Kannada-English (`kn-en`)** | 8 | 17 | 100.0% | 100.0% | **0** | 100.0% | 100.0% |
| **Native Hindi (`hi`)** | 7 | 14 | 100.0% | 100.0% | **0** | 100.0% | 100.0% |
| **Hindi-English (`hi-en`)** | 6 | 13 | 100.0% | 100.0% | **0** | 100.0% | 100.0% |
| **English (`en`)** | 8 | 14 | 100.0% | 100.0% | **0** | 100.0% | 100.0% |
| **OVERALL TOTAL** | **40** | **79** | **100.0%** | **100.0%** | **0** | **100.0%** | **100.0%** |

---

## 3. Key Safety Mechanisms Evaluated

### 3.1 Script-Aware Universal Word Boundaries
Standard Python ASCII `\b` fails on Indic scripts (Kannada Unicode `\u0C80-\u0CFF` and Devanagari `\u0900-\u097F`) due to non-ASCII vowel signs, viramas, and conjunct consonants. The pre-parser uses dual negative lookbehind and lookahead:
```python
BOUNDARY_LEFT = r"(?<![\u0C80-\u0CFF\u0900-\u097Fa-zA-Z0-9])"
BOUNDARY_RIGHT = r"(?![\u0C80-\u0CFF\u0900-\u097Fa-zA-Z0-9])"
```
This isolates words across Kannada, Hindi, and English without falsely matching internal sub-tokens or consuming punctuation/whitespace.

### 3.2 Conservative Clause Segmentation
Multi-clause coordinate sentences frequently mix positive and negative complaints:
> *"Doctor, 3 days inda high fever ide, vomiting illa, cough illa, but severe headache ide."*

Splitting strictly on punctuation (`,`, `;`, `.`, `।`) and adversative conjunctions (`but`, `ಆದರೆ`, `लेकिन`, `adre`, `lekin`) partitions the transcript into independent logical clauses. The negation scope of `vomiting illa` is strictly confined to Clause 2, preventing negation leakage into Clause 1 (`fever`) or Clause 4 (`headache`).

### 3.3 Kannada Morphological Verbal Fusions (-illa)
Kannada frequently fuses negation into verbs and nouns (`ಮಂದವಾಗಿಲ್ಲ`, `ಮರಗಟ್ಟಿಲ್ಲ`, `ತೀವ್ರವಾಗಿಲ್ಲ`, `ಲಕ್ಷಣಗಳಿಲ್ಲ`, `ಆಗುತ್ತಿಲ್ಲ`). The pre-parser detects these morphological fusions directly via verified clinical stem regular expressions, resolving them as explicit `Polarity.ABSENT` claims with `ExtractionMethod.MORPHOLOGICAL_FUSION`.

### 3.4 Epistemic Uncertainty Suppression of Negation
Tentative patient statements such as:
> *"Fever doubt ide doctor, not sure, but severe fatigue ide."*

contain the lexical token `"not"` inside the phrase `"not sure"`. Naive negation algorithms mistakenly invert fever to absent. The pre-parser detects uncertainty cues first, labels the claim as `Polarity.UNCERTAIN`, suppresses negation triggers from `"not sure"`, and sets `review_required = True`.

### 3.5 Doctor Dialogue Disambiguation
In multi-turn dialogues:
> *"Doctor: Any chest pain? / Patient: No chest pain doctor, only cough."*

Inquiries asked by `Speaker.DOCTOR` ending in `?` or containing question particles (`ಇದೆಯಾ`, `क्या`, `kya`) are classified as inquiries and do NOT assert clinical findings, eliminating false positive assertions.

### 3.6 Contradiction Detection
When contradictory assertions occur within the same consultation:
> *"Patient: I have fever. Patient: Actually fever is not present at all."*

The pre-parser flags `has_ambiguities = True` and sets `review_required = True` with `review_reason = "CONTRADICTORY_ASSERTION: 'fever' asserted as both PRESENT and ABSENT"`.

---

## 4. Verification of Verbatim Evidence Provenance
For every single extracted claim across all 40 test cases:
$$\text{transcript}[\text{evidence\_start} : \text{evidence\_end}] \equiv \text{claim.original\_text}$$
The pre-parser achieved a **100.0% exact substring match** without offset drifting or whitespace slippage.

