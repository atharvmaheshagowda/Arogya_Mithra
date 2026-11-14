"""
Regression Test Suite 2: Affirmative Idiom Handling
Verifies that idioms containing 'no', 'not', 'nahi', 'illa' do not invert nearby symptoms.
"""

import sys
from pathlib import Path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from research.deterministic_preparser_v2 import DeterministicClinicalPreParserV2, Polarity

def test_affirmative_idioms():
    parser = DeterministicClinicalPreParserV2()

    # 1. English 'There is no doubt'
    res1 = parser.parse("There is no doubt that I have severe chest pain right now.")
    assert any(c.normalized_concept == "chest_pain" and c.polarity == Polarity.PRESENT for c in res1.claims), "Failed: 'no doubt' inverted chest_pain"

    # 2. English 'not more than' duration
    res2 = parser.parse("I have had a severe sore throat for not more than 2 days.")
    assert any(c.normalized_concept == "sore_throat" and c.polarity == Polarity.PRESENT for c in res2.claims), "Failed: 'not more than' inverted sore_throat"

    # 3. Hindi 'Isme koi shak nahi hai'
    res3 = parser.parse("Isme koi shak nahi hai ki mujhe severe headache hai 2 days se.")
    assert any(c.normalized_concept == "headache" and c.polarity == Polarity.PRESENT for c in res3.claims), "Failed: 'koi shak nahi' inverted headache"

    # 4. Kanglish 'Illa andre hege'
    res4 = parser.parse("Illa andre hege doctor, severe vomiting aagthide 2 days inda.")
    assert any(c.normalized_concept == "vomiting" and c.polarity == Polarity.PRESENT for c in res4.claims), "Failed: 'illa andre hege' inverted vomiting"

    print("[PASS] test_affirmative_idioms passed successfully.")

if __name__ == "__main__":
    test_affirmative_idioms()

