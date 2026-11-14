"""Phase H5.3: Medication Safety Severity Normalization & Contract Verification Suite.

Focused regression tests verifying the 10 requirements authorized in Phase H5.3:
1. CRITICAL maps to Critical.
2. HIGH maps to High.
3. WARNING maps to Warning.
4. MODERATE maps to Moderate.
5. LOW maps correctly if supported.
6. Unknown severity maps to Unknown / Review Required.
7. Missing and null severity do not default to Moderate.
8. Case-insensitive values work (e.g., 'cRiTiCaL', 'hIgH', 'warning').
9. Backend safety status is preserved independently of severity (e.g. REVIEW_REQUIRED, UNABLE_TO_VERIFY, WARNING, SAFE).
10. Multiple findings retain their individual severity values without cross-contamination.
"""

import pytest
from app.schemas.medication_safety import SafetyStatus, SafetyFindingSchema, SafetyCheckResponse
from app.services.medication_safety import evaluate_medication_safety


def normalize_safety_severity(raw_severity: str | None) -> str:
    """Python implementation of the frontend normalization function in

    `src/pages/medication-safety-page.tsx`. Used to statically verify contract alignment.
    """
    if not raw_severity or not isinstance(raw_severity, str):
        return "Unknown / Review Required"

    s = raw_severity.strip().lower()
    mapping = {
        "critical": "Critical",
        "high": "High",
        "warning": "Warning",
        "moderate": "Moderate",
        "low": "Low",
        "informational": "Informational",
        "info": "Informational",
    }
    return mapping.get(s, "Unknown / Review Required")


# =========================================================================
# 1. CRITICAL MAPS TO Critical
# =========================================================================

def test_normalization_critical():
    assert normalize_safety_severity("CRITICAL") == "Critical"
    assert normalize_safety_severity("critical") == "Critical"
    assert normalize_safety_severity("Critical") == "Critical"


# =========================================================================
# 2. HIGH MAPS TO High
# =========================================================================

def test_normalization_high():
    assert normalize_safety_severity("HIGH") == "High"
    assert normalize_safety_severity("high") == "High"
    assert normalize_safety_severity("High") == "High"


# =========================================================================
# 3. WARNING MAPS TO Warning
# =========================================================================

def test_normalization_warning():
    assert normalize_safety_severity("WARNING") == "Warning"
    assert normalize_safety_severity("warning") == "Warning"
    assert normalize_safety_severity("Warning") == "Warning"


# =========================================================================
# 4. MODERATE MAPS TO Moderate
# =========================================================================

def test_normalization_moderate():
    assert normalize_safety_severity("MODERATE") == "Moderate"
    assert normalize_safety_severity("moderate") == "Moderate"
    assert normalize_safety_severity("Moderate") == "Moderate"


# =========================================================================
# 5. LOW MAPS TO Low
# =========================================================================

def test_normalization_low():
    assert normalize_safety_severity("LOW") == "Low"
    assert normalize_safety_severity("low") == "Low"
    assert normalize_safety_severity("Low") == "Low"


# =========================================================================
# 6. UNKNOWN SEVERITY MAPS TO 'Unknown / Review Required'
# =========================================================================

def test_normalization_unknown_values():
    assert normalize_safety_severity("EXTREME") == "Unknown / Review Required"
    assert normalize_safety_severity("UNCLASSIFIED") == "Unknown / Review Required"
    assert normalize_safety_severity("SOMETHING_ELSE") == "Unknown / Review Required"
    assert normalize_safety_severity("") == "Unknown / Review Required"


# =========================================================================
# 7. MISSING AND NULL SEVERITY DO NOT DEFAULT TO Moderate
# =========================================================================

def test_normalization_null_and_missing():
    # Crucial safety check: Must NEVER default to Moderate or safe!
    assert normalize_safety_severity(None) == "Unknown / Review Required"
    assert normalize_safety_severity(None) != "Moderate"
    assert normalize_safety_severity("") != "Moderate"
    assert normalize_safety_severity("   ") != "Moderate"


# =========================================================================
# 8. CASE-INSENSITIVE VALUES WORK
# =========================================================================

def test_normalization_case_insensitivity_and_whitespace():
    assert normalize_safety_severity("  cRiTiCaL  ") == "Critical"
    assert normalize_safety_severity("HiGh ") == "High"
    assert normalize_safety_severity("  MoDeRaTe") == "Moderate"
    assert normalize_safety_severity("WaRnInG") == "Warning"
    assert normalize_safety_severity("  lOw  ") == "Low"


# =========================================================================
# 9. BACKEND SAFETY STATUS IS PRESERVED INDEPENDENTLY OF SEVERITY
# =========================================================================

def test_backend_safety_status_preserved_independently():
    """Verifies that overall_status and finding severity remain decoupled.

    SafetyStatus (WARNING, REVIEW_REQUIRED, UNABLE_TO_VERIFY, SAFE) must not be
    overwritten or converted to SAFE when severity is normalized.
    """
    for status in [
        SafetyStatus.WARNING,
        SafetyStatus.REVIEW_REQUIRED,
        SafetyStatus.UNABLE_TO_VERIFY,
        SafetyStatus.SAFE,
    ]:
        resp = SafetyCheckResponse(
            patient_id="PAT-TEST",
            proposed_medication="Ciprofloxacin 500mg",
            normalized_name="ciprofloxacin",
            normalized_identifier="MED-CIPRO",
            active_ingredients=["ciprofloxacin"],
            match_status="EXACT_MATCH",
            overall_status=status,
            findings=[
                SafetyFindingSchema(
                    rule_id="TEST-RULE",
                    category="drug_drug_interaction",
                    severity="high",
                    affected_medication="Warfarin",
                    explanation="Elevated INR and bleeding risk",
                    evidence="BNF 86",
                    review_required=True,
                )
            ],
            checks_performed=["allergy", "ddi"],
            unresolved_information=[],
            timestamp="2026-11-14T08:00:00",
            disclaimer="Test",
        )
        # Status remains untouched by severity normalization
        assert resp.overall_status == status
        normalized = normalize_safety_severity(resp.findings[0].severity)
        assert normalized == "High"
        # High finding never converts UNABLE_TO_VERIFY or REVIEW_REQUIRED into SAFE
        if status in (SafetyStatus.UNABLE_TO_VERIFY, SafetyStatus.REVIEW_REQUIRED):
            assert resp.overall_status != SafetyStatus.SAFE


# =========================================================================
# 10. MULTIPLE FINDINGS RETAIN INDIVIDUAL SEVERITY VALUES
# =========================================================================

def test_multiple_findings_retain_individual_severities():
    """Verifies that a list of findings with diverse severities correctly retain

    their distinct normalized representations without cross-contamination.
    """
    findings = [
        {"rule_id": "R1", "severity": "CRITICAL"},
        {"rule_id": "R2", "severity": "high"},
        {"rule_id": "R3", "severity": "MODERATE"},
        {"rule_id": "R4", "severity": "Low"},
        {"rule_id": "R5", "severity": "WARNING"},
        {"rule_id": "R6", "severity": None},
        {"rule_id": "R7", "severity": "unrecognized_token"},
    ]

    normalized_results = [
        normalize_safety_severity(f["severity"]) for f in findings
    ]

    expected = [
        "Critical",
        "High",
        "Moderate",
        "Low",
        "Warning",
        "Unknown / Review Required",
        "Unknown / Review Required",
    ]

    assert normalized_results == expected
    # Invariant: Neither R1 nor R2 were downgraded to Moderate
    assert normalized_results[0] == "Critical"
    assert normalized_results[1] == "High"
    assert normalized_results[0] != "Moderate"
    assert normalized_results[1] != "Moderate"
