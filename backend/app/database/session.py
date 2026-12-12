"""Database engine creation, session lifecycle management, and health checks."""

from __future__ import annotations

import logging
from collections.abc import Generator
from typing import Any

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.engine.url import make_url
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import Settings, get_settings

logger = logging.getLogger(__name__)


def create_db_engine(
    database_url: str,
    *,
    pool_size: int = 5,
    max_overflow: int = 10,
    pool_timeout: int = 30,
    pool_recycle: int = 1800,
    echo: bool = False,
) -> Engine:
    """Create a configured SQLAlchemy 2.x Engine for PostgreSQL or SQLite."""
    parsed_url = make_url(database_url)
    backend_name = parsed_url.get_backend_name()

    if backend_name == "sqlite":
        engine_kwargs: dict[str, Any] = {
            "echo": echo,
            "connect_args": {"check_same_thread": False},
        }
        if parsed_url.database in (None, "", ":memory:"):
            engine_kwargs["poolclass"] = StaticPool
        return create_engine(database_url, **engine_kwargs)

    connect_args: dict[str, Any] = {}
    # Supabase Transaction Pooler (PgBouncer on port 6543) does not support
    # server-side prepared statements across pooled transactions.
    if backend_name == "postgresql" and parsed_url.port == 6543:
        connect_args["prepare_threshold"] = None

    return create_engine(
        database_url,
        echo=echo,
        pool_pre_ping=True,
        pool_size=pool_size,
        max_overflow=max_overflow,
        pool_timeout=pool_timeout,
        pool_recycle=pool_recycle,
        connect_args=connect_args,
    )


class DatabaseManager:
    """Encapsulates the SQLAlchemy Engine and SessionLocal lifecycle."""

    def __init__(self, engine: Engine) -> None:
        self.engine = engine
        self.session_factory = sessionmaker(
            bind=self.engine,
            autocommit=False,
            autoflush=False,
            expire_on_commit=False,
            class_=Session,
        )

    @classmethod
    def from_settings(cls, settings: Settings) -> "DatabaseManager":
        """Build a DatabaseManager from application settings."""
        engine = create_db_engine(
            settings.sqlalchemy_database_url,
            pool_size=settings.db_pool_size,
            max_overflow=settings.db_max_overflow,
            pool_timeout=settings.db_pool_timeout,
            pool_recycle=settings.db_pool_recycle,
            echo=settings.db_echo,
        )
        return cls(engine=engine)

    def get_session(self) -> Generator[Session, None, None]:
        """Yield a managed SQLAlchemy session, rolling back on unhandled errors."""
        session = self.session_factory()
        try:
            yield session
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def check_connection(self) -> tuple[bool, str | None]:
        """Actively verify database connectivity using ``SELECT 1``.

        Returns ``(True, None)`` only when a live query succeeds. Never leaks
        credentials in the returned error message.
        """
        try:
            with self.engine.connect() as connection:
                connection.execute(text("SELECT 1"))
            return True, None
        except SQLAlchemyError as exc:
            logger.warning("Database readiness check failed: %s", exc.__class__.__name__)
            return False, f"Database connection check failed ({exc.__class__.__name__})."
        except Exception as exc:  # pragma: no cover - defensive fallback
            logger.warning("Unexpected database readiness error: %s", exc.__class__.__name__)
            return False, f"Database connection check failed ({exc.__class__.__name__})."

    def dispose(self) -> None:
        """Close all pooled connections cleanly."""
        self.engine.dispose()


_default_manager: DatabaseManager | None = None


def get_db_manager() -> DatabaseManager:
    """Return the lazily initialized default DatabaseManager."""
    global _default_manager
    if _default_manager is None:
        _default_manager = DatabaseManager.from_settings(get_settings())
    return _default_manager


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a database session."""
    yield from get_db_manager().get_session()
