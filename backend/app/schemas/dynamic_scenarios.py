"""Pydantic schemas for Dynamic Startup-Specific Scenarios, Conversations & Real-World Problems."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ScenarioOptionSchema(BaseModel):
    option_key: str
    label: str
    description: str
    approach_type: str
    estimated_cash_delta_inr: Decimal = Decimal("0.00")
    estimated_revenue_delta_inr: Decimal = Decimal("0.00")
    estimated_expense_delta_inr: Decimal = Decimal("0.00")
    customer_delta: int = 0
    morale_delta: int = 0
    reputation_delta: int = 0
    satisfaction_delta: int = 0
    quality_score: int = 75
    learning_takeaway: str


class ScenarioConversationTurn(BaseModel):
    speaker_type: str  # stakeholder | founder | mentor
    speaker_name: str
    speaker_role: str
    message: str
    follow_up_question: str | None = None
    ai_source: str = "deterministic_engine"
    timestamp: str


class CompanyScenarioEventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    session_id: uuid.UUID
    startup_id: uuid.UUID | None = None
    template_key: str
    industry_code: str
    category: str
    department: str
    stakeholder_type: str
    stakeholder_name: str
    stakeholder_role: str
    customer_personality: str | None = None
    severity: str
    difficulty: str
    status: str
    turn_triggered: int
    title: str
    situation: str
    why_it_matters: str
    founder_prompt: str
    options_json: list[dict[str, Any]]
    conversation_json: list[dict[str, Any]]
    selected_option_key: str | None = None
    custom_response: str | None = None
    cash_delta_inr: Decimal
    revenue_delta_inr: Decimal
    expense_delta_inr: Decimal
    consequences_json: dict[str, Any] | None = None
    learning_feedback: str | None = None
    ai_source: str
    escalation_count: int
    unlocked_opportunity_key: str | None = None
    resolved_at: datetime | None = None
    created_at: datetime


class GenerateScenarioRequest(BaseModel):
    session_id: uuid.UUID | None = None
    category: str | None = Field(default=None, max_length=60)
    department: str | None = Field(default=None, max_length=60)
    stakeholder_type: str | None = Field(default=None, max_length=40)
    customer_personality: str | None = Field(default=None, max_length=40)


class DiscussScenarioRequest(BaseModel):
    message: str = Field(min_length=3, max_length=1500)


class DiscussScenarioResponse(BaseModel):
    event: CompanyScenarioEventResponse
    stakeholder_reply: str
    follow_up_question: str
    reasoning_feedback: str
    ai_source: str


class ResolveScenarioRequest(BaseModel):
    option_key: str | None = Field(default=None, max_length=60)
    custom_response: str | None = Field(default=None, max_length=1500)


class RecommendedLearningActivity(BaseModel):
    concept: str
    reason: str
    route_label: str
    route_path: str


class ResolveScenarioResponse(BaseModel):
    event: CompanyScenarioEventResponse
    updated_cash_balance: Decimal
    updated_revenue: Decimal
    updated_expenses: Decimal
    updated_active_customers: int
    updated_team_morale: Decimal
    updated_brand_reputation: Decimal
    xp_awarded: int
    learning_feedback: str
    recommended_learning_activity: RecommendedLearningActivity | None = None
    unlocked_opportunity: CompanyScenarioEventResponse | None = None


class EscalationCheckResponse(BaseModel):
    escalated_count: int
    escalated_events: list[CompanyScenarioEventResponse]
    updated_cash_balance: Decimal
    updated_brand_reputation: Decimal
