# Arogya Mithra — Phase L2.1: Known Limitations of Local Hybrid Extraction Prototype

This document outlines the known architectural, linguistic, and operational boundaries of the Phase L2.1 hybrid clinical extraction prototype.

---

## 1. Vocabulary & Concept Coverage Boundaries

1. **PreParser Canonical Lexicon (22 Concepts)**:
   - The deterministic engine provides absolute truth anchoring for 22 core symptoms (`fever`, `cough`, `headache`, `chest pain`, `vomiting`, `nausea`, `fatigue`, `breathlessness`, `abdominal pain`, `diarrhea`, `joint pain`, `back pain`, `loss of appetite`, `weight loss`, `burning micturition`, `dizziness`, `insomnia`, `rash`, `constipation`, `throat pain`, `leg swelling`, `itching`).
   - Symptoms outside this list (e.g., `tinnitus`, `diplopia`, `hematuria`, `tremors`) rely on the LLM candidate generator.
2. **Review Requirement for Novel LLM Concepts**:
   - Every grounded concept extracted by the LLM outside the deterministic dictionary is classified as `NEW_GROUNDED_CANDIDATE` and unconditionally asserts `review_required = True`.
   - The prototype intentionally does not auto-commit novel concepts without clinician oversight.

---

## 2. Model-Specific Operational Limitations

1. **Sarvam-1 (Base Completion Model)**:
   - `sarvam-1:research` is a base model without instruction fine-tuning.
   - When queried with structured JSON prompts, it consistently repeats prompt template tokens or outputs ungrounded text.
   - While the Reconciliation Engine successfully neutralized 100% of these hallucinations, Sarvam-1 cannot currently serve as an effective candidate generator until Supervised Fine-Tuning (SFT) is executed in Phase 5C.6.
2. **Local GPU Inference Latency**:
   - `llama3.2:latest` incurs ~4,044 ms inference time per consultation.
   - `gemma2:2b` incurs ~2,418 ms inference time.
   - In real-time outpatient clinics, synchronous blocking during consultation is unfeasible; extraction must execute asynchronously in the background.

---

## 3. Linguistic & Speech Recognition Boundaries

1. **Unpunctuated Mixed-Code ASR Streams**:
   - When Kanglish or Hinglish speech is transcribed without punctuation (e.g., HYB-018: `nanage headache ide vomiting illa fever ide eradu dina inda cough illa`), LLMs frequently lose clause boundaries.
   - In HYB-018, both Llama 3.2 and Gemma 2 attributed `illa` across adjacent tokens, creating multiple polarity inversions that had to be corrected by the deterministic preparser.
2. **Phonetic Spelling Variations**:
   - Non-standard transliterations (e.g., `tale novu`, `thale novu`, `talenovu`) are handled by PreParser V2's fuzzy matchers and morphological rules, but extreme phonetic anomalies may degrade deterministic recall.
3. **Implicit Kinship Context**:
   - If a family member is mentioned early in a long transcript, pronouns later in the transcript may lose kinship binding in the deterministic window. The current window is 120 characters / sentence-scoped.

---

## 4. Architectural Boundaries

1. **Isolated Research Prototype**:
   - This prototype lives exclusively in `research/local_hybrid_prototype/`.
   - It is not connected to the live FastAPI backend, WebSocket audio stream, or SQLite database.
2. **Sequential Model Invocation**:
   - To safeguard consumer GPU hardware (4 GB VRAM), models must be invoked sequentially. Concurrency requires multi-instance GPU scaling or quantized model offloading.

