"""3D Startup City world state, challenge run persistence, HQ customization & leaderboard endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db_session
from app.models.user import User
from app.schemas.game import (
    GameLeaderboardResponse,
    GameRunRecordResponse,
    GameRunSubmitRequest,
    GameRunSubmitResponse,
    GameWorldStateResponse,
    HQCustomizeRequest,
)
from app.services import game_service

router = APIRouter(prefix="/game", tags=["3D Game World & Challenges"])


@router.get(
    "/world-state",
    response_model=GameWorldStateResponse,
    summary="Get shared 3D Startup City and Miniature World state",
)
def get_world_state(
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
) -> GameWorldStateResponse:
    return game_service.build_world_state(db, current_user)


@router.post(
    "/runs",
    response_model=GameRunSubmitResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Persist a completed 3D challenge run and update progression",
)
def submit_run(
    payload: GameRunSubmitRequest,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
) -> GameRunSubmitResponse:
    return game_service.submit_game_run(db, current_user, payload)


@router.get(
    "/runs",
    response_model=list[GameRunRecordResponse],
    summary="List authenticated player's challenge run history",
)
def list_runs(
    limit: int = Query(default=20, ge=1, le=50),
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
) -> list[GameRunRecordResponse]:
    return game_service.list_user_runs(db, current_user, limit=limit)


@router.patch(
    "/hq-customize",
    response_model=GameWorldStateResponse,
    summary="Customize Startup HQ visual theme or upgrade HQ expansion tier",
)
def customize_hq(
    payload: HQCustomizeRequest,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
) -> GameWorldStateResponse:
    return game_service.customize_hq(db, current_user, payload)


@router.get(
    "/leaderboard",
    response_model=GameLeaderboardResponse,
    summary="Get real PostgreSQL personal or classroom cohort leaderboard",
)
def get_leaderboard(
    scope: str = Query(default="cohort", pattern="^(cohort|personal)$"),
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
) -> GameLeaderboardResponse:
    return game_service.get_leaderboard(db, current_user, scope=scope)
