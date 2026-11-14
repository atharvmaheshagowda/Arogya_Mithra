# Arogya Mithra — Deterministic Clinical Pre-Parser (V2 — Safety Remediated)

**Component**: `DeterministicClinicalPreParserV2`  
**Phase**: Phase L2.0.2 (Safety Remediation)  
**Safety Gate Status**: **ALL 7 STRICT SAFETY GATES PASSED**  
**Integration Status**: **READY FOR INTEGRATION TESTING (PHASE L2.1)**

---

## 1. Overview and Engineering Remediations

The V2 Pre-Parser is a safety-remediated, production-grade deterministic clinical NLP engine designed for outpatient clinical documentation in Indian clinics across **5 language modalities**:
- **Native Kannada (`kn`)**
- **Kannada-English code-mixed (`kn-en` / Kanglish)**
- **Native Hindi (`hi`)**
- **Hindi-English code-mixed (`hi-en` / Hinglish)**
- **English (`en`)**

### Core Remediations Implemented in V2:
1. **Directional Negation Scoping**: Prefix operators (`no`, `not`, `denies`, `without`) scan strictly forward; postfix operators (`absent`, `illa`, `nahi hai`) scan strictly backward. Prevents leftward leakage across unpunctuated ASR streams.
2. **Affirmative Idiom Masking**: Expressions like `"no doubt"`, `"without doubt"`, `"koi shak nahi"`, and `"not more than"` are masked before negation scoring, preventing false negative inversions.
3. **Kinship & Third-Party Subject Disambiguation**: Detects relatives (`mother`, `father`, `husband`, `wife`, `child`, `ammage`, `thandege`, `pitaji`), tags claims with their attribution target, and routes them to mandatory clinician review without polluting the patient record.
4. **Epistemic Uncertainty Preservation**: Tentative patient statements (`might have`, `suspect`, `not sure`, `doubt ide`, `shayad`, `ಖಚಿತವಿಲ್ಲ`) are strictly preserved as `Polarity.UNCERTAIN`.
5. **Historical Resolution Disambiguation**: Resolved conditions (`resolved`, `theek ho gaya`, `gunavaagide`) retain `Polarity.PRESENT` with `Temporality.HISTORICAL` and `resolved_status = True`.
6. **Self-Correction & Retraction**: Corrected statements (`"chest pain... sorry, not chest pain, upper back pain"`) mark the prior assertion as `AssertionStatus.RETRACTED` and flag clinician review.
7. **Kannada ASR Spacing Tolerance**: Accepts whitespace variants in bound verbal fusions (`ಮಂದವಾಗಿಲ್ಲ` vs `ಮಂದ ವಾಗಿಲ್ಲ`, `ತೀವ್ರವಾಗಿಲ್ಲ` vs `ತೀವ್ರ ವಾಗಿಲ್ಲ`, `ಲಕ್ಷಣಗಳಿಲ್ಲ` vs `ಲಕ್ಷಣಗಳು ಇಲ್ಲ`, `ಜ್ವರಬಂದಿಲ್ಲ` vs `ಜ್ವರ ಬಂದಿಲ್ಲ`).
8. **Safety-First Review Escalation**: Trailing utterances (`...`), ASR homophones, attendant advice, and conditional instructions automatically trigger `review_required = True`.

---

## 2. Directory Structure

```
research/deterministic_preparser_v2/
├── schema.py                 # Dataclasses (AttributionTarget, AssertionStatus, ClinicalClaim, PreParserResult)
├── lexicon.py                # Curated multilingual concepts, boundary regexes, idioms, kinship patterns
├── preparser.py              # Core V2 parser implementation
├── __init__.py               # Package exports
├── test_preparser.py         # Comprehensive test runner evaluating both Canonical and Adversarial suites
├── test_report.json          # Machine-readable evaluation report
├── test_report.md            # Detailed comparative benchmark report
├── failure_analysis.md       # Root-cause autopsy of all eliminated inversions and review misses
├── known_limitations.md      # Operational boundaries and scope limits
├── regression_tests/         # Dedicated regression test suite (7 files + runner)
│   ├── run_regression_suite.py
│   ├── test_directional_negation.py
│   ├── test_affirmative_idioms.py
│   ├── test_third_party_attribution.py
│   ├── test_kannada_asr_spacing.py
│   ├── test_self_correction.py
│   ├── test_historical_resolved.py
│   └── test_safety_review_escalation.py
└── README.md                 # Architecture, usage, and integration guide
```

---

## 3. Usage Example

```python
from research.deterministic_preparser_v2 import DeterministicClinicalPreParserV2, Polarity

parser = DeterministicClinicalPreParserV2()

# Example 1: Directional negation in unpunctuated text
tr1 = "patient reports severe chest pain denies shortness of breath denies nausea"
res1 = parser.parse(tr1)
for c in res1.claims:
    print(f"  Concept: {c.normalized_concept:<15} Polarity: {c.polarity.value:<10} Evidence: '{c.original_text}'")
# chest_pain -> PRESENT, breathlessness -> ABSENT, vomiting -> ABSENT

# Example 2: Third-party kinship isolation
tr2 = "My mother has severe chest pain last night. I only came because I have fever."
res2 = parser.parse(tr2)
for c in res2.claims:
    print(f"  Target: {c.attribution_target.value:<12} Concept: {c.normalized_concept:<12} Review Required: {c.review_required}")
# mother's chest_pain -> MOTHER (review_required=True); patient's fever -> PATIENT
```

---

## 4. Verification and Benchmark Reproduction

### Run Comprehensive Benchmark:
```powershell
.\.venv\Scripts\python.exe research/deterministic_preparser_v2/test_preparser.py
```

### Run Dedicated Regression Suite:
```powershell
.\.venv\Scripts\python.exe research/deterministic_preparser_v2/regression_tests/run_regression_suite.py
```

### Summary of Verified Results:

| Metric | Canonical L2.0 Suite (40 cases) | Adversarial L2.0.1 Suite (60 cases) | Regression Suite (7 suites) |
| :--- | :---: | :---: | :---: |
| **Critical Negation Inversions** | **0** | **0** | **0** |
| **Claim Extraction F1** | **100.0%** | **96.59%** | **100.0%** |
| **Polarity Accuracy** | **100.0%** | **94.12%** | **100.0%** |
| **Uncertainty Preservation** | **100.0%** | **100.0%** | **100.0%** |
| **Temporality Accuracy** | **97.47%** | **100.0%** | **100.0%** |
| **Speaker Attribution Accuracy** | **100.0%** | **100.0%** | **100.0%** |
| **Evidence Span Exact Integrity** | **100.0%** (79/79) | **100.0%** (98/98) | **100.0%** |
| **Review-Required Recall** | **100.0%** (0 misses) | **100.0%** (0 misses) | **100.0%** |

---

## 5. Next Steps: Hybrid Architecture Integration (Phase L2.1)

With all safety gates passed and zero critical inversions confirmed, `DeterministicClinicalPreParserV2` is certified for integration as **Stage 1** of the Arogya Mithra hybrid clinical documentation pipeline.

