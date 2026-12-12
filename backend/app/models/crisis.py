"""Boardroom crisis, report, stakeholder perspective, learner decision, and crisis response ORM models."""

from __future__ import annotations

import uuid
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, JSONBType, TimestampMixin, default_json_dict

if TYPE_CHECKING:
    from app.models.learning import LearningEvaluation
    from app.models.scenario import Mission
    from app.models.session import GameSession
    from app.models.user import User


class CrisisEvent(TimestampMixin, Base):
    """Session-scoped Boardroom Crisis incident triggered deterministically by business performance."""

    __tablename__ = "crisis_events"
    __table_args__ = (
        CheckConstraint("severity IN ('low', 'medium', 'high', 'critical')", name="severity_valid"),
        CheckConstraint("triggered_turn >= 1", name="triggered_turn_positive"),
        CheckConstraint(
            "resolved_turn IS NULL OR resolved_turn >= triggered_turn",
            name="resolved_after_triggered",
        ),
        CheckConstraint(
            "status IN ('active', 'mitigated', 'resolved', 'escalated', 'expired')",
            name="status_valid",
        ),
        CheckConstraint(
            "category IS NULL OR category IN ('financial', 'operational', 'customer_satisfaction', 'marketing_demand', 'human_resource', 'technology')",
            name="category_valid",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("game_sessions.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=True,
    )
    mission_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("missions.id", ondelete="SET NULL"),
        nullable=True,
    )
    crisis_code: Mapped[str] = mapped_column(String(60), nullable=False)
    category: Mapped[str | None] = mapped_column(String(40), index=True, nullable=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[str] = mapped_column(String(20), nullable=False)
    triggered_turn: Mapped[int] = mapped_column(Integer, nullable=False)
    resolved_turn: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="active",
        server_default="active",
        index=True,
    )
    trigger_metrics: Mapped[dict[str, Any]] = mapped_column(
        JSONBType,
        nullable=False,
        default=default_json_dict,
    )
    contributing_decision_ids: Mapped[list[str]] = mapped_column(
        JSONBType,
        nullable=False,
        default=list,
    )
    impact_summary: Mapped[dict[str, Any]] = mapped_column(
        JSONBType,
        nullable=False,
        default=default_json_dict,
    )

    # Relationships
    session: Mapped[GameSession] = relationship(back_populates="crisis_events")
    user: Mapped[User | None] = relationship()
    mission: Mapped[Mission | None] = relationship(back_populates="crisis_events")
    decisions: Mapped[list[StudentDecision]] = relationship(back_populates="crisis_event")
    stakeholder_reports: Mapped[list[StakeholderReport]] = relationship(
        back_populates="crisis_event",
        cascade="all, delete-orphan",
    )
    boardroom_report: Mapped[BoardroomReport | None] = relationship(
        back_populates="crisis_event",
        uselist=False,
        cascade="all, delete-orphan",
    )
    response_options: Mapped[list[CrisisResponseOption]] = relationship(
        back_populates="crisis_event",
        cascade="all, delete-orphan",
    )
    crisis_response: Mapped[CrisisResponse | None] = relationship(
        back_populates="crisis_event",
        uselist=False,
        cascade="all, delete-orphan",
    )


class BoardroomReport(TimestampMixin, Base):
    """Structured executive Boardroom Report persisted for a triggered crisis."""

    __tablename__ = "boardroom_reports"
    __table_args__ = (CheckConstraint("turn_number >= 1", name="turn_number_positive"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    crisis_event_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("crisis_events.id", ondelete="CASCADE"),
        unique=True,
        index=True,
        nullable=False,
    )
    session_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("game_sessions.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    turn_number: Mapped[int] = mapped_column(Integer, nullable=False)
    headline: Mapped[str] = mapped_column(String(200), nullable=False)
    crisis_summary: Mapped[str] = mapped_column(Text, nullable=False)
    triggering_conditions: Mapped[dict[str, Any]] = mapped_column(JSONBType, nullable=False, default=default_json_dict)
    financial_metrics: Mapped[dict[str, Any]] = mapped_column(JSONBType, nullable=False, default=default_json_dict)
    operational_metrics: Mapped[dict[str, Any]] = mapped_column(JSONBType, nullable=False, default=default_json_dict)
    customer_impact: Mapped[dict[str, Any]] = mapped_column(JSONBType, nullable=False, default=default_json_dict)
    department_impact: Mapped[dict[str, Any]] = mapped_column(JSONBType, nullable=False, default=default_json_dict)
    contributing_decisions: Mapped[list[dict[str, Any]]] = mapped_column(JSONBType, nullable=False, default=list)
    business_risks: Mapped[list[str]] = mapped_column(JSONBType, nullable=False, default=list)

    # Relationships
    crisis_event: Mapped[CrisisEvent] = relationship(back_populates="boardroom_report")
    session: Mapped[GameSession] = relationship()
    user: Mapped[User] = relationship()


class CrisisResponseOption(TimestampMixin, Base):
    """Crisis-specific response strategy option with documented deterministic effects."""

    __tablename__ = "crisis_response_options"
    __table_args__ = (
        UniqueConstraint("crisis_event_id", "option_code", name="uq_crisis_response_options_code"),
        CheckConstraint("estimated_cost >= 0", name="estimated_cost_non_negative"),
        CheckConstraint("risk_level IN ('low', 'medium', 'high')", name="risk_level_valid"),
        CheckConstraint(
            "resolution_outcome IN ('resolved', 'mitigated', 'escalated')",
            name="resolution_outcome_valid",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    crisis_event_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("crisis_events.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    option_code: Mapped[str] = mapped_column(String(60), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    strategy_type: Mapped[str] = mapped_column(String(50), nullable=False)
    estimated_cost: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False,
        default=Decimal("0.00"),
        server_default="0.00",
    )
    expected_effects: Mapped[dict[str, Any]] = mapped_column(JSONBType, nullable=False, default=default_json_dict)
    risk_level: Mapped[str] = mapped_column(String(20), nullable=False)
    resolution_outcome: Mapped[str] = mapped_column(String(30), nullable=False)

    # Relationships
    crisis_event: Mapped[CrisisEvent] = relationship(back_populates="response_options")


class CrisisResponse(TimestampMixin, Base):
    """Persisted learner crisis response, reasoning, and authoritative calculated consequences."""

    __tablename__ = "crisis_responses"
    __table_args__ = (
        UniqueConstraint("session_id", "idempotency_key", name="uq_crisis_responses_session_idempotency"),
        CheckConstraint("executed_turn >= 1", name="executed_turn_positive"),
        CheckConstraint("cost_incurred >= 0", name="cost_incurred_non_negative"),
        CheckConstraint(
            "outcome_status IN ('resolved', 'mitigated', 'escalated')",
            name="outcome_status_valid",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    crisis_event_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("crisis_events.id", ondelete="CASCADE"),
        unique=True,
        index=True,
        nullable=False,
    )
    response_option_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("crisis_response_options.id", ondelete="RESTRICT"),
        nullable=False,
    )
    session_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("game_sessions.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    decision_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("student_decisions.id", ondelete="SET NULL"),
        nullable=True,
    )
    idempotency_key: Mapped[str | None] = mapped_column(String(128), nullable=True)
    executed_turn: Mapped[int] = mapped_column(Integer, nullable=False)
    reasoning: Mapped[str] = mapped_column(Text, nullable=False)
    cost_incurred: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False,
        default=Decimal("0.00"),
        server_default="0.00",
    )
    outcome_status: Mapped[str] = mapped_column(String(30), nullable=False)
    state_before: Mapped[dict[str, Any]] = mapped_column(JSONBType, nullable=False, default=default_json_dict)
    state_after: Mapped[dict[str, Any]] = mapped_column(JSONBType, nullable=False, default=default_json_dict)
    consequences_json: Mapped[dict[str, Any]] = mapped_column(JSONBType, nullable=False, default=default_json_dict)

    # Relationships
    crisis_event: Mapped[CrisisEvent] = relationship(back_populates="crisis_response")
    response_option: Mapped[CrisisResponseOption] = relationship()
    session: Mapped[GameSession] = relationship()
    user: Mapped[User] = relationship()
    decision: Mapped[StudentDecision | None] = relationship()


class StudentDecision(TimestampMixin, Base):
    """Strategic, operational, marketing, or crisis decision made by a learner."""

    __tablename__ = "student_decisions"
    __table_args__ = (
        CheckConstraint("turn_number >= 1", name="turn_number_positive"),
        CheckConstraint(
            "decision_type IN ('pricing', 'marketing', 'operations', 'hiring', 'funding', 'crisis_response', 'product', 'strategy')",
            name="decision_type_valid",
        ),
        UniqueConstraint("session_id", "idempotency_key", name="uq_student_decisions_session_idempotency"),
        Index("ix_student_decisions_session_turn", "session_id", "turn_number"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("game_sessions.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    mission_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("missions.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    crisis_event_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("crisis_events.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    turn_number: Mapped[int] = mapped_column(Integer, nullable=False)
    idempotency_key: Mapped[str | None] = mapped_column(String(128), nullable=True)
    decision_type: Mapped[str] = mapped_column(String(50), index=True, nullable=False)
    summary: Mapped[str] = mapped_column(String(300), nullable=False)
    rationale: Mapped[str | None] = mapped_column(Text, nullable=True)
    financial_impact: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False,
        default=Decimal("0.00"),
        server_default="0.00",
    )
    decision_payload: Mapped[dict[str, Any]] = mapped_column(
        JSONBType,
        nullable=False,
        default=default_json_dict,
    )
    outcome_payload: Mapped[dict[str, Any]] = mapped_column(
        JSONBType,
        nullable=False,
        default=default_json_dict,
    )

    # Relationships
    session: Mapped[GameSession] = relationship(back_populates="decisions")
    user: Mapped[User] = relationship(back_populates="decisions")
    mission: Mapped[Mission | None] = relationship(back_populates="decisions")
    crisis_event: Mapped[CrisisEvent | None] = relationship(back_populates="decisions")
    evaluations: Mapped[list[LearningEvaluation]] = relationship(back_populates="decision")


class StakeholderReport(TimestampMixin, Base):
    """Boardroom memo, executive perspective, or stakeholder alert delivered in a session."""

    __tablename__ = "stakeholder_reports"
    __table_args__ = (
        CheckConstraint("turn_number >= 1", name="turn_number_positive"),
        CheckConstraint(
            "stakeholder_role IN ('investor', 'co_founder', 'operations_lead', 'marketing_lead', 'customer_voice', 'board_member', 'regulator', 'cfo', 'coo', 'cmo', 'hr_lead', 'tech_lead')",
            name="stakeholder_role_valid",
        ),
        CheckConstraint(
            "sentiment IN ('positive', 'neutral', 'concerned', 'critical')",
            name="sentiment_valid",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("game_sessions.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    crisis_event_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("crisis_events.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    turn_number: Mapped[int] = mapped_column(Integer, nullable=False)
    stakeholder_role: Mapped[str] = mapped_column(String(60), nullable=False)
    stakeholder_name: Mapped[str] = mapped_column(String(120), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    sentiment: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="neutral",
        server_default="neutral",
    )
    is_read: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")

    # Relationships
    session: Mapped[GameSession] = relationship(back_populates="stakeholder_reports")
    crisis_event: Mapped[CrisisEvent | None] = relationship(back_populates="stakeholder_reports")
