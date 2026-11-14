"""
Regression Test Suite 6: Historical vs Current Progression
Verifies that resolved historical symptoms retain their clinical history (Polarity.PRESENT, Temporality.HISTORICAL)
and are never converted into Polarity.ABSENT.
"""

import sys
from pathlib import Path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from research.deterministic_preparser_v2 import (
    DeterministicClinicalPreParserV2,
    Polarity,
    Temporality
)

def test_historical_resolved():
    parser = DeterministicClinicalPreParserV2()

    # 1. Productive cough in the past resolved, current headache
    text1 = "I had a productive cough in the past which has resolved. Now I have a severe headache."
    res1 = parser.parse(text1)

    cough_claim = next((c for c in res1.claims if c.normalized_concept == "cough"), None)
    headache_claim = next((c for c in res1.claims if c.normalized_concept == "headache"), None)

    assert cough_claim is not None, "Failed: cough claim missing"
    assert cough_claim.polarity == Polarity.PRESENT, f"Expected cough PRESENT in history, got {cough_claim.polarity}"
    assert cough_claim.temporality == Temporality.HISTORICAL, f"Expected cough HISTORICAL, got {cough_claim.temporality}"
    assert cough_claim.resolved_status is True, "Expected cough resolved_status=True"

    assert headache_claim is not None, "Failed: headache claim missing"
    assert headache_claim.polarity == Polarity.PRESENT
    assert headache_claim.temporality == Temporality.CURRENT

    # 2. Kannada historical diarrhea resolved, current fatigue
    text2 = "ಹಿಂದಿನ ವಾರ ಭೇದಿ ಇತ್ತು, ಈಗ ಗುಣವಾಗಿದೆ. ಇಂದು ಬೆಳಿಗ್ಗೆಯಿಂದ ಸುಸ್ತು ಇದೆ."
    res2 = parser.parse(text2)
    diarrhea_claim = next((c for c in res2.claims if c.normalized_concept == "diarrhea"), None)
    fatigue_claim = next((c for c in res2.claims if c.normalized_concept == "fatigue"), None)

    assert diarrhea_claim.polarity == Polarity.PRESENT and diarrhea_claim.temporality == Temporality.HISTORICAL
    assert fatigue_claim.polarity == Polarity.PRESENT and fatigue_claim.temporality == Temporality.CURRENT

    print("[PASS] test_historical_resolved passed successfully.")

if __name__ == "__main__":
    test_historical_resolved()

