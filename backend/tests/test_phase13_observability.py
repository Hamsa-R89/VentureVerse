"""Phase 13 observability tests: structured logging, correlation IDs, Prometheus metrics, and Sentry scrubbing."""

from __future__ import annotations

import json
import logging

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.logging import JsonFormatter, redact_secrets, request_id_ctx
from app.core.observability import init_sentry, sentry_before_send
from app.main import create_app


def test_request_correlation_id_generated_propagated_and_retained_on_errors() -> None:
    app = create_app(settings=Settings(environment="test", rate_limit_backend="memory"))
    client = TestClient(app)

    # Auto-generated correlation ID
    r_auto = client.get("/api/v1/health")
    assert r_auto.status_code == 200
    auto_id = r_auto.headers.get("X-Request-ID")
    assert auto_id is not None and len(auto_id) >= 16

    # Valid caller-provided correlation ID is echoed back
    r_custom = client.get("/api/v1/health", headers={"X-Request-ID": "trace-abc-123"})
    assert r_custom.status_code == 200
    assert r_custom.headers.get("X-Request-ID") == "trace-abc-123"

    # Invalid/injection correlation ID is replaced with a fresh UUID
    r_bad = client.get("/api/v1/health", headers={"X-Request-ID": "bad\r\nid with spaces!"})
    assert r_bad.status_code == 200
    replaced_id = r_bad.headers.get("X-Request-ID")
    assert replaced_id is not None and replaced_id != "bad\r\nid with spaces!"

    # Error responses retain the correlation ID
    r_err = client.get("/api/v1/auth/me", headers={"X-Request-ID": "err-trace-999"})
    assert r_err.status_code == 401
    assert r_err.headers.get("X-Request-ID") == "err-trace-999"


def test_json_structured_logging_and_secret_redaction() -> None:
    formatter = JsonFormatter()
    token = request_id_ctx.set("req-json-42")
    try:
        record = logging.LogRecord(
            name="app.main",
            level=logging.INFO,
            pathname=__file__,
            lineno=1,
            msg="Auth header Bearer eyJhbGciOiJIUzI1NiJ9.secret.sig key=AIzaSyDummyKeyValue1234567890 password=SuperSecret123!",
            args=(),
            exc_info=None,
        )
        record.http_method = "POST"
        record.route = "/api/v1/auth/login"
        record.status_code = 200
        record.duration_ms = 12.34
        record.error_category = None

        rendered = formatter.format(record)
        parsed = json.loads(rendered)
        assert parsed["request_id"] == "req-json-42"
        assert parsed["http_method"] == "POST"
        assert parsed["route"] == "/api/v1/auth/login"
        assert parsed["status_code"] == 200
        assert parsed["duration_ms"] == 12.34
        assert "eyJhbGciOiJIUzI1NiJ9" not in parsed["message"]
        assert "AIzaSyDummyKeyValue1234567890" not in parsed["message"]
        assert "SuperSecret123!" not in parsed["message"]
        assert "[REDACTED]" in parsed["message"]
        assert "[REDACTED_API_KEY]" in parsed["message"]
    finally:
        request_id_ctx.reset(token)

    assert "[REDACTED]" in redact_secrets("token=abc123xyz")


def test_prometheus_metrics_endpoint_exposes_real_runtime_metrics() -> None:
    app = create_app(settings=Settings(environment="test", rate_limit_backend="memory"))
    client = TestClient(app)

    # Trigger a real request first
    r_health = client.get("/api/v1/health")
    assert r_health.status_code == 200

    r_metrics = client.get("/metrics")
    assert r_metrics.status_code == 200
    body = r_metrics.text
    assert "ventureverse_http_requests_total" in body
    assert "ventureverse_http_request_duration_seconds" in body
    assert "ventureverse_http_active_requests" in body
    assert "ventureverse_db_up" in body
    assert "ventureverse_redis_up" in body
    assert "ventureverse_gemini_circuit_breaker_open" in body
    assert 'route="/health"' in body
    assert "ventureverse_http_errors_total" in body


def test_sentry_disabled_when_unconfigured_and_scrubs_secrets() -> None:
    assert init_sentry(Settings(environment="test", sentry_dsn=None)) is False

    token = request_id_ctx.set("sentry-corr-77")
    try:
        raw_event = {
            "request": {
                "headers": {
                    "Authorization": "Bearer secret-jwt",
                    "X-CSRF-Token": "csrf-val",
                    "User-Agent": "pytest",
                },
                "cookies": {"vv_refresh_token": "raw-refresh"},
                "data": {"email": "learner@example.com", "password": "MyPassword123!"},
            }
        }
        scrubbed = sentry_before_send(raw_event, {})
        assert scrubbed["tags"]["request_id"] == "sentry-corr-77"
        assert "cookies" not in scrubbed["request"]
        assert scrubbed["request"]["headers"]["Authorization"] == "[REDACTED]"
        assert scrubbed["request"]["headers"]["X-CSRF-Token"] == "[REDACTED]"
        assert scrubbed["request"]["headers"]["User-Agent"] == "pytest"
        assert scrubbed["request"]["data"]["password"] == "[REDACTED]"
    finally:
        request_id_ctx.reset(token)
