"""AI agent interaction, learning evaluation, and session result ORM models."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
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
    from app.models.crisis import StudentDecision
    from app.models.scenario import BusinessConcept, Mission, Scenario
    from app.models.session import GameSession
    from app.models.user import User


class AgentInteraction(TimestampMixin, Base):
    """Audit log of learner interactions with specialized AI agents and the orchestrator."""

    __tablename__ = "agent_interactions"
    __table_args__ = (
        CheckConstraint("turn_number >= 1", name="turn_number_positive"),
        CheckConstraint(
            "agent_type IN ('orchestrator', 'concept_connector', 'mentor', 'market_analyst', "
            "'boardroom_challenger', 'evaluator', 'startup_studio', 'strategy_advisor', "
            "'finance_advisor', 'marketing_advisor', 'operations_advisor', 'hr_advisor', 'technology_advisor')",
            name="agent_type_valid",
        ),
        CheckConstraint(
            "interaction_type IN ('chat', 'hint', 'feedback', 'crisis_briefing', 'debrief', "
            "'concept_connection', 'evaluation', 'idea_analysis', 'advisor_recommendation')",
            name="interaction_type_valid",
        ),
        CheckConstraint("status IN ('succeeded', 'failed')", name="status_valid"),
        CheckConstraint("tokens_used IS NULL OR tokens_used >= 0", name="tokens_used_non_negative"),
        CheckConstraint("latency_ms IS NULL OR latency_ms >= 0", name="latency_ms_non_negative"),
        Index("ix_agent_interactions_session_agent_created", "session_id", "agent_type", "created_at"),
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
        nullable=True,
    )
    turn_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    agent_type: Mapped[str] = mapped_column(String(50), index=True, nullable=False)
    interaction_type: Mapped[str] = mapped_column(
        String(40),
        nullable=False,
        default="chat",
        server_default="chat",
    )
    user_prompt: Mapped[str] = mapped_column(Text, nullable=False)
    agent_response: Mapped[str] = mapped_column(Text, nullable=False)
    context_snapshot: Mapped[dict[str, Any]] = mapped_column(
        JSONBType,
        nullable=False,
        default=default_json_dict,
    )
    tokens_used: Mapped[int | None] = mapped_column(Integer, nullable=True)
    latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    provider_model: Mapped[str | None] = mapped_column(String(100), nullable=True)
    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="succeeded",
        server_default="succeeded",
    )

    # Relationships
    session: Mapped[GameSession] = relationship(back_populates="agent_interactions")
    user: Mapped[User] = relationship(back_populates="agent_interactions")
    mission: Mapped[Mission | None] = relationship(back_populates="agent_interactions")


class LearnerReflection(TimestampMixin, Base):
    """Genuine learner reflection linked to a session, optional mission, and optional decision."""

    __tablename__ = "learner_reflections"
    __table_args__ = (CheckConstraint("revision_number >= 1", name="revision_number_positive"),)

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
    decision_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("student_decisions.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    decision_made: Mapped[str] = mapped_column(Text, nullable=False)
    decision_reasoning: Mapped[str] = mapped_column(Text, nullable=False)
    expected_outcome: Mapped[str] = mapped_column(Text, nullable=False)
    actual_outcome: Mapped[str] = mapped_column(Text, nullable=False)
    key_learning: Mapped[str] = mapped_column(Text, nullable=False)
    next_time_change: Mapped[str] = mapped_column(Text, nullable=False)
    revision_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    revision_history: Mapped[list[dict[str, Any]]] = mapped_column(JSONBType, nullable=False, default=list)

    # Relationships
    session: Mapped[GameSession] = relationship()
    user: Mapped[User] = relationship()
    mission: Mapped[Mission | None] = relationship()
    decision: Mapped[StudentDecision | None] = relationship()


class SessionMissionProgress(TimestampMixin, Base):
    """Tracks ordered mission progression, timestamps, and factual completion evidence per session."""

    __tablename__ = "session_mission_progress"
    __table_args__ = (
        UniqueConstraint("session_id", "mission_id", name="uq_session_mission_progress_session_mission"),
        CheckConstraint("status IN ('locked', 'in_progress', 'completed')", name="status_valid"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("game_sessions.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    mission_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("missions.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="locked", server_default="locked")
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completion_evidence: Mapped[dict[str, Any]] = mapped_column(
        JSONBType,
        nullable=False,
        default=default_json_dict,
    )

    # Relationships
    session: Mapped[GameSession] = relationship()
    mission: Mapped[Mission] = relationship()
    user: Mapped[User] = relationship()


class LearningEvaluation(TimestampMixin, Base):
    """Rubric-based evaluation of a learner's decision, concept mastery, reflection, or session."""

    __tablename__ = "learning_evaluations"
    __table_args__ = (
        CheckConstraint(
            "evaluation_scope IN ('decision', 'mission', 'concept', 'crisis', 'session_final')",
            name="evaluation_scope_valid",
        ),
        CheckConstraint("score >= 0 AND score <= 100", name="score_range"),
        CheckConstraint(
            "mastery_level IN ('novice', 'developing', 'proficient', 'mastery')",
            name="mastery_level_valid",
        ),
        CheckConstraint("evaluation_version >= 1", name="evaluation_version_positive"),
        UniqueConstraint(
            "session_id",
            "source_submission_hash",
            name="uq_learning_evaluations_session_submission_hash",
        ),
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
    decision_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("student_decisions.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    concept_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("business_concepts.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    reflection_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("learner_reflections.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    supersedes_evaluation_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("learning_evaluations.id", name="fk_learning_evaluations_supersedes_id", ondelete="SET NULL"),
        nullable=True,
    )
    source_submission_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    evaluation_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    is_latest: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true", index=True)
    evaluation_scope: Mapped[str] = mapped_column(String(40), nullable=False)
    score: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    mastery_level: Mapped[str] = mapped_column(String(30), nullable=False)
    strengths: Mapped[str | None] = mapped_column(Text, nullable=True)
    improvements: Mapped[str | None] = mapped_column(Text, nullable=True)
    rubric_breakdown: Mapped[dict[str, Any]] = mapped_column(
        JSONBType,
        nullable=False,
        default=default_json_dict,
    )

    # Relationships
    session: Mapped[GameSession] = relationship(back_populates="learning_evaluations")
    user: Mapped[User] = relationship(back_populates="learning_evaluations")
    decision: Mapped[StudentDecision | None] = relationship(back_populates="evaluations")
    concept: Mapped[BusinessConcept | None] = relationship(back_populates="learning_evaluations")


class SessionResult(TimestampMixin, Base):
    """Consolidated end-of-session outcomes and scores for progress and replay."""

    __tablename__ = "session_results"
    __table_args__ = (
        CheckConstraint("total_revenue >= 0", name="total_revenue_non_negative"),
        CheckConstraint(
            "final_market_share >= 0 AND final_market_share <= 100",
            name="final_market_share_range",
        ),
        CheckConstraint("overall_score >= 0 AND overall_score <= 100", name="overall_score_range"),
        CheckConstraint("financial_score >= 0 AND financial_score <= 100", name="financial_score_range"),
        CheckConstraint("marketing_score >= 0 AND marketing_score <= 100", name="marketing_score_range"),
        CheckConstraint("crisis_score >= 0 AND crisis_score <= 100", name="crisis_score_range"),
        CheckConstraint(
            "learning_mastery_score >= 0 AND learning_mastery_score <= 100",
            name="learning_mastery_score_range",
        ),
        CheckConstraint(
            "outcome_status IN ('thriving', 'sustainable', 'struggling', 'bankrupt', 'incomplete')",
            name="outcome_status_valid",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("game_sessions.id", ondelete="CASCADE"),
        unique=True,
        index=True,
        nullable=False,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    scenario_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("scenarios.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    final_cash_balance: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    total_revenue: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False,
        default=Decimal("0.00"),
        server_default="0.00",
    )
    total_profit: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False,
        default=Decimal("0.00"),
        server_default="0.00",
    )
    final_market_share: Mapped[Decimal] = mapped_column(
        Numeric(5, 2),
        nullable=False,
        default=Decimal("0.00"),
        server_default="0.00",
    )
    overall_score: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    financial_score: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    marketing_score: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    crisis_score: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    learning_mastery_score: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    outcome_status: Mapped[str] = mapped_column(String(30), nullable=False)
    executive_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    highlights_json: Mapped[dict[str, Any]] = mapped_column(
        JSONBType,
        nullable=False,
        default=default_json_dict,
    )

    # Relationships
    session: Mapped[GameSession] = relationship(back_populates="session_result")
    user: Mapped[User] = relationship(back_populates="session_results")
    scenario: Mapped[Scenario] = relationship(back_populates="session_results")


class FrameworkAnalysis(TimestampMixin, Base):
    """Persisted Theory-to-Reality business framework analysis (SWOT, Customer Segmentation, Break-Even)."""

    __tablename__ = "framework_analyses"
    __table_args__ = (
        CheckConstraint(
            "framework_type IN ('swot', 'customer_segmentation', 'break_even')",
            name="framework_type_valid",
        ),
        CheckConstraint("revision_number >= 1", name="framework_revision_number_positive"),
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
    framework_type: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    content_json: Mapped[dict[str, Any]] = mapped_column(
        JSONBType,
        nullable=False,
        default=default_json_dict,
    )
    calculated_metrics_json: Mapped[dict[str, Any]] = mapped_column(
        JSONBType,
        nullable=False,
        default=default_json_dict,
    )
    summary_notes: Mapped[str] = mapped_column(Text, nullable=False)
    revision_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    revision_history: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONBType,
        nullable=False,
        default=list,
    )
