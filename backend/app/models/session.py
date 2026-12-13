"""Game session, live business state, and historical snapshot ORM models."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, JSONBType, TimestampMixin, default_json_dict

if TYPE_CHECKING:
    from app.models.crisis import CrisisEvent, StakeholderReport, StudentDecision
    from app.models.learning import AgentInteraction, LearningEvaluation, SessionResult
    from app.models.marketing import Campaign
    from app.models.scenario import Mission, Scenario
    from app.models.startup import Startup
    from app.models.user import User


class GameSession(TimestampMixin, Base):
    """An individual learner playthrough of a business scenario."""

    __tablename__ = "game_sessions"
    __table_args__ = (
        CheckConstraint("session_number >= 1", name="session_number_positive"),
        CheckConstraint("current_turn >= 1", name="current_turn_positive"),
        CheckConstraint(
            "status IN ('in_progress', 'paused', 'completed', 'abandoned', 'bankrupt')",
            name="status_valid",
        ),
        Index("ix_game_sessions_user_scenario_status", "user_id", "scenario_id", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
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
    startup_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("startups.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    current_mission_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("missions.id", ondelete="SET NULL"),
        nullable=True,
    )
    session_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="in_progress",
        server_default="in_progress",
        index=True,
    )
    current_turn: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    settings_snapshot: Mapped[dict[str, Any]] = mapped_column(
        JSONBType,
        nullable=False,
        default=default_json_dict,
    )

    # Relationships
    user: Mapped[User] = relationship(back_populates="game_sessions")
    scenario: Mapped[Scenario] = relationship(back_populates="game_sessions")
    startup: Mapped[Startup | None] = relationship(back_populates="game_sessions")
    current_mission: Mapped[Mission | None] = relationship()
    business_state: Mapped[BusinessState | None] = relationship(
        back_populates="session",
        uselist=False,
        cascade="all, delete-orphan",
    )
    metric_snapshots: Mapped[list[BusinessMetricSnapshot]] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="BusinessMetricSnapshot.turn_number",
    )
    campaigns: Mapped[list[Campaign]] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
    )
    crisis_events: Mapped[list[CrisisEvent]] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
    )
    stakeholder_reports: Mapped[list[StakeholderReport]] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
    )
    decisions: Mapped[list[StudentDecision]] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
    )
    agent_interactions: Mapped[list[AgentInteraction]] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
    )
    learning_evaluations: Mapped[list[LearningEvaluation]] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
    )
    session_result: Mapped[SessionResult | None] = relationship(
        back_populates="session",
        uselist=False,
        cascade="all, delete-orphan",
    )


class BusinessState(TimestampMixin, Base):
    """Current mutable financial and operational state for a single game session."""

    __tablename__ = "business_states"
    __table_args__ = (
        CheckConstraint("turn_number >= 1", name="turn_number_positive"),
        CheckConstraint("cumulative_revenue >= 0", name="cumulative_revenue_non_negative"),
        CheckConstraint("cumulative_expenses >= 0", name="cumulative_expenses_non_negative"),
        CheckConstraint("monthly_burn_rate >= 0", name="monthly_burn_rate_non_negative"),
        CheckConstraint("active_customers >= 0", name="active_customers_non_negative"),
        CheckConstraint("total_orders >= 0", name="total_orders_non_negative"),
        CheckConstraint("average_order_value >= 0", name="average_order_value_non_negative"),
        CheckConstraint("customer_acquisition_cost >= 0", name="cac_non_negative"),
        CheckConstraint(
            "customer_retention_rate >= 0 AND customer_retention_rate <= 100",
            name="retention_rate_range",
        ),
        CheckConstraint(
            "brand_reputation >= 0 AND brand_reputation <= 100",
            name="brand_reputation_range",
        ),
        CheckConstraint(
            "market_share >= 0 AND market_share <= 100",
            name="market_share_range",
        ),
        CheckConstraint("operational_capacity >= 0", name="operational_capacity_non_negative"),
        CheckConstraint("team_morale >= 0 AND team_morale <= 100", name="team_morale_range"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("game_sessions.id", ondelete="CASCADE"),
        unique=True,
        index=True,
        nullable=False,
    )
    turn_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    cash_balance: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    cumulative_revenue: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False,
        default=Decimal("0.00"),
        server_default="0.00",
    )
    cumulative_expenses: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False,
        default=Decimal("0.00"),
        server_default="0.00",
    )
    monthly_burn_rate: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False,
        default=Decimal("0.00"),
        server_default="0.00",
    )
    active_customers: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    total_orders: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    average_order_value: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
        default=Decimal("0.00"),
        server_default="0.00",
    )
    customer_acquisition_cost: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
        default=Decimal("0.00"),
        server_default="0.00",
    )
    customer_retention_rate: Mapped[Decimal] = mapped_column(
        Numeric(5, 2),
        nullable=False,
        default=Decimal("0.00"),
        server_default="0.00",
    )
    brand_reputation: Mapped[Decimal] = mapped_column(
        Numeric(5, 2),
        nullable=False,
        default=Decimal("50.00"),
        server_default="50.00",
    )
    market_share: Mapped[Decimal] = mapped_column(
        Numeric(5, 2),
        nullable=False,
        default=Decimal("0.00"),
        server_default="0.00",
    )
    operational_capacity: Mapped[int] = mapped_column(Integer, nullable=False, default=100, server_default="100")
    team_morale: Mapped[Decimal] = mapped_column(
        Numeric(5, 2),
        nullable=False,
        default=Decimal("75.00"),
        server_default="75.00",
    )
    extra_metrics: Mapped[dict[str, Any]] = mapped_column(
        JSONBType,
        nullable=False,
        default=default_json_dict,
    )

    # Relationships
    session: Mapped[GameSession] = relationship(back_populates="business_state")


class BusinessMetricSnapshot(TimestampMixin, Base):
    """Per-turn historical snapshot of startup metrics for analytics and replay."""

    __tablename__ = "business_metric_snapshots"
    __table_args__ = (
        UniqueConstraint("session_id", "turn_number", name="uq_snapshots_session_turn"),
        CheckConstraint("turn_number >= 0", name="turn_number_non_negative"),
        CheckConstraint("period_revenue >= 0", name="period_revenue_non_negative"),
        CheckConstraint("period_expenses >= 0", name="period_expenses_non_negative"),
        CheckConstraint("active_customers >= 0", name="active_customers_non_negative"),
        CheckConstraint("orders_fulfilled >= 0", name="orders_fulfilled_non_negative"),
        CheckConstraint("customer_acquisition_cost >= 0", name="cac_non_negative"),
        CheckConstraint(
            "customer_retention_rate >= 0 AND customer_retention_rate <= 100",
            name="retention_rate_range",
        ),
        CheckConstraint(
            "brand_reputation >= 0 AND brand_reputation <= 100",
            name="brand_reputation_range",
        ),
        CheckConstraint(
            "market_share >= 0 AND market_share <= 100",
            name="market_share_range",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("game_sessions.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    turn_number: Mapped[int] = mapped_column(Integer, nullable=False)
    cash_balance: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    period_revenue: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False,
        default=Decimal("0.00"),
        server_default="0.00",
    )
    period_expenses: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False,
        default=Decimal("0.00"),
        server_default="0.00",
    )
    net_profit: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False,
        default=Decimal("0.00"),
        server_default="0.00",
    )
    active_customers: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    orders_fulfilled: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    customer_acquisition_cost: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
        default=Decimal("0.00"),
        server_default="0.00",
    )
    customer_retention_rate: Mapped[Decimal] = mapped_column(
        Numeric(5, 2),
        nullable=False,
        default=Decimal("0.00"),
        server_default="0.00",
    )
    brand_reputation: Mapped[Decimal] = mapped_column(
        Numeric(5, 2),
        nullable=False,
        default=Decimal("50.00"),
        server_default="50.00",
    )
    market_share: Mapped[Decimal] = mapped_column(
        Numeric(5, 2),
        nullable=False,
        default=Decimal("0.00"),
        server_default="0.00",
    )
    metrics_payload: Mapped[dict[str, Any]] = mapped_column(
        JSONBType,
        nullable=False,
        default=default_json_dict,
    )

    # Relationships
    session: Mapped[GameSession] = relationship(back_populates="metric_snapshots")
