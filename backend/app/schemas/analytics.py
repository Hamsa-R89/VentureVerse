"""Pydantic v2 schemas for Reflections, Mission Progression, Session Results, Learner Progress, and Strategy Comparison."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.ai import LearningEvaluationRecordResponse
from app.schemas.crisis import CrisisEventSummaryResponse
from app.schemas.marketing import CampaignExecutionResultResponse
from app.schemas.session import (
    BusinessStateResponse,
    GameSessionSummaryResponse,
    MetricSnapshotResponse,
    SessionResultResponse,
    StudentDecisionResponse,
)


# ---------------------------------------------------------------------------
# Learner Reflections
# ---------------------------------------------------------------------------


class ReflectionCreateRequest(BaseModel):
    """Genuine learner reflection submission."""

    model_config = ConfigDict(extra="forbid")

    mission_id: uuid.UUID | None = None
    decision_id: uuid.UUID | None = None
    decision_made: str = Field(min_length=10, max_length=2000)
    decision_reasoning: str = Field(min_length=10, max_length=2000)
    expected_outcome: str = Field(min_length=10, max_length=2000)
    actual_outcome: str = Field(min_length=10, max_length=2000)
    key_learning: str = Field(min_length=10, max_length=2000)
    next_time_change: str = Field(min_length=10, max_length=2000)


class ReflectionUpdateRequest(BaseModel):
    """Partial update to an owned learner reflection (previous revision is archived)."""

    model_config = ConfigDict(extra="forbid")

    decision_made: str | None = Field(default=None, min_length=10, max_length=2000)
    decision_reasoning: str | None = Field(default=None, min_length=10, max_length=2000)
    expected_outcome: str | None = Field(default=None, min_length=10, max_length=2000)
    actual_outcome: str | None = Field(default=None, min_length=10, max_length=2000)
    key_learning: str | None = Field(default=None, min_length=10, max_length=2000)
    next_time_change: str | None = Field(default=None, min_length=10, max_length=2000)


class ReflectionResponse(BaseModel):
    """Persisted learner reflection with revision audit trail."""

    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID
    session_id: uuid.UUID
    user_id: uuid.UUID
    mission_id: uuid.UUID | None
    decision_id: uuid.UUID | None
    decision_made: str
    decision_reasoning: str
    expected_outcome: str
    actual_outcome: str
    key_learning: str
    next_time_change: str
    revision_number: int
    revision_history: list[dict[str, Any]]
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------------------
# Mission Progression
# ---------------------------------------------------------------------------


class MissionObjectiveCheckItem(BaseModel):
    """Granular, PostgreSQL-verified status of a single mission objective."""

    model_config = ConfigDict(extra="forbid")

    key: str
    label: str
    is_met: bool
    required_action: str
    target_route_suffix: str
    current_value: str
    required_value: str
    missing_explanation: str | None = None


class MissionProgressItemResponse(BaseModel):
    """Ordered mission status, live objective checklist, and completion evidence for a game session."""

    model_config = ConfigDict(extra="forbid")

    progress_id: uuid.UUID
    mission_id: uuid.UUID
    code: str
    title: str
    description: str
    mission_type: str
    sequence_order: int
    target_turn: int
    objectives_json: dict[str, Any]
    status: str
    started_at: datetime | None
    completed_at: datetime | None
    completion_evidence: dict[str, Any]
    objective_checks: list[MissionObjectiveCheckItem] = Field(default_factory=list)
    ready_to_complete: bool = False
    observed_evidence: dict[str, Any] = Field(default_factory=dict)


class MissionCompletionResponse(BaseModel):
    """Result returned when a mission is verified and completed."""

    model_config = ConfigDict(extra="forbid")

    completed_mission: MissionProgressItemResponse
    next_mission: MissionProgressItemResponse | None = None


# ---------------------------------------------------------------------------
# Comprehensive Session Results
# ---------------------------------------------------------------------------


class SessionFullResultResponse(BaseModel):
    """Complete session result separating deterministic simulation facts from AI observations."""

    model_config = ConfigDict(extra="forbid")

    session: GameSessionSummaryResponse
    is_completed: bool
    persisted_result: SessionResultResponse | None
    simulated_outcomes: dict[str, Any]
    business_state: BusinessStateResponse
    snapshots: list[MetricSnapshotResponse]
    decisions: list[StudentDecisionResponse]
    campaigns: list[CampaignExecutionResultResponse]
    crises: list[CrisisEventSummaryResponse]
    missions: list[MissionProgressItemResponse]
    reflections: list[ReflectionResponse]
    evaluations: list[LearningEvaluationRecordResponse]
    ai_observations: dict[str, Any]


# ---------------------------------------------------------------------------
# Learner Progress Dashboard
# ---------------------------------------------------------------------------


class ConceptMasteryItem(BaseModel):
    """Concept-level mastery derived from latest persisted evaluations."""

    model_config = ConfigDict(extra="forbid")

    concept_id: uuid.UUID
    concept_slug: str
    concept_name: str
    latest_score: Decimal
    mastery_level: str
    evaluation_count: int
    last_evaluated_at: datetime


class LearningTrendPoint(BaseModel):
    """Chronological evaluation score point for progress trends."""

    model_config = ConfigDict(extra="forbid")

    evaluation_id: uuid.UUID
    session_id: uuid.UUID
    evaluation_scope: str
    score: Decimal
    mastery_level: str
    created_at: datetime


class LearnerProgressDashboardResponse(BaseModel):
    """Database-backed progress analytics for the authenticated learner."""

    model_config = ConfigDict(extra="forbid")

    total_sessions_started: int
    sessions_completed: int
    missions_completed: int
    total_missions_tracked: int
    mission_completion_rate: Decimal | None
    total_evaluations: int
    average_evaluation_score: Decimal | None
    dimension_averages: dict[str, Decimal | None]
    concept_mastery: list[ConceptMasteryItem]
    learning_trends: list[LearningTrendPoint]
    evaluation_history: list[LearningEvaluationRecordResponse]
    recent_activity: list[dict[str, Any]]
    methodology_notes: dict[str, str]


# ---------------------------------------------------------------------------
# Replay & Strategy Comparison
# ---------------------------------------------------------------------------


class MetricDelta(BaseModel):
    """Exact Decimal comparison between a baseline session and a compared session."""

    model_config = ConfigDict(extra="forbid")

    baseline_value: Decimal
    compared_value: Decimal
    absolute_diff: Decimal
    percent_change: Decimal | None


class ComparedSessionSummary(BaseModel):
    """Persisted metrics & strategy profile for a single session in a comparison."""

    model_config = ConfigDict(extra="forbid")

    session_id: uuid.UUID
    session_number: int
    status: str
    current_turn: int
    final_cash_balance: Decimal
    cumulative_revenue: Decimal
    cumulative_expenses: Decimal
    net_profit: Decimal
    total_orders: int
    delivery_capacity: int
    customer_satisfaction: Decimal
    decisions_count: int
    campaigns_launched: int
    crises_responded: int
    average_evaluation_score: Decimal | None
    dimension_averages: dict[str, Decimal | None]


class SessionPairDelta(BaseModel):
    """Calculated differences between baseline session and another session."""

    model_config = ConfigDict(extra="forbid")

    baseline_session_id: uuid.UUID
    compared_session_id: uuid.UUID
    financial_deltas: dict[str, MetricDelta]
    operational_deltas: dict[str, MetricDelta]
    strategy_notes: list[str]


class SessionComparisonResponse(BaseModel):
    """Strategy comparison across 2–4 compatible sessions owned by the authenticated learner."""

    model_config = ConfigDict(extra="forbid")

    scenario_slug: str
    initial_capital: Decimal
    currency_code: str
    sessions: list[ComparedSessionSummary]
    deltas_vs_baseline: list[SessionPairDelta]
    disclaimer: str
