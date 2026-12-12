"""Pydantic v2 schemas for Boardroom Crisis detection, reports, perspectives, options, and responses."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.session import BusinessStateResponse


class StakeholderPerspectiveResponse(BaseModel):
    """Structured executive perspective persisted for a crisis."""

    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID
    crisis_event_id: uuid.UUID | None
    turn_number: int
    stakeholder_role: str
    stakeholder_name: str
    title: str
    content: str
    sentiment: str
    is_read: bool
    created_at: datetime


class CrisisResponseOptionResponse(BaseModel):
    """Crisis-specific response strategy option available to the learner."""

    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID
    crisis_event_id: uuid.UUID
    option_code: str
    title: str
    description: str
    strategy_type: str
    estimated_cost: Decimal
    expected_effects: dict[str, Any]
    risk_level: str
    resolution_outcome: str


class BoardroomReportResponse(BaseModel):
    """Structured Boardroom Report separating factual metrics from business risks."""

    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID
    crisis_event_id: uuid.UUID
    session_id: uuid.UUID
    turn_number: int
    headline: str
    crisis_summary: str
    triggering_conditions: dict[str, Any]
    financial_metrics: dict[str, Any]
    operational_metrics: dict[str, Any]
    customer_impact: dict[str, Any]
    department_impact: dict[str, Any]
    contributing_decisions: list[dict[str, Any]]
    business_risks: list[str]
    response_options: list[CrisisResponseOptionResponse] = Field(default_factory=list)
    created_at: datetime


class CrisisResponseRecord(BaseModel):
    """Persisted learner crisis response and deterministic consequences."""

    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID
    crisis_event_id: uuid.UUID
    response_option_id: uuid.UUID
    session_id: uuid.UUID
    user_id: uuid.UUID
    decision_id: uuid.UUID | None
    executed_turn: int
    reasoning: str
    cost_incurred: Decimal
    outcome_status: str
    state_before: dict[str, Any]
    state_after: dict[str, Any]
    consequences_json: dict[str, Any]
    created_at: datetime


class CrisisEventSummaryResponse(BaseModel):
    """Crisis event overview."""

    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID
    session_id: uuid.UUID
    crisis_code: str
    category: str | None
    title: str
    description: str
    severity: str
    triggered_turn: int
    resolved_turn: int | None
    status: str
    trigger_metrics: dict[str, Any]
    created_at: datetime
    updated_at: datetime


class CrisisDetailResponse(CrisisEventSummaryResponse):
    """Full crisis details including boardroom report, stakeholder perspectives, options, and response."""

    boardroom_report: BoardroomReportResponse | None = None
    stakeholder_perspectives: list[StakeholderPerspectiveResponse] = Field(default_factory=list)
    response_options: list[CrisisResponseOptionResponse] = Field(default_factory=list)
    crisis_response: CrisisResponseRecord | None = None


class CrisisDetectionResponse(BaseModel):
    """Result of running deterministic crisis detection on a game session."""

    model_config = ConfigDict(extra="forbid")

    session_id: uuid.UUID
    evaluated_turn: int
    newly_triggered_count: int
    active_crises_count: int
    newly_triggered: list[CrisisEventSummaryResponse]
    active_crises: list[CrisisEventSummaryResponse]


class SubmitCrisisResponseRequest(BaseModel):
    """Learner crisis response submission."""

    model_config = ConfigDict(extra="forbid")

    option_code: str = Field(min_length=2, max_length=60)
    reasoning: str = Field(min_length=10, max_length=2000)
    idempotency_key: str | None = Field(default=None, min_length=4, max_length=128)


class CrisisResponseExecutionResponse(BaseModel):
    """Result returned after executing and persisting a crisis response."""

    model_config = ConfigDict(extra="forbid")

    crisis: CrisisEventSummaryResponse
    response: CrisisResponseRecord
    business_state: BusinessStateResponse


class CrisisStatusResponse(BaseModel):
    """Resolution status summary for a crisis event."""

    model_config = ConfigDict(extra="forbid")

    crisis_id: uuid.UUID
    crisis_code: str
    category: str | None
    severity: str
    status: str
    triggered_turn: int
    resolved_turn: int | None
    has_response: bool
    outcome_status: str | None = None
