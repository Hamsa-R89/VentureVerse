"""Pydantic v2 schemas for 15-stage founder journey, delegation, boardroom, multi-dept crisis & department work."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class FounderStageItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    stage_number: int
    title: str
    simple_goal: str
    why_it_matters: str
    target_tab: str
    target_room: str
    completed: bool
    current: bool
    outcome_note: str | None = None


class FounderJourneyResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: uuid.UUID
    startup_name: str
    current_stage: int
    completed_count: int
    total_stages: int
    project_name: str | None
    project_budget: dict[str, Any] | None
    stages: list[FounderStageItem]


class ProjectBudgetRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: uuid.UUID | None = None
    project_name: str = Field(min_length=3, max_length=150)
    marketing_budget_inr: Decimal = Field(ge=Decimal("0.00"))
    operations_budget_inr: Decimal = Field(ge=Decimal("0.00"))
    product_budget_inr: Decimal = Field(ge=Decimal("0.00"))
    hr_budget_inr: Decimal = Field(ge=Decimal("0.00"))
    expected_revenue_inr: Decimal = Field(gt=Decimal("0.00"))


class AdvanceJourneyStageRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: uuid.UUID | None = None
    stage_number: int = Field(ge=1, le=15)
    note: str | None = Field(default=None, max_length=400)


class CreateDelegationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: uuid.UUID | None = None
    employee_id: uuid.UUID
    department: str = Field(min_length=2, max_length=60)
    title: str = Field(min_length=3, max_length=180)
    instructions: str = Field(min_length=5, max_length=1500)
    priority: Literal["low", "medium", "high"] = "medium"
    due_turn: int = Field(ge=1, le=50)


class DelegatedTaskResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID
    session_id: uuid.UUID
    employee_id: uuid.UUID
    employee_name: str | None = None
    employee_role: str | None = None
    department: str
    title: str
    instructions: str
    priority: str
    due_turn: int
    status: str
    progress_percent: int
    employee_response: str
    outcome_summary: str | None
    consequence_json: dict[str, Any] | None
    completed_at: datetime | None
    created_at: datetime


class AdvanceDelegationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: Literal["progress", "complete", "mark_late_failed"] = "complete"
    founder_review_note: str | None = Field(default=None, max_length=600)


class StakeholderMeetingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID
    session_id: uuid.UUID
    title: str
    stakeholder_name: str
    stakeholder_role: str
    project_proposal_summary: str
    proposed_budget_inr: Decimal
    expected_revenue_inr: Decimal
    funding_requested_inr: Decimal
    status: str
    questions_json: list[dict[str, Any]]
    founder_responses_json: dict[str, Any]
    negotiated_terms_json: dict[str, Any]
    final_decision: str | None
    simulation_impact_json: dict[str, Any] | None
    completed_at: datetime | None
    created_at: datetime


class BoardroomRespondRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    project_proposal_summary: str = Field(min_length=10, max_length=1500)
    proposed_budget_inr: Decimal = Field(gt=Decimal("0.00"))
    expected_revenue_inr: Decimal = Field(gt=Decimal("0.00"))
    funding_requested_inr: Decimal = Field(ge=Decimal("0.00"))
    equity_offered_percent: Decimal = Field(default=Decimal("8.00"), ge=Decimal("0.00"), le=Decimal("35.00"))
    answers: dict[str, str] = Field(default_factory=dict)


class BoardroomFinalizeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision: Literal["approve_with_investment", "self_fund_lean", "defer"]


class MultiDeptCrisisResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID
    session_id: uuid.UUID
    crisis_type: str
    severity: str
    title: str
    description: str
    trigger_metrics_json: dict[str, Any]
    status: str
    department_contributions_json: list[dict[str, Any]]
    selected_actions_json: list[dict[str, Any]]
    delegated_task_ids_json: list[str]
    final_outcome_json: dict[str, Any] | None
    resolved_at: datetime | None
    created_at: datetime


class ResolveMultiDeptCrisisRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    selected_departments: list[str] = Field(min_length=2, max_length=6)
    delegate_to_managers: bool = True
    founder_plan_summary: str = Field(min_length=5, max_length=1000)


class DepartmentActionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: uuid.UUID | None = None
    department: Literal["Finance", "Marketing", "Sales", "Product", "Operations", "HR", "Support"]
    action_key: str = Field(min_length=2, max_length=80)
    budget_inr: Decimal = Field(default=Decimal("0.00"), ge=Decimal("0.00"))
    notes: str = Field(default="", max_length=600)


class DepartmentActionResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    department: str
    action_key: str
    summary: str
    lesson_learned: str
    cash_before: Decimal
    cash_after: Decimal
    active_customers: int
    team_morale: Decimal
    customer_satisfaction: Decimal
    brand_reputation: Decimal
    xp_awarded: int
