"""Safe, idempotent startup database bootstrap (Alembic migrations + catalog seed).

Used as a pre-Uvicorn container startup step so single-container deployments
(such as Render Free web services without a separate migrate container or
Pre-Deploy Command) initialize schema and reference catalog data safely on boot.

Concurrency guarantee on PostgreSQL:
- Acquires a session-level PostgreSQL advisory lock with a bounded lock_timeout
  (default 30s) on a single physical connection.
- Passes that exact connection into Alembic (`config.attributes["connection"]`)
  and binds catalog seeding (`Session(bind=conn)`) to that same connection.
- Explicitly tracks lock acquisition and releases the lock in `finally` after
  rolling back any aborted transaction, never unlocking an unacquired lock.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import text
from sqlalchemy.engine import Connection
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.database.session import DatabaseManager
from app.services.seed_service import seed_quickbite_scenario

logger = logging.getLogger(__name__)

# Fixed application-scoped PostgreSQL advisory lock key to serialize concurrent startups.
_BOOTSTRAP_LOCK_KEY = 84729104
_DEFAULT_LOCK_TIMEOUT_SECONDS = 30


def _env_flag(name: str, *, default: bool) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() not in {"0", "false", "no", "off"}


def _resolve_lock_timeout_seconds(override: int | None = None) -> int:
    if override is not None:
        timeout = int(override)
    else:
        raw = os.environ.get("BOOTSTRAP_LOCK_TIMEOUT_SECONDS", str(_DEFAULT_LOCK_TIMEOUT_SECONDS)).strip()
        try:
            timeout = int(raw)
        except ValueError as exc:
            raise ValueError("BOOTSTRAP_LOCK_TIMEOUT_SECONDS must be a positive integer.") from exc
    if timeout < 1 or timeout > 3600:
        raise ValueError("Lock timeout must be between 1 and 3600 seconds.")
    return timeout


def _resolve_alembic_config(database_url: str, *, connection: Connection | None = None) -> Config:
    backend_root = Path(__file__).resolve().parents[2]
    alembic_ini = backend_root / "alembic.ini"
    cfg = Config(str(alembic_ini))
    cfg.set_main_option("script_location", str(backend_root / "alembic"))
    cfg.attributes["database_url"] = database_url
    if connection is not None:
        cfg.attributes["connection"] = connection
    return cfg


def _is_lock_timeout_error(exc: SQLAlchemyError) -> bool:
    orig = getattr(exc, "orig", None)
    sqlstate = getattr(orig, "sqlstate", None) or getattr(orig, "pgcode", None)
    return sqlstate == "55P03" or "lock timeout" in str(exc).lower()


def run_startup_bootstrap(
    settings: Settings | None = None,
    *,
    lock_timeout_seconds: int | None = None,
    seed_catalog: bool | None = None,
) -> None:
    """Apply pending Alembic migrations and optionally ensure reference catalog seed exists."""
    resolved = settings or get_settings()
    db_url = resolved.sqlalchemy_database_url
    timeout_s = _resolve_lock_timeout_seconds(lock_timeout_seconds)
    should_seed = _env_flag("AUTO_SEED_CATALOG_ON_STARTUP", default=True) if seed_catalog is None else seed_catalog

    manager = DatabaseManager.from_settings(resolved)
    is_postgres = manager.engine.dialect.name == "postgresql"
    conn: Connection | None = None
    lock_acquired = False

    try:
        conn = manager.engine.connect()

        if is_postgres:
            try:
                conn.execute(text(f"SET lock_timeout = '{timeout_s}s'"))
                conn.execute(text("SELECT pg_advisory_lock(:key)"), {"key": _BOOTSTRAP_LOCK_KEY})
                lock_acquired = True
                # Reset lock_timeout so subsequent DDL/seed queries use database defaults.
                conn.execute(text("SET lock_timeout = DEFAULT"))
                conn.commit()
                logger.info("Acquired PostgreSQL bootstrap advisory lock (timeout=%ss).", timeout_s)
            except SQLAlchemyError as exc:
                if conn.in_transaction():
                    conn.rollback()
                if _is_lock_timeout_error(exc):
                    logger.error(
                        "Timed out after %ss waiting for PostgreSQL bootstrap advisory lock (db=%s).",
                        timeout_s,
                        resolved.redacted_database_url,
                    )
                    raise TimeoutError(
                        f"Timed out after {timeout_s}s waiting for PostgreSQL startup migration lock."
                    ) from exc
                raise

        alembic_cfg = _resolve_alembic_config(db_url, connection=conn)
        logger.info("Running Alembic upgrade to head (db=%s).", resolved.redacted_database_url)
        command.upgrade(alembic_cfg, "head")
        if conn.in_transaction():
            conn.commit()

        if should_seed:
            with Session(bind=conn, autocommit=False, autoflush=False, expire_on_commit=False) as db:
                seed_quickbite_scenario(db)
            if conn.in_transaction():
                conn.commit()
            logger.info("Startup database bootstrap complete (migrations at head, catalog seed verified).")
        else:
            logger.info("Startup database bootstrap complete (migrations at head, catalog seeding disabled).")
    finally:
        if conn is not None:
            try:
                if conn.in_transaction():
                    conn.rollback()
                if is_postgres and lock_acquired:
                    conn.execute(text("SELECT pg_advisory_unlock(:key)"), {"key": _BOOTSTRAP_LOCK_KEY})
                    conn.commit()
                    logger.info("Released PostgreSQL bootstrap advisory lock.")
            except Exception as unlock_exc:
                logger.warning(
                    "Failed to release PostgreSQL bootstrap advisory lock cleanly: %s",
                    unlock_exc.__class__.__name__,
                )
            finally:
                conn.close()
        manager.dispose()


def main() -> None:
    """CLI entrypoint invoked before Uvicorn starts."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s [%(name)s] %(message)s")
    if not _env_flag("AUTO_MIGRATE_ON_STARTUP", default=True):
        logger.info("AUTO_MIGRATE_ON_STARTUP is disabled; skipping startup migrations.")
        return
    run_startup_bootstrap()


if __name__ == "__main__":
    main()
