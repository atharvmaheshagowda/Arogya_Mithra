# Phase L2.1.2: Known Limitations & Evaluation Boundaries

This document outlines the operational and architectural limitations of the Phase L2.1.2 remediated hybrid extraction prototype.

---

## 1. Strict Research Prototype Disclaimer

> [!CAUTION]
> This software is an isolated academic research prototype designed to evaluate clinical NLP safety mechanisms. It does **not** constitute a certified medical device, clinical diagnostic tool, or autonomous documentation system.
> Real-world outpatient deployment requires formal institutional review board (IRB) approval, comprehensive clinical trial validation, and continuous physician verification of all extracted fields.

---

## 2. Concept Dictionary Boundaries

1. **22 Canonical Clinical Concepts**:
   - The deterministic engine and semantic validator provide guaranteed truth anchoring for 22 primary outpatient symptoms:
     `fever`, `cough`, `headache`, `chest pain`, `vomiting`, `nausea`, `fatigue`, `breathlessness`, `abdominal pain`, `diarrhea`, `joint pain`, `back pain`, `loss of appetite`, `weight loss`, `burning micturition`, `dizziness`, `insomnia`, `rash`, `constipation`, `throat pain`, `leg swelling`, `itching`.
2. **Novel Candidate Concepts**:
   - Symptoms outside this list (e.g., `tinnitus`, `diplopia`, `seizure`, `hematuria`) rely on the LLM candidate generator.
   - For novel concepts, the semantic validator verifies that the concept name appears in the quote, and the system marks the claim as `NEW_GROUNDED_CANDIDATE` with mandatory `review_required = True`.
   - Novel concepts are never committed automatically without clinician sign-off.

---

## 3. Local Hardware and Model Latency

1. **Hardware Constraints**:
   - Evaluated on an NVIDIA RTX 3050 Laptop GPU (4 GB VRAM) with 16 GB system RAM.
   - Local LLM inference requires ~2.4 seconds (`gemma2:2b`) to ~4.0 seconds (`llama3.2:latest`).
   - The system is designed for asynchronous background processing after consultation completion, not synchronous real-time audio chunk transcription.
2. **Sarvam-1 Base Completion Model**:
   - `sarvam-1:research` (Q4_K_M) is a completion base model. Without Supervised Fine-Tuning (SFT), it cannot reliably follow structured JSON extraction prompts and frequently emits prompt template tokens.
   - While the V2 prototype safely quarantines 100% of these invalid outputs, Sarvam-1 cannot serve as a reliable candidate generator until fine-tuned in later research phases.
