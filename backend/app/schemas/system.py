"""Pydantic v2 response schemas for root, health, and readiness endpoints."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict


class RootResponse(BaseModel):
    """Metadata returned by the root endpoint."""

    model_config = ConfigDict(extra="forbid")

    name: str
    version: str
    environment: str
    api_v1_prefix: str
    docs_url: str | None
    health_url: str
    readiness_url: str


class HealthResponse(BaseModel):
    """Liveness response reporting application process health only."""

    model_config = ConfigDict(extra="forbid")

    status: Literal["ok"]
    service: str
    version: str
    environment: str
    timestamp: datetime


class DependencyStatus(BaseModel):
    """Status of an individual backing dependency (e.g. PostgreSQL)."""

    model_config = ConfigDict(extra="forbid")

    status: Literal["up", "down"]
    detail: str | None = None


class ReadinessResponse(BaseModel):
    """Readiness response reflecting verified backing service availability."""

    model_config = ConfigDict(extra="forbid")

    status: Literal["ready", "not_ready"]
    service: str
    version: str
    timestamp: datetime
    dependencies: dict[str, DependencyStatus]
