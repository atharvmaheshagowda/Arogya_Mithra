# Phase L2.1.1: Known Limitations & Evaluation Boundaries

This document defines the strict operational and clinical boundaries of the Phase L2.1.1 audit.

---

## 1. Synthetic Research Prototype Disclaimer

> [!CAUTION]
> This evaluation is an isolated research prototype test based exclusively on synthetic consultations. It does **not** constitute clinical validation, medical device testing, or evidence of clinical safety in live hospital or clinic operations.
> Under no circumstances should this system be connected to live outpatient workflows without clinical trial authorization, comprehensive human-in-the-loop review, and complete remediation of identified vulnerabilities.

---

## 2. Verified vs. Unverified Properties

### Properties Verified by Independent Audit
1. **Deterministic Polarity Immutability**:
   - For all 22 dictionary concepts, when the deterministic parser asserts `ABSENT` or `PRESENT`, local LLMs cannot reverse that polarity.
2. **Sequential Model Independence**:
   - Sequential execution of `llama3.2:latest`, `gemma2:2b`, and `sarvam-1:research` prevents GPU VRAM contention on 4 GB laptop hardware.
3. **Quarantine of Fabricated Quotes**:
   - Quotes that do not exist anywhere in the consultation transcript are safely quarantined when non-empty.

### Properties That Failed or Remain Vulnerable
1. **Semantic Concept-Quote Association**:
   - The engine does not verify whether the quoted text actually mentions or implies the candidate concept name.
2. **Transliteration Kinship Spacing**:
   - Splitting dative suffixes (e.g. `Amma ge` vs `ammage`) breaks kinship target detection.
3. **Regional Uncertainty Preservation**:
   - Transliterated particles of doubt (`irabahudu ansuthe`) are not preserved, leading to dangerous over-confidence (uncertain claims converted to confirmed active complaints).
4. **Empty Quote Invariant**:
   - Empty quotes bypass the hallucination rejection gate due to a conditional check flaw.

---

## 3. Operational & Model Boundaries

1. **Sarvam-1 (Q4_K_M Base Model)**:
   - Sarvam-1 in its base completion state cannot be used for structured JSON extraction. 100% of its candidate evidence quotes were invalid template echoes.
2. **Latency Trade-Off**:
   - End-to-end extraction averages 4.05 seconds for Llama 3.2 and 2.42 seconds for Gemma 2. This requires an asynchronous backend queuing architecture; it cannot run synchronously on live speech streams without latency lag.
3. **Dictionary Coverage (22 Concepts)**:
   - Concepts outside the 22-term dictionary rely on LLM candidate proposals. Until the semantic grounding vulnerability (ADV-01) is resolved, novel LLM concepts pose a risk of spurious symptom creation.

