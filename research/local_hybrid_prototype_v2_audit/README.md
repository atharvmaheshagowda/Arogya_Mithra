# Phase L2.1.3: Independent Audit of Hybrid Prototype V2

This directory contains the independent safety audit of the Local Hybrid Clinical Extraction Prototype V2 (`research/local_hybrid_prototype_v2/`), conducted under strict read-only constraints.

---

## Audit Artifacts

- [`audit_report.md`](file:///c:/Users/Atharv%20mahesha%20gowda/Desktop/Projects/MedSync%20AI/research/local_hybrid_prototype_v2_audit/audit_report.md): The comprehensive audit report covering all Audits A through G, independent metric recalculations, and technical defect breakdowns.
- [`audit_report.json`](file:///c:/Users/Atharv%20mahesha%20gowda/Desktop/Projects/MedSync%20AI/research/local_hybrid_prototype_v2_audit/audit_report.json): Machine-readable audit conclusions and verified vs. failed property assessments.
- [`independent_test_results.json`](file:///c:/Users/Atharv%20mahesha%20gowda/Desktop/Projects/MedSync%20AI/research/local_hybrid_prototype_v2_audit/independent_test_results.json): Exact replication results of the 24 regression tests from Prototype V2 (24/24 passed).
- [`adversarial_cases.json`](file:///c:/Users/Atharv%20mahesha%20gowda/Desktop/Projects/MedSync%20AI/research/local_hybrid_prototype_v2_audit/adversarial_cases.json): 9 targeted adversarial probe cases challenging Indic matras, offset integrity, and retraction scoping.
- [`adversarial_results.json`](file:///c:/Users/Atharv%20mahesha%20gowda/Desktop/Projects/MedSync%20AI/research/local_hybrid_prototype_v2_audit/adversarial_results.json): Execution results from the adversarial audit probe (4 passed, 5 failed).
- [`failure_analysis.md`](file:///c:/Users/Atharv%20mahesha%20gowda/Desktop/Projects/MedSync%20AI/research/local_hybrid_prototype_v2_audit/failure_analysis.md): Root-cause technical analysis of the 3 critical defects uncovered during the audit.
- [`known_limitations.md`](file:///c:/Users/Atharv%20mahesha%20gowda/Desktop/Projects/MedSync%20AI/research/local_hybrid_prototype_v2_audit/known_limitations.md): Operational boundaries and strict non-clinical research prototype disclaimers.

---

## How to Reproduce Audit Probes

```powershell
# Run the adversarial probe suite
.\.venv\Scripts\python.exe research/local_hybrid_prototype_v2_audit/run_adversarial_audit.py
```

---

## Summary of Findings & Final Decision

- **Prototype Decision**: **CONDITIONAL GO — Corrections and Retesting Required**
- **Backend Integration Gate**: **STRICT NO-GO**
- **Three Required Fixes**:
  1. Fix Indic matra stripping in `semantic_validator.py` by preserving Unicode combining marks (`M` category).
  2. Fix evidence offset shift in `enhanced_preparser.py` by replacing zero-width spaces (`\u200b`) with a single space instead of deleting them.
  3. Fix over-retraction in `enhanced_preparser.py` by removing the blanket distance threshold `or (r_start - prec.evidence_end) < 30` that retracts unrelated preceding symptoms.

