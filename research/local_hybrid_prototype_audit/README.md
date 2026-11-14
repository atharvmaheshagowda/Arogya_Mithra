# Phase L2.1.1: Independent Hybrid Prototype Safety Audit

This directory contains the independent safety audit of the Local Hybrid Clinical Extraction Prototype (`research/local_hybrid_prototype/`), conducted under strict read-only restrictions.

---

## Audit Artifacts

- [`audit_report.md`](file:///c:/Users/Atharv%20mahesha%20gowda/Desktop/Projects/MedSync%20AI/research/local_hybrid_prototype_audit/audit_report.md): The primary comprehensive audit report detailing independent metric recalculations, code path audits, adversarial results, and the integration decision.
- [`audit_report.json`](file:///c:/Users/Atharv%20mahesha%20gowda/Desktop/Projects/MedSync%20AI/research/local_hybrid_prototype_audit/audit_report.json): Machine-readable audit conclusions and verified vs. failed properties.
- [`independent_metrics.json`](file:///c:/Users/Atharv%20mahesha%20gowda/Desktop/Projects/MedSync%20AI/research/local_hybrid_prototype_audit/independent_metrics.json): Independently recomputed claim counts, latencies, recall fractions, and leakage counts.
- [`adversarial_test_cases.json`](file:///c:/Users/Atharv%20mahesha%20gowda/Desktop/Projects/MedSync%20AI/research/local_hybrid_prototype_audit/adversarial_test_cases.json): 14 controlled adversarial test cases challenging the reconciliation engine directly.
- [`adversarial_test_results.json`](file:///c:/Users/Atharv%20mahesha%20gowda/Desktop/Projects/MedSync%20AI/research/local_hybrid_prototype_audit/adversarial_test_results.json): Execution results from the controlled adversarial test harness.
- [`failure_analysis.md`](file:///c:/Users/Atharv%20mahesha%20gowda/Desktop/Projects/MedSync%20AI/research/local_hybrid_prototype_audit/failure_analysis.md): Technical deep-dive into the 3 adversarial vulnerabilities and 3 benchmark leakages.
- [`known_limitations.md`](file:///c:/Users/Atharv%20mahesha%20gowda/Desktop/Projects/MedSync%20AI/research/local_hybrid_prototype_audit/known_limitations.md): Evaluation boundaries and strict non-clinical research prototype disclaimers.

---

## How to Reproduce the Audit Tests

### 1. Recompute Independent Benchmark Metrics
```powershell
.\.venv\Scripts\python.exe research/local_hybrid_prototype_audit/recalculate.py
```

### 2. Execute Controlled Adversarial Reconciliation Tests
```powershell
.\.venv\Scripts\python.exe research/local_hybrid_prototype_audit/run_adversarial_tests.py
```

---

## Final Decision Summary

- **Prototype Decision**: **CONDITIONAL GO (Isolated Research Prototype Only)**
- **Backend Integration Gate**: **STRICT NO-GO**
- **Required Fixes**:
  1. Semantic concept-quote coupling (preventing concept "fever" from being grounded by quote "chest pain").
  2. Empty quote gate enforcement.
  3. Whitespace-tolerant regex for kinship dative suffixes (`Amma ge`).
  4. Regional uncertainty preservation (`irabahudu ansuthe`).
  5. Clause-spanning backward self-correction scoping.

