"""Database-backed learner profile and password management service."""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.exceptions import AuthenticationError, NotFoundError
from app.core.security import hash_password, verify_password
from app.models.auth import AuthSession
from app.models.user import LearnerProfile, User
from app.schemas.learner import (
    AuthUserResponse,
    ChangePasswordRequest,
    LearnerMeResponse,
    LearnerProfileResponse,
    LearnerProfileUpdateRequest,
)

logger = logging.getLogger(__name__)


def _get_or_404_profile(db: Session, user_id: uuid.UUID) -> LearnerProfile:
    profile = db.scalar(select(LearnerProfile).where(LearnerProfile.user_id == user_id))
    if profile is None:
        raise NotFoundError("Learner profile not found.")
    return profile


def get_learner_me(db: Session, user: User) -> LearnerMeResponse:
    """Return the authenticated learner's account identity and profile."""
    profile = _get_or_404_profile(db, user.id)
    return LearnerMeResponse(
        account=AuthUserResponse.model_validate(user),
        profile=LearnerProfileResponse.model_validate(profile),
    )


def update_learner_me(
    db: Session,
    user: User,
    payload: LearnerProfileUpdateRequest,
) -> LearnerMeResponse:
    """Update editable fields for the authenticated learner only."""
    profile = _get_or_404_profile(db, user.id)
    updates = payload.model_dump(exclude_unset=True)

    if "full_name" in updates and updates["full_name"] is not None:
        user.full_name = updates.pop("full_name")
    else:
        updates.pop("full_name", None)

    for field_name, field_value in updates.items():
        setattr(profile, field_name, field_value)

    db.commit()
    db.refresh(user)
    db.refresh(profile)
    logger.info("Updated learner profile user_id=%s", user.id)
    return LearnerMeResponse(
        account=AuthUserResponse.model_validate(user),
        profile=LearnerProfileResponse.model_validate(profile),
    )


def change_learner_password(
    db: Session,
    user: User,
    current_session_id: uuid.UUID,
    payload: ChangePasswordRequest,
) -> None:
    """Verify current password, update bcrypt hash, and revoke other active sessions."""
    if not verify_password(payload.current_password, user.password_hash):
        raise AuthenticationError("Current password is incorrect.")

    if verify_password(payload.new_password, user.password_hash):
        raise AuthenticationError("New password must be different from the current password.")

    now = datetime.now(timezone.utc)
    user.password_hash = hash_password(payload.new_password)

    # Revoke all other active sessions for this user while keeping the current session valid.
    db.execute(
        update(AuthSession)
        .where(
            AuthSession.user_id == user.id,
            AuthSession.id != current_session_id,
            AuthSession.revoked_at.is_(None),
        )
        .values(revoked_at=now)
    )
    db.commit()
    logger.info("Changed password and revoked other sessions for user_id=%s", user.id)
