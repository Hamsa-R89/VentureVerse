"""Learner identity and profile ORM models."""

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
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, JSONBType, TimestampMixin, default_json_dict

if TYPE_CHECKING:
    from app.models.auth import AuthSession
    from app.models.crisis import StudentDecision
    from app.models.learning import AgentInteraction, LearningEvaluation, SessionResult
    from app.models.session import GameSession


class User(TimestampMixin, Base):
    """Core user account for learners, educators, and administrators."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(
            "role IN ('learner', 'educator', 'admin')",
            name="role_valid",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    role: Mapped[str] = mapped_column(String(30), nullable=False, default="learner", server_default="learner")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    is_verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relationships
    learner_profile: Mapped[LearnerProfile | None] = relationship(
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )
    game_sessions: Mapped[list[GameSession]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    decisions: Mapped[list[StudentDecision]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    agent_interactions: Mapped[list[AgentInteraction]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    learning_evaluations: Mapped[list[LearningEvaluation]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    session_results: Mapped[list[SessionResult]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    auth_sessions: Mapped[list[AuthSession]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )


class LearnerProfile(TimestampMixin, Base):
    """Extended educational background and progress summary for a learner."""

    __tablename__ = "learner_profiles"
    __table_args__ = (
        CheckConstraint(
            "experience_level IN ('beginner', 'intermediate', 'advanced')",
            name="experience_level_valid",
        ),
        CheckConstraint(
            "total_sessions_completed >= 0",
            name="total_sessions_completed_non_negative",
        ),
        CheckConstraint(
            "highest_score IS NULL OR (highest_score >= 0 AND highest_score <= 100)",
            name="highest_score_range",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        index=True,
        nullable=False,
    )
    institution: Mapped[str | None] = mapped_column(String(200), nullable=True)
    academic_level: Mapped[str | None] = mapped_column(String(50), nullable=True)
    experience_level: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="beginner",
        server_default="beginner",
    )
    learning_goals: Mapped[str | None] = mapped_column(Text, nullable=True)
    preferred_language: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="en",
        server_default="en",
    )
    total_sessions_completed: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )
    highest_score: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(
        JSONBType,
        nullable=False,
        default=default_json_dict,
    )

    # Relationships
    user: Mapped[User] = relationship(back_populates="learner_profile")
