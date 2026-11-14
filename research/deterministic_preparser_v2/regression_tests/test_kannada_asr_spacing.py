"""
Regression Test Suite 4: Kannada ASR Whitespace Spacing Tolerance
Verifies that Kannada bound morphological negations resolve correctly whether written fused or with whitespace.
"""

import sys
from pathlib import Path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from research.deterministic_preparser_v2 import DeterministicClinicalPreParserV2, Polarity

def test_kannada_spacing_variants():
    parser = DeterministicClinicalPreParserV2()

    # 1. ಮಂದವಾಗಿಲ್ಲ vs ಮಂದ ವಾಗಿಲ್ಲ
    res1_fused = parser.parse("ದೃಷ್ಟಿ ಮಂದವಾಗಿಲ್ಲ, ತಲೆನೋವು ಇದೆ.")
    res1_space = parser.parse("ದೃಷ್ಟಿ ಮಂದ ವಾಗಿಲ್ಲ ತಲೆನೋವು ಇದೆ.")
    assert any(c.normalized_concept == "blurred_vision" and c.polarity == Polarity.ABSENT for c in res1_fused.claims)
    assert any(c.normalized_concept == "blurred_vision" and c.polarity == Polarity.ABSENT for c in res1_space.claims), "Failed: 'ಮಂದ ವಾಗಿಲ್ಲ' inverted to PRESENT"

    # 2. ತೀವ್ರವಾಗಿಲ್ಲ vs ತೀವ್ರ ವಾಗಿಲ್ಲ
    res2_fused = parser.parse("ಹೊಟ್ಟೆ ನೋವು ತೀವ್ರವಾಗಿಲ್ಲ.")
    res2_space = parser.parse("ಹೊಟ್ಟೆ ನೋವು ತೀವ್ರ ವಾಗಿಲ್ಲ.")
    assert any(c.normalized_concept == "stomach_pain" and c.polarity == Polarity.ABSENT for c in res2_fused.claims)
    assert any(c.normalized_concept == "stomach_pain" and c.polarity == Polarity.ABSENT for c in res2_space.claims)

    # 3. ಲಕ್ಷಣಗಳಿಲ್ಲ vs ಲಕ್ಷಣಗಳು ಇಲ್ಲ
    res3_fused = parser.parse("ಮೂಳೆ ಮುರಿತದ ಲಕ್ಷಣಗಳಿಲ್ಲ, ಕೇವಲ ಊತ ಇದೆ.")
    res3_space = parser.parse("ಮೂಳೆ ಮುರಿತದ ಲಕ್ಷಣಗಳು ಇಲ್ಲ, ಕೇವಲ ಊತ ಇದೆ.")
    assert any(c.normalized_concept == "bone_fracture" and c.polarity == Polarity.ABSENT for c in res3_fused.claims)
    assert any(c.normalized_concept == "bone_fracture" and c.polarity == Polarity.ABSENT for c in res3_space.claims)

    # 4. ಜ್ವರಬಂದಿಲ್ಲ vs ಜ್ವರ ಬಂದಿಲ್ಲ vs ಜ್ವರವಿಲ್ಲ
    res4_fused = parser.parse("ಜ್ವರಬಂದಿಲ್ಲ.")
    res4_space = parser.parse("ಜ್ವರ ಬಂದಿಲ್ಲ.")
    res4_sandhi = parser.parse("ಜ್ವರವಿಲ್ಲ.")
    assert any(c.normalized_concept == "fever" and c.polarity == Polarity.ABSENT for c in res4_fused.claims)
    assert any(c.normalized_concept == "fever" and c.polarity == Polarity.ABSENT for c in res4_space.claims)
    assert any(c.normalized_concept == "fever" and c.polarity == Polarity.ABSENT for c in res4_sandhi.claims)

    print("[PASS] test_kannada_spacing_variants passed successfully.")

if __name__ == "__main__":
    test_kannada_spacing_variants()

