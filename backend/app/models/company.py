"""SQLAlchemy ORM models for VentureVerse Company-Life Simulator (employees, messages, assignments, NL decisions)."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    JSON,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin


class CompanyEmployee(TimestampMixin, Base):
    """Persistent in-game AI manager or employee working inside a player's startup company."""

    __tablename__ = "company_employees"
    __table_args__ = (
        CheckConstraint(
            "work_status IN ('working', 'in_meeting', 'waiting_for_founder', 'crisis_response', 'available')",
            name="company_employee_status_valid",
        ),
        UniqueConstraint("session_id", "role_key", name="uq_company_employee_session_role"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    session_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("game_sessions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    startup_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("startups.id", ondelete="SET NULL"), nullable=True, index=True
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    role_key: Mapped[str] = mapped_column(String(60), nullable=False)
    role_title: Mapped[str] = mapped_column(String(120), nullable=False)
    department: Mapped[str] = mapped_column(String(60), nullable=False)
    room_id: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    responsibilities: Mapped[str] = mapped_column(Text, nullable=False)
    work_status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="working", server_default="working"
    )
    current_task: Mapped[str] = mapped_column(String(240), nullable=False, default="")
    salary_inr: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), nullable=False, default=Decimal("45000.00"), server_default="45000.00"
    )
    morale: Mapped[int] = mapped_column(Integer, nullable=False, default=78, server_default="78")
    avatar_color: Mapped[str] = mapped_column(String(24), nullable=False, default="#37D6C0")


class CompanyAssignment(TimestampMixin, Base):
    """Real department work assignment issued by an AI manager to the founder."""

    __tablename__ = "company_assignments"
    __table_args__ = (
        CheckConstraint(
            "status IN ('open', 'in_progress', 'completed')",
            name="company_assignment_status_valid",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    session_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("game_sessions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    startup_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("startups.id", ondelete="SET NULL"), nullable=True, index=True
    )
    employee_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("company_employees.id", ondelete="SET NULL"), nullable=True, index=True
    )
    department: Mapped[str] = mapped_column(String(60), nullable=False)
    room_id: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    context: Mapped[str] = mapped_column(Text, nullable=False)
    objective: Mapped[str] = mapped_column(Text, nullable=False)
    budget_limit_inr: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), nullable=False, default=Decimal("0.00"), server_default="0.00"
    )
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="open", server_default="open"
    )
    due_turn: Mapped[int] = mapped_column(Integer, nullable=False, default=2, server_default="2")
    reward_xp: Mapped[int] = mapped_column(Integer, nullable=False, default=75, server_default="75")
    result_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class NaturalLanguageDecision(TimestampMixin, Base):
    """Validated natural-language business decision proposal requiring explicit founder confirmation."""

    __tablename__ = "natural_language_decisions"
    __table_args__ = (
        CheckConstraint(
            "validation_status IN ('valid', 'rejected')",
            name="nl_decision_validation_status_valid",
        ),
        CheckConstraint(
            "status IN ('pending_confirmation', 'executed', 'cancelled', 'rejected')",
            name="nl_decision_status_valid",
        ),
        UniqueConstraint("user_id", "idempotency_key", name="uq_nl_decision_user_idempotency"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    session_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("game_sessions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    startup_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("startups.id", ondelete="SET NULL"), nullable=True, index=True
    )
    assignment_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("company_assignments.id", ondelete="SET NULL"), nullable=True
    )
    idempotency_key: Mapped[str] = mapped_column(String(128), nullable=False)
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    parsed_intent: Mapped[str] = mapped_column(String(80), nullable=False)
    department: Mapped[str] = mapped_column(String(60), nullable=False)
    proposed_operation_json: Mapped[dict[str, Any]] = mapped_column(
        JSON, nullable=False, default=dict
    )
    validation_status: Mapped[str] = mapped_column(String(20), nullable=False)
    validation_notes: Mapped[str] = mapped_column(Text, nullable=False)
    requires_confirmation: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="pending_confirmation", server_default="pending_confirmation"
    )
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    executed_decision_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("student_decisions.id", ondelete="SET NULL"), nullable=True
    )
    simulation_outcome_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)


class CompanyMessage(TimestampMixin, Base):
    """Persistent in-game company inbox & threaded conversations with AI managers/employees."""

    __tablename__ = "company_messages"
    __table_args__ = (
        CheckConstraint(
            "sender_type IN ('employee', 'founder', 'system')",
            name="company_message_sender_type_valid",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    session_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("game_sessions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    startup_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("startups.id", ondelete="SET NULL"), nullable=True, index=True
    )
    employee_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("company_employees.id", ondelete="SET NULL"), nullable=True, index=True
    )
    assignment_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("company_assignments.id", ondelete="SET NULL"), nullable=True
    )
    proposed_decision_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("natural_language_decisions.id", ondelete="SET NULL"), nullable=True
    )
    sender_type: Mapped[str] = mapped_column(String(20), nullable=False)
    sender_name: Mapped[str] = mapped_column(String(120), nullable=False)
    sender_role: Mapped[str] = mapped_column(String(120), nullable=False)
    department: Mapped[str] = mapped_column(String(60), nullable=False)
    room_id: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    ai_source: Mapped[str] = mapped_column(
        String(30), nullable=False, default="system", server_default="system"
    )
    is_read: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )


class FounderJourneyProgress(TimestampMixin, Base):
    """Persistent 15-stage guided founder journey and project budget per startup session."""

    __tablename__ = "founder_journey_progress"
    __table_args__ = (
        UniqueConstraint("session_id", name="uq_founder_journey_session"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    session_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("game_sessions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    current_stage: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    completed_stages_json: Mapped[list[int]] = mapped_column(JSON, nullable=False, default=list)
    stage_outcomes_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    project_name: Mapped[str | None] = mapped_column(String(160), nullable=True)
    project_budget_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)


class DelegatedTask(TimestampMixin, Base):
    """Real work delegated by the founder to a specific company employee with deadline & consequences."""

    __tablename__ = "delegated_tasks"
    __table_args__ = (
        CheckConstraint(
            "status IN ('assigned', 'in_progress', 'completed', 'late', 'failed')",
            name="delegated_task_status_valid",
        ),
        CheckConstraint(
            "priority IN ('low', 'medium', 'high')",
            name="delegated_task_priority_valid",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    session_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("game_sessions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("company_employees.id", ondelete="CASCADE"), nullable=False, index=True
    )
    department: Mapped[str] = mapped_column(String(60), nullable=False)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    instructions: Mapped[str] = mapped_column(Text, nullable=False)
    priority: Mapped[str] = mapped_column(String(20), nullable=False, default="medium", server_default="medium")
    due_turn: Mapped[int] = mapped_column(Integer, nullable=False, default=2, server_default="2")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="assigned", server_default="assigned")
    progress_percent: Mapped[int] = mapped_column(Integer, nullable=False, default=15, server_default="15")
    employee_response: Mapped[str] = mapped_column(Text, nullable=False, default="")
    outcome_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    consequence_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class StakeholderMeeting(TimestampMixin, Base):
    """Interactive Boardroom meeting with investors & stakeholders affecting the live simulation."""

    __tablename__ = "stakeholder_meetings"
    __table_args__ = (
        CheckConstraint(
            "status IN ('invited', 'in_progress', 'approved', 'rejected', 'negotiated')",
            name="stakeholder_meeting_status_valid",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    session_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("game_sessions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    stakeholder_name: Mapped[str] = mapped_column(String(120), nullable=False)
    stakeholder_role: Mapped[str] = mapped_column(String(120), nullable=False)
    project_proposal_summary: Mapped[str] = mapped_column(Text, nullable=False)
    proposed_budget_inr: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), nullable=False, default=Decimal("100000.00"), server_default="100000.00"
    )
    expected_revenue_inr: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), nullable=False, default=Decimal("180000.00"), server_default="180000.00"
    )
    funding_requested_inr: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), nullable=False, default=Decimal("150000.00"), server_default="150000.00"
    )
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="invited", server_default="invited")
    questions_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    founder_responses_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    negotiated_terms_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    final_decision: Mapped[str | None] = mapped_column(String(60), nullable=True)
    simulation_impact_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class MultiDeptCrisis(TimestampMixin, Base):
    """State-driven company crisis requiring multi-department collaboration and confirmed resolution."""

    __tablename__ = "multi_dept_crises"
    __table_args__ = (
        CheckConstraint(
            "status IN ('active', 'responding', 'resolved')",
            name="multi_dept_crisis_status_valid",
        ),
        CheckConstraint(
            "severity IN ('medium', 'high', 'critical')",
            name="multi_dept_crisis_severity_valid",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    session_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("game_sessions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    crisis_type: Mapped[str] = mapped_column(String(60), nullable=False)
    severity: Mapped[str] = mapped_column(String(20), nullable=False, default="high", server_default="high")
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    trigger_metrics_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="active", server_default="active")
    department_contributions_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    selected_actions_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    delegated_task_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    final_outcome_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class CompanyScenarioEvent(TimestampMixin, Base):
    """Persistent dynamic startup-specific business problem, question, or stakeholder conversation."""

    __tablename__ = "company_scenario_events"
    __table_args__ = (
        CheckConstraint(
            "status IN ('open', 'in_discussion', 'resolved', 'escalated', 'expired')",
            name="company_scenario_event_status_valid",
        ),
        CheckConstraint(
            "severity IN ('low', 'medium', 'high', 'critical')",
            name="company_scenario_event_severity_valid",
        ),
        CheckConstraint(
            "difficulty IN ('beginner', 'intermediate', 'advanced')",
            name="company_scenario_event_difficulty_valid",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    session_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("game_sessions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    startup_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("startups.id", ondelete="SET NULL"), nullable=True, index=True
    )
    template_key: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    industry_code: Mapped[str] = mapped_column(String(40), nullable=False, default="general", server_default="general")
    category: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    department: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    stakeholder_type: Mapped[str] = mapped_column(String(40), nullable=False)
    stakeholder_name: Mapped[str] = mapped_column(String(120), nullable=False)
    stakeholder_role: Mapped[str] = mapped_column(String(120), nullable=False)
    customer_personality: Mapped[str | None] = mapped_column(String(40), nullable=True)
    severity: Mapped[str] = mapped_column(String(20), nullable=False, default="medium", server_default="medium")
    difficulty: Mapped[str] = mapped_column(String(20), nullable=False, default="beginner", server_default="beginner")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="open", server_default="open")
    turn_triggered: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    situation: Mapped[str] = mapped_column(Text, nullable=False)
    why_it_matters: Mapped[str] = mapped_column(Text, nullable=False)
    founder_prompt: Mapped[str] = mapped_column(Text, nullable=False)
    options_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    conversation_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    selected_option_key: Mapped[str | None] = mapped_column(String(60), nullable=True)
    custom_response: Mapped[str | None] = mapped_column(Text, nullable=True)
    cash_delta_inr: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), nullable=False, default=Decimal("0.00"), server_default="0.00"
    )
    revenue_delta_inr: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), nullable=False, default=Decimal("0.00"), server_default="0.00"
    )
    expense_delta_inr: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), nullable=False, default=Decimal("0.00"), server_default="0.00"
    )
    consequences_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    learning_feedback: Mapped[str | None] = mapped_column(Text, nullable=True)
    ai_source: Mapped[str] = mapped_column(
        String(40), nullable=False, default="deterministic_engine", server_default="deterministic_engine"
    )
    escalation_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    unlocked_opportunity_key: Mapped[str | None] = mapped_column(String(100), nullable=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
