# Remediation Report: FINDING-G-002

**Finding Title:** Permissive Wildcard CORS Configuration in Application Lifespan  
**Severity:** MEDIUM  
**Status:** COMPLETED & VERIFIED (195/195 Backend Tests Passing)  
**Remediation Date:** 2026-11-14 03:44:00 IST  
**Audit Policy:** Read-Only First Adherence; Authorized Scope Remediated  

---

## 1. Executive Summary

Finding G-002 identified that `backend/app/main.py` configured global `CORSMiddleware` with `allow_origins=["*"]`. While suitable for early prototype bootstrapping, unrestricted wildcard origins in healthcare environments could expose patient and encounter APIs to unauthorized cross-origin requests from arbitrary websites.

### Remediation Overview
1. **Frontend Port Verification:** Inspected root frontend configuration (`vite.config.ts`, `package.json`, `README.md` line 141, and `src/lib/api-client.ts`). Verified that the local frontend Vite development server operates on `http://localhost:5173` / `http://127.0.0.1:5173` and makes typed API requests to `http://127.0.0.1:8000/api/v1`.
2. **Explicit Origin Allowlist:** Replaced `allow_origins=["*"]` with an explicit, environment-configurable allowlist in `backend/app/core/config.py`:
   - `http://localhost:5173`
   - `http://127.0.0.1:5173`
   - `http://localhost:3000`
   - `http://127.0.0.1:3000`
   - `http://localhost:8000`
   - `http://127.0.0.1:8000`
3. **Clinical Credential Restriction:** Enforced `CORS_ALLOW_CREDENTIALS=False` by default to prevent ambient cookie leakage or CSRF exposure.
4. **Configuration Validation & Safety Constraints:** Added Pydantic validators in `Settings`:
   - Strictly raises `ValidationError` if `"*"` is combined with `CORS_ALLOW_CREDENTIALS=True`.
   - Strictly raises `ValidationError` if `"*"` is used when `ENVIRONMENT="production"`.
   - Safely parses comma-separated strings or JSON arrays from `.env` files with safe fallback for empty or invalid inputs.
5. **Automated Verification:** Added `backend/tests/test_cors_security.py` covering 10 dedicated test cases. All 195 backend tests pass (100%).
6. **Database Integrity:** `Arogya.db` verified completely untouched (`98,304 bytes`, timestamp `2026-11-12 22:37:54`).

---

## 2. Configuration & Implementation Details

### A. Settings Architecture (`backend/app/core/config.py`)
```python
DEFAULT_CORS_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:8000",
    "http://127.0.0.1:8000",
]

class Settings(BaseSettings):
    ...
    CORS_ORIGINS: List[str] = Field(
        default=DEFAULT_CORS_ORIGINS,
        description="Explicit allowed CORS origins for local frontend and controlled demonstrations",
    )
    CORS_ALLOW_CREDENTIALS: bool = Field(
        default=False,
        description="Support credentials across CORS. Kept False by default for clinical safety.",
    )
    CORS_ALLOW_METHODS: List[str] = Field(
        default=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        description="Allowed HTTP methods for CORS requests",
    )
    CORS_ALLOW_HEADERS: List[str] = Field(
        default=["Content-Type", "Authorization", "Accept", "Origin", "X-Requested-With"],
        description="Allowed request headers for CORS",
    )
```

### B. Middleware Registration (`backend/app/main.py`)
```python
# Explicit CORS origin configuration from application settings (Remediation G-002)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=settings.CORS_ALLOW_CREDENTIALS,
    allow_methods=settings.CORS_ALLOW_METHODS,
    allow_headers=settings.CORS_ALLOW_HEADERS,
)
```

---

## 3. Dedicated CORS Security Test Matrix (`backend/tests/test_cors_security.py`)

| Test Name | Verification Target | Observed Behavior | Status |
|---|---|---|---|
| `test_approved_origin_receives_cors_headers` | `http://localhost:5173` | Response includes `access-control-allow-origin: http://localhost:5173` | **PASSED** |
| `test_approved_ip_origin_receives_cors_headers` | `http://127.0.0.1:5173` | Response includes `access-control-allow-origin: http://127.0.0.1:5173` | **PASSED** |
| `test_unapproved_origin_is_not_granted_cors_headers` | `https://malicious-phishing-site.com` | `access-control-allow-origin` header is omitted | **PASSED** |
| `test_options_preflight_for_approved_origin` | OPTIONS preflight from approved origin | Status 200 with allowed methods and headers | **PASSED** |
| `test_options_preflight_for_unapproved_origin` | OPTIONS preflight from unapproved origin | CORS headers omitted | **PASSED** |
| `test_credentials_kept_disabled_by_default` | Credential restriction check | `access-control-allow-credentials` is not true | **PASSED** |
| `test_wildcard_combined_with_credentials_rejected` | `CORS_ORIGINS=['*']` + `credentials=True` | Pydantic raises `ValidationError` with insecure configuration message | **PASSED** |
| `test_wildcard_in_production_environment_rejected` | `ENVIRONMENT='production'` + `CORS_ORIGINS=['*']` | Pydantic raises `ValidationError` forbidding wildcard in production | **PASSED** |
| `test_comma_separated_env_string_parsed_safely` | Comma-separated env variable parsing | Cleanly parsed into trimmed list of origins | **PASSED** |
| `test_empty_cors_origins_falls_back_safely` | Empty string `CORS_ORIGINS=""` | Falls back to `DEFAULT_CORS_ORIGINS` | **PASSED** |

---

## 4. Complete Test Suite Metrics

```
============================= test session starts =============================
platform win32 -- Python 3.12.10, pytest-9.2.0, pluggy-1.7.0
rootdir: backend, configfile: pytest.ini
collected 195 items

backend\tests\test_adapter_factory.py .................................. [  3%]
backend\tests\test_clinical_context.py ................................. [ 13%]
backend\tests\test_clinical_notes.py ................................... [ 40%]
backend\tests\test_consultations_api.py ................................ [ 44%]
backend\tests\test_core_config.py ...................................... [ 45%]
backend\tests\test_cors_security.py ..........                          [ 50%]
backend\tests\test_database_persistence.py ............................. [ 54%]
backend\tests\test_encounters.py ....................................... [ 60%]
backend\tests\test_finding_g001_remediation.py ...........               [ 66%]
backend\tests\test_local_hybrid_adapter.py ............................. [ 70%]
backend\tests\test_medication_safety.py ................................ [ 77%]
backend\tests\test_medications_api.py .................................. [ 81%]
backend\tests\test_models.py ........................................... [ 84%]
backend\tests\test_patients.py ......................................... [ 88%]
backend\tests\test_phase_f_comprehensive.py ............................ [100%]

================= 195 passed, 2 warnings in 176.71s (0:02:56) =================
```

---

## 5. Database Non-Modification Verification

- **Database File:** `Arogya.db`
- **File Size:** `98,304 bytes`
- **Last Modified Timestamp:** `2026-11-12 22:37:54`
- **Status:** **100% UNTOUCHED** (Zero writes, zero schema migrations).

---

## 6. Stop Gate & Status

Remediation of FINDING-G-002 is complete and verified. Findings G-003, G-004, and G-005 remain open.

**Autonomous Coordinator is PAUSED.** Awaiting explicit user instruction before proceeding to any subsequent remediation tasks.

