"""FastAPI application factory and ASGI entrypoint for VentureVerse."""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_v1_router
from app.core.config import Settings, get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging
from app.core.rate_limiter import LoginRateLimiter
from app.database.session import DatabaseManager
from app.schemas.system import RootResponse

logger = logging.getLogger(__name__)


def create_app(
    settings: Settings | None = None,
    db_manager: DatabaseManager | None = None,
) -> FastAPI:
    """Create and configure a FastAPI application instance."""
    resolved_settings = settings or get_settings()
    configure_logging(resolved_settings.log_level, resolved_settings.log_format)

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        application.state.settings = resolved_settings
        manager = db_manager or DatabaseManager.from_settings(resolved_settings)
        application.state.db_manager = manager
        logger.info(
            "Starting %s v%s (env=%s, db=%s)",
            resolved_settings.app_name,
            resolved_settings.app_version,
            resolved_settings.environment,
            resolved_settings.redacted_database_url,
        )
        try:
            yield
        finally:
            if db_manager is None:
                manager.dispose()
            logger.info("Shutdown complete for %s", resolved_settings.app_name)

    application = FastAPI(
        title=resolved_settings.app_name,
        version=resolved_settings.app_version,
        description=(
            "VentureVerse backend API — AI-powered business simulation and "
            "experiential learning platform."
        ),
        debug=resolved_settings.debug,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    # Ensure state is initialized even before lifespan enters (e.g., direct inspection)
    application.state.settings = resolved_settings
    application.state.login_rate_limiter = LoginRateLimiter(
        max_attempts=resolved_settings.login_rate_limit_attempts,
        window_seconds=resolved_settings.login_rate_limit_window_seconds,
    )
    application.state.ai_rate_limiter = LoginRateLimiter(
        max_attempts=resolved_settings.ai_rate_limit_requests,
        window_seconds=resolved_settings.ai_rate_limit_window_seconds,
    )
    if db_manager is not None:
        application.state.db_manager = db_manager

    # CORS middleware
    application.add_middleware(
        CORSMiddleware,
        allow_origins=resolved_settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Centralized exception handling
    register_exception_handlers(application)

    # Root metadata endpoint
    @application.get(
        "/",
        response_model=RootResponse,
        tags=["System"],
        summary="Service metadata",
    )
    def root() -> RootResponse:
        prefix = resolved_settings.api_v1_prefix
        return RootResponse(
            name=resolved_settings.app_name,
            version=resolved_settings.app_version,
            environment=resolved_settings.environment,
            api_v1_prefix=prefix,
            docs_url="/docs",
            health_url=f"{prefix}/health",
            readiness_url=f"{prefix}/ready",
        )

    # Versioned API router
    application.include_router(api_v1_router, prefix=resolved_settings.api_v1_prefix)

    return application


app = create_app()
