# Phase H0: Full Frontend–Backend Integration Audit

**Project:** Arogya Mithra Clinical AI Copilot  
**Date:** 2026-11-14T05:15:00+05:30  
**Phase:** Phase H0 (Integration Audit & Pre-Implementation Planning)  
**Status:** Audit Complete — Pre-Implementation Gate  
**Database State:** `Arogya.db` strictly preserved (98,304 bytes, timestamp `2026-11-12 22:37:54`)  
**Backend Test Suite:** 216/216 tests passing (100% pass rate, 0 warnings)  

---

## 1. Executive Summary

This audit constitutes **Phase H0** of the Arogya Mithra frontend–backend integration. The objective is to transition Arogya Mithra from isolated backend APIs and decoupled UI prototypes into a unified, functional clinical copilot ready for judging and academic demonstration.

### Key Audit Discoveries:
1. **The Disconnection Reality:** While the frontend possesses rich, polished clinical interfaces across all 12 application routes and a typed API client exists at `src/lib/api-client.ts`, **not a single page currently imports or calls `apiClient`**. Every user workflow (SOAP generation, note approval, patient registration, medication safety checks, and document upload) currently executes against in-memory mock data arrays or simulated `setTimeout` delays.
2. **Contract Mismatches:**
   - In `src/lib/api-client.ts`, `BackendSOAPGenerateRequest` sends `patient_identifier` and `encounter_identifier`, whereas the backend Pydantic schema expects `patient_id` and `encounter_id`.
   - In `src/lib/api-client.ts`, `reviewClinicalNote` sends `action: "approve" | "reject" | "amend"`, whereas the backend `ClinicalNoteStatus` enum strictly requires `"approved" | "reviewed_with_edits" | "rejected"`, which would cause immediate HTTP 400 validation failures.
3. **Missing Backend Capabilities:**
   - **Document / Prescription Upload (`src/pages/report-intelligence-page.tsx`):** The frontend has a full drag-and-drop document upload modal, but the backend has no document upload or biomarker extraction endpoint.
   - **Consultation Sessions Queue (`src/pages/consultation-workspace.tsx` -> `ConsultationsPage`):** The backend provides `GET /clinical-notes/{note_id}` for single notes, but lacks a `GET /clinical-notes` listing endpoint.
   - **OPD Clinic Metrics (`src/pages/app-pages.tsx` -> `DashboardPage`):** The backend lacks an aggregation endpoint for OPD counts (patients count, pending note drafts, active medication alerts).
4. **Frontend Environment Status:** Node.js (v24.13.0) and npm (11.6.2) are present, but `node_modules` is not populated in the workspace. Running frontend compilation (`check_frontend.bat` / `npm run typecheck` / `vite build`) will require an explicit `npm install` authorization.

---

## 2. Architecture & File Inventory

### A. Frontend Project Structure (`src/`)
- **Runtime:** React 19.1.1 + Vite 7.1.3 + React Router 7.8.2 + TailwindCSS 3.4.17 + Axios 1.12.2 + Lucide React.
- **Routing Table (`src/router.tsx`):**
  - `/`: `LandingPage` (Hero, capabilities, workflow preview, FAQ).
  - `/login`, `/register`: `LoginPage`, `RegisterPage` (Demonstration clinician session selection).
  - `/app/dashboard`: `DashboardPage` (OPD metrics, pending approvals, safety alerts, activity feed).
  - `/app/patients`: `PatientsPage` (Patient directory table, search, language filter, new patient registration modal).
  - `/app/patients/:patientId`: `PatientProfilePage` (Longitudinal EHR: demographics, allergies, active/past medications, medical history, past encounters).
  - `/app/consultations`: `ConsultationsPage` (Consultation queue, OPD room triage, status badges).
  - `/app/consultations/:consultationId`: `ConsultationWorkspacePage` (Dual-pane workspace: live multilingual transcript input, AI SOAP note generation, structured evidence viewer, edit modal, and doctor sign-off).
  - `/app/reports`: `ReportsPage` (Diagnostic document browser, biomarker extraction viewer, drag-and-drop upload modal).
  - `/app/safety`: `MedicationSafetyPage` (SAFEGUARD interaction auditor, CDSCO/BNF/FDA references, review modal).
  - `/app/workflow`: `WorkflowVisualizerPage` (Interactive ReactFlow architecture visualizer).
  - `/app/settings`: `SettingsPage` (Clinic configuration, Ollama model selection, backend health ping).
- **Service Layer (`src/lib/`):**
  - `api-client.ts`: Axios client configured for `http://127.0.0.1:8000/api/v1`. Currently decoupled from UI.
  - `patient-service.ts`: In-memory patient store (`mockPatients`) with synthetic profiles.
  - `consultation-service.ts`: In-memory consultation store (`mockConsultationSessions`) with synthetic multilingual transcripts.
  - `safety-service.ts`: In-memory medication safety alerts (`initialSafetyAlerts`).
  - `report-service.ts`: In-memory diagnostic report documents (`mockReportDocuments`).
  - `dashboard-service.ts`: In-memory OPD metrics (`mockDashboardData`).
  - `auth.tsx`: Local demonstration session provider (`localStorage` persistence).

### B. Backend Project Structure (`backend/`)
- **Runtime:** FastAPI 0.162.5 + Starlette 1.10.0 + SQLAlchemy 2.0.44 + SQLite (`Arogya.db`).
- **Active Routers Registered in `app/main.py`:**
  - `GET /api/v1/health`: System health and SQLite database connectivity status.
  - `POST /api/v1/patients`: Patient registration with duplicate ID prevention.
  - `GET /api/v1/patients`: Paginated patient cohort listing.
  - `GET /api/v1/patients/{patient_id}`: Comprehensive patient details with allergies and history.
  - `GET /api/v1/patients/{patient_id}/history`: Chronological encounter timeline with vitals.
  - `POST /api/v1/encounters`: Outpatient encounter creation.
  - `GET /api/v1/encounters/{encounter_id}`: Encounter retrieval with vital measurements.
  - `POST /api/v1/encounters/{encounter_id}/vitals`: Vital signs recording.
  - `POST /api/v1/medications`: Medication catalogue registration.
  - `GET /api/v1/medications`: Medication catalogue listing.
  - `POST /api/v1/patients/{patient_id}/medications`: Patient medication assignment.
  - `GET /api/v1/patients/{patient_id}/medications`: Active and historical patient medications.
  - `POST /api/v1/patients/{patient_id}/medication-safety-check`: Deterministic pharmacology audit.
  - `GET /api/v1/patients/{patient_id}/clinical-context`: Unified clinical context aggregation.
  - `POST /api/v1/clinical-notes/generate`: Evidence-grounded SOAP draft generation.
  - `GET /api/v1/clinical-notes/{note_id}`: SOAP note retrieval.
  - `PATCH /api/v1/clinical-notes/{note_id}/review`: Physician review, editing, and sign-off.
- **Database Status (`Arogya.db`):**
  - Verified read-only query confirms 7 tables: `patients` (4 rows), `allergies` (4 rows), `encounters` (4 rows), `medical_histories` (5 rows), `vital_signs` (4 rows), `medications` (1 row), `patient_medications` (1 row).
  - Seeded synthetic patients: `SYN-PAT-001` (Ramesh Kumar), `SYN-PAT-002` (Sunita Devi), `SYN-PAT-003` (David D'Souza), `PAT-20261112-0D0CC7` (Dev Demo Patient).

---

## 3. Comprehensive Feature-to-Endpoint Integration Matrix

Each of the 13 identified frontend features has been audited and classified:

| Feature ID | Category | Feature Name | Frontend Location | User Action | Backend Endpoint | Classification | Gap / Action Required |
| :---: | :---: | :--- | :--- | :--- | :--- | :---: | :--- |
| **FEAT-001** | SYSTEM | Backend Health & Connectivity | `src/lib/api-client.ts`, `SettingsPage` | App startup / settings check | `GET /api/v1/health` | **CONNECTED_AND_WORKING** | Operational. Wire into global AppShell status pill. |
| **FEAT-002** | PATIENT | Patient Directory Listing | `PatientsPage` | View / search patient cohort | `GET /api/v1/patients` | **CONNECTED_BUT_BROKEN** | Endpoint works; frontend currently invokes local mock `getPatients()`. Wire to `apiClient.getPatients()`. |
| **FEAT-003** | PATIENT | New Patient Registration | `PatientsPage` (Add Modal) | Submit registration form | `POST /api/v1/patients` | **FRONTEND_ONLY** | Endpoint exists; `apiClient` lacks `createPatient`; UI appends to in-memory array. Wire to backend. |
| **FEAT-004** | PATIENT | Patient Profile & History | `PatientProfilePage` | View EHR, allergies, vitals | `GET /api/v1/patients/{id}/clinical-context` | **FRONTEND_ONLY** | Context aggregator endpoint is fully tested; UI calls mock `getPatientById()`. Wire to backend. |
| **FEAT-005** | CONSULT | Consultations Queue / List | `ConsultationsPage` | View OPD consultation sessions | `GET /api/v1/clinical-notes` | **MOCK_DATA_OR_PLACEHOLDER** | Backend lacks `GET /clinical-notes` list endpoint. Implement endpoint and wire to page. |
| **FEAT-006** | CONSULT | Multilingual Note Generation | `ConsultationWorkspacePage` | Click 'Generate Note' | `POST /api/v1/clinical-notes/generate` | **CONNECTED_BUT_BROKEN** | Endpoint fully functional; `apiClient` has field mismatches; UI runs dummy `setTimeout`. Align contracts and wire. |
| **FEAT-007** | CLINICAL | SOAP Display & Evidence | `ConsultationWorkspacePage` | View structured findings & banner | `POST /generate` & `GET /{note_id}` | **MOCK_DATA_OR_PLACEHOLDER** | Backend produces full extraction metadata & banners; UI displays static mock. Wire to backend response. |
| **FEAT-008** | CLINICAL | Physician Review & Sign-off | `ConsultationWorkspacePage` | Approve/amend SOAP note | `PATCH /clinical-notes/{id}/review` | **CONNECTED_BUT_BROKEN** | Endpoint works; `apiClient` uses invalid action strings (`"approve"`); UI only updates React state. Align enum and wire. |
| **FEAT-009** | SAFETY | Prescription Safety Check | `MedicationSafetyPage` | Run drug-allergy / DDI check | `POST /{id}/medication-safety-check` | **FRONTEND_ONLY** | Pharmacology engine is 100% verified; UI renders static mock alerts. Connect interactive safety checker form. |
| **FEAT-010** | REPORTS | Document Upload & Extraction | `ReportsPage` | Drop PDF/image to extract | `POST /api/v1/reports/upload` | **NOT_IMPLEMENTED** | No backend document upload endpoint exists; UI runs fake progress timer. Implement lightweight compliant endpoint. |
| **FEAT-011** | DASHBOARD| OPD Metrics Aggregation | `DashboardPage` | View OPD stats & alerts | `GET /api/v1/dashboard/summary` | **MOCK_DATA_OR_PLACEHOLDER** | Backend lacks aggregation endpoint; UI imports static data. Implement live summary endpoint. |
| **FEAT-012** | VISUAL | Workflow Pipeline Visualizer | `WorkflowVisualizerPage` | Explore architecture diagram | N/A (Client Presentation) | **CONNECTED_AND_WORKING** | Presentation architecture walkthrough; operates as designed. |
| **FEAT-013** | AUTH | Clinician Demo Session | `src/lib/auth.tsx` | Switch demonstration doctor | N/A (Client Demo State) | **MOCK_DATA_OR_PLACEHOLDER** | Client-side session per Phase G CORS design. Add clear UI labeling as demonstration profile. |

---

## 4. Contract Alignment & Discrepancy Breakdown

### Discrepancy 1: SOAP Generation Request Field Names
- **Problem:** `src/lib/api-client.ts` defines:
  ```typescript
  export interface BackendSOAPGenerateRequest {
    consultation_text: string;
    language_code?: string;
    patient_identifier?: string;
    encounter_identifier?: string;
  }
  ```
- **Backend Schema (`app/schemas/clinical_note.py`):**
  ```python
  class SOAPGenerateRequest(BaseModel):
      consultation_text: str
      patient_id: Optional[str] = None
      encounter_id: Optional[str] = None
      language_code: str = "en"
  ```
- **Consequence:** Requests passing `patient_identifier` had their patient context silently ignored by the backend because Pydantic dropped extra unrecognized fields.
- **Resolution (Phase H1):** Support both `patient_id` and `patient_identifier` via Pydantic validation alias in backend, and standardize `api-client.ts` to send `patient_id` and `encounter_id`.

### Discrepancy 2: Note Review Action Enum Values
- **Problem:** `src/lib/api-client.ts` declares:
  ```typescript
  action: "approve" | "reject" | "amend";
  ```
- **Backend Schema (`app/schemas/clinical_note.py`):**
  ```python
  class ClinicalNoteStatus(str, Enum):
      DRAFT = "draft"
      REVIEWED_WITH_EDITS = "reviewed_with_edits"
      APPROVED = "approved"
      REJECTED = "rejected"
  ```
- **Consequence:** Any review call sent by `api-client.ts` resulted in HTTP 400 Bad Request (`Invalid review action 'approve'`).
- **Resolution (Phase H1):** Standardize `api-client.ts` to send `"approved" | "reviewed_with_edits" | "rejected"`, while adding tolerant alias normalization in `backend/app/schemas/clinical_note.py` to accept `"approve"` and `"amend"` gracefully.

### Discrepancy 3: Missing Patient ID Alignment Between Mock & DB
- **Problem:** Frontend mock data uses MRNs like `"AM-94021"`, whereas SQLite database uses `"SYN-PAT-001"`.
- **Resolution (Phase H1):** When fetching patients, the frontend will list live database patients (`SYN-PAT-001`, `SYN-PAT-002`, `SYN-PAT-003`), while retaining mock patients only as a secondary fallback if the backend is unreachable.

---

## 5. Implementation Roadmap (Phases H1 to H6)

```
[Phase H0: Audit & Matrix]  <--- COMPLETED IN THIS TURN
         │
         ▼
[Phase H1: Contract Alignment]
   - Update src/lib/api-client.ts (field names, action enums, response types)
   - Add tolerant validation aliases in backend schemas
   - Add createPatient, getClinicalNotes, getDashboardMetrics to api-client.ts
         │
         ▼
[Phase H2: Missing Backend Endpoints]
   - Implement GET /api/v1/clinical-notes (paginated notes queue)
   - Implement GET /api/v1/dashboard/summary (live OPD metrics)
   - Implement POST /api/v1/reports/upload (lightweight file intake & biomarker extraction)
   - Add unit and integration tests (target: 216 -> ~230 passing tests)
         │
         ▼
[Phase H3: Complete Frontend Page Integration]
   - Wire PatientsPage & PatientProfilePage to real backend
   - Wire ConsultationWorkspacePage (LISTEN audio/transcript, generate SOAP, review/approve)
   - Wire MedicationSafetyPage to real safety check endpoint
   - Wire ReportsPage upload modal to real backend endpoint
   - Wire DashboardPage to live summary metrics
         │
         ▼
[Phase H4: Clinical Safety Verification]
   - Verify negation and uncertainty preservation end-to-end
   - Verify DETERMINISTIC_ONLY and MODEL_ASSISTED warning banners render in UI
   - Verify DRAFT status invariant is enforced until explicit physician sign-off
         │
         ▼
[Phase H5: End-to-End Integration Testing]
   - Author backend/tests/test_full_integration_e2e.py
   - Test full flow: Register Patient -> Create Encounter -> Generate SOAP -> Review Note -> Safety Check
         │
         ▼
[Phase H6: Final Verification & Walkthrough]
   - Run full backend test suite
   - Request npm install approval and execute frontend typecheck/build checks
   - Produce final integration report and matrix
```

---

## 6. Audit Sign-Off & Next Steps

Phase H0 audit is **COMPLETE**. All 13 features have been inventoried, classified, and mapped to backend endpoints in [research/PHASE_H0_INTEGRATION_MATRIX.json](file:///c:/Users/Atharv%20mahesha%20gowda/Desktop/Projects/MedSync%20AI/research/PHASE_H0_INTEGRATION_MATRIX.json).

**Autonomous Coordinator is PAUSED.** Awaiting user authorization to proceed to **Phase H1: Backend–Frontend Contract Alignment**.

