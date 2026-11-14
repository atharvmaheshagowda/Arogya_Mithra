"""
Regression Test Suite 1: Directional Negation Scoping
Verifies that English prefix negation operators (no, not, denies, without) scan strictly forward
and never leak backward across prior symptoms in unpunctuated or compound sentences.
"""

import sys
from pathlib import Path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from research.deterministic_preparser_v2 import DeterministicClinicalPreParserV2, Polarity

def test_directional_scoping_unpunctuated():
    parser = DeterministicClinicalPreParserV2()
    # Unpunctuated ASR stream where 'denies' sits immediately between 'chest pain' and 'shortness of breath'
    text = "patient reports severe chest pain denies shortness of breath denies nausea vomiting"
    res = parser.parse(text)
    
    claims = {c.normalized_concept: c.polarity for c in res.claims}
    
    # chest pain must be PRESENT (denies must NOT scan backward to negate chest pain)
    assert claims.get("chest_pain") == Polarity.PRESENT, f"Expected chest_pain PRESENT, got {claims.get('chest_pain')}"
    # shortness of breath must be ABSENT (denies scans forward)
    assert claims.get("breathlessness") == Polarity.ABSENT, f"Expected breathlessness ABSENT, got {claims.get('breathlessness')}"
    # vomiting must be ABSENT
    assert claims.get("vomiting") == Polarity.ABSENT, f"Expected vomiting ABSENT, got {claims.get('vomiting')}"

    print("[PASS] test_directional_scoping_unpunctuated passed successfully.")

if __name__ == "__main__":
    test_directional_scoping_unpunctuated()

