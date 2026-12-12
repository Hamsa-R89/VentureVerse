"""Authenticated learner reflection endpoints under /api/v1."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db_session
from app.models.user import User
from app.schemas.analytics import (
    ReflectionCreateRequest,
    ReflectionResponse,
    ReflectionUpdateRequest,
)
from app.services import reflection_service

router = APIRouter(tags=["Reflections"])


@router.post(
    "/sessions/{session_id}/reflections",
    response_model=ReflectionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit a learner reflection for a game session",
)
def create_reflection(
    session_id: uuid.UUID,
    payload: ReflectionCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> ReflectionResponse:
    """Persist a genuine learner reflection linked to an owned session."""
    return reflection_service.create_reflection(db, current_user, session_id, payload)


@router.get(
    "/sessions/{session_id}/reflections",
    response_model=list[ReflectionResponse],
    status_code=status.HTTP_200_OK,
    summary="List learner reflections for an owned session",
)
def list_reflections(
    session_id: uuid.UUID,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> list[ReflectionResponse]:
    """Retrieve paginated reflections for an owned game session."""
    return reflection_service.list_session_reflections(db, current_user, session_id, limit=limit, offset=offset)


@router.patch(
    "/reflections/{reflection_id}",
    response_model=ReflectionResponse,
    status_code=status.HTTP_200_OK,
    summary="Update an owned learner reflection (archives prior revision)",
)
def update_reflection(
    reflection_id: uuid.UUID,
    payload: ReflectionUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> ReflectionResponse:
    """Update reflection text while preserving prior revision history."""
    return reflection_service.update_reflection(db, current_user, reflection_id, payload)
