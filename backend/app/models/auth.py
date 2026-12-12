"""Authentication session and refresh-token rotation ORM model."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.user import User


class AuthSession(TimestampMixin, Base):
    """Database-backed authentication session supporting JWT revocation and refresh rotation.

    Raw refresh tokens are never persisted; only their SHA-256 hex digest is stored
    in ``refresh_token_hash``. Each rotation creates a new ``AuthSession`` in the same
    ``token_family_id`` and revokes the previous row. Re-presenting a revoked refresh
    token revokes the entire token family.
    """

    __tablename__ = "auth_sessions"
    __table_args__ = (
        CheckConstraint("length(refresh_token_hash) = 64", name="refresh_token_hash_len"),
        Index("ix_auth_sessions_user_revoked", "user_id", "revoked_at"),
        Index("ix_auth_sessions_family_id", "token_family_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    token_family_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False, default=uuid.uuid4)
    refresh_token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    replaced_by_session_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("auth_sessions.id", ondelete="SET NULL"),
        nullable=True,
    )
    user_agent: Mapped[str | None] = mapped_column(String(300), nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(64), nullable=True)

    # Relationships
    user: Mapped[User] = relationship(back_populates="auth_sessions")
    replaced_by_session: Mapped[AuthSession | None] = relationship(
        remote_side=[id],
        uselist=False,
    )
