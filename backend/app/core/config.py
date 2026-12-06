import warnings
from pathlib import Path
from typing import Any, List, Optional
from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

SUPPORTED_LLM_PROVIDERS = {"mock", "gemini", "openai", "generic_http", "local_hybrid"}

DEFAULT_CORS_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:8000",
    "http://127.0.0.1:8000",
]


def _parse_bool_setting(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        val = value.strip().lower()
        if val in ("true", "1", "yes", "on"):
            return True
        if val in ("false", "0", "no", "off"):
            return False
    return bool(value)

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
AUTHORITATIVE_DB_PATH = PROJECT_ROOT / "Arogya.db"


class Settings(BaseSettings):
    PROJECT_NAME: str = "Arogya Mithra"
    ENVIRONMENT: str = "development"
    DATABASE_URL: str = Field(
        default=f"sqlite:///{AUTHORITATIVE_DB_PATH.as_posix()}",
        description="Authoritative SQLite database URL anchored to project repository root",
    )
    VERSION: str = "0.1.0"
    API_V1_STR: str = "/api/v1"

    # CORS Security Settings (Remediation G-002)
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

    # Phase 5C LLM Provider Settings
    LLM_PROVIDER: str = Field(
        default="mock",
        description="LLM provider for clinical note generation ('mock', 'local_hybrid', 'gemini', 'openai', 'generic_http')",
    )
    LLM_API_KEY: Optional[SecretStr] = Field(
        default=None,
        description="Optional API key for external LLM provider (masked in logs/repr)",
    )
    GEMINI_API_KEY: Optional[SecretStr] = Field(
        default=None,
        description="Optional Gemini API key for Google Generative AI endpoints (masked in logs/repr)",
    )
    LLM_MODEL: Optional[str] = Field(
        default=None,
        description="Optional model identifier specified by deployment (not hardcoded to outdated models)",
    )
    LLM_TIMEOUT_SECONDS: float = Field(
        default=30.0,
        ge=1.0,
        le=120.0,
        description="Timeout in seconds for LLM generation requests (1.0 - 120.0)",
    )
    ALLOW_DETERMINISTIC_FALLBACK: bool = Field(
        default=True,
        description=(
            "When True (default), if local model inference fails or times out in LocalHybridExtractionAdapter, "
            "the adapter safely retains deterministic pre-parser claims (tagged as DETERMINISTIC_ONLY with review_required=True). "
            "When False (fail-closed strict mode), raises an explicit RuntimeError on model inference failure. "
            "Note: The factory will never silently substitute DeterministicMockSOAPAdapter when a real or hybrid provider is configured."
        ),
    )
    LLM_FALLBACK_TO_MOCK: Optional[bool] = Field(
        default=None,
        description="DEPRECATED: Use ALLOW_DETERMINISTIC_FALLBACK instead. Legacy alias preserved for backward compatibility.",
    )
    LLM_BASE_URL: Optional[str] = Field(
        default=None,
        description="Optional base URL for OpenAI-compatible or local inference endpoints",
    )

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def validate_cors_origins(cls, value: Any) -> List[str]:
        if isinstance(value, str):
            val_str = value.strip()
            if val_str.startswith("[") and val_str.endswith("]"):
                import json
                try:
                    parsed = json.loads(val_str)
                    if isinstance(parsed, list):
                        return [str(item).strip() for item in parsed if str(item).strip()]
                except Exception:
                    pass
            cleaned = [o.strip() for o in val_str.split(",") if o.strip()]
            return cleaned if cleaned else list(DEFAULT_CORS_ORIGINS)
        if isinstance(value, list):
            cleaned = [str(o).strip() for o in value if str(o).strip()]
            return cleaned if cleaned else list(DEFAULT_CORS_ORIGINS)
        return list(DEFAULT_CORS_ORIGINS)

    @model_validator(mode="after")
    def validate_cors_security(self) -> "Settings":
        # Disallow wildcard combined with credentials
        if "*" in self.CORS_ORIGINS and self.CORS_ALLOW_CREDENTIALS:
            raise ValueError(
                "Insecure CORS configuration: Wildcard origin ('*') cannot be combined with "
                "CORS_ALLOW_CREDENTIALS=True. Explicit origins must be configured."
            )
        # Disallow bare wildcard in production
        if self.ENVIRONMENT == "production" and "*" in self.CORS_ORIGINS:
            raise ValueError(
                "Wildcard CORS origin ('*') is strictly forbidden in production environment. "
                "Specify explicit allowed origins."
            )
        return self

    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def resolve_database_url(cls, value: str) -> str:
        if isinstance(value, str):
            if value == "sqlite:///./Arogya.db" or value.startswith("sqlite:///./"):
                rel_file = value[len("sqlite:///./") :]
                abs_path = (PROJECT_ROOT / rel_file).resolve()
                return f"sqlite:///{abs_path.as_posix()}"
        return value

    @field_validator("LLM_PROVIDER", mode="before")
    @classmethod
    def validate_llm_provider(cls, value: str) -> str:
        if isinstance(value, str):
            cleaned = value.strip().lower()
            if cleaned not in SUPPORTED_LLM_PROVIDERS:
                raise ValueError(
                    f"Unsupported LLM_PROVIDER '{value}'. "
                    f"Supported providers: {', '.join(sorted(SUPPORTED_LLM_PROVIDERS))}"
                )
            return cleaned
        return value

    @model_validator(mode="before")
    @classmethod
    def resolve_fallback_aliases_and_conflicts(cls, data: Any) -> Any:
        if isinstance(data, dict):
            modern_key = None
            legacy_key = None
            for k in list(data.keys()):
                if k.upper() == "ALLOW_DETERMINISTIC_FALLBACK":
                    modern_key = k
                elif k.upper() == "LLM_FALLBACK_TO_MOCK":
                    legacy_key = k

            has_modern = modern_key is not None
            has_legacy = legacy_key is not None

            if has_legacy:
                warnings.warn(
                    "Configuration setting 'LLM_FALLBACK_TO_MOCK' is deprecated and will be removed in a future release. "
                    "Use 'ALLOW_DETERMINISTIC_FALLBACK' instead.",
                    DeprecationWarning,
                    stacklevel=2,
                )

            if has_modern and has_legacy:
                modern_val = _parse_bool_setting(data[modern_key])
                legacy_val = _parse_bool_setting(data[legacy_key])
                if modern_val != legacy_val:
                    raise ValueError(
                        f"Configuration conflict: Both 'ALLOW_DETERMINISTIC_FALLBACK={modern_val}' and deprecated "
                        f"'LLM_FALLBACK_TO_MOCK={legacy_val}' are explicitly configured with contradictory values. "
                        "Please remove 'LLM_FALLBACK_TO_MOCK' and use 'ALLOW_DETERMINISTIC_FALLBACK' only."
                    )

            if not has_modern and has_legacy:
                data["ALLOW_DETERMINISTIC_FALLBACK"] = data[legacy_key]

        return data

    @model_validator(mode="after")
    def sync_legacy_fallback_setting(self) -> "Settings":
        if self.LLM_FALLBACK_TO_MOCK is None:
            object.__setattr__(self, "LLM_FALLBACK_TO_MOCK", self.ALLOW_DETERMINISTIC_FALLBACK)
        return self

    def get_gemini_api_key(self) -> Optional[str]:
        """Retrieve Gemini API key with fallback to generic LLM_API_KEY."""
        if self.GEMINI_API_KEY:
            return self.GEMINI_API_KEY.get_secret_value()
        if self.LLM_API_KEY:
            return self.LLM_API_KEY.get_secret_value()
        return None

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()

