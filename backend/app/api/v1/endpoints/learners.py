"""Learner profile and password management endpoints under /api/v1/learners."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import AuthContext, get_current_auth_context, get_current_user, get_db_session
from app.models.user import User
from app.schemas.analytics import LearnerProgressDashboardResponse
from app.schemas.auth import MessageResponse
from app.schemas.learner import (
    ChangePasswordRequest,
    LearnerMeResponse,
    LearnerProfileUpdateRequest,
)
from app.services import analytics_service, learner_service

router = APIRouter(prefix="/learners", tags=["Learners"])


@router.get(
    "/me",
    response_model=LearnerMeResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve authenticated learner account and profile",
)
def get_my_learner_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> LearnerMeResponse:
    """Return the authenticated learner's account identity and profile."""
    return learner_service.get_learner_me(db, current_user)


@router.patch(
    "/me",
    response_model=LearnerMeResponse,
    status_code=status.HTTP_200_OK,
    summary="Update authenticated learner profile",
)
def update_my_learner_profile(
    payload: LearnerProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> LearnerMeResponse:
    """Update editable fields on the authenticated learner's own profile."""
    return learner_service.update_learner_me(db, current_user, payload)


@router.post(
    "/me/change-password",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Change authenticated learner password",
)
def change_my_password(
    payload: ChangePasswordRequest,
    auth: AuthContext = Depends(get_current_auth_context),
    db: Session = Depends(get_db_session),
) -> MessageResponse:
    """Verify current password, store new bcrypt hash, and revoke other active sessions."""
    learner_service.change_learner_password(db, auth.user, auth.session.id, payload)
    return MessageResponse(message="Password updated successfully.")


@router.get(
    "/me/progress",
    response_model=LearnerProgressDashboardResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve database-backed learning progress dashboard for the authenticated learner",
)
def get_my_progress(
    limit: int = Query(default=25, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> LearnerProgressDashboardResponse:
    """Return persisted sessions, mission completion, evaluation averages, concept mastery, trends, and activity."""
    return analytics_service.get_learner_progress_dashboard(db, current_user, limit=limit)
