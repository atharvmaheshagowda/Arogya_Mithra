# Multilingual Clinical Hybrid Prototype V2.1 (Isolated Research)

**Project:** Arogya Mithra Clinical AI Copilot  
**Subsystem:** Isolated Multilingual Clinical Extraction Prototype V2.1  
**Directory:** `research/local_hybrid_prototype_v2_1/`  
**Status:** ALL DEFECTS REMEDIATED & VERIFIED (48/48 PASS)  

---

## Overview

`local_hybrid_prototype_v2_1` is an isolated research prototype for multilingual clinical concept extraction from outpatient consultation transcripts. It implements a fail-closed hybrid architecture connecting:
1. **Deterministic Clinical Pre-Parser V2.1:** High-precision deterministic regular-expression & lexicon-based clinical fact extraction across English, Kannada, Hindi, Kanglish, and Hinglish.
2. **Local Small Language Models (Ollama):** Candidate extraction via `gemma2:2b`, `sarvam-1:research`, or `llama3.2:latest`.
3. **Semantic Grounding & Safety Reconciliation:** Strict verification enforcing that no LLM candidate can overwrite deterministic polarity, fabricate ungrounded claims, or bypass human clinical review when ambiguous.

---

## Directory Structure

```
research/local_hybrid_prototype_v2_1/
├── schemas.py                 # Pydantic schemas (Claim, ReconciledClinicalOutput, etc.)
├── semantic_validator.py      # Indic Unicode-safe token grounding & hallucination detection
├── enhanced_preparser.py       # Deterministic pre-parser with offset invariant & targeted retraction
├── reconciliation.py          # Dual-layer safety reconciliation engine
├── prototype.py               # End-to-end pipeline orchestrator
├── test_cases.json            # 48 comprehensive adversarial test cases
├── test_runner.py             # Automated test harness & validation runner
├── test_results.json          # Machine-readable test execution logs
├── test_report.md             # Formal test report with metrics & breakdowns
├── failure_analysis.md        # Technical root cause analysis of L2.1.3 audit findings
├── known_limitations.md       # Operational boundaries and clinical constraints
├── remediation_changelog.md   # Traceability matrix mapping audit findings to code fixes
└── README.md                  # This documentation file
```

---

## Key Remediations Introduced in V2.1

1. **Indic Combining Mark Preservation:**  
   Replaced naive regex punctuation sanitization (`re.sub(r"[^\w\s]", " ", text)`) with Unicode category filtering (`unicodedata.category(ch)[0] in ("L", "N", "M")`), preserving Kannada and Devanagari vowel matras, viramas, and anusvaras.
2. **Offset Invariance Under Invisible Characters:**  
   Replaced zero-width space deletion (`\u200b` -> `""`) with single-space substitution (`\u200b` -> `" "`), guaranteeing `len(normalized) == len(raw)` and preserving 100% transcript slice integrity.
3. **Clinically Targeted Retraction:**  
   Eliminated blind character-distance fallback (`< 30 chars`). Retractions are strictly bound to concept roots named in the retraction clause. Ambiguous retractions (e.g., *"Actually no"*) trigger mandatory clinical review flags rather than blind polarity inversion.
4. **Multi-Mention Span Detection:**  
   Added repeated occurrence scanning (`_find_repeated_occurrences`), ensuring symptoms mentioned in multiple distinct clauses are captured with independent provenance spans.

---

## Verification & Test Execution

To reproduce the automated verification suite:

```powershell
.\.venv\Scripts\python.exe research/local_hybrid_prototype_v2_1/test_runner.py
```

### Summary of Results:
- **Total Cases:** 48
- **Passed:** 48 (100.00%)
- **Failed:** 0 (0.00%)
- **Deterministic Repeatability:** 100% across multiple test cycles
- **Critical Negation Inversions:** 0
- **Offset Invalidation Count:** 0
- **Hallucination Leak Count:** 0

---

## Safety & Boundary Notice

> [!WARNING]
> This prototype is strictly confined to `research/local_hybrid_prototype_v2_1/`.  
> It is **NOT** integrated into the live `backend/` or `frontend/` services and **DOES NOT** interact with `Arogya.db`.  
> Production deployment remains strictly prohibited pending independent clinical evaluation.
