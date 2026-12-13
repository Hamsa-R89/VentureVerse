"""FastAPI application factory and ASGI entrypoint for VentureVerse."""

from __future__ import annotations

import logging
import re
import time
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_v1_router
from app.core.config import Settings, get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging, request_id_ctx
from app.core.metrics import (
    HTTP_ACTIVE_REQUESTS,
    record_http_request,
    render_metrics_payload,
)
from app.core.observability import init_sentry
from app.core.rate_limiter import create_rate_limiter
from app.database.session import DatabaseManager
from app.schemas.system import RootResponse

logger = logging.getLogger(__name__)
_VALID_REQUEST_ID_RE = re.compile(r"^[A-Za-z0-9._-]{1,64}$")

# CSP supporting VentureVerse React + Vite + Three.js WebGL/blob textures + Google Fonts without unsafe-eval
_CSP_POLICY = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
    "font-src 'self' https://fonts.gstatic.com data:; "
    "img-src 'self' data: blob:; "
    "connect-src 'self'; "
    "frame-ancestors 'none'; "
    "base-uri 'self'; "
    "form-action 'self'"
)


def create_app(
    settings: Settings | None = None,
    db_manager: DatabaseManager | None = None,
) -> FastAPI:
    """Create and configure a FastAPI application instance."""
    resolved_settings = settings or get_settings()
    configure_logging(resolved_settings.log_level, resolved_settings.log_format)
    init_sentry(resolved_settings)

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        application.state.settings = resolved_settings
        manager = db_manager or DatabaseManager.from_settings(resolved_settings)
        application.state.db_manager = manager
        logger.info(
            "Starting %s v%s (env=%s, db=%s, rl=%s)",
            resolved_settings.app_name,
            resolved_settings.app_version,
            resolved_settings.environment,
            resolved_settings.redacted_database_url,
            resolved_settings.rate_limit_backend,
        )
        try:
            yield
        finally:
            if db_manager is None:
                manager.dispose()
            logger.info("Shutdown complete for %s", resolved_settings.app_name)

    docs_enabled = resolved_settings.effective_api_docs_enabled
    application = FastAPI(
        title=resolved_settings.app_name,
        version=resolved_settings.app_version,
        description=(
            "VentureVerse backend API — AI-powered business simulation and "
            "experiential learning platform."
        ),
        debug=resolved_settings.debug,
        docs_url="/docs" if docs_enabled else None,
        redoc_url="/redoc" if docs_enabled else None,
        openapi_url="/openapi.json" if docs_enabled else None,
        lifespan=lifespan,
    )

    # Ensure state is initialized even before lifespan enters
    application.state.settings = resolved_settings
    application.state.login_rate_limiter = create_rate_limiter(
        resolved_settings,
        key_prefix="vv:rl:login:",
        max_attempts=resolved_settings.login_rate_limit_attempts,
        window_seconds=resolved_settings.login_rate_limit_window_seconds,
        fail_closed=True,
    )
    application.state.ai_rate_limiter = create_rate_limiter(
        resolved_settings,
        key_prefix="vv:rl:ai:",
        max_attempts=resolved_settings.ai_rate_limit_requests,
        window_seconds=resolved_settings.ai_rate_limit_window_seconds,
        fail_closed=True,
    )
    if db_manager is not None:
        application.state.db_manager = db_manager

    # Explicit CORS allowlists (no wildcard methods or headers)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=resolved_settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "Idempotency-Key", "X-CSRF-Token", "X-Request-ID"],
        expose_headers=["Retry-After", "X-Request-ID"],
    )

    # Request Correlation, Structured Access Logging & Prometheus HTTP Metrics Middleware
    @application.middleware("http")
    async def observability_and_security_headers(
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        incoming_id = request.headers.get("X-Request-ID", "").strip()
        correlation_id = incoming_id if _VALID_REQUEST_ID_RE.match(incoming_id) else uuid.uuid4().hex
        token = request_id_ctx.set(correlation_id)
        request.state.request_id = correlation_id
        request.state.error_category = None

        start_ts = time.perf_counter()
        HTTP_ACTIVE_REQUESTS.inc()
        status_code = 500
        try:
            response = await call_next(request)
            status_code = response.status_code
        finally:
            HTTP_ACTIVE_REQUESTS.dec()
            duration_s = time.perf_counter() - start_ts
            route_obj = request.scope.get("route")
            route_template = getattr(route_obj, "path", None) or "unmatched"
            error_cat = getattr(request.state, "error_category", None)
            if route_template != "/metrics":
                record_http_request(
                    method=request.method,
                    route=route_template,
                    status_code=status_code,
                    duration_seconds=duration_s,
                    error_category=error_cat,
                )
                logger.info(
                    "%s %s -> %s (%.1fms)",
                    request.method,
                    route_template,
                    status_code,
                    duration_s * 1000.0,
                    extra={
                        "request_id": correlation_id,
                        "http_method": request.method,
                        "route": route_template,
                        "status_code": status_code,
                        "duration_ms": round(duration_s * 1000.0, 2),
                        "error_category": error_cat,
                    },
                )
            request_id_ctx.reset(token)

        response.headers["X-Request-ID"] = correlation_id
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        # Keep Swagger/ReDoc usable in dev while enforcing strict CSP on API/production responses
        if not (docs_enabled and request.url.path in ("/docs", "/redoc")):
            response.headers.setdefault("Content-Security-Policy", _CSP_POLICY)
        if resolved_settings.is_production or request.url.scheme == "https":
            response.headers.setdefault(
                "Strict-Transport-Security",
                f"max-age={resolved_settings.hsts_max_age_seconds}; includeSubDomains",
            )
        return response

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
            docs_url="/docs" if docs_enabled else None,
            health_url=f"{prefix}/health",
            readiness_url=f"{prefix}/ready",
        )

    # Prometheus metrics endpoint (internal network scrape; not exposed via Nginx /api/ proxy)
    if resolved_settings.metrics_enabled:
        @application.get("/metrics", include_in_schema=False)
        def prometheus_metrics() -> Response:
            payload, media_type = render_metrics_payload(application)
            return Response(content=payload, media_type=media_type)

    # Versioned API router
    application.include_router(api_v1_router, prefix=resolved_settings.api_v1_prefix)

    return application


app = create_app()
