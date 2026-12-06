import os
from typing import Optional

from app.core.config import Settings, settings as default_settings
from app.services.adapters.base import ClinicalNoteAdapter
from app.services.adapters.gemini_adapter import (
    GeminiConfigurationError,
    GeminiSOAPAdapter,
    LLMAdapterNotImplementedError,
)
from app.services.adapters.mock_adapter import DeterministicMockSOAPAdapter
from app.services.adapters.local_hybrid_adapter import LocalHybridExtractionAdapter


def get_clinical_note_adapter(
    settings: Optional[Settings] = None,
) -> ClinicalNoteAdapter:
    """Factory creating the appropriate ClinicalNoteAdapter based on configuration.

    Requirements:
    1. 'mock' provider returns DeterministicMockSOAPAdapter (default behavior).
    2. 'local_hybrid' provider returns LocalHybridExtractionAdapter (multilingual research hybrid).
    3. 'gemini' provider returns GeminiSOAPAdapter if configured with API key.
       If key is missing, raises GeminiConfigurationError explaining how to configure.
    4. Other real providers ('openai', 'generic_http') raise LLMAdapterNotImplementedError.
    5. Never silently fall back to mock when a real provider was explicitly configured.
    6. Offline and deterministic by default.
    """
    active_settings = settings or default_settings
    provider = active_settings.LLM_PROVIDER.strip().lower()

    if provider == "mock":
        return DeterministicMockSOAPAdapter()

    if provider == "local_hybrid":
        return LocalHybridExtractionAdapter(
            ollama_base_url=active_settings.LLM_BASE_URL or "http://127.0.0.1:11434",
            default_model=active_settings.LLM_MODEL or "llama3.2:latest",
            timeout_seconds=int(active_settings.LLM_TIMEOUT_SECONDS),
            fallback_to_deterministic=active_settings.ALLOW_DETERMINISTIC_FALLBACK,
        )

    if provider == "gemini":
        api_key = None
        if hasattr(active_settings, "get_gemini_api_key"):
            api_key = active_settings.get_gemini_api_key()
        elif getattr(active_settings, "GEMINI_API_KEY", None):
            api_key = active_settings.GEMINI_API_KEY.get_secret_value()
        elif getattr(active_settings, "LLM_API_KEY", None):
            api_key = active_settings.LLM_API_KEY.get_secret_value()

        if not api_key:
            api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("LLM_API_KEY")

        if not api_key or not api_key.strip():
            raise GeminiConfigurationError(
                f"LLM adapter for provider '{provider}' is not yet implemented without an API key. "
                "GEMINI_API_KEY is not configured. Set the GEMINI_API_KEY environment variable "
                "(or LLM_API_KEY) or switch to LLM_PROVIDER='mock' for offline development."
            )

        return GeminiSOAPAdapter(settings=active_settings)

    if provider in ("openai", "generic_http"):
        raise LLMAdapterNotImplementedError(
            f"LLM adapter for provider '{provider}' is not yet implemented in Phase 5C.1. "
            "Real HTTP adapter integration will be enabled in Phase 5C.2. "
            "To use offline deterministic generation, set LLM_PROVIDER='mock'."
        )

    raise ValueError(f"Unknown LLM provider '{provider}'.")
