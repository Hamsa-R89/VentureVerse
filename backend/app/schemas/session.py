"""Pydantic v2 schemas for game sessions, business state, decisions, and snapshots."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class CreateSessionRequest(BaseModel):
    """Request to start a new game session for a scenario."""

    model_config = ConfigDict(extra="forbid")

    scenario_slug: str = Field(default="quickbite-bengaluru", min_length=2, max_length=100)


class BusinessStateResponse(BaseModel):
    """Current financial and operational state of a startup session."""

    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID
    session_id: uuid.UUID
    turn_number: int
    cash_balance: Decimal
    cumulative_revenue: Decimal
    cumulative_expenses: Decimal
    monthly_burn_rate: Decimal
    active_customers: int
    total_orders: int
    average_order_value: Decimal
    customer_acquisition_cost: Decimal
    customer_retention_rate: Decimal
    brand_reputation: Decimal
    market_share: Decimal
    operational_capacity: int
    team_morale: Decimal
    extra_metrics: dict[str, Any]
    updated_at: datetime


class GameSessionSummaryResponse(BaseModel):
    """Summary of a learner's game session."""

    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID
    user_id: uuid.UUID
    scenario_id: uuid.UUID
    scenario_slug: str | None = None
    startup_id: uuid.UUID | None = None
    startup_name: str | None = None
    industry_code: str | None = None
    session_number: int
    status: str
    current_turn: int
    started_at: datetime
    completed_at: datetime | None
    created_at: datetime
    updated_at: datetime


class GameSessionDetailResponse(GameSessionSummaryResponse):
    """Detailed game session response including live business state."""

    business_state: BusinessStateResponse | None = None


class DecisionSubmissionRequest(BaseModel):
    """Learner turn decision submitted to the deterministic simulation engine."""

    model_config = ConfigDict(extra="forbid")

    idempotency_key: str | None = Field(default=None, min_length=4, max_length=128)
    decision_type: Literal[
        "pricing",
        "marketing",
        "operations",
        "hiring",
        "funding",
        "crisis_response",
        "product",
        "strategy",
    ] = "strategy"
    summary: str = Field(min_length=3, max_length=300)
    rationale: str | None = Field(default=None, max_length=2000)
    marketing_spend: Decimal = Field(default=Decimal("0.00"), ge=Decimal("0.00"))
    delivery_capacity_investment: Decimal = Field(default=Decimal("0.00"), ge=Decimal("0.00"))
    team_investment: Decimal = Field(default=Decimal("0.00"), ge=Decimal("0.00"))
    tech_investment: Decimal = Field(default=Decimal("0.00"), ge=Decimal("0.00"))
    price_per_order: Decimal = Field(default=Decimal("320.00"), ge=Decimal("10.00"), le=Decimal("100000.00"))
    discount_percent: Decimal = Field(default=Decimal("0.00"), ge=Decimal("0.00"), le=Decimal("40.00"))


class StudentDecisionResponse(BaseModel):
    """Persisted learner decision and its calculated simulation outcome."""

    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID
    session_id: uuid.UUID
    user_id: uuid.UUID
    turn_number: int
    idempotency_key: str | None
    decision_type: str
    summary: str
    rationale: str | None
    financial_impact: Decimal
    decision_payload: dict[str, Any]
    outcome_payload: dict[str, Any]
    created_at: datetime


class MetricSnapshotResponse(BaseModel):
    """Turn-level business performance snapshot."""

    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID
    session_id: uuid.UUID
    turn_number: int
    cash_balance: Decimal
    period_revenue: Decimal
    period_expenses: Decimal
    net_profit: Decimal
    active_customers: int
    orders_fulfilled: int
    customer_acquisition_cost: Decimal
    customer_retention_rate: Decimal
    brand_reputation: Decimal
    market_share: Decimal
    metrics_payload: dict[str, Any]
    created_at: datetime


class DecisionExecutionResponse(BaseModel):
    """Response returned after executing and persisting a simulation decision."""

    model_config = ConfigDict(extra="forbid")

    session_id: uuid.UUID
    status: str
    executed_turn: int
    next_turn: int
    decision: StudentDecisionResponse
    business_state: BusinessStateResponse
    snapshot: MetricSnapshotResponse


class SessionResultResponse(BaseModel):
    """Final consolidated session result generated on completion."""

    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID
    session_id: uuid.UUID
    user_id: uuid.UUID
    scenario_id: uuid.UUID
    final_cash_balance: Decimal
    total_revenue: Decimal
    total_profit: Decimal
    final_market_share: Decimal
    overall_score: Decimal
    financial_score: Decimal
    marketing_score: Decimal
    crisis_score: Decimal
    learning_mastery_score: Decimal
    outcome_status: str
    executive_summary: str | None
    highlights_json: dict[str, Any]
    created_at: datetime


class CompleteSessionResponse(BaseModel):
    """Response returned when completing a game session."""

    model_config = ConfigDict(extra="forbid")

    session: GameSessionSummaryResponse
    result: SessionResultResponse
