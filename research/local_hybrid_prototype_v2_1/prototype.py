"""
Local Hybrid Clinical Extraction Prototype V2.1 (Phase L2.1.4).
Integrates EnhancedDeterministicPreParser, OllamaAdapter, and ReconciliationEngine
with strict fail-closed clinical safety invariants, Indic combining mark preservation,
1-to-1 character length mapping, and targeted self-correction.
"""

import time
import traceback
from typing import Optional, Dict, Any

from research.local_hybrid_prototype_v2_1.schemas import (
    HybridExtractionResult,
    LLMResponse,
)
from research.local_hybrid_prototype_v2_1.enhanced_preparser import EnhancedDeterministicPreParser
from research.local_hybrid_prototype_v2_1.ollama_adapter import OllamaAdapter
from research.local_hybrid_prototype_v2_1.reconciliation import ReconciliationEngine


class LocalHybridClinicalExtractorV2_1:
    def __init__(
        self,
        ollama_base_url: str = "http://127.0.0.1:11434",
        default_model: str = "llama3.2:latest",
        timeout_seconds: int = 60,
    ):
        self.preparser = EnhancedDeterministicPreParser()
        self.ollama = OllamaAdapter(
            base_url=ollama_base_url,
            default_model=default_model,
            timeout_seconds=timeout_seconds,
        )
        self.reconciler = ReconciliationEngine()
        self.default_model = default_model

    def extract(
        self,
        raw_transcript: str,
        case_id: str = "SYN-001",
        model_name: Optional[str] = None,
        use_json_format: bool = True,
    ) -> HybridExtractionResult:
        target_model = model_name or self.default_model
        t0 = time.perf_counter()

        # Fail-closed guard for empty/whitespace transcript
        if not raw_transcript or not raw_transcript.strip():
            return HybridExtractionResult(
                case_id=case_id,
                raw_transcript=raw_transcript or "",
                model_name=target_model,
                review_required=True,
                review_reasons=["Empty or whitespace consultation transcript"],
                is_safe=False,
                failure_mode="EMPTY_TRANSCRIPT",
            )

        # Step 1: Run Enhanced Deterministic PreParser
        t_prep_start = time.perf_counter()
        try:
            prep_result = self.preparser.parse(raw_transcript)
        except Exception as e:
            return HybridExtractionResult(
                case_id=case_id,
                raw_transcript=raw_transcript,
                model_name=target_model,
                review_required=True,
                review_reasons=[f"Deterministic PreParser failure: {str(e)}"],
                is_safe=False,
                failure_mode="PREPARSER_EXCEPTION",
            )
        t_prep_end = time.perf_counter()
        preparser_latency_ms = (t_prep_end - t_prep_start) * 1000.0

        # Step 2: Query Local LLM via Ollama
        llm_response: LLMResponse = self.ollama.query(
            transcript=raw_transcript,
            model=target_model,
            use_json_format=use_json_format,
        )
        llm_latency_ms = llm_response.latency_ms

        # Step 3: Run Reconciliation Engine (with fail-closed protection)
        t_rec_start = time.perf_counter()
        (
            reconciled_claims,
            active_patient_symptoms,
            isolated_claims,
            hallucinations,
            disagreements,
            rec_review_required,
            rec_review_reasons,
        ) = self.reconciler.reconcile(
            raw_transcript=raw_transcript,
            deterministic_claims=prep_result.claims,
            llm_candidates=llm_response.parsed_candidates,
        )
        t_rec_end = time.perf_counter()
        reconciliation_latency_ms = (t_rec_end - t_rec_start) * 1000.0
        total_latency_ms = (time.perf_counter() - t0) * 1000.0

        overall_review_required = (
            prep_result.review_required
            or rec_review_required
            or (not llm_response.is_valid_json and bool(llm_response.parse_error))
        )
        all_reasons = list(rec_review_reasons)
        if prep_result.review_reason and prep_result.review_reason not in all_reasons:
            all_reasons.append(f"PreParser flag: {prep_result.review_reason}")
        if not llm_response.is_valid_json and llm_response.parse_error:
            all_reasons.append(f"LLM format issue: {llm_response.parse_error}")

        failure_mode = None
        if not llm_response.is_valid_json and llm_response.parse_error:
            failure_mode = f"LLM_ERROR: {llm_response.parse_error}"

        return HybridExtractionResult(
            case_id=case_id,
            raw_transcript=raw_transcript,
            model_name=target_model,
            deterministic_claims=[c.to_dict() for c in prep_result.claims],
            llm_candidates=[c.to_dict() for c in llm_response.parsed_candidates],
            reconciled_claims=reconciled_claims,
            active_patient_symptoms=active_patient_symptoms,
            isolated_claims=isolated_claims,
            hallucinations_detected=hallucinations,
            disagreements=disagreements,
            review_required=overall_review_required,
            review_reasons=all_reasons,
            total_latency_ms=total_latency_ms,
            preparser_latency_ms=preparser_latency_ms,
            llm_latency_ms=llm_latency_ms,
            reconciliation_latency_ms=reconciliation_latency_ms,
            is_safe=not bool(failure_mode),
            failure_mode=failure_mode,
            metadata={
                "llm_is_valid_json": llm_response.is_valid_json,
                "preparser_claims_count": len(prep_result.claims),
                "llm_candidates_count": len(llm_response.parsed_candidates),
                "reconciled_claims_count": len(reconciled_claims),
                "active_symptoms_count": len(active_patient_symptoms),
                "isolated_claims_count": len(isolated_claims),
                "hallucinations_count": len(hallucinations),
                "disagreements_count": len(disagreements),
            },
        )
