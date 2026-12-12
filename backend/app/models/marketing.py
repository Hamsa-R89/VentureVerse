"""Marketing Arena catalog, campaign, channel allocation, and execution result ORM models."""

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
    from app.models.crisis import StudentDecision
    from app.models.scenario import Mission
    from app.models.session import GameSession
    from app.models.user import User


class MarketingAudience(TimestampMixin, Base):
    """Configurable target audience segment for Marketing Arena campaigns."""

    __tablename__ = "marketing_audiences"
    __table_args__ = (
        CheckConstraint("estimated_market_size > 0", name="market_size_positive"),
        CheckConstraint("avg_order_value > 0", name="avg_order_value_positive"),
        CheckConstraint("orders_per_customer > 0", name="orders_per_customer_positive"),
        CheckConstraint("response_multiplier > 0", name="response_multiplier_positive"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    slug: Mapped[str] = mapped_column(String(60), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    estimated_market_size: Mapped[int] = mapped_column(Integer, nullable=False)
    avg_order_value: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    orders_per_customer: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    response_multiplier: Mapped[Decimal] = mapped_column(
        Numeric(5, 2),
        nullable=False,
        default=Decimal("1.00"),
        server_default="1.00",
    )
    channel_affinities: Mapped[dict[str, Any]] = mapped_column(
        JSONBType,
        nullable=False,
        default=default_json_dict,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true", index=True)

    # Relationships
    campaigns: Mapped[list[Campaign]] = relationship(back_populates="audience")


class MarketingChannel(TimestampMixin, Base):
    """Configurable marketing channel with deterministic CPM, CTR, and conversion parameters."""

    __tablename__ = "marketing_channels"
    __table_args__ = (
        CheckConstraint("cpm_inr > 0", name="cpm_positive"),
        CheckConstraint("base_ctr_percent > 0 AND base_ctr_percent <= 100", name="ctr_range"),
        CheckConstraint(
            "base_conversion_rate_percent > 0 AND base_conversion_rate_percent <= 100",
            name="conversion_rate_range",
        ),
        CheckConstraint("reach_ratio > 0 AND reach_ratio <= 1", name="reach_ratio_range"),
        CheckConstraint("min_allocation_inr >= 0", name="min_allocation_non_negative"),
        CheckConstraint("max_allocation_inr > 0", name="max_allocation_positive"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    slug: Mapped[str] = mapped_column(String(60), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    cpm_inr: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    base_ctr_percent: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    base_conversion_rate_percent: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    reach_ratio: Mapped[Decimal] = mapped_column(
        Numeric(4, 2),
        nullable=False,
        default=Decimal("0.75"),
        server_default="0.75",
    )
    min_allocation_inr: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
        default=Decimal("1000.00"),
        server_default="1000.00",
    )
    max_allocation_inr: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
        default=Decimal("100000.00"),
        server_default="100000.00",
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true", index=True)


class Campaign(TimestampMixin, Base):
    """Marketing campaign created within a specific learner game session."""

    __tablename__ = "campaigns"
    __table_args__ = (
        CheckConstraint(
            "objective IN ('awareness', 'acquisition', 'retention', 'reactivation', 'crisis_recovery')",
            name="objective_valid",
        ),
        CheckConstraint("total_budget > 0", name="total_budget_positive"),
        CheckConstraint("spent_budget >= 0", name="spent_budget_non_negative"),
        CheckConstraint("spent_budget <= total_budget", name="spent_within_budget"),
        CheckConstraint("start_turn >= 1", name="start_turn_positive"),
        CheckConstraint("end_turn IS NULL OR end_turn >= start_turn", name="end_turn_after_start"),
        CheckConstraint(
            "status IN ('draft', 'active', 'paused', 'completed', 'cancelled')",
            name="status_valid",
        ),
        UniqueConstraint("session_id", "launch_idempotency_key", name="uq_campaigns_session_launch_idempotency"),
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
        index=True,
        nullable=True,
    )
    audience_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("marketing_audiences.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    decision_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("student_decisions.id", ondelete="SET NULL"),
        nullable=True,
    )
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    objective: Mapped[str] = mapped_column(String(60), nullable=False)
    target_segment: Mapped[str] = mapped_column(String(100), nullable=False)
    total_budget: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    spent_budget: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False,
        default=Decimal("0.00"),
        server_default="0.00",
    )
    start_turn: Mapped[int] = mapped_column(Integer, nullable=False)
    end_turn: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="draft",
        server_default="draft",
        index=True,
    )
    launch_idempotency_key: Mapped[str | None] = mapped_column(String(128), nullable=True)
    launched_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    performance_summary: Mapped[dict[str, Any]] = mapped_column(
        JSONBType,
        nullable=False,
        default=default_json_dict,
    )

    # Relationships
    session: Mapped[GameSession] = relationship(back_populates="campaigns")
    user: Mapped[User | None] = relationship()
    mission: Mapped[Mission | None] = relationship(back_populates="campaigns")
    audience: Mapped[MarketingAudience | None] = relationship(back_populates="campaigns")
    decision: Mapped[StudentDecision | None] = relationship()
    allocations: Mapped[list[CampaignAllocation]] = relationship(
        back_populates="campaign",
        cascade="all, delete-orphan",
    )
    execution_result: Mapped[CampaignExecutionResult | None] = relationship(
        back_populates="campaign",
        uselist=False,
        cascade="all, delete-orphan",
    )


class CampaignAllocation(TimestampMixin, Base):
    """Channel-level budget allocation, estimated metrics, and actual simulated outcomes."""

    __tablename__ = "campaign_allocations"
    __table_args__ = (
        UniqueConstraint("campaign_id", "channel", name="uq_campaign_allocations_channel"),
        CheckConstraint(
            "channel IN ('social_media', 'search_ads', 'influencer', 'referral', 'local_events', 'discount_coupons', 'pr_media', 'content_marketing')",
            name="channel_valid",
        ),
        CheckConstraint("allocated_amount >= 0", name="allocated_amount_non_negative"),
        CheckConstraint(
            "allocation_percentage >= 0 AND allocation_percentage <= 100",
            name="allocation_percentage_range",
        ),
        CheckConstraint("estimated_impressions >= 0", name="estimated_impressions_non_negative"),
        CheckConstraint("estimated_reach >= 0", name="estimated_reach_non_negative"),
        CheckConstraint("estimated_clicks >= 0", name="estimated_clicks_non_negative"),
        CheckConstraint("estimated_conversions >= 0", name="estimated_conversions_non_negative"),
        CheckConstraint("actual_impressions >= 0", name="actual_impressions_non_negative"),
        CheckConstraint("actual_clicks >= 0", name="actual_clicks_non_negative"),
        CheckConstraint("actual_conversions >= 0", name="actual_conversions_non_negative"),
        CheckConstraint("actual_revenue >= 0", name="actual_revenue_non_negative"),
        CheckConstraint(
            "conversion_rate_percent >= 0 AND conversion_rate_percent <= 100",
            name="conversion_rate_range",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    campaign_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("campaigns.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    channel: Mapped[str] = mapped_column(String(60), nullable=False)
    allocated_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    allocation_percentage: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)

    # Estimated pre-launch metrics
    estimated_impressions: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    estimated_reach: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    estimated_clicks: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    estimated_conversions: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")

    # Actual post-launch simulated outcomes
    actual_impressions: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    actual_clicks: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    actual_conversions: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    conversion_rate_percent: Mapped[Decimal] = mapped_column(
        Numeric(5, 2),
        nullable=False,
        default=Decimal("0.00"),
        server_default="0.00",
    )
    actual_cac: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    actual_revenue: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False,
        default=Decimal("0.00"),
        server_default="0.00",
    )
    actual_roi: Mapped[Decimal | None] = mapped_column(Numeric(8, 2), nullable=True)

    # Relationships
    campaign: Mapped[Campaign] = relationship(back_populates="allocations")


class CampaignExecutionResult(TimestampMixin, Base):
    """Authoritative simulated performance record and business intelligence for a launched campaign."""

    __tablename__ = "campaign_execution_results"
    __table_args__ = (
        CheckConstraint("executed_turn >= 1", name="executed_turn_positive"),
        CheckConstraint("total_spent >= 0", name="total_spent_non_negative"),
        CheckConstraint("total_impressions >= 0", name="total_impressions_non_negative"),
        CheckConstraint("total_reach >= 0", name="total_reach_non_negative"),
        CheckConstraint("total_clicks >= 0", name="total_clicks_non_negative"),
        CheckConstraint(
            "blended_conversion_rate >= 0 AND blended_conversion_rate <= 100",
            name="blended_conversion_rate_range",
        ),
        CheckConstraint("customers_acquired >= 0", name="customers_acquired_non_negative"),
        CheckConstraint("blended_cac >= 0", name="blended_cac_non_negative"),
        CheckConstraint("demand_generated >= 0", name="demand_generated_non_negative"),
        CheckConstraint("orders_fulfilled >= 0", name="orders_fulfilled_non_negative"),
        CheckConstraint("unfulfilled_orders >= 0", name="unfulfilled_orders_non_negative"),
        CheckConstraint("attributable_revenue >= 0", name="attributable_revenue_non_negative"),
        CheckConstraint(
            "satisfaction_before >= 0 AND satisfaction_before <= 100",
            name="satisfaction_before_range",
        ),
        CheckConstraint(
            "satisfaction_after >= 0 AND satisfaction_after <= 100",
            name="satisfaction_after_range",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    campaign_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("campaigns.id", ondelete="CASCADE"),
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
    executed_turn: Mapped[int] = mapped_column(Integer, nullable=False)
    total_spent: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    total_impressions: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    total_reach: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    total_clicks: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    blended_conversion_rate: Mapped[Decimal] = mapped_column(
        Numeric(5, 2),
        nullable=False,
        default=Decimal("0.00"),
        server_default="0.00",
    )
    customers_acquired: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    blended_cac: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
        default=Decimal("0.00"),
        server_default="0.00",
    )
    demand_generated: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    orders_fulfilled: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    unfulfilled_orders: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    attributable_revenue: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False,
        default=Decimal("0.00"),
        server_default="0.00",
    )
    marketing_roi: Mapped[Decimal] = mapped_column(
        Numeric(8, 2),
        nullable=False,
        default=Decimal("0.00"),
        server_default="0.00",
    )
    cash_before: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    cash_after: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    satisfaction_before: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    satisfaction_after: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    capacity_constrained: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default="false",
    )
    insights_json: Mapped[dict[str, Any]] = mapped_column(
        JSONBType,
        nullable=False,
        default=default_json_dict,
    )

    # Relationships
    campaign: Mapped[Campaign] = relationship(back_populates="execution_result")
    session: Mapped[GameSession] = relationship()
    user: Mapped[User] = relationship()
