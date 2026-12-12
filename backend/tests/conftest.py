"""Pytest configuration and isolated test fixtures for VentureVerse backend."""

from __future__ import annotations

import os
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

import app.models  # noqa: F401 - register all ORM models on Base.metadata
from app.core.config import Settings, normalize_database_url
from app.database.base import Base
from app.database.session import DatabaseManager, create_db_engine
from app.main import create_app


def _enable_sqlite_foreign_keys(engine: Engine) -> None:
    """Ensure SQLite enforces FOREIGN KEY and ON DELETE constraints during tests."""

    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, _connection_record) -> None:  # type: ignore[no-untyped-def]
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


@pytest.fixture()
def sqlite_db_manager() -> Generator[DatabaseManager, None, None]:
    """Isolated in-memory SQLite DatabaseManager with all 17 tables created."""
    engine = create_db_engine("sqlite+pysqlite:///:memory:")
    _enable_sqlite_foreign_keys(engine)
    Base.metadata.create_all(bind=engine)
    manager = DatabaseManager(engine=engine)
    try:
        yield manager
    finally:
        Base.metadata.drop_all(bind=engine)
        manager.dispose()


@pytest.fixture()
def db_session(sqlite_db_manager: DatabaseManager) -> Generator[Session, None, None]:
    """Yield a clean SQLAlchemy session backed by the isolated SQLite test DB."""
    yield from sqlite_db_manager.get_session()


@pytest.fixture()
def test_settings() -> Settings:
    """Settings configured for isolated test execution."""
    return Settings(
        app_name="VentureVerse Test API",
        app_version="0.1.0-test",
        environment="test",
        debug=True,
        database_url=SecretStr("sqlite+pysqlite:///:memory:"),
        cors_origins=["http://localhost:3000"],
    )


@pytest.fixture()
def client_with_working_db(
    test_settings: Settings,
    sqlite_db_manager: DatabaseManager,
) -> Generator[TestClient, None, None]:
    """FastAPI TestClient wired to an isolated, healthy test database."""
    application = create_app(settings=test_settings, db_manager=sqlite_db_manager)
    with TestClient(application) as client:
        yield client


@pytest.fixture()
def client_with_unavailable_db() -> Generator[TestClient, None, None]:
    """FastAPI TestClient wired to an unreachable PostgreSQL port to test 503 readiness."""
    unreachable_settings = Settings(
        app_name="VentureVerse Test API",
        app_version="0.1.0-test",
        environment="test",
        database_url=SecretStr(
            "postgresql+psycopg://postgres:supersecret@127.0.0.1:59999/unavailable?connect_timeout=2"
        ),
        db_pool_timeout=2,
    )
    application = create_app(settings=unreachable_settings)
    with TestClient(application) as client:
        yield client


@pytest.fixture()
def postgres_test_url() -> str:
    """Return TEST_DATABASE_URL for optional PostgreSQL integration tests.

    Skips automatically if TEST_DATABASE_URL is not configured, and refuses to
    run against hosted Supabase URLs to prevent destructive operations.
    """
    raw_url = os.getenv("TEST_DATABASE_URL", "").strip()
    if not raw_url:
        settings_test_url = Settings().test_database_url
        if settings_test_url is not None:
            raw_url = settings_test_url.get_secret_value().strip()
    if not raw_url:
        pytest.skip("TEST_DATABASE_URL is not set; skipping live PostgreSQL integration test.")
    lowered = raw_url.lower()
    if "supabase.co" in lowered or "supabase.com" in lowered:
        pytest.fail("Refusing to run destructive integration tests against a Supabase database URL.")
    return normalize_database_url(raw_url)
