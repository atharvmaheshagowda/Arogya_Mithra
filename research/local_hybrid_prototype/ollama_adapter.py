"""
Ollama Adapter for Local Hybrid Clinical Extraction Prototype (Phase L2.1).
Connects to local Ollama (http://127.0.0.1:11434) to query local LLMs sequentially.
Extracts candidate clinical symptoms with verbatim evidence quotes and metadata.
"""

import json
import re
import time
import urllib.request
import urllib.error
from typing import List, Dict, Any, Optional

from research.local_hybrid_prototype.schemas import (
    LLMCandidateClaim,
    LLMResponse,
    Polarity,
    Temporality,
    AttributionTarget,
)


EXTRACTION_PROMPT_TEMPLATE = """You are a clinical information extraction assistant for outpatient consultations.
Extract all clinical symptoms mentioned in the patient consultation transcript below.

For each symptom, extract:
- "concept": standardized English symptom name (e.g. "fever", "headache", "cough", "chest pain", "vomiting", "joint pain", "dizziness")
- "verbatim_quote": the exact phrase copied word-for-word from the transcript
- "polarity": "PRESENT" if experienced, "ABSENT" if denied/absent, "UNCERTAIN" if doubtful or suspected
- "temporality": "CURRENT" if ongoing/active, "HISTORICAL" if in the past or resolved
- "duration": duration string if mentioned (e.g. "3 days"), else null
- "attribution": "PATIENT" if the patient has it, or the relation ("FATHER", "MOTHER", "SPOUSE", "CHILD", "OTHER")

Respond ONLY with a valid JSON object in this exact format:
{{
  "symptoms": [
    {{
      "concept": "fever",
      "verbatim_quote": "exact quote from transcript",
      "polarity": "PRESENT",
      "temporality": "CURRENT",
      "duration": "3 days",
      "attribution": "PATIENT"
    }}
  ]
}}

Transcript:
\"\"\"
{transcript}
\"\"\"
"""


class OllamaAdapter:
    def __init__(
        self,
        base_url: str = "http://127.0.0.1:11434",
        default_model: str = "llama3.2:latest",
        timeout_seconds: int = 60,
    ):
        self.base_url = base_url.rstrip("/")
        self.default_model = default_model
        self.timeout_seconds = timeout_seconds

    def query(
        self,
        transcript: str,
        model: Optional[str] = None,
        use_json_format: bool = True,
    ) -> LLMResponse:
        target_model = model or self.default_model
        prompt = EXTRACTION_PROMPT_TEMPLATE.format(transcript=transcript)

        payload: Dict[str, Any] = {
            "model": target_model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.0,
                "num_predict": 512,
            },
        }

        # Sarvam-1 is a base model; Ollama format=json can sometimes cause timeouts or infinite loops
        # with models not trained on JSON grammar. If model is sarvam-1, we may omit format=json.
        if use_json_format and "sarvam" not in target_model.lower():
            payload["format"] = "json"

        req = urllib.request.Request(
            f"{self.base_url}/api/generate",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        start_time = time.perf_counter()
        raw_text = ""
        try:
            with urllib.request.urlopen(req, timeout=self.timeout_seconds) as response:
                res_data = json.loads(response.read().decode("utf-8"))
                raw_text = res_data.get("response", "")
        except Exception as e:
            elapsed_ms = (time.perf_counter() - start_time) * 1000.0
            return LLMResponse(
                model_name=target_model,
                raw_text=raw_text,
                parsed_candidates=[],
                latency_ms=elapsed_ms,
                is_valid_json=False,
                parse_error=str(e),
            )

        elapsed_ms = (time.perf_counter() - start_time) * 1000.0
        parsed_candidates, is_valid_json, parse_err = self._parse_llm_output(raw_text)

        return LLMResponse(
            model_name=target_model,
            raw_text=raw_text,
            parsed_candidates=parsed_candidates,
            latency_ms=elapsed_ms,
            is_valid_json=is_valid_json,
            parse_error=parse_err,
        )

    def _parse_llm_output(self, raw_text: str) -> tuple[List[LLMCandidateClaim], bool, Optional[str]]:
        candidates: List[LLMCandidateClaim] = []
        is_valid_json = False
        parse_err = None

        cleaned_text = raw_text.strip()
        # Remove markdown fences if present
        if cleaned_text.startswith("```json"):
            cleaned_text = cleaned_text[7:]
        elif cleaned_text.startswith("```"):
            cleaned_text = cleaned_text[3:]
        if cleaned_text.endswith("```"):
            cleaned_text = cleaned_text[:-3]
        cleaned_text = cleaned_text.strip()

        # Try direct JSON parsing
        try:
            data = json.loads(cleaned_text)
            is_valid_json = True
            symptoms = []
            if isinstance(data, dict):
                symptoms = data.get("symptoms", [])
                if not symptoms and "concepts" in data:
                    symptoms = data.get("concepts", [])
            elif isinstance(data, list):
                symptoms = data

            for item in symptoms:
                if isinstance(item, dict):
                    candidate = self._dict_to_candidate(item)
                    if candidate:
                        candidates.append(candidate)
            return candidates, is_valid_json, None
        except Exception as err:
            parse_err = f"JSON parse failed: {err}"

        # Fallback: regex search for JSON block
        json_match = re.search(r"\{[\s\S]*\}", raw_text)
        if json_match:
            try:
                data = json.loads(json_match.group(0))
                symptoms = data.get("symptoms", []) if isinstance(data, dict) else []
                for item in symptoms:
                    if isinstance(item, dict):
                        candidate = self._dict_to_candidate(item)
                        if candidate:
                            candidates.append(candidate)
                return candidates, True, None
            except Exception:
                pass

        # Fallback for base completion models (like Sarvam-1) that output free text lines
        # e.g., "Symptom: fever, Quote: fever since yesterday, Polarity: PRESENT"
        line_candidates = self._fallback_text_extraction(raw_text)
        if line_candidates:
            return line_candidates, False, "Extracted via text fallback (non-JSON)"

        return [], False, parse_err

    def _dict_to_candidate(self, item: Dict[str, Any]) -> Optional[LLMCandidateClaim]:
        concept = str(item.get("concept") or item.get("symptom") or "").strip().lower()
        if not concept:
            return None

        verbatim_quote = str(item.get("verbatim_quote") or item.get("quote") or item.get("evidence") or "").strip()
        polarity_str = str(item.get("polarity", "PRESENT")).strip().upper()
        polarity = Polarity.PRESENT
        if "ABS" in polarity_str or "NEG" in polarity_str or "DEN" in polarity_str or "NO" in polarity_str:
            polarity = Polarity.ABSENT
        elif "UNC" in polarity_str or "POSS" in polarity_str or "MAY" in polarity_str or "DOUBT" in polarity_str:
            polarity = Polarity.UNCERTAIN

        temporality_str = str(item.get("temporality", "CURRENT")).strip().upper()
        temporality = Temporality.CURRENT
        if "HIST" in temporality_str or "PAST" in temporality_str or "RESOLV" in temporality_str:
            temporality = Temporality.HISTORICAL

        attr_str = str(item.get("attribution", "PATIENT")).strip().upper()
        attribution = AttributionTarget.PATIENT
        for target in AttributionTarget:
            if target.value in attr_str:
                attribution = target
                break

        duration = item.get("duration")
        if duration:
            duration = str(duration).strip()

        return LLMCandidateClaim(
            concept=concept,
            verbatim_quote=verbatim_quote,
            polarity=polarity,
            temporality=temporality,
            duration_text=duration,
            attribution_target=attribution,
            raw_response_snippet=json.dumps(item) if item else None,
        )

    def _fallback_text_extraction(self, text: str) -> List[LLMCandidateClaim]:
        """Heuristic fallback extraction for non-JSON outputs from base models."""
        candidates = []
        for line in text.splitlines():
            line = line.strip()
            if not line:
                continue
            # Look for lines mentioning symptoms
            m = re.search(r"(?:symptom|complaint|condition)[:\s]+([a-zA-Z\s]+)", line, re.IGNORECASE)
            if m:
                concept = m.group(1).strip().lower()
                pol = Polarity.ABSENT if any(w in line.lower() for w in ["absent", "no", "denies", "none"]) else Polarity.PRESENT
                candidates.append(LLMCandidateClaim(
                    concept=concept,
                    verbatim_quote="",
                    polarity=pol,
                    temporality=Temporality.CURRENT,
                    raw_response_snippet=line,
                ))
        return candidates

