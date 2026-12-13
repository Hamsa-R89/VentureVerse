"""Optional, environment-driven Sentry error tracking with strict secret scrubbing."""

from __future__ import annotations

import logging
from typing import Any

from app.core.config import Settings
from app.core.logging import get_request_id, redact_secrets

logger = logging.getLogger(__name__)

_SENSITIVE_HEADERS = frozenset(
    {"authorization", "cookie", "set-cookie", "x-csrf-token", "x-api-key", "proxy-authorization"}
)
_SENSITIVE_KEYS = frozenset(
    {
        "password",
        "current_password",
        "new_password",
        "refresh_token",
        "access_token",
        "token",
        "secret",
        "jwt_secret_key",
        "gemini_api_key",
        "database_url",
        "redis_url",
    }
)


def _scrub_mapping(data: dict[str, Any]) -> dict[str, Any]:
    cleaned: dict[str, Any] = {}
    for key, value in data.items():
        lowered = key.lower()
        if lowered in _SENSITIVE_KEYS or lowered in _SENSITIVE_HEADERS:
            cleaned[key] = "[REDACTED]"
        elif isinstance(value, dict):
            cleaned[key] = _scrub_mapping(value)
        elif isinstance(value, str):
            cleaned[key] = redact_secrets(value)
        else:
            cleaned[key] = value
    return cleaned


def sentry_before_send(event: dict[str, Any], _hint: dict[str, Any]) -> dict[str, Any]:
    """Attach correlation ID and strip credentials, cookies, and tokens before sending to Sentry."""
    tags = event.setdefault("tags", {})
    if isinstance(tags, dict):
        tags.setdefault("request_id", get_request_id())

    request_data = event.get("request")
    if isinstance(request_data, dict):
        headers = request_data.get("headers")
        if isinstance(headers, dict):
            request_data["headers"] = _scrub_mapping(headers)
        request_data.pop("cookies", None)
        body = request_data.get("data")
        if isinstance(body, dict):
            request_data["data"] = _scrub_mapping(body)
        elif isinstance(body, str):
            request_data["data"] = redact_secrets(body)

    return event


def init_sentry(settings: Settings) -> bool:
    """Initialize Sentry SDK only when SENTRY_DSN is explicitly configured.

    Returns True when Sentry was initialized, False when disabled or unconfigured.
    """
    if settings.sentry_dsn is None:
        return False
    raw_dsn = settings.sentry_dsn.get_secret_value().strip()
    if not raw_dsn or "placeholder" in raw_dsn.lower() or "change_me" in raw_dsn.lower():
        return False

    try:
        import sentry_sdk
    except ImportError:
        logger.warning("SENTRY_DSN is set but sentry-sdk is not installed; error tracking disabled.")
        return False

    sentry_kwargs: dict[str, Any] = {
        "dsn": raw_dsn,
        "environment": settings.environment,
        "release": f"ventureverse-backend@{settings.app_version}",
        "traces_sample_rate": settings.sentry_traces_sample_rate,
        "before_send": sentry_before_send,
    }
    sentry_sdk.init(**sentry_kwargs)
    logger.info("Sentry error tracking initialized for environment=%s", settings.environment)
    return True
