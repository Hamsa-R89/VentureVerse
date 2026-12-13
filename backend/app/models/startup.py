"""Generic multi-industry startup, business model, tutorial progress, and AI advisor ORM models."""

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
    from app.models.learning import AgentInteraction
    from app.models.scenario import Scenario
    from app.models.session import GameSession
    from app.models.user import User


class IndustryConfiguration(TimestampMixin, Base):
    """Reusable configuration defining economic, operational, KPI, and mission rules for an industry."""

    __tablename__ = "industry_configurations"
    __table_args__ = (
        CheckConstraint(
            "revenue_model IN ('commission_delivery', 'subscription_saas', 'transaction_fintech', "
            "'course_edtech', 'ecommerce_margin', 'agri_yield_sales', 'generic_unit_sales')",
            name="revenue_model_valid",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String(60), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    revenue_model: Mapped[str] = mapped_column(String(50), nullable=False)
    default_currency: Mapped[str] = mapped_column(String(3), nullable=False, default="INR", server_default="INR")
    pricing_unit_label: Mapped[str] = mapped_column(
        String(80), nullable=False, default="Price per Unit", server_default="Price per Unit"
    )
    capacity_unit_label: Mapped[str] = mapped_column(
        String(80), nullable=False, default="Operational Capacity", server_default="Operational Capacity"
    )
    default_departments_json: Mapped[list[dict[str, Any]]] = mapped_column(JSONBType, nullable=False, default=list)
    simulation_defaults_json: Mapped[dict[str, Any]] = mapped_column(
        JSONBType, nullable=False, default=default_json_dict
    )
    kpi_definitions_json: Mapped[list[dict[str, Any]]] = mapped_column(JSONBType, nullable=False, default=list)
    crisis_rules_json: Mapped[list[dict[str, Any]]] = mapped_column(JSONBType, nullable=False, default=list)
    mission_templates_json: Mapped[list[dict[str, Any]]] = mapped_column(JSONBType, nullable=False, default=list)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true", index=True)

    # Relationships
    startups: Mapped[list[Startup]] = relationship(back_populates="industry_config")


class Startup(TimestampMixin, Base):
    """Independent user-created or tutorial startup managed on the generic simulation engine."""

    __tablename__ = "startups"
    __table_args__ = (
        CheckConstraint("initial_capital > 0", name="initial_capital_positive"),
        CheckConstraint("status IN ('draft', 'active', 'archived')", name="status_valid"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    owner_user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    industry_config_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("industry_configurations.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    scenario_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("scenarios.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    slug: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    tagline: Mapped[str | None] = mapped_column(String(300), nullable=True)
    idea_summary: Mapped[str] = mapped_column(Text, nullable=False)
    problem_statement: Mapped[str | None] = mapped_column(Text, nullable=True)
    target_customers: Mapped[str | None] = mapped_column(Text, nullable=True)
    proposed_solution: Mapped[str | None] = mapped_column(Text, nullable=True)
    industry_name: Mapped[str] = mapped_column(String(100), nullable=False)
    business_model_type: Mapped[str] = mapped_column(
        String(60), nullable=False, default="hybrid", server_default="hybrid"
    )
    geographic_market: Mapped[str] = mapped_column(
        String(120), nullable=False, default="Bengaluru, India", server_default="Bengaluru, India"
    )
    revenue_model: Mapped[str] = mapped_column(
        String(60), nullable=False, default="generic_unit_sales", server_default="generic_unit_sales"
    )
    initial_capital: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    currency_code: Mapped[str] = mapped_column(String(3), nullable=False, default="INR", server_default="INR")
    is_tutorial: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="draft", server_default="draft", index=True)
    configuration_json: Mapped[dict[str, Any]] = mapped_column(JSONBType, nullable=False, default=default_json_dict)
    assumptions_json: Mapped[dict[str, Any]] = mapped_column(JSONBType, nullable=False, default=default_json_dict)

    # Relationships
    owner: Mapped[User] = relationship()
    industry_config: Mapped[IndustryConfiguration] = relationship(back_populates="startups")
    scenario: Mapped[Scenario] = relationship()
    memberships: Mapped[list[StartupMembership]] = relationship(
        back_populates="startup",
        cascade="all, delete-orphan",
    )
    business_model: Mapped[StartupBusinessModel | None] = relationship(
        back_populates="startup",
        uselist=False,
        cascade="all, delete-orphan",
    )
    game_sessions: Mapped[list[GameSession]] = relationship(back_populates="startup")


class StartupMembership(TimestampMixin, Base):
    """Authorized members collaborating on a startup (enforces multi-user startup isolation)."""

    __tablename__ = "startup_memberships"
    __table_args__ = (
        UniqueConstraint("startup_id", "user_id", name="uq_startup_memberships_startup_user"),
        CheckConstraint(
            "member_role IN ('founder', 'co_founder', 'operator', 'viewer')",
            name="member_role_valid",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    startup_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("startups.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    member_role: Mapped[str] = mapped_column(String(30), nullable=False, default="founder", server_default="founder")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")

    # Relationships
    startup: Mapped[Startup] = relationship(back_populates="memberships")
    user: Mapped[User] = relationship()


class StartupBusinessModel(TimestampMixin, Base):
    """Editable Business Model Canvas, AI assumptions, and explicit user approval record."""

    __tablename__ = "startup_business_models"
    __table_args__ = (CheckConstraint("revision_number >= 1", name="revision_number_positive"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    startup_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("startups.id", ondelete="CASCADE"),
        unique=True,
        index=True,
        nullable=False,
    )
    value_proposition: Mapped[str] = mapped_column(Text, nullable=False)
    customer_segments_json: Mapped[list[str]] = mapped_column(JSONBType, nullable=False, default=list)
    channels_json: Mapped[list[str]] = mapped_column(JSONBType, nullable=False, default=list)
    customer_relationships_json: Mapped[list[str]] = mapped_column(JSONBType, nullable=False, default=list)
    revenue_streams_json: Mapped[list[str]] = mapped_column(JSONBType, nullable=False, default=list)
    key_resources_json: Mapped[list[str]] = mapped_column(JSONBType, nullable=False, default=list)
    key_activities_json: Mapped[list[str]] = mapped_column(JSONBType, nullable=False, default=list)
    key_partners_json: Mapped[list[str]] = mapped_column(JSONBType, nullable=False, default=list)
    cost_structure_json: Mapped[list[str]] = mapped_column(JSONBType, nullable=False, default=list)
    products_services_json: Mapped[list[str]] = mapped_column(JSONBType, nullable=False, default=list)
    competitor_assumptions_json: Mapped[list[str]] = mapped_column(JSONBType, nullable=False, default=list)
    key_risks_json: Mapped[list[str]] = mapped_column(JSONBType, nullable=False, default=list)
    ai_recommendations_json: Mapped[list[str]] = mapped_column(JSONBType, nullable=False, default=list)
    follow_up_questions_json: Mapped[list[str]] = mapped_column(JSONBType, nullable=False, default=list)
    user_approved: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revision_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")

    # Relationships
    startup: Mapped[Startup] = relationship(back_populates="business_model")


class TutorialProgress(TimestampMixin, Base):
    """Independent per-user guided QuickBite Bengaluru tutorial state (9 lessons)."""

    __tablename__ = "tutorial_progress"
    __table_args__ = (
        UniqueConstraint("user_id", "tutorial_slug", name="uq_tutorial_progress_user_slug"),
        CheckConstraint("current_lesson >= 1 AND current_lesson <= 9", name="current_lesson_range"),
        CheckConstraint(
            "status IN ('not_started', 'in_progress', 'paused', 'completed')",
            name="status_valid",
        ),
        CheckConstraint("restart_count >= 0", name="restart_count_non_negative"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    startup_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("startups.id", ondelete="SET NULL"),
        nullable=True,
    )
    session_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("game_sessions.id", ondelete="SET NULL"),
        nullable=True,
    )
    tutorial_slug: Mapped[str] = mapped_column(
        String(100), nullable=False, default="quickbite-bengaluru", server_default="quickbite-bengaluru"
    )
    current_lesson: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    completed_lessons_json: Mapped[list[int]] = mapped_column(JSONBType, nullable=False, default=list)
    skipped_lessons_json: Mapped[list[int]] = mapped_column(JSONBType, nullable=False, default=list)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="in_progress", server_default="in_progress"
    )
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    restart_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")

    # Relationships
    user: Mapped[User] = relationship()
    startup: Mapped[Startup | None] = relationship()
    session: Mapped[GameSession | None] = relationship()


class AdvisorRecommendation(TimestampMixin, Base):
    """Persisted recommendation from one of the 6 specialist AI advisors grounded in startup data."""

    __tablename__ = "advisor_recommendations"
    __table_args__ = (
        CheckConstraint(
            "advisor_role IN ('strategy', 'finance', 'marketing', 'operations', 'hr', 'technology')",
            name="advisor_role_valid",
        ),
        CheckConstraint("turn_number >= 1", name="turn_number_positive"),
        CheckConstraint("status IN ('pending_review', 'approved', 'dismissed')", name="status_valid"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    startup_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("startups.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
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
    interaction_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("agent_interactions.id", ondelete="SET NULL"),
        nullable=True,
    )
    advisor_role: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    turn_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    recommendations_json: Mapped[list[str]] = mapped_column(JSONBType, nullable=False, default=list)
    cited_metrics_json: Mapped[dict[str, str]] = mapped_column(JSONBType, nullable=False, default=default_json_dict)
    assumptions_json: Mapped[list[str]] = mapped_column(JSONBType, nullable=False, default=list)
    missing_info_json: Mapped[list[str]] = mapped_column(JSONBType, nullable=False, default=list)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="pending_review", server_default="pending_review"
    )

    # Relationships
    startup: Mapped[Startup | None] = relationship()
    session: Mapped[GameSession] = relationship()
    user: Mapped[User] = relationship()
    interaction: Mapped[AgentInteraction | None] = relationship()
