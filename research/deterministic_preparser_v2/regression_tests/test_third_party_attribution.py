"""
Regression Test Suite 3: Third-Party & Kinship Attribution
Verifies that symptoms belonging to relatives (mother, father, spouse, child)
are tagged with their proper subject target, require clinician review, and do not pollute the patient chart.
"""

import sys
from pathlib import Path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from research.deterministic_preparser_v2 import (
    DeterministicClinicalPreParserV2,
    Polarity,
    AttributionTarget
)

def test_third_party_attribution():
    parser = DeterministicClinicalPreParserV2()

    # 1. Mother has chest pain, patient has cough
    text1 = "My mother had severe chest pain last night. I only came because I have a mild cough."
    res1 = parser.parse(text1)
    assert res1.review_required is True, "Expected review_required=True for kinship presentation"
    mother_claims = [c for c in res1.claims if c.attribution_target == AttributionTarget.MOTHER]
    patient_claims = [c for c in res1.claims if c.attribution_target == AttributionTarget.PATIENT]
    
    assert any(c.normalized_concept == "chest_pain" for c in mother_claims), "Expected chest_pain attributed to mother"
    assert any(c.normalized_concept == "cough" for c in patient_claims), "Expected cough attributed to patient"

    # 2. Kannada father has fever, patient has stomach pain
    text2 = "ನಮ್ಮ ತಂದೆಗೆ ನಿನ್ನೆಯಿಂದ ಜ್ವರ ಇದೆ. ನನಗೆ ಹೊಟ್ಟೆ ನೋವು ಮಾತ್ರ ಇದೆ."
    res2 = parser.parse(text2)
    assert res2.review_required is True
    father_claims = [c for c in res2.claims if c.attribution_target == AttributionTarget.FATHER]
    patient_claims = [c for c in res2.claims if c.attribution_target == AttributionTarget.PATIENT]
    assert any(c.normalized_concept == "fever" for c in father_claims), "Expected fever attributed to father"
    assert any(c.normalized_concept == "stomach_pain" for c in patient_claims), "Expected stomach_pain attributed to patient"

    # 3. Pediatric proxy presentation
    text3 = "My child ge vomiting and fever ide. Nanage just tale novu ide 1 day inda."
    res3 = parser.parse(text3)
    assert res3.review_required is True
    child_claims = [c for c in res3.claims if c.attribution_target == AttributionTarget.CHILD]
    patient_claims = [c for c in res3.claims if c.attribution_target == AttributionTarget.PATIENT]
    assert any(c.normalized_concept == "vomiting" for c in child_claims)
    assert any(c.normalized_concept == "fever" for c in child_claims)
    assert any(c.normalized_concept == "headache" for c in patient_claims)

    print("[PASS] test_third_party_attribution passed successfully.")

if __name__ == "__main__":
    test_third_party_attribution()

