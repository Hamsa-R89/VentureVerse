"""Authenticated Theory-to-Reality business framework endpoints under /api/v1."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db_session
from app.models.user import User
from app.schemas.framework import (
    FrameworkAnalysisCreateRequest,
    FrameworkAnalysisResponse,
    FrameworkAnalysisUpdateRequest,
)
from app.services import framework_service

router = APIRouter(tags=["Business Frameworks"])


@router.post(
    "/sessions/{session_id}/frameworks",
    response_model=FrameworkAnalysisResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Save a SWOT, Customer Segmentation, or Break-Even framework analysis",
)
def create_framework_analysis(
    session_id: uuid.UUID,
    payload: FrameworkAnalysisCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> FrameworkAnalysisResponse:
    """Validate, calculate deterministic metrics, and persist a framework analysis for an owned session."""
    return framework_service.create_framework_analysis(db, current_user, session_id, payload)


@router.get(
    "/sessions/{session_id}/frameworks",
    response_model=list[FrameworkAnalysisResponse],
    status_code=status.HTTP_200_OK,
    summary="List saved business framework analyses for an owned session",
)
def list_framework_analyses(
    session_id: uuid.UUID,
    framework_type: str | None = Query(default=None, max_length=40),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> list[FrameworkAnalysisResponse]:
    """Retrieve persisted framework analyses for an owned game session."""
    return framework_service.list_session_framework_analyses(
        db,
        current_user,
        session_id,
        framework_type=framework_type,
    )


@router.patch(
    "/frameworks/{analysis_id}",
    response_model=FrameworkAnalysisResponse,
    status_code=status.HTTP_200_OK,
    summary="Update an owned framework analysis (archives prior revision)",
)
def update_framework_analysis(
    analysis_id: uuid.UUID,
    payload: FrameworkAnalysisUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> FrameworkAnalysisResponse:
    """Update a saved framework analysis while preserving revision history."""
    return framework_service.update_framework_analysis(db, current_user, analysis_id, payload)
