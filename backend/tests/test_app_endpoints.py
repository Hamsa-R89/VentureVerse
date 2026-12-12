"""Tests for FastAPI startup, root, health, readiness, CORS, and error handling."""

from __future__ import annotations

from fastapi import status
from fastapi.testclient import TestClient

from app.core.exceptions import DatabaseConnectionError
from app.main import create_app


def test_root_endpoint(client_with_working_db: TestClient) -> None:
    """Root endpoint returns service metadata and API navigation URLs."""
    response = client_with_working_db.get("/")
    assert response.status_code == status.HTTP_200_OK
    payload = response.json()
    assert payload["name"] == "VentureVerse Test API"
    assert payload["version"] == "0.1.0-test"
    assert payload["api_v1_prefix"] == "/api/v1"
    assert payload["health_url"] == "/api/v1/health"
    assert payload["readiness_url"] == "/api/v1/ready"


def test_openapi_schema_loads(client_with_working_db: TestClient) -> None:
    """OpenAPI schema is generated and exposes root, health, and readiness paths."""
    response = client_with_working_db.get("/openapi.json")
    assert response.status_code == status.HTTP_200_OK
    schema = response.json()
    assert "/" in schema["paths"]
    assert "/api/v1/health" in schema["paths"]
    assert "/api/v1/ready" in schema["paths"]


def test_health_endpoint_succeeds_when_db_working(client_with_working_db: TestClient) -> None:
    """Health endpoint returns 200 OK reporting process liveness."""
    response = client_with_working_db.get("/api/v1/health")
    assert response.status_code == status.HTTP_200_OK
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["service"] == "VentureVerse Test API"
    assert "timestamp" in payload


def test_health_endpoint_remains_ok_when_db_unavailable(client_with_unavailable_db: TestClient) -> None:
    """Health (liveness) stays 200 OK even when the database is unreachable."""
    response = client_with_unavailable_db.get("/api/v1/health")
    assert response.status_code == status.HTTP_200_OK
    assert response.json()["status"] == "ok"


def test_readiness_endpoint_ready_when_db_verified(client_with_working_db: TestClient) -> None:
    """Readiness returns 200 OK only when database connectivity is verified."""
    response = client_with_working_db.get("/api/v1/ready")
    assert response.status_code == status.HTTP_200_OK
    payload = response.json()
    assert payload["status"] == "ready"
    assert payload["dependencies"]["database"]["status"] == "up"


def test_readiness_endpoint_returns_503_when_db_unavailable(client_with_unavailable_db: TestClient) -> None:
    """Readiness returns 503 Service Unavailable and never leaks credentials when DB is down."""
    response = client_with_unavailable_db.get("/api/v1/ready")
    assert response.status_code == status.HTTP_503_SERVICE_UNAVAILABLE
    payload = response.json()
    assert payload["status"] == "not_ready"
    assert payload["dependencies"]["database"]["status"] == "down"
    assert "supersecret" not in response.text


def test_cors_headers_applied(client_with_working_db: TestClient) -> None:
    """Configured CORS origins receive Access-Control-Allow-Origin headers."""
    response = client_with_working_db.get(
        "/api/v1/health",
        headers={"Origin": "http://localhost:3000"},
    )
    assert response.status_code == status.HTTP_200_OK
    assert response.headers.get("access-control-allow-origin") == "http://localhost:3000"


def test_centralized_exception_handler(test_settings, sqlite_db_manager) -> None:  # type: ignore[no-untyped-def]
    """Custom AppException is serialized into the standard error envelope."""
    application = create_app(settings=test_settings, db_manager=sqlite_db_manager)

    @application.get("/_test_db_error")
    def trigger_error() -> None:
        raise DatabaseConnectionError("Simulated outage")

    with TestClient(application) as client:
        response = client.get("/_test_db_error")
    assert response.status_code == status.HTTP_503_SERVICE_UNAVAILABLE
    assert response.json() == {
        "error": {
            "code": "database_unavailable",
            "message": "Simulated outage",
        }
    }
