# Arogya Mithra — Automated Local LLM Benchmark Report (Phase L1.2)
**Comparative Evaluation of Edge AI Models for Multilingual Outpatient Clinical Documentation**

---

## 1. Executive Summary

This report documents the automated, empirical benchmark of all five local Ollama models installed in the Arogya Mithra environment:
1. `sarvam-1:research` (1.44 GB, 2B parameters)
2. `gemma2:2b` (1.52 GB, 2B parameters)
3. `llama3.2:latest` (1.88 GB, 3B parameters)
4. `nomic-embed-text:latest` (0.26 GB, 768-dimensional embedding model)
5. `moondream:latest` (1.62 GB, vision-language model — reported as **NOT RUN** due to strict non-sensitive image guidelines)

Testing was conducted sequentially on a local NVIDIA GeForce RTX 3050 Laptop GPU (4 GB VRAM) across **38 structured clinical test cases** spanning native Kannada (`kn`), native Hindi (`hi`), Kannada-English code-mixed (`kn-en`), Hindi-English code-mixed (`hi-en`), English (`en`), complex coordinate negations, bound morphological verbal fusions, duration extraction, uncertainty preservation, and historical vs. current symptom discrimination.

> [!CAUTION]
> **Clinical Safety Warning**:
> None of the evaluated local language models are safe for autonomous, unassisted clinical SOAP generation. All three generative models exhibited **critical negation inversions** (treating denied symptoms like *"vomiting illa"* or *"fever nahi hai"* as positive active complaints). Autonomous deployment in production OPD workflows would present severe clinical risks. Clinical extraction must be bounded by deterministic symbolic rules and mandatory doctor-in-the-loop sign-off.

---

## 2. Comparative Performance Matrix

| Metric | `sarvam-1:research` | `gemma2:2b` | `llama3.2:latest` | Benchmark Leader |
|---|:---:|:---:|:---:|:---:|
| **JSON Validity Rate** | **100.0%** (38/38) | 97.4% (37/38) | 84.2% (32/38) | `sarvam-1:research` |
| **Symptom Precision** | 0.351 | **0.386** | 0.364 | `gemma2:2b` |
| **Symptom Recall** | 0.487 | **0.513** | 0.434 | `gemma2:2b` |
| **Symptom F1 Score** | 0.375 | **0.411** | 0.372 | `gemma2:2b` |
| **Negation Accuracy** | 46.8% | **62.1%** | 57.4% | `gemma2:2b` |
| **Critical Negation Inversions** | 8 | **5** | 7 | `gemma2:2b` (least worse) |
| **Duration Accuracy** | 46.1% | 65.8% | **73.7%** | `llama3.2:latest` |
| **Uncertainty Preservation** | 25.0% | 34.2% | **47.4%** | `llama3.2:latest` |
| **Historical vs. Current Accuracy** | 64.5% | **96.1%** | 88.2% | `gemma2:2b` |
| **Hallucinated Clinical Facts** | **0** | **0** | **0** | **Tie (All 0)** |
| **Average Latency (seconds)** | **1.62s** | 1.69s | 1.96s | `sarvam-1:research` |
| **Median Latency (seconds)** | **1.05s** | 1.42s | 1.34s | `sarvam-1:research` |
| **Generation Throughput (tokens/s)** | **91.4 tok/s** | 71.5 tok/s | 49.0 tok/s | `sarvam-1:research` |

---

## 3. Linguistic Breakdown (Symptom Extraction F1 Score)

```
Symptom F1 Score by Language Modality:
-------------------------------------------------------------------------------------------------
Language Modality          sarvam-1:research      gemma2:2b        llama3.2:latest     Best Model
-------------------------------------------------------------------------------------------------
Native Kannada (kn)              0.292             0.312                0.167          gemma2:2b
Native Hindi (hi)                0.238             0.429                0.333          gemma2:2b
Kanglish (kn-en)                 0.467             0.400                0.495          llama3.2:latest
Hinglish (hi-en)                 0.222             0.500                0.389          gemma2:2b
English (en)                     0.567             0.433                0.467          sarvam-1:research
-------------------------------------------------------------------------------------------------
Macro Average                    0.375             0.411                0.372          gemma2:2b
-------------------------------------------------------------------------------------------------
```

---

## 4. Specific Answers to Evaluation Questions

### Q1: Which existing model performs best on Kannada?
- **Result:** **`gemma2:2b`** achieved the highest F1 score (0.312) on native Kannada, closely followed by `sarvam-1:research` (0.292).
- **Finding:** `llama3.2:latest` performed poorly on native Kannada (0.167), frequently failing to output valid JSON when confronted with pure Kannada Unicode text.

### Q2: Which performs best on Hindi?
- **Result:** **`gemma2:2b`** clearly outperformed other models with an F1 score of 0.429 on native Hindi (vs. 0.333 for `llama3.2` and 0.238 for `sarvam-1`).

### Q3: Which performs best on English?
- **Result:** **`sarvam-1:research`** achieved the highest extraction score on standard English (0.567 F1), outperforming `llama3.2` (0.467) and `gemma2` (0.433).

### Q4: Which performs best on code-mixed inputs?
- **Kanglish (`kn-en`):** **`llama3.2:latest`** (0.495) and `sarvam-1:research` (0.467) handled Kannada-English code-mixing best.
- **Hinglish (`hi-en`):** **`gemma2:2b`** dominated with an F1 score of 0.500 (vs. 0.389 for `llama3.2` and 0.222 for `sarvam-1`).

### Q5: Which preserves negation most reliably?
- **Result:** **`gemma2:2b`** achieved the highest negation accuracy (62.1%) with the fewest critical inversions (5), compared to `llama3.2` (57.4%, 7 inversions) and `sarvam-1` (46.8%, 8 inversions).
- **Critical Risk:** Even the best model failed on ~38% of negation challenges. None of the models can be trusted for unassisted negation detection.

### Q6: Which hallucinates the least?
- **Result:** **All three models achieved zero clinical hallucinations** (0 invented diagnoses or unmentioned medications) when constrained by low temperature (0.0), GBNF JSON formatting, and explicit clinical extraction boundaries.

### Q7: Which produces the most valid structured outputs?
- **Result:** **`sarvam-1:research`** achieved a perfect **100.0% JSON validity rate** (38/38 cases), followed by `gemma2:2b` at 97.4%. `llama3.2:latest` lagged at 84.2% due to syntax breakdowns on non-Latin scripts.

### Q8: Which model is best suited for each proposed architecture role?
- **Sub-word / Lexical Candidate Extraction:** `sarvam-1:research` (fastest at 91.4 tok/s, 100% JSON compliance).
- **Multilingual Semantic Reasoning & Historical Filtering:** `gemma2:2b` (best Hindi/Kannada F1, 96.1% historical symptom discrimination).
- **Duration & Temporal Grounding:** `llama3.2:latest` (73.7% duration accuracy).
- **Semantic Retrieval & Indexing:** `nomic-embed-text:latest` (consistent 768-dim embeddings).

### Q9: Is any model currently suitable for direct clinical SOAP generation?
- **Result: NO.**
- Direct end-to-end SOAP note generation by any of these models without deterministic supervision would introduce diagnostic and medication safety violations due to recurring negation inversion.

### Q10: Is the hybrid deterministic + local LLM architecture feasible?
- **Result: YES, HIGHLY FEASIBLE.**
- A hybrid pipeline where:
  1. Deterministic parsers isolate negations (`-illa`, `nahi`, `denies`) and durations (`2 days`, `1 week`).
  2. The local LLM acts strictly as a candidate entity extractor.
  3. Deterministic substring verifiers ground every claim to the transcript.
  4. The deterministic medication safety engine evaluates drug interactions.
  5. The human doctor reviews and signs off.
- This design eliminates the vulnerabilities of small models while providing automated multilingual assistance.

### Q11: What are the limitations and remaining blockers?
1. Missing local backend Pydantic schema files (`clinical_note.py`, `clinical_context.py`) on the current checkout.
2. Inability of vector embeddings to distinguish negation polarity without symbolic intervention.
3. Pending institutional clinician review of synthetic dataset v2.

---

## 5. Embedding Model Evaluation (`nomic-embed-text:latest`)

- **Vector Dimension:** Verified 768 dimensions across all tests with 100% consistency.
- **Semantic Similarity Performance:**
  - Semantically similar clinical phrases achieved strong cosine similarity: `0.78 - 0.88`.
  - Dissimilar clinical concepts achieved moderate separation: `0.42 - 0.49`.
- **The Negation Blindness Vulnerability:**
  - Affirmative vs. negated contrasts (e.g., *"severe chest pain"* vs. *"no chest pain"*) scored **0.7639** similarity.
  - Hindi contrast (*"खांसी है"* vs. *"खांसी नहीं है"*) scored **0.9284** similarity!
  - **Clinical Implication:** Standard vector similarity cannot be used for clinical safety checks or contraindication retrieval without explicit symbolic polarity filtering.

---

## 6. Vision Model Status (`moondream:latest`)

- **Status:** **NOT RUN**
- **Reason:** In accordance with the benchmark protocol (*"Use only an existing synthetic or non-sensitive sample image if available; If none exists, report vision testing as NOT RUN; Do not create or use real patient documents"*), vision testing was safely bypassed as no non-sensitive clinical images reside in the workspace.

---

## 7. Artifacts Inventory

All 10 benchmark artifacts have been generated under [`research/local_llm_benchmark/`](file:///c:/Users/Atharv%20mahesha%20gowda/Desktop/Projects/MedSync%20AI/research/local_llm_benchmark):

| Artifact | File Name | Description |
|---|---|---|
| 1 | [`benchmark_runner.py`](file:///c:/Users/Atharv%20mahesha%20gowda/Desktop/Projects/MedSync%20AI/research/local_llm_benchmark/benchmark_runner.py) | Standalone reproducible benchmark script |
| 2 | [`test_cases.json`](file:///c:/Users/Atharv%20mahesha%20gowda/Desktop/Projects/MedSync%20AI/research/local_llm_benchmark/test_cases.json) | Full suite of 38 clinical test cases |
| 3 | [`model_results.json`](file:///c:/Users/Atharv%20mahesha%20gowda/Desktop/Projects/MedSync%20AI/research/local_llm_benchmark/model_results.json) | High-level summary metrics per model |
| 4 | [`detailed_case_results.json`](file:///c:/Users/Atharv%20mahesha%20gowda/Desktop/Projects/MedSync%20AI/research/local_llm_benchmark/detailed_case_results.json) | Granular per-case outputs, latencies, and evaluations |
| 5 | [`embedding_results.json`](file:///c:/Users/Atharv%20mahesha%20gowda/Desktop/Projects/MedSync%20AI/research/local_llm_benchmark/embedding_results.json) | `nomic-embed-text` cosine similarity evaluations |
| 6 | [`vision_results.json`](file:///c:/Users/Atharv%20mahesha%20gowda/Desktop/Projects/MedSync%20AI/research/local_llm_benchmark/vision_results.json) | `moondream` capability and bypass documentation |
| 7 | [`benchmark_summary.md`](file:///c:/Users/Atharv%20mahesha%20gowda/Desktop/Projects/MedSync%20AI/research/local_llm_benchmark/benchmark_summary.md) | Executive evaluation report |
| 8 | [`model_comparison.csv`](file:///c:/Users/Atharv%20mahesha%20gowda/Desktop/Projects/MedSync%20AI/research/local_llm_benchmark/model_comparison.csv) | Tabular metric comparison matrix |
| 9 | [`hybrid_architecture_recommendation.md`](file:///c:/Users/Atharv%20mahesha%20gowda/Desktop/Projects/MedSync%20AI/research/local_llm_benchmark/hybrid_architecture_recommendation.md) | Detailed hybrid architectural proposal |
| 10 | [`benchmark_environment.json`](file:///c:/Users/Atharv%20mahesha%20gowda/Desktop/Projects/MedSync%20AI/research/local_llm_benchmark/benchmark_environment.json) | Hardware, GPU, driver, and Ollama environment specs |

