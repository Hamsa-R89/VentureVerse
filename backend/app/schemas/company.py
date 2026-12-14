"""Pydantic v2 schemas for VentureVerse Company-Life Simulator."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class CompanyEmployeeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID
    name: str
    role_key: str
    role_title: str
    department: str
    room_id: str
    responsibilities: str
    work_status: str
    current_task: str
    salary_inr: Decimal
    morale: int
    avatar_color: str


class CompanyAssignmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID
    employee_id: uuid.UUID | None
    department: str
    room_id: str
    title: str
    context: str
    objective: str
    budget_limit_inr: Decimal
    status: str
    due_turn: int
    reward_xp: int
    result_summary: str | None
    completed_at: datetime | None
    created_at: datetime


class NaturalLanguageDecisionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID
    session_id: uuid.UUID
    assignment_id: uuid.UUID | None
    idempotency_key: str
    raw_text: str
    parsed_intent: str
    department: str
    proposed_operation_json: dict[str, Any]
    validation_status: str
    validation_notes: str
    requires_confirmation: bool
    status: str
    confirmed_at: datetime | None
    executed_decision_id: uuid.UUID | None
    simulation_outcome_json: dict[str, Any] | None
    created_at: datetime


class CompanyMessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID
    employee_id: uuid.UUID | None
    assignment_id: uuid.UUID | None
    proposed_decision_id: uuid.UUID | None
    sender_type: str
    sender_name: str
    sender_role: str
    department: str
    room_id: str
    body: str
    ai_source: str
    is_read: bool
    created_at: datetime


class RoomActivityStatus(BaseModel):
    model_config = ConfigDict(extra="forbid")

    room_id: str
    department: str
    unread_messages: int
    open_assignments: int
    employee_count: int
    meeting_active: bool
    crisis_active: bool
    status_label: str


class StoryChapterInfo(BaseModel):
    model_config = ConfigDict(extra="forbid")

    chapter_number: int
    title: str
    objective: str
    completed: bool
    current: bool


class CompanyStateResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: uuid.UUID
    startup_id: uuid.UUID | None
    startup_name: str
    industry_code: str
    turn_number: int
    cash_balance: Decimal
    cumulative_revenue: Decimal
    cumulative_expenses: Decimal
    active_customers: int
    team_morale: Decimal
    brand_reputation: Decimal
    customer_satisfaction: Decimal
    unread_count: int
    open_assignments_count: int
    active_crises_count: int
    story_chapter: int
    story_chapters: list[StoryChapterInfo]
    employees: list[CompanyEmployeeResponse]
    assignments: list[CompanyAssignmentResponse]
    messages: list[CompanyMessageResponse]
    pending_decisions: list[NaturalLanguageDecisionResponse]
    room_activity: dict[str, RoomActivityStatus]


class SendCompanyMessageRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: uuid.UUID | None = None
    employee_id: uuid.UUID
    assignment_id: uuid.UUID | None = None
    body: str = Field(min_length=2, max_length=2000)
    idempotency_key: str | None = Field(default=None, min_length=4, max_length=128)


class SendCompanyMessageResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    founder_message: CompanyMessageResponse
    reply_message: CompanyMessageResponse
    proposed_decision: NaturalLanguageDecisionResponse | None = None


class ProposeNaturalDecisionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: uuid.UUID | None = None
    employee_id: uuid.UUID | None = None
    assignment_id: uuid.UUID | None = None
    raw_text: str = Field(min_length=4, max_length=2000)
    idempotency_key: str = Field(min_length=4, max_length=128)


class ConfirmDecisionResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision: NaturalLanguageDecisionResponse
    manager_followup: CompanyMessageResponse
    cash_before: Decimal
    cash_after: Decimal
    turn_after: int
    xp_awarded: int
    assignment_completed: bool


class HireEmployeeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: uuid.UUID | None = None
    name: str = Field(min_length=2, max_length=100)
    role_title: str = Field(min_length=2, max_length=100)
    department: Literal["Marketing", "Finance", "Sales", "Product", "Operations", "HR", "Support"]
    salary_inr: Decimal = Field(ge=Decimal("15000.00"), le=Decimal("250000.00"))
