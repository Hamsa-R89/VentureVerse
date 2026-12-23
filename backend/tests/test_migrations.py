"""Tests for Alembic configuration, offline PostgreSQL DDL, and online upgrade/downgrade."""

from __future__ import annotations

import io
from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import inspect

from app.database.session import create_db_engine
from tests.test_database_and_models import EXPECTED_TABLES

BACKEND_DIR = Path(__file__).resolve().parents[1]
ALEMBIC_INI = BACKEND_DIR / "alembic.ini"


def _make_alembic_config(database_url: str, output_buffer: io.StringIO | None = None) -> Config:
    cfg = Config(str(ALEMBIC_INI), stdout=output_buffer) if output_buffer is not None else Config(str(ALEMBIC_INI))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    cfg.attributes["database_url"] = database_url
    return cfg


def test_alembic_has_single_initial_head() -> None:
    """Alembic script directory contains a single linear head revision across Phases 1-15."""
    cfg = _make_alembic_config("postgresql+psycopg://postgres:postgres@localhost:5432/ventureverse")
    script_dir = ScriptDirectory.from_config(cfg)
    heads = script_dir.get_heads()
    assert heads == ["20261214_0016"]
    rev16 = script_dir.get_revision("20261214_0016")
    rev15 = script_dir.get_revision("20261214_0015")
    rev14 = script_dir.get_revision("20261214_0014")
    rev13 = script_dir.get_revision("20261214_0013")
    rev12 = script_dir.get_revision("20261213_0012")
    rev11 = script_dir.get_revision("20261213_0011")
    rev10 = script_dir.get_revision("20261213_0010")
    assert rev16 is not None and rev16.down_revision == "20261214_0015"
    assert rev15 is not None and rev15.down_revision == "20261214_0014"
    assert rev14 is not None and rev14.down_revision == "20261214_0013"
    assert rev13 is not None and rev13.down_revision == "20261213_0012"
    assert rev12 is not None and rev12.down_revision == "20261213_0011"
    assert rev11 is not None and rev11.down_revision == "20261213_0010"
    assert rev10 is not None and rev10.down_revision == "20261213_0009"


def test_alembic_offline_postgresql_sql_generation() -> None:
    """Offline Alembic upgrade generates valid PostgreSQL DDL for all 17 tables."""
    buffer = io.StringIO()
    cfg = _make_alembic_config(
        "postgresql+psycopg://postgres:postgres@localhost:5432/ventureverse",
        output_buffer=buffer,
    )
    command.upgrade(cfg, "head", sql=True)
    generated_sql = buffer.getvalue()

    assert "JSONB" in generated_sql
    assert "UUID" in generated_sql
    assert "NUMERIC(14, 2)" in generated_sql
    for table_name in EXPECTED_TABLES:
        assert f"CREATE TABLE {table_name}" in generated_sql


def test_alembic_online_upgrade_and_downgrade_isolated_sqlite(tmp_path: Path) -> None:
    """Alembic upgrade head creates all 17 tables and downgrade base drops them cleanly."""
    db_file = tmp_path / "alembic_test.sqlite3"
    db_url = f"sqlite+pysqlite:///{db_file.as_posix()}"
    cfg = _make_alembic_config(db_url)

    command.upgrade(cfg, "head")
    engine = create_db_engine(db_url)
    try:
        tables_after_upgrade = set(inspect(engine).get_table_names()) - {"alembic_version"}
        assert tables_after_upgrade == EXPECTED_TABLES
    finally:
        engine.dispose()

    command.downgrade(cfg, "base")
    engine = create_db_engine(db_url)
    try:
        tables_after_downgrade = set(inspect(engine).get_table_names()) - {"alembic_version"}
        assert tables_after_downgrade == set()
    finally:
        engine.dispose()


def test_startup_bootstrap_migrates_seeds_and_enables_registration_idempotently(tmp_path: Path) -> None:
    """Startup bootstrap initializes an empty DB idempotently so /auth/register succeeds without 503."""
    from fastapi.testclient import TestClient

    from app.core.config import Settings
    from app.database.bootstrap import run_startup_bootstrap
    from app.database.session import DatabaseManager
    from app.main import create_app

    db_file = tmp_path / "bootstrap_reg_test.sqlite3"
    db_url = f"sqlite+pysqlite:///{db_file.as_posix()}"
    settings = Settings(
        environment="test",
        database_url=db_url,
        jwt_secret_key="test-secret-key-for-bootstrap-regression-32-chars",
        rate_limit_backend="memory",
    )

    # Running bootstrap twice must remain idempotent and safe
    run_startup_bootstrap(settings)
    run_startup_bootstrap(settings)

    manager = DatabaseManager.from_settings(settings)
    try:
        app = create_app(settings=settings, db_manager=manager)
        with TestClient(app) as client:
            reg_payload = {
                "full_name": "Bootstrap Founder",
                "email": "bootstrap.founder@example.com",
                "password": "ValidPassword!123",
                "role": "learner",
            }
            resp = client.post("/api/v1/auth/register", json=reg_payload)
            assert resp.status_code == 201, resp.text
            assert resp.json()["user"]["email"] == "bootstrap.founder@example.com"

            dup_resp = client.post("/api/v1/auth/register", json=reg_payload)
            assert dup_resp.status_code == 409
    finally:
        manager.dispose()


def test_startup_bootstrap_catalog_seed_toggle_respects_env_independently(
    tmp_path: Path, monkeypatch: object
) -> None:
    """AUTO_SEED_CATALOG_ON_STARTUP=false runs migrations while skipping catalog seeding."""
    from sqlalchemy import text

    from app.core.config import Settings
    from app.database.bootstrap import run_startup_bootstrap

    db_file = tmp_path / "bootstrap_no_seed.sqlite3"
    db_url = f"sqlite+pysqlite:///{db_file.as_posix()}"
    settings = Settings(
        environment="test",
        database_url=db_url,
        jwt_secret_key="test-secret-key-for-bootstrap-toggle-32-chars",
        rate_limit_backend="memory",
    )

    monkeypatch.setenv("AUTO_SEED_CATALOG_ON_STARTUP", "false")  # type: ignore[attr-defined]
    run_startup_bootstrap(settings)

    engine = create_db_engine(db_url)
    try:
        tables = set(inspect(engine).get_table_names())
        assert "users" in tables and "scenarios" in tables
        with engine.connect() as conn:
            scenario_count = conn.execute(text("SELECT count(*) FROM scenarios")).scalar_one()
        assert scenario_count == 0
    finally:
        engine.dispose()


def test_postgres_startup_bootstrap_advisory_lock_same_conn_timeout_failure_and_concurrency(
    postgres_test_url: str,
    monkeypatch: object,
) -> None:
    """Real PostgreSQL integration test for startup bootstrap locking, timeout, failure cleanup, concurrency, and registration."""
    import concurrent.futures
    import time
    import uuid

    import pytest
    from fastapi.testclient import TestClient
    from pydantic import SecretStr
    from sqlalchemy import text

    import app.database.bootstrap as bootstrap_mod
    from app.core.config import Settings
    from app.database.session import DatabaseManager
    from app.main import create_app

    pg_settings = Settings(
        environment="test",
        database_url=SecretStr(postgres_test_url),
        jwt_secret_key=SecretStr("x" * 40),
        rate_limit_backend="memory",
    )

    probe_engine = create_db_engine(postgres_test_url)

    def _assert_lock_is_free() -> None:
        with probe_engine.connect() as conn:
            acquired = conn.execute(
                text("SELECT pg_try_advisory_lock(:key)"), {"key": bootstrap_mod._BOOTSTRAP_LOCK_KEY}
            ).scalar_one()
            assert acquired is True, "Advisory lock leaked and is still held!"
            conn.execute(
                text("SELECT pg_advisory_unlock(:key)"), {"key": bootstrap_mod._BOOTSTRAP_LOCK_KEY}
            )
            conn.commit()

    try:
        # 1 & 2 & 3. Verify lock is acquired on the SAME physical backend PID passed to Alembic, and released on success
        observed_pids: list[tuple[int, bool]] = []
        real_upgrade = bootstrap_mod.command.upgrade

        def _spy_upgrade(cfg: Config, revision: str) -> None:
            conn = cfg.attributes.get("connection")
            assert conn is not None, "bootstrap must pass its locked connection to Alembic"
            alembic_pid = conn.execute(text("SELECT pg_backend_pid()")).scalar_one()
            # Confirm lock is currently held by this exact backend PID in pg_locks
            lock_held_by_self = conn.execute(
                text(
                    "SELECT count(*) > 0 FROM pg_locks "
                    "WHERE locktype = 'advisory' AND granted = true AND pid = :pid"
                ),
                {"pid": alembic_pid},
            ).scalar_one()
            observed_pids.append((int(alembic_pid), bool(lock_held_by_self)))
            real_upgrade(cfg, revision)

        monkeypatch.setattr(bootstrap_mod.command, "upgrade", _spy_upgrade)  # type: ignore[attr-defined]
        bootstrap_mod.run_startup_bootstrap(pg_settings, lock_timeout_seconds=10, seed_catalog=True)
        assert len(observed_pids) == 1 and observed_pids[0][1] is True
        _assert_lock_is_free()

        # 4. Verify advisory lock is released cleanly even when Alembic migration fails
        def _failing_upgrade(cfg: Config, revision: str) -> None:
            raise RuntimeError("Simulated migration failure")

        monkeypatch.setattr(bootstrap_mod.command, "upgrade", _failing_upgrade)  # type: ignore[attr-defined]
        with pytest.raises(RuntimeError, match="Simulated migration failure"):
            bootstrap_mod.run_startup_bootstrap(pg_settings, lock_timeout_seconds=10, seed_catalog=False)
        _assert_lock_is_free()

        # 5. Verify bounded lock timeout aborts startup and NEVER runs migrations without the lock
        upgrade_called_on_timeout = False

        def _should_not_run(cfg: Config, revision: str) -> None:
            nonlocal upgrade_called_on_timeout
            upgrade_called_on_timeout = True

        monkeypatch.setattr(bootstrap_mod.command, "upgrade", _should_not_run)  # type: ignore[attr-defined]
        with probe_engine.connect() as holder_conn:
            assert holder_conn.execute(
                text("SELECT pg_try_advisory_lock(:key)"), {"key": bootstrap_mod._BOOTSTRAP_LOCK_KEY}
            ).scalar_one() is True
            holder_conn.commit()
            try:
                with pytest.raises(TimeoutError, match="Timed out after 1s"):
                    bootstrap_mod.run_startup_bootstrap(pg_settings, lock_timeout_seconds=1, seed_catalog=False)
                assert upgrade_called_on_timeout is False
            finally:
                holder_conn.execute(
                    text("SELECT pg_advisory_unlock(:key)"), {"key": bootstrap_mod._BOOTSTRAP_LOCK_KEY}
                )
                holder_conn.commit()
        _assert_lock_is_free()

        # 6. Verify concurrent bootstrap calls serialize strictly without overlapping DDL
        intervals: list[tuple[float, float]] = []

        def _slow_upgrade(cfg: Config, revision: str) -> None:
            start = time.monotonic()
            real_upgrade(cfg, revision)
            time.sleep(0.25)
            end = time.monotonic()
            intervals.append((start, end))

        monkeypatch.setattr(bootstrap_mod.command, "upgrade", _slow_upgrade)  # type: ignore[attr-defined]
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            f1 = pool.submit(bootstrap_mod.run_startup_bootstrap, pg_settings, lock_timeout_seconds=10, seed_catalog=False)
            f2 = pool.submit(bootstrap_mod.run_startup_bootstrap, pg_settings, lock_timeout_seconds=10, seed_catalog=False)
            f1.result()
            f2.result()

        assert len(intervals) == 2
        intervals.sort(key=lambda pair: pair[0])
        assert intervals[0][1] <= intervals[1][0] + 0.02, f"Concurrent upgrades overlapped: {intervals}"
        _assert_lock_is_free()

        # 7 & 8 & 9. Verify real PostgreSQL registration succeeds and duplicate email returns 409
        pg_manager = DatabaseManager.from_settings(pg_settings)
        try:
            app = create_app(settings=pg_settings, db_manager=pg_manager)
            unique_email = f"pg.bootstrap.{uuid.uuid4().hex[:8]}@example.com"
            payload = {
                "full_name": "PG Bootstrap Founder",
                "email": unique_email,
                "password": "ValidPassword!123",
                "role": "learner",
            }
            with TestClient(app) as client:
                r1 = client.post("/api/v1/auth/register", json=payload)
                assert r1.status_code == 201, r1.text
                r2 = client.post("/api/v1/auth/register", json=payload)
                assert r2.status_code == 409
        finally:
            pg_manager.dispose()
    finally:
        probe_engine.dispose()
