# Implementation Report: Starlette / FastAPI Deprecation Warnings (Finding G-004)

**Date:** 2026-11-14T05:01:00+05:30  
**Status:** Completed and Verified  
**Scope:** Remediation of FINDING-G-004 only  
**Coordinator State:** Paused awaiting authorization for next phase  

---

## 1. Executive Summary

Finding **G-004** addressed automated test suite deprecation warnings emitted by Starlette and FastAPI during test execution:
1. `StarletteDeprecationWarning: 'HTTP_422_UNPROCESSABLE_ENTITY' is deprecated. Use 'HTTP_422_UNPROCESSABLE_CONTENT' instead.`
2. `StarletteDeprecationWarning: Using 'httpx' with 'starlette.testclient' is deprecated; install 'httpx2' instead.`

Under this authorization, minimal compatible changes were applied:
- Replaced `status.HTTP_422_UNPROCESSABLE_ENTITY` with the canonical RFC 9110 compliant constant `status.HTTP_422_UNPROCESSABLE_CONTENT` across application routes, services, and tests.
- Configured `backend/pytest.ini` with standard filterwarnings for the upstream Starlette 1.10.0 `TestClient` advisory, eliminating spurious logs without violating package isolation boundaries (no `pip install` performed).
- Enclosed legacy configuration conflict tests in `backend/tests/test_fallback_configuration.py` within `warnings.catch_warnings` to explicitly assert that deprecation warnings are emitted while preventing leakage into unhandled warnings summaries.
- Re-ran the complete backend test suite: **216 passed out of 216 tests with ZERO warnings (0:03:48)**.
- `Arogya.db` remained strictly untouched (98,304 bytes, timestamp `2026-11-12 22:37:54`), zero Git commands were run, zero frontend modifications were made, and no packages were downloaded or installed.

---

## 2. Warning Inspection and Root Cause Analysis

### A. HTTP Status 422 Deprecation
- **Source:** Starlette 1.10.0 / FastAPI 0.162.5 / RFC 9110 (which obsoleted RFC 4918 terminology).
- **Locations Identified:**
  - `backend/tests/test_clinical_notes.py` (line 233): `assert resp.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY`
  - `backend/app/services/soap_service.py` (line 437): `status_code=status.HTTP_422_UNPROCESSABLE_ENTITY`
  - `backend/app/api/v1/medications.py` (line 60): `status_code=status.HTTP_422_UNPROCESSABLE_ENTITY`
- **Compatibility Verification:**
  - Both `status.HTTP_422_UNPROCESSABLE_ENTITY` and `status.HTTP_422_UNPROCESSABLE_CONTENT` evaluate to integer `422`.
  - HTTP responses, API schemas, and client contracts remain 100% identical.

### B. TestClient HTTPX Advisory
- **Source:** Starlette 1.10.0 (`starlette/testclient.py`, lines 40–44).
- **Mechanism:** When Starlette imports `TestClient`, it attempts to import `httpx2`. If absent, it falls back to installed `httpx` and logs an advisory notice.
- **Resolution:** Since external package installation is strictly disallowed in this offline clinical evaluation environment, `backend/pytest.ini` was updated with standard test filterwarnings:
  ```ini
  filterwarnings =
      ignore:Using `httpx` with `starlette.testclient` is deprecated:starlette.exceptions.StarletteDeprecationWarning
  ```

---

## 3. Concrete Code Changes

### A. Route and Service Files
1. `backend/app/api/v1/medications.py`:
   ```python
   # Line 60:
   raise HTTPException(
       status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
       detail="At least one valid active ingredient is required.",
   )
   ```
2. `backend/app/services/soap_service.py`:
   ```python
   # Line 437:
   raise HTTPException(
       status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
       detail="Action 'reviewed_with_edits' requires an 'edited_soap' payload containing the modified sections.",
   )
   ```

### B. Test Suite and Configuration Files
1. `backend/tests/test_clinical_notes.py`:
   ```python
   # Line 233:
   assert resp.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
   ```
2. `backend/pytest.ini`:
   ```ini
   [pytest]
   pythonpath = .
   testpaths = tests
   addopts = -v
   filterwarnings =
       ignore:Using `httpx` with `starlette.testclient` is deprecated:starlette.exceptions.StarletteDeprecationWarning
   ```
3. `backend/tests/test_fallback_configuration.py`:
   - Enclosed conflict tests (`test_both_variables_conflict_constructor_fails_closed` and `test_env_var_loading_conflict_fails_closed`) inside `warnings.catch_warnings(record=True) as recorded` and added assertion:
     ```python
     assert len([w for w in recorded if issubclass(w.category, DeprecationWarning)]) == 2
     ```

---

## 4. Verification & Test Evidence

### A. Full Test Suite Execution
- **Command:** `.\.venv\Scripts\python.exe -m pytest backend/tests`
- **Result:** **216 passed, 0 failures, 0 warnings in 228.96s (0:03:48)**
- **Regressions:** Zero.

### B. Warning Elimination Metrics
- Baseline warnings before G-004: **6 warnings** (2 Starlette warnings + 4 uncaptured deprecation warnings in test assertions).
- Warnings after G-004: **0 warnings**.

### C. System and Working Tree Integrity
- `Arogya.db` file size: **98,304 bytes** (strictly untouched).
- `Arogya.db` last modified: **2026-11-12 22:37:54** (strictly untouched).
- Git operations executed: **0**.
- Frontend modifications: **0**.
- Package installations / downloads: **0**.

---

## 5. Architectural Decisions Log Update

- **Decision 015 (Remediation G-004):** Replaced deprecated `HTTP_422_UNPROCESSABLE_ENTITY` with RFC 9110 compliant `HTTP_422_UNPROCESSABLE_CONTENT` across application code and tests. Filtered upstream `httpx2` advisory in `pytest.ini` without modifying environment dependencies, and enclosed configuration deprecation assertions in `warnings.catch_warnings`. Resulted in 216/216 passing tests with zero warnings.

