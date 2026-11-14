"""
Test suite validating remediation of FINDING-G-002:
CORS Security Remediation - Explicit Allowed Origins, Credential Restriction,
and Configuration Safety Validation.
"""

import pytest
from pydantic import ValidationError
from starlette.testclient import TestClient

from app.core.config import Settings, DEFAULT_CORS_ORIGINS
from app.main import app


# =========================================================================
# 1. APPROVED ORIGIN HEADERS
# =========================================================================

def test_approved_origin_receives_cors_headers(client):
    """Approved development frontend origin (http://localhost:5173) receives access-control-allow-origin."""
    headers = {"Origin": "http://localhost:5173"}
    response = client.get("/api/v1/health", headers=headers)
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"


def test_approved_ip_origin_receives_cors_headers(client):
    """Approved loopback IP origin (http://127.0.0.1:5173) receives access-control-allow-origin."""
    headers = {"Origin": "http://127.0.0.1:5173"}
    response = client.get("/api/v1/health", headers=headers)
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://127.0.0.1:5173"


# =========================================================================
# 2. UNAPPROVED ORIGIN REJECTION
# =========================================================================

def test_unapproved_origin_is_not_granted_cors_headers(client):
    """Unapproved external or attacker origin does not receive access-control-allow-origin."""
    headers = {"Origin": "https://malicious-phishing-site.com"}
    response = client.get("/api/v1/health", headers=headers)
    assert response.status_code == 200
    # In standard CORS, unapproved origins do not get allow-origin header
    assert "access-control-allow-origin" not in response.headers


# =========================================================================
# 3. OPTIONS PREFLIGHT VERIFICATION
# =========================================================================

def test_options_preflight_for_approved_origin(client):
    """OPTIONS preflight from approved origin returns 200 and allowed methods."""
    headers = {
        "Origin": "http://localhost:5173",
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "content-type",
    }
    response = client.options("/api/v1/clinical-notes/generate", headers=headers)
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"
    assert "POST" in response.headers.get("access-control-allow-methods", "")


def test_options_preflight_for_unapproved_origin(client):
    """OPTIONS preflight from unapproved origin does not grant allow-origin header."""
    headers = {
        "Origin": "https://unauthorized-origin.com",
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "content-type",
    }
    response = client.options("/api/v1/clinical-notes/generate", headers=headers)
    assert "access-control-allow-origin" not in response.headers


# =========================================================================
# 4. CREDENTIALS BEHAVIOR
# =========================================================================

def test_credentials_kept_disabled_by_default(client):
    """Credentials are kept disabled by default for clinical safety."""
    headers = {"Origin": "http://localhost:5173"}
    response = client.get("/api/v1/health/ping", headers=headers)
    # When allow_credentials=False, Starlette does not send access-control-allow-credentials: true
    assert response.headers.get("access-control-allow-credentials") != "true"


# =========================================================================
# 5. CONFIGURATION SAFETY & CONSTRAINTS VALIDATION
# =========================================================================

def test_wildcard_combined_with_credentials_rejected():
    """Attempting to combine wildcard origin with CORS_ALLOW_CREDENTIALS=True is rejected."""
    with pytest.raises(ValidationError) as exc_info:
        Settings(
            CORS_ORIGINS=["*"],
            CORS_ALLOW_CREDENTIALS=True,
        )
    assert "Insecure CORS configuration" in str(exc_info.value)


def test_wildcard_in_production_environment_rejected():
    """Wildcard origin in production environment is strictly rejected."""
    with pytest.raises(ValidationError) as exc_info:
        Settings(
            ENVIRONMENT="production",
            CORS_ORIGINS=["*"],
            CORS_ALLOW_CREDENTIALS=False,
        )
    assert "strictly forbidden in production environment" in str(exc_info.value)


def test_comma_separated_env_string_parsed_safely():
    """CORS_ORIGINS passed as comma-separated string is parsed safely into clean list."""
    s = Settings(CORS_ORIGINS="http://localhost:5173, http://127.0.0.1:5173, http://demo.clinic.local")
    assert s.CORS_ORIGINS == [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://demo.clinic.local",
    ]


def test_empty_cors_origins_falls_back_safely():
    """Empty or whitespace CORS_ORIGINS falls back to safe default localhost origins."""
    s = Settings(CORS_ORIGINS="")
    assert s.CORS_ORIGINS == DEFAULT_CORS_ORIGINS
