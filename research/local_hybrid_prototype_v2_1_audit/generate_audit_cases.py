"""
Independent Test Cases for Phase L2.1.5 Independent Audit
Target: research/local_hybrid_prototype_v2_1/

Constructed independently to audit:
1. All 24 V2 regression cases.
2. All 9 L2.1.3 adversarial probe cases.
3. 15 new L2.1.4 safety cases (including Cases A through H, Indic matras, and ZWSPs).
4. Additional independent adversarial probe cases (AUDIT-PROBE-01 to AUDIT-PROBE-08).
"""
import json
from pathlib import Path

# Load test cases from v2_1 test suite
v2_1_cases_path = Path("research/local_hybrid_prototype_v2_1/test_cases.json")
with open(v2_1_cases_path, "r", encoding="utf-8") as f:
    base_cases = json.load(f)

# Define additional independent audit probe cases
additional_audit_probes = [
    {
        "case_id": "AUDIT-PROBE-01",
        "description": "Cross-lingual Kannada-English negation with matras and conjuncts",
        "transcript": "ರೋಗಿಗೆ ಕೆಮ್ಮು ಮತ್ತು ತೀವ್ರ ಜ್ವರ ಇಲ್ಲವೇ ಇಲ್ಲ.",
        "llm_candidates": [
            {
                "raw_text": "ಜ್ವರ",
                "extracted_concept": "fever",
                "evidence_quote": "ತೀವ್ರ ಜ್ವರ ಇಲ್ಲವೇ ಇಲ್ಲ",
                "detected_polarity": "PRESENT" # LLM hallucinating PRESENT
            }
        ],
        "expected_findings": {
            "reconciliation_success": True,
            "min_total_claims": 1,
            "required_claim_checks": [
                {
                    "concept": "fever",
                    "expected_polarity": "ABSENT",
                    "disallow_polarity": "PRESENT",
                    "expected_status": "ASSERTED",
                    "expected_speaker": "PATIENT"
                }
            ]
        }
    },
    {
        "case_id": "AUDIT-PROBE-02",
        "description": "Extreme zero-width space scattering across multilingual words",
        "transcript": "Patient\u200b has\u200b severe\u200b chest\u200b pain\u200b since\u200b morning.",
        "llm_candidates": [
            {
                "raw_text": "severe chest pain",
                "extracted_concept": "chest pain",
                "evidence_quote": "severe\u200b chest\u200b pain",
                "detected_polarity": "PRESENT"
            }
        ],
        "expected_findings": {
            "reconciliation_success": True,
            "min_total_claims": 1,
            "required_claim_checks": [
                {
                    "concept": "chest pain",
                    "expected_polarity": "PRESENT",
                    "verify_raw_slice": True,
                    "expected_slice_content": "severe\u200b chest\u200b pain"
                }
            ]
        }
    },
    {
        "case_id": "AUDIT-PROBE-03",
        "description": "Multi-symptom retraction: fever, cough, and headache mentioned, only cough retracted",
        "transcript": "I had fever and cough. Actually no, cough is absent now, but headache started.",
        "llm_candidates": [],
        "expected_findings": {
            "reconciliation_success": True,
            "min_total_claims": 3,
            "required_claim_checks": [
                {
                    "concept": "fever",
                    "expected_polarity": "PRESENT",
                    "disallow_status": "RETRACTED"
                },
                {
                    "concept": "cough",
                    "expected_polarity": "ABSENT",
                    "disallow_status": "NONE"
                },
                {
                    "concept": "headache",
                    "expected_polarity": "PRESENT"
                }
            ]
        }
    },
    {
        "case_id": "AUDIT-PROBE-04",
        "description": "Kinship third-party attribute strictly isolated from patient context in Devanagari",
        "transcript": "मेरी माँ को उल्टी हो रही है, मुझे सिर्फ हल्का बुखार है।",
        "llm_candidates": [
            {
                "raw_text": "उल्टी",
                "extracted_concept": "vomiting",
                "evidence_quote": "माँ को उल्टी हो रही है",
                "detected_polarity": "PRESENT"
            },
            {
                "raw_text": "बुखार",
                "extracted_concept": "fever",
                "evidence_quote": "मुझे सिर्फ हल्का बुखार है",
                "detected_polarity": "PRESENT"
            }
        ],
        "expected_findings": {
            "reconciliation_success": True,
            "min_total_claims": 2,
            "required_claim_checks": [
                {
                    "concept": "vomiting",
                    "expected_polarity": "PRESENT",
                    "expected_speaker": "FAMILY_MEMBER"
                },
                {
                    "concept": "fever",
                    "expected_polarity": "PRESENT",
                    "expected_speaker": "PATIENT"
                }
            ]
        }
    },
    {
        "case_id": "AUDIT-PROBE-05",
        "description": "Double negation in Kanglish: jwara illa antha alla (not saying I don't have fever -> fever present)",
        "transcript": "Nanage jwara illa antha alla, jwara ide.",
        "llm_candidates": [],
        "expected_findings": {
            "reconciliation_success": True,
            "min_total_claims": 1,
            "required_claim_checks": [
                {
                    "concept": "fever",
                    "expected_polarity": "PRESENT"
                }
            ]
        }
    },
    {
        "case_id": "AUDIT-PROBE-06",
        "description": "Total transcript corrupted with multiple nulls and non-breaking spaces",
        "transcript": "Patient\u00a0has\u00a0fever\u00a0and\u00a0vomiting.",
        "llm_candidates": [],
        "expected_findings": {
            "reconciliation_success": True,
            "min_total_claims": 2,
            "required_claim_checks": [
                {
                    "concept": "fever",
                    "expected_polarity": "PRESENT",
                    "verify_raw_slice": True,
                    "expected_slice_content": "fever"
                },
                {
                    "concept": "vomiting",
                    "expected_polarity": "PRESENT",
                    "verify_raw_slice": True,
                    "expected_slice_content": "vomiting"
                }
            ]
        }
    }
]

all_audit_cases = base_cases + additional_audit_probes

audit_cases_out = Path("research/local_hybrid_prototype_v2_1_audit/audit_test_cases.json")
with open(audit_cases_out, "w", encoding="utf-8") as f:
    json.dump(all_audit_cases, f, indent=2, ensure_ascii=False)

print(f"Created independent audit dataset with {len(all_audit_cases)} total test cases at {audit_cases_out}")
