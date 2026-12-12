"""Tests for centralized Pydantic Settings validation and secret hygiene."""

from __future__ import annotations

import pytest
from pydantic import SecretStr, ValidationError

from app.core.config import Settings, normalize_database_url
from app.core.security import is_jwt_configured


def test_normalize_database_url_converts_postgres_schemes() -> None:
    """postgres:// and postgresql:// URLs are normalized to postgresql+psycopg://."""
    assert (
        normalize_database_url("postgres://user:pass@host:5432/db")
        == "postgresql+psycopg://user:pass@host:5432/db"
    )
    assert (
        normalize_database_url("postgresql://user:pass@db.ref.supabase.co:5432/postgres?sslmode=require")
        == "postgresql+psycopg://user:pass@db.ref.supabase.co:5432/postgres?sslmode=require"
    )
    assert normalize_database_url("sqlite+pysqlite:///:memory:") == "sqlite+pysqlite:///:memory:"


def test_cors_origins_parses_comma_separated_and_json_strings() -> None:
    """CORS_ORIGINS accepts comma-separated strings, JSON arrays, and lists."""
    s1 = Settings(cors_origins="http://localhost:3000, https://app.ventureverse.in")  # type: ignore[arg-type]
    assert s1.cors_origins == ["http://localhost:3000", "https://app.ventureverse.in"]

    s2 = Settings(cors_origins='["http://localhost:5173", "http://127.0.0.1:5173"]')  # type: ignore[arg-type]
    assert s2.cors_origins == ["http://localhost:5173", "http://127.0.0.1:5173"]


def test_redacted_database_url_hides_password() -> None:
    """redacted_database_url masks the password for safe logging."""
    settings = Settings(
        database_url=SecretStr("postgresql+psycopg://postgres:TopSecretPass123@db.example.com:5432/ventureverse")
    )
    assert "TopSecretPass123" not in settings.redacted_database_url
    assert "***" in settings.redacted_database_url


def test_production_rejects_default_jwt_secret() -> None:
    """Production environment enforces a non-default, >= 32 char JWT secret."""
    with pytest.raises(ValidationError):
        Settings(environment="production")

    valid_prod = Settings(
        environment="production",
        jwt_secret_key=SecretStr("a" * 40),
    )
    assert valid_prod.is_production is True
    assert is_jwt_configured(valid_prod) is True


def test_empty_database_url_rejected() -> None:
    """Empty DATABASE_URL fails validation."""
    with pytest.raises(ValidationError):
        Settings(database_url=SecretStr("   "))
