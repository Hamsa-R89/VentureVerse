"""Alembic migration environment wired to VentureVerse SQLAlchemy metadata."""

from __future__ import annotations

from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

import app.models  # noqa: F401 - ensure all ORM models register on Base.metadata
from app.core.config import Settings
from app.database.base import Base

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def get_database_url() -> str:
    """Resolve the migration database URL from Alembic attributes, x-args, or settings."""
    if config.attributes.get("database_url"):
        return str(config.attributes["database_url"])
    x_args = context.get_x_argument(as_dictionary=True)
    if "database_url" in x_args and x_args["database_url"]:
        return x_args["database_url"]
    configured_url = config.get_main_option("sqlalchemy.url")
    if config.attributes.get("use_configured_url") and configured_url:
        return configured_url
    return Settings().sqlalchemy_database_url


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode to emit SQL without a live DB connection."""
    url = get_database_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        compare_type=True,
        compare_server_default=True,
        output_buffer=config.stdout,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode using a live SQLAlchemy connection."""
    existing_connection = config.attributes.get("connection")
    if existing_connection is not None:
        # Caller owns the connection lifecycle (e.g. startup bootstrap holding an advisory lock).
        # Do not close or dispose the caller-owned connection here.
        context.configure(
            connection=existing_connection,
            target_metadata=target_metadata,
            compare_type=True,
            compare_server_default=True,
        )

        with context.begin_transaction():
            context.run_migrations()
        return

    url = get_database_url()
    section = config.get_section(config.config_ini_section, {})
    section["sqlalchemy.url"] = url

    connectable = engine_from_config(
        section,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
            compare_server_default=True,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
