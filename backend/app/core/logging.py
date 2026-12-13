"""Structured application logging with request correlation IDs and secret redaction."""

from __future__ import annotations

import json
import logging
import re
import sys
from contextvars import ContextVar
from datetime import datetime, timezone
from typing import Any

# Correlation ID propagated across async/sync log calls within a single HTTP request.
request_id_ctx: ContextVar[str] = ContextVar("request_id", default="-")

# Defensive redaction patterns to prevent accidental secret leakage in log messages.
_SECRET_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"(Bearer\s+)[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE), r"\1[REDACTED]"),
    (re.compile(r"AIza[0-9A-Za-z\-_]{20,}"), "[REDACTED_API_KEY]"),
    (
        re.compile(
            r"((?:password|passwd|secret|token|api_key|csrf|authorization)\s*[=:]\s*)([^\s,;\"'&]+)",
            re.IGNORECASE,
        ),
        r"\1[REDACTED]",
    ),
)

_STRUCTURED_EXTRA_FIELDS: tuple[str, ...] = (
    "http_method",
    "route",
    "status_code",
    "duration_ms",
    "error_category",
)


def redact_secrets(text: str) -> str:
    """Scrub known credential/token patterns from a log message."""
    sanitized = text
    for pattern, replacement in _SECRET_PATTERNS:
        sanitized = pattern.sub(replacement, sanitized)
    return sanitized


def get_request_id() -> str:
    """Return the active request correlation ID (or '-' outside a request)."""
    return request_id_ctx.get()


class JsonFormatter(logging.Formatter):
    """Structured JSON log formatter with request correlation and safe secret redaction."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "request_id": getattr(record, "request_id", None) or get_request_id(),
            "message": redact_secrets(record.getMessage()),
        }
        for field in _STRUCTURED_EXTRA_FIELDS:
            value = getattr(record, field, None)
            if value is not None:
                payload[field] = value
        if record.exc_info:
            payload["exception"] = redact_secrets(self.formatException(record.exc_info))
        return json.dumps(payload, ensure_ascii=True)


class StandardFormatter(logging.Formatter):
    """Human-readable formatter that includes correlation IDs and redacts secrets."""

    def format(self, record: logging.LogRecord) -> str:
        req_id = getattr(record, "request_id", None) or get_request_id()
        record.request_id = req_id
        rendered = super().format(record)
        return redact_secrets(rendered)


def configure_logging(log_level: str = "INFO", log_format: str = "standard") -> None:
    """Configure root application logging without exposing secrets."""
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, log_level.upper(), logging.INFO))

    handler = logging.StreamHandler(sys.stdout)
    if log_format == "json":
        handler.setFormatter(JsonFormatter())
    else:
        handler.setFormatter(
            StandardFormatter(
                fmt="%(asctime)s | %(levelname)-8s | %(request_id)s | %(name)s | %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S",
            )
        )

    root_logger.handlers.clear()
    root_logger.addHandler(handler)
