"""Authenticated Boardroom Crisis endpoints under /api/v1/crises."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Header, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db_session
from app.models.user import User
from app.schemas.crisis import (
    BoardroomReportResponse,
    CrisisDetailResponse,
    CrisisDetectionResponse,
    CrisisEventSummaryResponse,
    CrisisResponseExecutionResponse,
    CrisisResponseOptionResponse,
    CrisisResponseRecord,
    CrisisStatusResponse,
    StakeholderPerspectiveResponse,
    SubmitCrisisResponseRequest,
)
from app.services import crisis_service

router = APIRouter(prefix="/crises", tags=["Boardroom Crisis"])


@router.post(
    "/sessions/{session_id}/detect",
    response_model=CrisisDetectionResponse,
    status_code=status.HTTP_200_OK,
    summary="Evaluate business state and detect eligible Boardroom Crises",
)
def detect_crises(
    session_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> CrisisDetectionResponse:
    """Run deterministic crisis detection against live session metrics and persist reports."""
    return crisis_service.detect_crises_for_session(db, current_user, session_id)


@router.get(
    "/sessions/{session_id}/active",
    response_model=list[CrisisEventSummaryResponse],
    status_code=status.HTTP_200_OK,
    summary="List active crises for a game session",
)
def list_active_crises(
    session_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> list[CrisisEventSummaryResponse]:
    """Return currently active or escalated crises for an owned game session."""
    return crisis_service.list_active_crises(db, current_user, session_id)


@router.get(
    "/sessions/{session_id}/history",
    response_model=list[CrisisEventSummaryResponse],
    status_code=status.HTTP_200_OK,
    summary="List full crisis and resolution history for a game session",
)
def list_crisis_history(
    session_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> list[CrisisEventSummaryResponse]:
    """Return all triggered and resolved crises for an owned game session."""
    return crisis_service.list_crisis_history(db, current_user, session_id)


@router.get(
    "/{crisis_id}",
    response_model=CrisisDetailResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve full crisis details",
)
def get_crisis(
    crisis_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> CrisisDetailResponse:
    """Return crisis details, boardroom report, stakeholder perspectives, options, and response."""
    return crisis_service.get_crisis_detail(db, current_user, crisis_id)


@router.get(
    "/{crisis_id}/report",
    response_model=BoardroomReportResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve persisted Boardroom Report for a crisis",
)
def get_crisis_report(
    crisis_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> BoardroomReportResponse:
    """Return the factual Boardroom Report and response options for an owned crisis."""
    return crisis_service.get_boardroom_report(db, current_user, crisis_id)


@router.get(
    "/{crisis_id}/stakeholders",
    response_model=list[StakeholderPerspectiveResponse],
    status_code=status.HTTP_200_OK,
    summary="Retrieve all 5 structured stakeholder perspectives for a crisis",
)
def get_crisis_stakeholders(
    crisis_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> list[StakeholderPerspectiveResponse]:
    """Return CFO, COO, CMO, HR, and Technology perspectives for an owned crisis."""
    return crisis_service.get_stakeholder_perspectives(db, current_user, crisis_id)


@router.get(
    "/{crisis_id}/options",
    response_model=list[CrisisResponseOptionResponse],
    status_code=status.HTTP_200_OK,
    summary="Retrieve available response strategies for a crisis",
)
def get_crisis_options(
    crisis_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> list[CrisisResponseOptionResponse]:
    """Return crisis-specific response options with costs, risk levels, and expected effects."""
    return crisis_service.get_response_options(db, current_user, crisis_id)


@router.post(
    "/{crisis_id}/respond",
    response_model=CrisisResponseExecutionResponse,
    status_code=status.HTTP_200_OK,
    summary="Submit a crisis response and apply deterministic consequences",
)
def respond_to_crisis(
    crisis_id: uuid.UUID,
    payload: SubmitCrisisResponseRequest,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> CrisisResponseExecutionResponse:
    """Validate and apply a learner's chosen crisis response atomically with idempotency protection."""
    return crisis_service.submit_crisis_response(
        db,
        current_user,
        crisis_id,
        payload,
        header_idempotency_key=idempotency_key,
    )


@router.get(
    "/{crisis_id}/consequences",
    response_model=CrisisResponseRecord,
    status_code=status.HTTP_200_OK,
    summary="Retrieve calculated consequences of a submitted crisis response",
)
def get_crisis_consequences(
    crisis_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> CrisisResponseRecord:
    """Return the persisted response, state before/after, and deterministic deltas."""
    return crisis_service.get_crisis_consequences(db, current_user, crisis_id)


@router.get(
    "/{crisis_id}/status",
    response_model=CrisisStatusResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve crisis resolution status",
)
def get_crisis_status(
    crisis_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> CrisisStatusResponse:
    """Return current resolution status for an owned crisis."""
    return crisis_service.get_crisis_status(db, current_user, crisis_id)
