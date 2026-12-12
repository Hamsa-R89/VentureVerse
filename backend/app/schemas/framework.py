"""Pydantic v2 schemas for Theory-to-Reality business frameworks and learning journeys."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class LearningJourneyResponse(BaseModel):
    """Official VentureVerse learning journey metadata served from the backend."""

    model_config = ConfigDict(extra="forbid")

    slug: Literal["connect_the_dots", "decision_arena", "theory_to_reality"]
    title: str
    tagline: str
    description: str
    recommended_for: str
    primary_workspace_route: str
    mission_codes: list[str]


class FrameworkAnalysisCreateRequest(BaseModel):
    """Create a persisted SWOT, Customer Segmentation, or Break-Even framework analysis."""

    model_config = ConfigDict(extra="forbid")

    framework_type: Literal["swot", "customer_segmentation", "break_even"]
    title: str = Field(min_length=3, max_length=200)
    mission_id: uuid.UUID | None = None
    content_json: dict[str, Any]
    summary_notes: str = Field(min_length=10, max_length=3000)


class FrameworkAnalysisUpdateRequest(BaseModel):
    """Update an owned framework analysis while archiving prior revision."""

    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=3, max_length=200)
    content_json: dict[str, Any] | None = None
    summary_notes: str | None = Field(default=None, min_length=10, max_length=3000)


class FrameworkAnalysisResponse(BaseModel):
    """Persisted business framework analysis with deterministic calculated metrics and revision history."""

    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID
    session_id: uuid.UUID
    user_id: uuid.UUID
    mission_id: uuid.UUID | None
    framework_type: str
    title: str
    content_json: dict[str, Any]
    calculated_metrics_json: dict[str, Any]
    summary_notes: str
    revision_number: int
    revision_history: list[dict[str, Any]]
    created_at: datetime
    updated_at: datetime
