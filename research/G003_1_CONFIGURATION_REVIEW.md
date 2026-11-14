# Configuration Review: LLM Fallback Naming & Audit Traceability (Finding G-003.1)

**Date:** 2026-11-14T04:15:00+05:30  
**Phase:** Phase G Remediation Review (Read-Only)  
**Status:** Review Complete — Pending User Approval of Remediation Plan  
**Target Files Analyzed:**
- `backend/app/core/config.py`
- `backend/app/services/adapters/factory.py`
- `backend/app/services/adapters/local_hybrid_adapter.py`
- `backend/tests/test_fallback_configuration.py`
- `.env` & `.env.example`
- `research/PHASE_G_FINDINGS.json`
- `research/PHASE_G_FINAL_READINESS_REPORT.md`
- `research/AUTONOMOUS_PROGRESS.md` & `research/AUTONOMOUS_PROGRESS.json`

---

## 1. Executive Summary

This review investigates the naming, semantics, and backward compatibility of the fallback configuration setting currently designated as `LLM_FALLBACK_TO_MOCK`, and re-establishes strict audit traceability for Phase G findings **G-004** and **G-005**.

### Key Findings
1. **Semantic Misnomer Confirmed:** The setting `LLM_FALLBACK_TO_MOCK` does **NOT** switch the application to the mock adapter (`DeterministicMockSOAPAdapter`). Instead, it permits `LocalHybridExtractionAdapter` to retain deterministic pre-parser extractions (`EnhancedDeterministicPreParser`) when local Ollama inference fails, tagging the note as `DETERMINISTIC_ONLY`. Calling this flag `LLM_FALLBACK_TO_MOCK` is fundamentally misleading to system administrators and clinical operators.
2. **Renaming Recommendation:** The setting should be renamed to `ALLOW_DETERMINISTIC_FALLBACK` to accurately describe its actual clinical and technical behavior.
3. **Backward Compatibility:** `LLM_FALLBACK_TO_MOCK` must be retained as an explicitly documented, deprecated alias that logs an operational deprecation warning while allowing legacy configuration deployments to function identically.
4. **Precedence and Conflict Resolution:** Contradictory settings (e.g. `ALLOW_DETERMINISTIC_FALLBACK=False` alongside legacy `LLM_FALLBACK_TO_MOCK=True`) must **fail-closed** at startup with an explicit `ValueError`, upholding medical software safety invariants against conflicting safety directives.
5. **Phase G Findings Traceability Restored:** The canonical definitions of **G-004** (Starlette Deprecation Warnings in Test Suite) and **G-005** (Local Ollama Cold-Start Latency) in `PHASE_G_FINDINGS.json` were inadvertently mislabeled in the coordinator's conversational wrap-up text as hypothetical items ("Model Identifier Configuration Visibility" and "Clinical Note Status Display Consistency"). The canonical tracking documents (`PHASE_G_FINDINGS.json`, `PHASE_G_FINAL_READINESS_REPORT.md`, `AUTONOMOUS_PROGRESS.json`) have maintained the authoritative findings without corruption.

---

## 2. Complete Inventory of `LLM_FALLBACK_TO_MOCK` Usages

An exhaustive search across the repository identified all occurrences of `LLM_FALLBACK_TO_MOCK`:

| File Path | Line(s) | Context / Role |
| :--- | :--- | :--- |
| `backend/app/core/config.py` | 61–72 | Field declaration on `Settings` BaseSettings model. |
| `backend/app/services/adapters/factory.py` | 38 | Passed as `fallback_to_deterministic=active_settings.LLM_FALLBACK_TO_MOCK` into `LocalHybridExtractionAdapter`. |
| `backend/tests/test_fallback_configuration.py` | 8, 9, 45, 61, 170, 182 | Test docstrings and test assertions verifying fallback enabled/disabled states. |
| `.env` | N/A | Not declared (file contains only `PROJECT_NAME`, `ENVIRONMENT`, `DATABASE_URL`). |
| `.env.example` | N/A | Not declared (file contains only template keys). |
| `research/G003_REMEDIATION_REPORT.md` | Multiple | Documenting Finding G-003 remediation. |
| `research/G003_TEST_RESULTS.json` | 38 | Test case description. |
| `research/AUTONOMOUS_DECISIONS.md` | 154, 156 | Decision 013 log entry. |
| `research/AUTONOMOUS_PROGRESS.md` | 73, 75 | Remediation summary entry. |
| `research/PHASE_G_FINAL_READINESS_REPORT.md` | 50, 179 | Initial Phase G audit finding. |
| `research/PHASE_G_FINDINGS.json` | 51, 52, 57 | Finding G-003 definition. |
| `research/PHASE_G_REMEDIATION_PLAN.md` | 31, 35 | Remediation plan draft. |

---

## 3. Technical Proof: Mock Provider vs. Deterministic-Only Fallback

### Execution Flow Inspection
When a clinical note is requested via `SOAPNoteService.generate_draft` with `LLM_PROVIDER="local_hybrid"`:
1. `get_clinical_note_adapter` evaluates `provider == "local_hybrid"`:
   ```python
   return LocalHybridExtractionAdapter(
       ollama_base_url=active_settings.LLM_BASE_URL or "http://127.0.0.1:11434",
       default_model=active_settings.LLM_MODEL or "llama3.2:latest",
       timeout_seconds=int(active_settings.LLM_TIMEOUT_SECONDS),
       fallback_to_deterministic=active_settings.LLM_FALLBACK_TO_MOCK,
   )
   ```
2. In `LocalHybridExtractionAdapter.generate_soap_note`:
   - Step 1: Pre-parser runs deterministically (`EnhancedDeterministicPreParser`).
   - Step 2: Ollama LLM query executes.
   - Step 3: If Ollama times out, port is refused, or returns malformed JSON:
     `model_inference_succeeded = False`
   - Step 4: Fallback evaluation:
     - If `self.fallback_to_deterministic is False`:
       Raises explicit `RuntimeError("Model inference failed under LocalHybridExtractionAdapter and deterministic fallback is disabled...")`.
     - If `self.fallback_to_deterministic is True`:
       Retains deterministic pre-parser claims, attaches `ExtractionMetadata(execution_status=DETERMINISTIC_ONLY, fallback_reason=..., review_required=True)`.

### Direct Evidence
- At **no point** is `DeterministicMockSOAPAdapter` instantiated or invoked during local hybrid execution.
- The output note is populated exclusively from the deterministic regex/lexicon pre-parser, preserving actual patient symptom extractions from the transcript, unlike the mock adapter which returns static mock fixtures.
- `note.extraction_metadata.execution_status` is explicitly set to `ExtractionExecutionStatus.DETERMINISTIC_ONLY`, **not** `ExtractionExecutionStatus.MOCK`.
- Therefore, naming this flag `LLM_FALLBACK_TO_MOCK` represents an architectural contradiction: it promises a fallback to Mock, while implementing a clinically superior fallback to deterministic extraction.

---

## 4. Renaming Proposal: `ALLOW_DETERMINISTIC_FALLBACK`

### Proposed Primary Setting
```python
    ALLOW_DETERMINISTIC_FALLBACK: bool = Field(
        default=True,
        description=(
            "When True (default), if local model inference fails or times out in LocalHybridExtractionAdapter, "
            "the adapter safely retains deterministic pre-parser claims (tagged as DETERMINISTIC_ONLY with review_required=True). "
            "When False (fail-closed strict mode), raises an explicit RuntimeError on model inference failure. "
            "Note: The adapter factory never silently substitutes DeterministicMockSOAPAdapter when a real or hybrid provider is configured."
        ),
    )
```

---

## 5. Backward Compatibility & Deprecation Strategy

To guarantee that existing deployment scripts, environment configurations, and external harnesses continue working without breakage:

1. **Deprecated Alias Acceptance:** Support `LLM_FALLBACK_TO_MOCK` via a Pydantic `model_validator(mode="before")`.
2. **Deprecation Logging:** Emit a standard library `logging.warning` or `warnings.warn(DeprecationWarning)` whenever `LLM_FALLBACK_TO_MOCK` is supplied in the environment or configuration dictionary.
3. **Property Accessor on Settings:** Provide a property on `Settings` so that legacy code accessing `settings.LLM_FALLBACK_TO_MOCK` continues to return `self.ALLOW_DETERMINISTIC_FALLBACK`:
   ```python
   @property
   def LLM_FALLBACK_TO_MOCK(self) -> bool:
       """Deprecated alias for ALLOW_DETERMINISTIC_FALLBACK."""
       return self.ALLOW_DETERMINISTIC_FALLBACK
   ```

---

## 6. Environment Variable Precedence & Conflict Matrix

In outpatient clinical AI deployments, contradictory configuration must never be silently resolved. A clear precedence and conflict policy is defined below:

| `ALLOW_DETERMINISTIC_FALLBACK` Env Value | `LLM_FALLBACK_TO_MOCK` Env Value | Effective Value | Behavioral Outcome | Rationale |
| :---: | :---: | :---: | :--- | :--- |
| *Not set* | *Not set* | `True` | Default resilience mode (deterministic fallback enabled). | Clean standard default. |
| `True` | *Not set* | `True` | Modern configuration respected. | Standard modern usage. |
| `False` | *Not set* | `False` | Modern strict fail-closed mode enabled. | Standard modern usage. |
| *Not set* | `True` | `True` | Legacy key respected; emit `DeprecationWarning`. | 100% backward compatibility. |
| *Not set* | `False` | `False` | Legacy strict key respected; emit `DeprecationWarning`. | 100% backward compatibility. |
| `True` | `True` | `True` | Redundant agreement; emit `DeprecationWarning` for legacy key. | Harmonious configuration. |
| `False` | `False` | `False` | Redundant agreement; emit `DeprecationWarning` for legacy key. | Harmonious configuration. |
| **`True`** | **`False`** | **ERROR** | **Raise `ValueError` at application initialization.** | **Fatal conflict:** Operator specified contradictory fallback directives. Fail-closed. |
| **`False`** | **`True`** | **ERROR** | **Raise `ValueError` at application initialization.** | **Fatal conflict:** Operator specified contradictory fallback directives. Fail-closed. |

### Medical Software Safety Justification
Silent precedence (e.g. silently favoring modern over legacy) could lead to clinical misconfiguration: an administrator might set `LLM_FALLBACK_TO_MOCK=False` expecting strict fail-closed behavior, unaware that a legacy container default had set `ALLOW_DETERMINISTIC_FALLBACK=True`. In healthcare safety-critical software, ambiguous safety boundaries must abort startup immediately.

---

## 7. Audit Traceability: Phase G Findings G-004 and G-005

### Discrepancy Identified
In Turn 10's coordinator wrap-up message, the remaining Phase G findings were summarized as:
- *FINDING-G-004 (Low): Model Identifier Configuration Visibility & Fallback*
- *FINDING-G-005 (Info): Clinical Note Status Display Consistency*

### Canonical Baseline Verification
Inspection of the canonical audit files generated during Phase G establishes the true identities of these findings:

| Finding ID | Canonical Definition (`PHASE_G_FINDINGS.json` & `PHASE_G_FINAL_READINESS_REPORT.md`) | Conversational Wrap-Up Text (Turn 10) | Root Cause Analysis |
| :---: | :--- | :--- | :--- |
| **FINDING-G-004** | **Severity: LOW**<br>**Category: TEST_INFRASTRUCTURE**<br>Title: `Starlette / FastAPI Deprecation Warnings in Automated Test Suite`<br>Evidence: 2 `StarletteDeprecationWarning` instances (`httpx2` client recommendation and `HTTP_422_UNPROCESSABLE_ENTITY` in `test_clinical_notes.py`). | *"Model Identifier Configuration Visibility & Fallback"* | Conversational agent hallucination during final text output. The agent summarized a potential feature idea rather than transcribing the exact key from `PHASE_G_FINDINGS.json`. |
| **FINDING-G-005** | **Severity: INFORMATIONAL**<br>**Category: DEMONSTRATION_OPERATIONS**<br>Title: `Local Ollama Cold-Start Latency Requires Pre-Warming for Smooth Demonstrations`<br>Evidence: 10–15s initial cold-start GPU/CPU memory allocation latency on `llama3.2:latest` / `sarvam-1:research`. | *"Clinical Note Status Display Consistency"* | Conversational agent hallucination during final text output. |

### Verification of Audit Artifacts
- `research/PHASE_G_FINDINGS.json` lines 60–84: Contains the exact, untampered definitions for G-004 and G-005.
- `research/PHASE_G_FINAL_READINESS_REPORT.md` lines 180–181: Contains the exact, untampered table rows for G-004 and G-005.
- `research/AUTONOMOUS_PROGRESS.json`: Authoritative tracker correctly references findings by ID.

### Correction & Traceability Enforcement
1. The conversational wrap-up text was erroneous; the canonical source of truth remains `research/PHASE_G_FINDINGS.json`.
2. All subsequent reports, trackers, and coordinator summaries must strictly quote the canonical titles from `PHASE_G_FINDINGS.json`.
3. Finding G-004 is **Starlette Deprecation Warnings in Test Suite**.
4. Finding G-005 is **Local Ollama Cold-Start Latency & Pre-Warming**.

