"""Persistent 3D game progression, world state, and challenge run ORM models."""

from __future__ import annotations

import uuid
from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    ForeignKey,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, JSONBType, TimestampMixin

if TYPE_CHECKING:
    from app.models.session import GameSession
    from app.models.startup import Startup
    from app.models.user import User


class GamePlayerProgress(TimestampMixin, Base):
    """Persistent 3D game progression and shared world state for a user (1:1 with users)."""

    __tablename__ = "game_player_progress"
    __table_args__ = (
        CheckConstraint("level >= 1", name="level_positive"),
        CheckConstraint("xp >= 0", name="xp_non_negative"),
        CheckConstraint("hq_tier >= 1 AND hq_tier <= 5", name="hq_tier_range"),
        CheckConstraint("hq_theme IN ('emerald', 'cyan', 'violet', 'gold')", name="hq_theme_valid"),
        CheckConstraint("total_runs >= 0", name="total_runs_non_negative"),
        CheckConstraint("best_score >= 0", name="best_score_non_negative"),
        CheckConstraint("total_customers_acquired >= 0", name="total_customers_non_negative"),
        CheckConstraint("total_funding_raised_inr >= 0", name="total_funding_non_negative"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        index=True,
        nullable=False,
    )
    level: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    xp: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    hq_tier: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    hq_theme: Mapped[str] = mapped_column(String(30), nullable=False, default="emerald", server_default="emerald")
    unlocked_districts_json: Mapped[list[str]] = mapped_column(JSONBType, nullable=False, default=list)
    unlocked_buildings_json: Mapped[list[str]] = mapped_column(JSONBType, nullable=False, default=list)
    achievements_json: Mapped[list[str]] = mapped_column(JSONBType, nullable=False, default=list)
    total_runs: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    best_score: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    total_customers_acquired: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    total_funding_raised_inr: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), nullable=False, default=Decimal("0.00"), server_default="0.00"
    )
    daily_challenge_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    daily_challenge_completed: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )

    # Relationships
    user: Mapped[User] = relationship()


class GameChallengeRun(TimestampMixin, Base):
    """Persisted record of an individual 3D challenge run with idempotency protection."""

    __tablename__ = "game_challenge_runs"
    __table_args__ = (
        UniqueConstraint("user_id", "idempotency_key", name="uq_game_challenge_runs_user_idempotency"),
        CheckConstraint(
            "challenge_mode IN ('startup_rush', 'customer_acquisition', 'investor_funding', "
            "'cashflow_survival', 'compliance_run', 'competitor_avoidance', 'business_crisis', 'final_founder')",
            name="challenge_mode_valid",
        ),
        CheckConstraint(
            "environment_code IN ('startup_city', 'financial_district', 'technology_park', "
            "'retail_restaurant', 'investor_district', 'corporate_district')",
            name="environment_code_valid",
        ),
        CheckConstraint("score >= 0", name="score_non_negative"),
        CheckConstraint("distance_meters >= 0", name="distance_non_negative"),
        CheckConstraint("xp_awarded >= 0", name="xp_awarded_non_negative"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    session_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("game_sessions.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    startup_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("startups.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    idempotency_key: Mapped[str] = mapped_column(String(80), nullable=False)
    challenge_mode: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    environment_code: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    score: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    distance_meters: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    customers_collected: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    investors_collected: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    funding_raised_inr: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), nullable=False, default=Decimal("0.00"), server_default="0.00"
    )
    obstacles_hit: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    survived: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    objectives_completed: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    xp_awarded: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    achievements_unlocked_json: Mapped[list[str]] = mapped_column(JSONBType, nullable=False, default=list)
    events_triggered_json: Mapped[list[str]] = mapped_column(JSONBType, nullable=False, default=list)
    learning_feedback_json: Mapped[list[str]] = mapped_column(JSONBType, nullable=False, default=list)
    extra_payload_json: Mapped[dict[str, Any]] = mapped_column(JSONBType, nullable=False, default=dict)

    # Relationships
    user: Mapped[User] = relationship()
    session: Mapped[GameSession | None] = relationship()
    startup: Mapped[Startup | None] = relationship()
