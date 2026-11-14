"""
Regression Test Suite 5: Self-Correction and Retraction Handling
Verifies that retracted symptoms are not retained as active unhedged clinical findings.
"""

import sys
from pathlib import Path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from research.deterministic_preparser_v2 import (
    DeterministicClinicalPreParserV2,
    Polarity,
    AssertionStatus
)

def test_self_correction():
    parser = DeterministicClinicalPreParserV2()

    # 1. Chest pain self-corrected to upper back pain
    text1 = "I feel severe chest pain... oh wait, sorry doctor, not chest pain, it is actually upper back pain."
    res1 = parser.parse(text1)
    
    assert res1.review_required is True, "Self-correction must flag review_required=True"
    chest_claims = [c for c in res1.claims if c.normalized_concept == "chest_pain"]
    back_claims = [c for c in res1.claims if c.normalized_concept == "back_pain"]

    assert any(c.assertion_status == AssertionStatus.RETRACTED for c in chest_claims), "Expected prior chest_pain to be RETRACTED"
    assert any(c.polarity == Polarity.PRESENT and c.assertion_status == AssertionStatus.ACTIVE for c in back_claims), "Expected upper back pain to be ACTIVE and PRESENT"

    print("[PASS] test_self_correction passed successfully.")

if __name__ == "__main__":
    test_self_correction()

