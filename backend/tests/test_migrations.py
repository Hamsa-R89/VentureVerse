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
