"""Authenticated game session management and deterministic simulation endpoints under /api/v1/sessions."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Header, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db_session
from app.core.exceptions import BadRequestError
from app.models.user import User
from app.schemas.analytics import (
    MissionCompletionResponse,
    MissionProgressItemResponse,
    SessionComparisonResponse,
    SessionFullResultResponse,
)
from app.schemas.session import (
    BusinessStateResponse,
    CompleteSessionResponse,
    CreateSessionRequest,
    DecisionExecutionResponse,
    DecisionSubmissionRequest,
    GameSessionDetailResponse,
    GameSessionSummaryResponse,
    MetricSnapshotResponse,
    StudentDecisionResponse,
)
from app.services import analytics_service, mission_service, session_service

router = APIRouter(prefix="/sessions", tags=["Game Sessions & Simulation"])


@router.post(
    "",
    response_model=GameSessionDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Start a new game session",
)
def create_session(
    payload: CreateSessionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> GameSessionDetailResponse:
    """Create a new game session initialized with scenario starting capital and baseline snapshot."""
    return session_service.create_game_session(db, current_user, payload.scenario_slug)


@router.get(
    "",
    response_model=list[GameSessionSummaryResponse],
    status_code=status.HTTP_200_OK,
    summary="List authenticated learner's game sessions",
)
def list_sessions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> list[GameSessionSummaryResponse]:
    """Return all game sessions owned by the authenticated learner."""
    return session_service.list_user_sessions(db, current_user)


@router.get(
    "/compare",
    response_model=SessionComparisonResponse,
    status_code=status.HTTP_200_OK,
    summary="Compare strategies and outcomes across 2–4 owned game sessions",
)
def compare_sessions(
    session_ids: str = Query(
        ...,
        description="Comma-separated list of 2 to 4 session UUIDs belonging to the authenticated learner.",
    ),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> SessionComparisonResponse:
    """Compare compatible sessions owned by the learner using exact Decimal calculations."""
    raw_parts = [part.strip() for part in session_ids.split(",") if part.strip()]
    parsed_ids: list[uuid.UUID] = []
    for part in raw_parts:
        try:
            parsed_ids.append(uuid.UUID(part))
        except ValueError as exc:
            raise BadRequestError(f"Invalid session UUID: '{part}'.", code="invalid_session_id") from exc
    return analytics_service.compare_sessions(db, current_user, parsed_ids)


@router.get(
    "/{session_id}",
    response_model=GameSessionDetailResponse,
    status_code=status.HTTP_200_OK,
    summary="Get game session details and current state",
)
def get_session(
    session_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> GameSessionDetailResponse:
    """Return session details and current business state (owner only)."""
    return session_service.get_session_detail(db, current_user, session_id)


@router.post(
    "/{session_id}/resume",
    response_model=GameSessionDetailResponse,
    status_code=status.HTTP_200_OK,
    summary="Resume an existing game session",
)
def resume_session(
    session_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> GameSessionDetailResponse:
    """Resume a paused or in-progress game session (owner only)."""
    return session_service.resume_session(db, current_user, session_id)


@router.post(
    "/{session_id}/complete",
    response_model=CompleteSessionResponse,
    status_code=status.HTTP_200_OK,
    summary="Complete a game session and compute final results",
)
def complete_session(
    session_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> CompleteSessionResponse:
    """Finalize an active game session and persist its consolidated SessionResult."""
    return session_service.complete_session(db, current_user, session_id)


@router.post(
    "/{session_id}/replay",
    response_model=GameSessionDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Replay a scenario as an independent new session",
)
def replay_session(
    session_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> GameSessionDetailResponse:
    """Start a brand-new independent session for the same scenario while preserving prior history."""
    return session_service.replay_session(db, current_user, session_id)


@router.get(
    "/{session_id}/state",
    response_model=BusinessStateResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve current business state for a session",
)
def get_business_state(
    session_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> BusinessStateResponse:
    """Return the live persisted business state and KPIs for an owned session."""
    return session_service.get_session_state(db, current_user, session_id)


@router.post(
    "/{session_id}/decisions",
    response_model=DecisionExecutionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit a business decision and execute one deterministic simulation turn",
)
def submit_decision(
    session_id: uuid.UUID,
    payload: DecisionSubmissionRequest,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> DecisionExecutionResponse:
    """Validate, simulate, and atomically persist a turn decision, state update, and snapshot."""
    return session_service.submit_decision(
        db,
        current_user,
        session_id,
        payload,
        header_idempotency_key=idempotency_key,
    )


@router.get(
    "/{session_id}/decisions",
    response_model=list[StudentDecisionResponse],
    status_code=status.HTTP_200_OK,
    summary="List decision history for a session",
)
def list_decisions(
    session_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> list[StudentDecisionResponse]:
    """Return all recorded decisions and calculated outcomes for an owned session."""
    return session_service.list_session_decisions(db, current_user, session_id)


@router.get(
    "/{session_id}/snapshots",
    response_model=list[MetricSnapshotResponse],
    status_code=status.HTTP_200_OK,
    summary="List turn-by-turn performance snapshots for a session",
)
def list_snapshots(
    session_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> list[MetricSnapshotResponse]:
    """Return ordered performance snapshots starting from turn 0 baseline."""
    return session_service.list_session_snapshots(db, current_user, session_id)


@router.get(
    "/{session_id}/result",
    response_model=SessionFullResultResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve comprehensive session results separating simulation facts from AI observations",
)
def get_session_result(
    session_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> SessionFullResultResponse:
    """Return persisted final state, snapshots, decisions, campaigns, crises, missions, reflections, and evaluations."""
    return analytics_service.get_session_full_result(db, current_user, session_id)


@router.get(
    "/{session_id}/missions",
    response_model=list[MissionProgressItemResponse],
    status_code=status.HTTP_200_OK,
    summary="Retrieve ordered mission progression for a game session",
)
def list_session_missions(
    session_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> list[MissionProgressItemResponse]:
    """Return ordered missions with status, timestamps, and completion evidence."""
    return mission_service.list_session_missions(db, current_user, session_id)


@router.post(
    "/{session_id}/missions/{mission_id}/complete",
    response_model=MissionCompletionResponse,
    status_code=status.HTTP_200_OK,
    summary="Verify objective evidence and complete an in-progress mission",
)
def complete_mission(
    session_id: uuid.UUID,
    mission_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> MissionCompletionResponse:
    """Validate real learner activity evidence, complete the mission, and unlock the next mission."""
    return mission_service.complete_mission(db, current_user, session_id, mission_id)


@router.post(
    "/{session_id}/missions/{mission_id}/resume",
    response_model=MissionProgressItemResponse,
    status_code=status.HTTP_200_OK,
    summary="Resume an in-progress mission",
)
def resume_mission(
    session_id: uuid.UUID,
    mission_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> MissionProgressItemResponse:
    """Resume an unlocked, incomplete mission in an owned session."""
    return mission_service.resume_mission(db, current_user, session_id, mission_id)
