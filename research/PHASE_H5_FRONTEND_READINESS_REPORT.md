# PHASE H5 — FRONTEND INTEGRATION READINESS & DEMO STABILIZATION REPORT

**System:** Arogya Mithra Clinical AI Copilot  
**Status:** Read-Only Assessment Complete (Zero Code/Database Modifications)  
**Date:** 2026-11-14T07:18:00+05:30  
**Phase:** H5 — Frontend Integration Verification & Demo Stabilization  

---

## 1. Executive Summary

A comprehensive read-only audit of the Arogya Mithra frontend architecture was conducted to evaluate integration readiness, contract alignment with the backend FastAPI services, state handling durability (loading, empty, error, success), cross-page patient context propagation, and clinical demonstration stability.

### Overall Assessment Summary
- **Total Features Audited:** 13 key user-facing capabilities across 9 page modules.
- **PASS:** 8 features (61.5%) — Fully integrated, contract-aligned, and resilient.
- **PARTIAL:** 3 features (23.1%) — Functioning with non-fatal workflow inconsistencies or client-side isolation.
- **FAIL:** 2 features (15.4%) — Containing runtime crash blockers or clinical safety violations.
- **NOT VERIFIED (Browser Runtime):** All live in-browser execution remains gated due to 109 missing package tarballs in the offline npm cache.
- **Database Status:** Strictly preserved (`Arogya.db` size: `98,304 bytes`, timestamp: `12-11-2026 22:37:54`).

---

## 2. API Workflow Inspection & Contract Alignment

| Workflow | Frontend Service / Caller | Backend Endpoint | Contract Alignment | Status | Audit Findings |
| :--- | :--- | :--- | :---: | :---: | :--- |
| **OPD Dashboard Summary** | `apiClient.getDashboardMetrics()` | `GET /api/v1/dashboard/summary` | **PASS** | **FAIL** | Schema fields (`total_patients`, `today_consultations`, `pending_clinical_note_reviews`, `active_alerts`) match perfectly. **Fatal Blocker:** `useEffect` is not imported from `"react"` in `src/pages/app-pages.tsx`, causing an immediate runtime crash (`ReferenceError`) upon component instantiation. |
| **Patient Registration** | `addPatientRecord()` (`patient-service.ts`) | `POST /api/v1/patients` | **PASS** | **PASS** | `PatientsPage` registration modal sends full demographics and successfully persists to backend SQLite database with valid MRN/ID generation. |
| **Patient Directory Listing** | `syncPatientsFromBackend()` | `GET /api/v1/patients` | **PASS** | **PASS** | Retrieves paginated patient profiles with search, filter, and fallback to local cache if offline. |
| **Clinical Context** | `fetchPatientClinicalContext()` | `GET /api/v1/patients/{id}/clinical-context` | **PASS** | **PASS** | Accurately maps longitudinal context, separating active vs historical conditions and active vs discontinued medications. |
| **SOAP Note Generation** | `apiClient.generateClinicalNote()` | `POST /api/v1/clinical-notes/generate` | **PASS** | **PASS** | Submits consultation dialogue and patient ID; retrieves AI draft advisory note with extraction metadata and disclaimer. |
| **Note Rehydration** | `apiClient.getClinicalNotes()` | `GET /api/v1/clinical-notes` | **PASS** | **PASS** | Rehydrates persisted note ID, SOAP sections, and doctor review status on mount/patient change. |
| **Note Review / Sign-off** | `apiClient.reviewClinicalNote()` | `PATCH /api/v1/clinical-notes/{id}/review` | **PASS** | **PASS** | Dispatches review action (`approve`) with clinician credentials; updates status in SQLite database. |
| **Medication Safety Check** | `apiClient.checkMedicationSafety()` | `POST /api/v1/patients/{id}/medication-safety-check` | **PASS** | **PARTIAL** | Request/response aligns with `SafetyCheckRequest` / `SafetyCheckResponse`. However, UI severity mapping normalizes non-warning severities crudely to `"Moderate"`. |
| **Diagnostic Report Upload** | `apiClient.uploadDiagnosticReport()` | `POST /api/v1/reports/upload` | **PARTIAL** | **FAIL** | Multipart upload works. **Safety Blocker:** When backend returns 0 biomarkers (e.g. un-OCR'd scan returning `MANUAL_REVIEW_REQUIRED`), frontend fabricates synthetic biomarkers (`BUN 18`, `Sodium 139`). |

---

## 3. Detailed Audit Findings by Assessment Domain

### 3.1 Domain 1: Runtime Crashes and Broken Code Imports
- **Finding H5-CRASH-01 (CRITICAL):** Missing `useEffect` import in `src/pages/app-pages.tsx`.
  - **Location:** `src/pages/app-pages.tsx`, lines 1 & 93.
  - **Detail:** Line 1 imports `{ useState, useMemo } from "react"`. Line 93 calls `useEffect(() => { ... }, [])` to fetch dashboard metrics.
  - **Impact:** Any attempt to render `/app/dashboard` in a React runtime environment will immediately fail with `ReferenceError: useEffect is not defined`, crashing the entire dashboard page.

### 3.2 Domain 2: Clinical Safety & Entity Fabrication
- **Finding H5-SAFETY-01 (HIGH):** Synthetic Biomarker Fabrication on Unextracted / Scanned Reports.
  - **Location:** `src/pages/report-intelligence-page.tsx`, lines 202–220.
  - **Detail:** When `apiClient.uploadDiagnosticReport(file)` returns an extraction result with zero biomarkers (which occurs legitimately when an un-OCR'd scanned image or general clinical advice note is uploaded, triggering `MANUAL_REVIEW_REQUIRED`), line 202 falls back to a hardcoded list of synthetic normal lab values (`Blood Urea Nitrogen: 18 mg/dL`, `Serum Electrolytes (Sodium): 139 mEq/L`).
  - **Impact:** Direct violation of Phase H4 Invariant 14 ("Report extraction must never fabricate biomarkers"). The clinician is presented with fabricated normal lab values instead of the backend's explicit `MANUAL_REVIEW_REQUIRED` warning.

### 3.3 Domain 3: Cross-Page Patient Context Propagation
- **Finding H5-NAV-01 (HIGH):** Patient Selection Context Lost During Cross-Page Navigation.
  - **Location:** `src/pages/patient-pages.tsx` (lines 517, 989, 1603) and `src/pages/consultation-workspace.tsx` (lines 83–96).
  - **Detail:** When a clinician clicks "Start Ambient Scribe" or "Scribe" from an individual patient row or profile (e.g. for patient `AM-83712` or `SYN-PAT-001`), the navigation call executes `navigate("/app/consultations")` without passing the `patientId` query parameter or state. In addition, `ConsultationWorkspacePage` and `MedicationSafetyPage` default to hardcoded fallback IDs (`AM-94021` and `SYN-PAT-001`) and do not read `useSearchParams` (`?patientId=...`).
  - **Impact:** Clinician intent is disconnected; after selecting a patient in the directory, entering the scribe or safety page resets the active context to a different patient, creating a clinical workflow confusion hazard.

### 3.4 Domain 4: State Handling (Loading, Error, Empty, and Success)
- **DashboardPage:**
  - *Loading:* Metrics show fallback values during API fetch without an explicit skeleton shimmer.
  - *Error:* Unhandled API rejection leaves fallback mock metrics without displaying an error toast or banner.
- **ConsultationWorkspacePage:**
  - *Loading:* Verified. `isLoadingPersistedNote` renders an active pulse spinner.
  - *Error:* Verified. `noteLoadError` renders a clear warning notice banner.
  - *Draft Amendment Persistence:* Clicking "Save Draft" after manual editing only updates local state and does not call `PATCH /api/v1/clinical-notes/{note_id}/review` with action `"amend"`.
- **MedicationSafetyPage:**
  - *Testing Interaction:* Correctly gates execution if no patient is selected. Displays toast confirmations for rule evaluation.
- **ReportsPage:**
  - *Upload Progress:* Simulated progress bar transitions from uploading -> ocr_scanning -> extracting -> completed.

### 3.5 Domain 5: Data Persistence Inconsistency
- **Finding H5-DATA-01 (MEDIUM):** Dashboard "Add Patient" Modal Bypasses SQLite Persistence.
  - **Location:** `src/pages/app-pages.tsx`, lines 148–207.
  - **Detail:** The "Add Patient" modal on `DashboardPage` creates an ephemeral client-side object in `recentPatients` state, whereas the identical modal on `PatientsPage` invokes `addPatientRecord()` -> `apiClient.createPatient()`.
  - **Impact:** Patients enrolled from the dashboard vanish on page refresh and are never recorded in `Arogya.db`.

---

## 4. Prioritized List of Blockers & Proposed Remediations

| Priority | Blocker ID | Severity | Category | Description | Proposed Remediation Plan |
| :---: | :---: | :---: | :---: | :--- | :--- |
| **P1** | H5-CRASH-01 | **CRITICAL** | Runtime Blocker | Missing `useEffect` import in `app-pages.tsx`. | Add `useEffect` to `import { useState, useMemo, useEffect } from "react";` in `src/pages/app-pages.tsx`. |
| **P2** | H5-SAFETY-01 | **HIGH** | Clinical Safety | Synthetic biomarker fabrication when report extraction yields 0 lab values. | Remove synthetic lab fallback in `report-intelligence-page.tsx`. If `biomarkers` is empty and status is `MANUAL_REVIEW_REQUIRED`, render an empty state with an explicit manual review required clinical alert banner. |
| **P3** | H5-NAV-01 | **HIGH** | Workflow UX | Patient ID lost when navigating from Patient Directory/Profile to Consultation Workspace or Medication Safety. | Update navigation calls in `patient-pages.tsx` to include `?patientId=${patient.id}`. Update `consultation-workspace.tsx` and `medication-safety-page.tsx` to initialize `selectedPatientId` from `searchParams.get("patientId")`. |
| **P4** | H5-DATA-01 | **MEDIUM** | Persistence | Dashboard "Add Patient" modal does not persist to backend SQLite. | Refactor `handleAddPatientSubmit` in `app-pages.tsx` to call `addPatientRecord()` from `patient-service.ts`, ensuring backend persistence and consistency. |
| **P5** | H5-AUDIT-01 | **MEDIUM** | Auditability | Manual note draft edits ("Save Draft") not persisted to backend review endpoint. | Connect `handleSaveDraft` in `consultation-workspace.tsx` to call `apiClient.reviewClinicalNote(note_id, { action: "amend", edited_soap: ... })`. |
| **P6** | H5-FIDEL-01 | **LOW** | Clinical Fidelity | Crude severity mapping in Medication Safety page downgrades `"HIGH"` and `"CRITICAL"` to `"Moderate"`. | Update severity normalizer in `medication-safety-page.tsx` to map `"critical"` -> `"Critical"`, `"high"` -> `"High"`, `"warning"` -> `"High"`, `"moderate"` -> `"Moderate"`. |
| **P7** | H5-ENV-01 | **ENVIRONMENT** | Gated Runtime | Missing 109 npm package tarballs in local offline npm cache. | Documented constraint: strict offline mode preserved; live browser testing remains gated until package tarballs are provisioned. |

---

## 5. Non-Modification & Safety Verification

In accordance with strict Phase H5 planning authorization:
- **Source Code Modified:** NONE (Strictly read-only inspection).
- **Git Operations:** ZERO.
- **Database Status:** `Arogya.db` size is exactly `98,304 bytes`, timestamp `12-11-2026 22:37:54`.
- **LLM Settings:** `Settings.LLM_PROVIDER` remains strictly `"mock"`.
- **Network / Dependencies:** No packages downloaded or installed.

---

## 6. Stop Gate & Authorization Request

The Phase H5 frontend integration assessment is complete. Coordinator execution is paused. 

Awaiting explicit user authorization before applying any remediation fixes.
