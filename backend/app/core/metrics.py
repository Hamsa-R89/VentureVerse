"""Prometheus-compatible runtime application metrics for VentureVerse.

All metrics are derived from real runtime measurements. Labels are strictly
bounded to low-cardinality values (HTTP method, parameterized FastAPI route
template, status class, error category, provider status) — never user IDs,
emails, tokens, or raw URLs containing entity identifiers.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest
from sqlalchemy.pool import QueuePool

if TYPE_CHECKING:
    from fastapi import FastAPI

# ---------------------------------------------------------------------------
# HTTP request metrics
# ---------------------------------------------------------------------------
HTTP_REQUESTS_TOTAL = Counter(
    "ventureverse_http_requests_total",
    "Total HTTP requests handled by the VentureVerse API.",
    labelnames=("method", "route", "status_class", "status_code"),
)

HTTP_REQUEST_DURATION_SECONDS = Histogram(
    "ventureverse_http_request_duration_seconds",
    "HTTP request latency in seconds.",
    labelnames=("method", "route"),
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0),
)

HTTP_ERRORS_TOTAL = Counter(
    "ventureverse_http_errors_total",
    "Total HTTP 4xx/5xx responses by error category.",
    labelnames=("method", "route", "error_category"),
)

HTTP_ACTIVE_REQUESTS = Gauge(
    "ventureverse_http_active_requests",
    "Number of HTTP requests currently in flight.",
)

# ---------------------------------------------------------------------------
# Infrastructure / dependency health & connection pool metrics
# ---------------------------------------------------------------------------
DB_UP = Gauge(
    "ventureverse_db_up",
    "Database connectivity status (1 = reachable, 0 = unreachable).",
)

DB_POOL_CHECKED_IN = Gauge(
    "ventureverse_db_pool_checked_in",
    "Idle connections currently checked into the SQLAlchemy QueuePool.",
)

DB_POOL_CHECKED_OUT = Gauge(
    "ventureverse_db_pool_checked_out",
    "Active connections currently checked out from the SQLAlchemy QueuePool.",
)

DB_POOL_OVERFLOW = Gauge(
    "ventureverse_db_pool_overflow",
    "Current overflow connections beyond base pool_size in SQLAlchemy QueuePool.",
)

REDIS_UP = Gauge(
    "ventureverse_redis_up",
    "Redis rate-limiter connectivity status (1 = reachable, 0 = unreachable/unconfigured).",
)

# ---------------------------------------------------------------------------
# Gemini AI provider & budget metrics
# ---------------------------------------------------------------------------
GEMINI_REQUESTS_TOTAL = Counter(
    "ventureverse_gemini_requests_total",
    "Total Gemini AI structured-output requests by outcome.",
    labelnames=("status",),
)

GEMINI_LATENCY_SECONDS = Histogram(
    "ventureverse_gemini_latency_seconds",
    "Gemini AI provider call latency in seconds.",
    buckets=(0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 20.0, 30.0),
)

GEMINI_PROVIDER_FAILURES_TOTAL = Counter(
    "ventureverse_gemini_provider_failures_total",
    "Total Gemini AI provider failures by reason.",
    labelnames=("reason",),
)

AI_BUDGET_REJECTIONS_TOTAL = Counter(
    "ventureverse_ai_budget_rejections_total",
    "Total AI requests rejected due to daily user or global token/request budgets.",
    labelnames=("scope",),
)

GEMINI_CIRCUIT_BREAKER_OPEN = Gauge(
    "ventureverse_gemini_circuit_breaker_open",
    "Gemini circuit breaker state (1 = open/tripped, 0 = closed/healthy).",
)

GEMINI_TOKENS_TOTAL = Counter(
    "ventureverse_gemini_tokens_total",
    "Cumulative Gemini tokens consumed across AI agents.",
)

# Initialize gauges to deterministic baseline values so Prometheus sees series immediately
GEMINI_CIRCUIT_BREAKER_OPEN.set(0)


def record_http_request(
    *,
    method: str,
    route: str,
    status_code: int,
    duration_seconds: float,
    error_category: str | None = None,
) -> None:
    """Record HTTP request count, latency, and error metrics."""
    status_class = f"{status_code // 100}xx"
    HTTP_REQUESTS_TOTAL.labels(
        method=method,
        route=route,
        status_class=status_class,
        status_code=str(status_code),
    ).inc()
    HTTP_REQUEST_DURATION_SECONDS.labels(method=method, route=route).observe(max(duration_seconds, 0.0))
    if status_code >= 400:
        category = error_category or (f"http_{status_code}")
        HTTP_ERRORS_TOTAL.labels(method=method, route=route, error_category=category).inc()


def record_gemini_success(*, latency_seconds: float, tokens_used: int | None) -> None:
    """Record a successful Gemini AI call and its token consumption."""
    GEMINI_REQUESTS_TOTAL.labels(status="success").inc()
    GEMINI_LATENCY_SECONDS.observe(max(latency_seconds, 0.0))
    GEMINI_CIRCUIT_BREAKER_OPEN.set(0)
    if tokens_used is not None and tokens_used > 0:
        GEMINI_TOKENS_TOTAL.inc(tokens_used)


def record_gemini_failure(*, reason: str, latency_seconds: float | None = None, circuit_open: bool = False) -> None:
    """Record a Gemini provider failure and update circuit-breaker gauge."""
    GEMINI_REQUESTS_TOTAL.labels(status=reason).inc()
    GEMINI_PROVIDER_FAILURES_TOTAL.labels(reason=reason).inc()
    if latency_seconds is not None:
        GEMINI_LATENCY_SECONDS.observe(max(latency_seconds, 0.0))
    if circuit_open:
        GEMINI_CIRCUIT_BREAKER_OPEN.set(1)


def set_gemini_circuit_breaker_open(is_open: bool) -> None:
    """Update the Gemini circuit breaker state gauge."""
    GEMINI_CIRCUIT_BREAKER_OPEN.set(1 if is_open else 0)


def record_ai_budget_rejection(scope: str) -> None:
    """Record a daily AI budget rejection ('user_tokens', 'user_requests', or 'global_tokens')."""
    AI_BUDGET_REJECTIONS_TOTAL.labels(scope=scope).inc()


def refresh_dependency_gauges(app: FastAPI) -> None:
    """Refresh live SQLAlchemy pool, PostgreSQL health, and Redis connectivity gauges."""
    db_manager: Any | None = getattr(app.state, "db_manager", None)
    if db_manager is not None:
        try:
            pool = db_manager.engine.pool
            if isinstance(pool, QueuePool):
                DB_POOL_CHECKED_IN.set(pool.checkedin())
                DB_POOL_CHECKED_OUT.set(pool.checkedout())
                DB_POOL_OVERFLOW.set(max(pool.overflow(), 0))
            healthy, _ = db_manager.check_connection()
            DB_UP.set(1 if healthy else 0)
        except Exception:
            DB_UP.set(0)

    # Probe Redis connectivity when Redis rate-limiter is configured
    rate_limiter: Any | None = getattr(app.state, "login_rate_limiter", None)
    redis_client = getattr(rate_limiter, "_client", None)
    if redis_client is not None:
        try:
            REDIS_UP.set(1 if redis_client.ping() else 0)
        except Exception:
            REDIS_UP.set(0)
    else:
        REDIS_UP.set(0)


def render_metrics_payload(app: FastAPI) -> tuple[bytes, str]:
    """Refresh live dependency gauges and serialize Prometheus exposition payload."""
    refresh_dependency_gauges(app)
    return generate_latest(), CONTENT_TYPE_LATEST
