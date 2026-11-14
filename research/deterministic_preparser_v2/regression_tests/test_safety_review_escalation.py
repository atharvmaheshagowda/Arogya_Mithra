"""
Regression Test Suite 7: Safety-First Review Escalation
Verifies that ambiguous, trailing, or conditional statements trigger mandatory review_required=True.
"""

import sys
from pathlib import Path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from research.deterministic_preparser_v2 import DeterministicClinicalPreParserV2

def test_safety_review_escalation():
    parser = DeterministicClinicalPreParserV2()

    # 1. Trailing incomplete utterance
    res1 = parser.parse("Doctor, in my chest there is some kind of...")
    assert res1.review_required is True, "Expected trailing ellipsis to require review"
    assert "TRAILING_ELLIPSIS" in res1.ambiguity_codes

    # 2. Kannada trailing ellipsis
    res2 = parser.parse("ಹೊಟ್ಟೆಯಲ್ಲಿ ಏನೋ ಒಂಥರಾ...")
    assert res2.review_required is True

    # 3. Conditional instruction
    res3 = parser.parse("Doctor: If fever does not recur tonight, do not take the antibiotic.")
    assert res3.review_required is True

    # 4. ASR homophone 'site'
    res4 = parser.parse("Loose motion site 2 days se, ulti nahi hai.")
    assert res4.review_required is True
    assert "ASR_HOMOPHONE_SITE" in res4.ambiguity_codes

    # 5. Attendant advice
    res5 = parser.parse("Attendant: Vomiting start aadre matthe barbeku.")
    assert res5.review_required is True

    print("[PASS] test_safety_review_escalation passed successfully.")

if __name__ == "__main__":
    test_safety_review_escalation()

