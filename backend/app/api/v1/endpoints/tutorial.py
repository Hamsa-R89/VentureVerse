"""QuickBite Bengaluru 9-Lesson Guided Beginner Tutorial API endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db_session
from app.models.user import User
from app.schemas.startup import TutorialProgressUpdateRequest, TutorialStateResponse
from app.services import tutorial_service

router = APIRouter(prefix="/tutorial", tags=["Guided Tutorial"])


@router.get(
    "/quickbite",
    response_model=TutorialStateResponse,
    summary="Retrieve QuickBite Bengaluru beginner tutorial curriculum and progress",
)
def get_quickbite_tutorial(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> TutorialStateResponse:
    return tutorial_service.get_quickbite_tutorial_state(db, current_user)


@router.post(
    "/quickbite/start",
    response_model=TutorialStateResponse,
    summary="Start or resume the QuickBite Bengaluru guided beginner tutorial",
)
def start_quickbite_tutorial(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> TutorialStateResponse:
    return tutorial_service.start_or_resume_quickbite_tutorial(db, current_user)


@router.patch(
    "/quickbite/progress",
    response_model=TutorialStateResponse,
    summary="Advance, complete, skip, pause, or resume tutorial lessons",
)
def update_quickbite_tutorial_progress(
    payload: TutorialProgressUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> TutorialStateResponse:
    return tutorial_service.update_quickbite_tutorial_progress(db, current_user, payload)


@router.post(
    "/quickbite/restart",
    response_model=TutorialStateResponse,
    summary="Safely restart the QuickBite tutorial with a fresh session without deleting prior data",
)
def restart_quickbite_tutorial(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> TutorialStateResponse:
    return tutorial_service.restart_quickbite_tutorial(db, current_user)
