"""Health (liveness) and readiness endpoints under /api/v1."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Response, status

from app.api.deps import get_app_settings, get_database_manager
from app.core.config import Settings
from app.database.session import DatabaseManager
from app.schemas.system import DependencyStatus, HealthResponse, ReadinessResponse

router = APIRouter(tags=["System"])


@router.get(
    "/health",
    response_model=HealthResponse,
    status_code=status.HTTP_200_OK,
    summary="Application liveness check",
    description="Reports whether the FastAPI application process is alive. Does not query external dependencies.",
)
def health_check(settings: Settings = Depends(get_app_settings)) -> HealthResponse:
    """Return process liveness status."""
    return HealthResponse(
        status="ok",
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
        timestamp=datetime.now(timezone.utc),
    )


@router.get(
    "/ready",
    response_model=ReadinessResponse,
    responses={
        status.HTTP_200_OK: {"description": "Application and database are ready."},
        status.HTTP_503_SERVICE_UNAVAILABLE: {"description": "One or more critical dependencies are unavailable."},
    },
    summary="Application readiness check",
    description="Actively verifies database connectivity before reporting ready.",
)
def readiness_check(
    response: Response,
    settings: Settings = Depends(get_app_settings),
    db_manager: DatabaseManager = Depends(get_database_manager),
) -> ReadinessResponse:
    """Verify database connectivity and report readiness accurately."""
    db_ok, db_error = db_manager.check_connection()
    if not db_ok:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return ReadinessResponse(
            status="not_ready",
            service=settings.app_name,
            version=settings.app_version,
            timestamp=datetime.now(timezone.utc),
            dependencies={
                "database": DependencyStatus(
                    status="down",
                    detail=db_error or "Database connection could not be verified.",
                )
            },
        )

    return ReadinessResponse(
        status="ready",
        service=settings.app_name,
        version=settings.app_version,
        timestamp=datetime.now(timezone.utc),
        dependencies={
            "database": DependencyStatus(status="up", detail="Connection verified."),
        },
    )
