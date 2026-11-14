"""
Adversarial Probe for Phase L2.1.3 Independent Audit.
Tests Audit B, C, D, E, F against research/local_hybrid_prototype_v2.
"""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from research.local_hybrid_prototype_v2.enhanced_preparser import (
    EnhancedDeterministicPreParser,
    normalize_transcript_text
)
from research.local_hybrid_prototype_v2.semantic_validator import validate_concept_evidence
from research.local_hybrid_prototype_v2.reconciliation import ReconciliationEngine
from research.local_hybrid_prototype_v2.prototype import LocalHybridClinicalExtractorV2
from research.deterministic_preparser_v2.schema import (
    Polarity,
    Temporality,
    AttributionTarget,
    AssertionStatus,
    ClinicalClaim as DeterministicClaim
)
from research.local_hybrid_prototype_v2.schemas import (
    LLMCandidateClaim,
    ReconciliationStatus
)

print("=== AUDIT C: EVIDENCE OFFSET INTEGRITY ===")
preparser = EnhancedDeterministicPreParser()

# Test C1: Zero-width space \u200b before symptom
t_zwsp = "Patient has\u200b severe fever since yesterday."
res_zwsp = preparser.parse(t_zwsp)
for c in res_zwsp.claims:
    extracted_slice = t_zwsp[c.evidence_start:c.evidence_end]
    expected_slice = c.original_text
    match = (extracted_slice == expected_slice)
    print(f"C1 ZWSP: original_text='{c.original_text}', slice='{extracted_slice}', match={match}, span=[{c.evidence_start}:{c.evidence_end}]")

# Test C2: Non-breaking space \u00a0
t_nbsp = "Patient has\u00a0fever since morning."
res_nbsp = preparser.parse(t_nbsp)
for c in res_nbsp.claims:
    extracted_slice = t_nbsp[c.evidence_start:c.evidence_end]
    match = (extracted_slice == c.original_text)
    print(f"C2 NBSP: original_text='{c.original_text}', slice='{extracted_slice}', match={match}, span=[{c.evidence_start}:{c.evidence_end}]")

# Test C3: Emoji before symptom
t_emoji = "Patient has 🤒 high fever."
res_emoji = preparser.parse(t_emoji)
for c in res_emoji.claims:
    extracted_slice = t_emoji[c.evidence_start:c.evidence_end]
    match = (extracted_slice == c.original_text)
    print(f"C3 Emoji: original_text='{c.original_text}', slice='{extracted_slice}', match={match}, span=[{c.evidence_start}:{c.evidence_end}]")


print("\n=== AUDIT D: SELF-CORRECTION SCOPE ===")
# Test D1: Unrelated symptom after retraction
# "Fever is present. Actually no, headache is absent."
t_d1 = "Fever is present. Actually no, headache is absent."
res_d1 = preparser.parse(t_d1)
print(f"D1 Claims for '{t_d1}':")
for c in res_d1.claims:
    print(f" - {c.normalized_concept}: status={c.assertion_status.value}, polarity={c.polarity.value}")

# Test D2: Multiple symptoms before retraction
# "Fever and cough are present. Actually no, fever is absent."
t_d2 = "Fever and cough are present. Actually no, fever is absent."
res_d2 = preparser.parse(t_d2)
print(f"D2 Claims for '{t_d2}':")
for c in res_d2.claims:
    print(f" - {c.normalized_concept}: status={c.assertion_status.value}, polarity={c.polarity.value}")


print("\n=== AUDIT B: CONCEPT-EVIDENCE VALIDATION ===")
test_b_cases = [
    ("fever", "severe chest pain"),
    ("cough", "high fever since 3 days"),
    ("fever", "pyrexia since morning"),
    ("breathlessness", "severe dyspnea"),
    ("fever", "ತೀವ್ರ ಜ್ವರ ಬಂದಿದೆ"),
    ("cough", "ತುಂಬಾ ಕೆಮ್ಮು ಬರುತ್ತಿದೆ"),
    ("fever", "बहुत तेज बुखार आ रहा है"),
    ("vomiting", "vomiting illa"),
    ("fever", "fever and severe cough"),
    ("vomiting", "fever and severe cough"),
    ("fever", "no fever at all"),
    ("fever", "take this paracetamol prescription"),
    ("abdominal pain", "severe burning urination"),
]

for concept, quote in test_b_cases:
    is_valid, reason, conflict = validate_concept_evidence(concept, quote)
    print(f"Concept: '{concept}' | Quote: '{quote}' -> Valid={is_valid}, Reason='{reason}', Conflict='{conflict}'")

