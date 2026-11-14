# Phase L2.1.3: Known Limitations & Evaluation Boundaries

This document outlines the strict operational and clinical boundaries of the Phase L2.1.3 independent audit of Prototype V2.

---

## 1. Non-Clinical Disclaimer

> [!CAUTION]
> This evaluation is an isolated research audit conducted on synthetic consultation data. It does **not** constitute clinical certification, medical software approval, or evidence of clinical efficacy.
> Live outpatient deployment of Arogya Mithra remains strictly prohibited until all identified defects are remediated and verified through full clinical trial oversight.

---

## 2. Evaluation Boundaries: Synthetic Regression vs. Adversarial Audit

A key finding of Phase L2.1.3 is that passing a fixed 24-case regression suite does not guarantee system safety against adversarial linguistic edge cases:

1. **Regression Blindspots**:
   - The 24 regression tests in Prototype V2 evaluated transliterated Kanglish quotes (`"vomiting illa"`, `"Amma ge joint pain"`) and English quotes (`"fever"` vs `"chest pain"`).
   - Because native script quotes with vowel matras were not included in the semantic validator unit tests, the Indic matra stripping bug remained undetected during initial regression testing.
2. **Adversarial Discovery**:
   - Only targeted adversarial probes evaluating character-level Unicode normalizations and multi-symptom retraction clauses revealed the offset-shifting and over-retraction defects.

---

## 3. Operational & Linguistic Boundaries

1. **Indic Unicode Processing**:
   - Any NLP pipeline processing Indian languages (Kannada, Hindi, Telugu, Tamil, Marathi) must treat Unicode combining marks (matras and viramas) as integral components of lexical words. Standard ASCII-oriented regex (`\w`) cannot be used for Indic text normalization.
2. **Zero-Width Normalization**:
   - In modern speech-to-text engines (e.g. Sarvam, Whisper, Google ASR) and copy-paste buffers, zero-width characters (`\u200b`, `\u200c`, `\u200d`) frequently appear. Preprocessors must preserve character counts or maintain explicit offset mapping vectors.
3. **Multi-Symptom Retraction Disambiguation**:
   - Real outpatient consultations frequently contain compound presentations with rapid self-corrections. Rule-based proximity thresholds (`distance < 30`) are too blunt for multi-symptom utterances.

