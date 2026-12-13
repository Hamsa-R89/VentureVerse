"""Centralized application configuration powered by Pydantic Settings."""

from __future__ import annotations

import json
from functools import lru_cache
from typing import Annotated, Any, Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict
from sqlalchemy.engine.url import make_url

DEFAULT_JWT_PLACEHOLDER = "CHANGE_ME_TO_A_SECURE_RANDOM_STRING_AT_LEAST_32_CHARS"


def normalize_database_url(raw_url: str) -> str:
    """Normalize PostgreSQL URLs to use the psycopg v3 SQLAlchemy driver.

    Supabase and other hosted providers commonly expose URLs starting with
    ``postgres://`` or ``postgresql://``. This helper ensures SQLAlchemy
    routes those URLs through ``postgresql+psycopg://`` while leaving
    explicit dialects (e.g. ``sqlite://``) untouched.
    """
    cleaned = raw_url.strip()
    if cleaned.startswith("postgres://"):
        return "postgresql+psycopg://" + cleaned[len("postgres://") :]
    if cleaned.startswith("postgresql://"):
        return "postgresql+psycopg://" + cleaned[len("postgresql://") :]
    return cleaned


class Settings(BaseSettings):
    """Typed, environment-driven settings for the VentureVerse backend."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application metadata
    app_name: str = Field(default="VentureVerse API", min_length=1, max_length=120)
    app_version: str = Field(default="0.1.0", min_length=1, max_length=32)
    environment: Literal["development", "staging", "production", "test"] = "development"
    debug: bool = False
    api_v1_prefix: str = Field(default="/api/v1", pattern=r"^/[a-zA-Z0-9/_-]+$")

    # Logging & Observability
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    log_format: Literal["standard", "json"] = "standard"
    metrics_enabled: bool = True
    sentry_dsn: SecretStr | None = None
    sentry_traces_sample_rate: float = Field(default=0.1, ge=0.0, le=1.0)

    # Database
    database_url: SecretStr = Field(
        default=SecretStr("postgresql+psycopg://postgres:postgres@localhost:5432/ventureverse")
    )
    test_database_url: SecretStr | None = None
    db_pool_size: int = Field(default=5, ge=1, le=100)
    db_max_overflow: int = Field(default=10, ge=0, le=100)
    db_pool_timeout: int = Field(default=30, ge=1, le=300)
    db_pool_recycle: int = Field(default=1800, ge=60, le=86400)
    db_echo: bool = False

    # CORS
    cors_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["http://localhost:3000", "http://localhost:5173"]
    )

    # Security / JWT & Cookies
    jwt_secret_key: SecretStr = Field(default=SecretStr(DEFAULT_JWT_PLACEHOLDER))
    jwt_algorithm: str = Field(default="HS256", min_length=3, max_length=20)
    jwt_issuer: str = Field(default="ventureverse-api", min_length=1, max_length=120)
    jwt_audience: str = Field(default="ventureverse-learners", min_length=1, max_length=120)
    jwt_access_token_expire_minutes: int = Field(default=15, ge=1, le=10080)
    jwt_refresh_token_expire_days: int = Field(default=7, ge=1, le=365)

    auth_refresh_cookie_name: str = Field(default="vv_refresh_token", min_length=1, max_length=64)
    auth_csrf_cookie_name: str = Field(default="vv_csrf_token", min_length=1, max_length=64)
    auth_csrf_header_name: str = Field(default="X-CSRF-Token", min_length=1, max_length=64)
    auth_cookie_secure: bool | None = None
    auth_cookie_samesite: Literal["lax", "strict", "none"] = "lax"
    auth_cookie_domain: str | None = None
    auth_cookie_path: str = "/api/v1/auth"

    # Security Headers & API Docs
    enable_api_docs: bool | None = None
    hsts_max_age_seconds: int = Field(default=31536000, ge=0, le=63072000)

    # Distributed Rate Limiting (Redis)
    rate_limit_backend: Literal["redis", "memory"] = "memory"
    redis_url: SecretStr | None = None
    redis_socket_timeout_seconds: float = Field(default=1.5, ge=0.1, le=30.0)
    login_rate_limit_attempts: int = Field(default=5, ge=1, le=1000)
    login_rate_limit_window_seconds: int = Field(default=60, ge=1, le=3600)

    # AI / Gemini Reliability & Daily Budgets
    gemini_api_key: SecretStr | None = None
    gemini_model: str = Field(default="gemini-flash-lite-latest", min_length=1, max_length=100)
    gemini_timeout_seconds: float = Field(default=30.0, ge=1.0, le=120.0)
    gemini_max_retries: int = Field(default=2, ge=0, le=5)
    ai_rate_limit_requests: int = Field(default=20, ge=1, le=1000)
    ai_rate_limit_window_seconds: int = Field(default=60, ge=1, le=3600)
    gemini_daily_user_token_budget: int = Field(default=100000, ge=1000, le=100000000)
    gemini_daily_global_token_budget: int = Field(default=2000000, ge=10000, le=1000000000)
    gemini_daily_user_request_limit: int = Field(default=100, ge=1, le=100000)
    gemini_circuit_breaker_threshold: int = Field(default=5, ge=1, le=100)
    gemini_circuit_breaker_cooldown_seconds: int = Field(default=60, ge=5, le=3600)

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: Any) -> list[str]:
        """Accept comma-separated strings, JSON arrays, or Python lists."""
        if value is None or value == "":
            return []
        if isinstance(value, list):
            return [str(origin).strip() for origin in value if str(origin).strip()]
        if isinstance(value, str):
            stripped = value.strip()
            if stripped.startswith("["):
                parsed = json.loads(stripped)
                if not isinstance(parsed, list):
                    raise ValueError("CORS_ORIGINS JSON value must be a list of strings.")
                return [str(origin).strip() for origin in parsed if str(origin).strip()]
            return [origin.strip() for origin in stripped.split(",") if origin.strip()]
        raise ValueError("CORS_ORIGINS must be a list or comma-separated string.")

    @field_validator("database_url")
    @classmethod
    def validate_database_url(cls, value: SecretStr) -> SecretStr:
        """Ensure DATABASE_URL is non-empty and parseable by SQLAlchemy."""
        raw = value.get_secret_value().strip()
        if not raw:
            raise ValueError("DATABASE_URL must not be empty.")
        normalized = normalize_database_url(raw)
        try:
            make_url(normalized)
        except Exception as exc:  # pragma: no cover - defensive parse guard
            raise ValueError(f"Invalid DATABASE_URL format: {exc}") from exc
        return SecretStr(normalized)

    @model_validator(mode="after")
    def validate_production_guards(self) -> "Settings":
        """Enforce basic security hygiene in production environments."""
        if self.environment == "production":
            secret = self.jwt_secret_key.get_secret_value()
            if secret == DEFAULT_JWT_PLACEHOLDER or len(secret) < 32:
                raise ValueError(
                    "JWT_SECRET_KEY must be set to a secure random string (>= 32 chars) in production."
                )
        return self

    @property
    def sqlalchemy_database_url(self) -> str:
        """Return the normalized SQLAlchemy database URL."""
        return self.database_url.get_secret_value()

    @property
    def redacted_database_url(self) -> str:
        """Return the database URL with password masked for safe logging."""
        return make_url(self.sqlalchemy_database_url).render_as_string(hide_password=True)

    @property
    def is_production(self) -> bool:
        """Return True when running in production environment."""
        return self.environment == "production"

    @property
    def effective_cookie_secure(self) -> bool:
        """Use Secure cookies automatically in production unless explicitly overridden."""
        if self.auth_cookie_secure is not None:
            return self.auth_cookie_secure
        return self.is_production

    @property
    def effective_api_docs_enabled(self) -> bool:
        """Disable interactive OpenAPI/Swagger UI automatically in production unless explicitly enabled."""
        if self.enable_api_docs is not None:
            return self.enable_api_docs
        return not self.is_production


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the cached application settings singleton."""
    return Settings()
