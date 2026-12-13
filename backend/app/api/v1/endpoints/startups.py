"""Industry Configurations, Startup Idea Studio, Multi-Startup Portfolio, and 6 Specialist AI Advisors."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.agents.provider import AIProvider
from app.api.deps import get_ai_provider, get_current_user, get_db_session
from app.models.user import User
from app.schemas.startup import (
    AdvisorRecommendationRecordResponse,
    IndustryConfigurationResponse,
    SpecialistAdvisorRequest,
    SpecialistAdvisorResponse,
    StartupApproveResponse,
    StartupConfigUpdateRequest,
    StartupDetailResponse,
    StartupIdeaAnalyzeRequest,
    StartupStatusUpdateRequest,
)
from app.services import startup_service

router = APIRouter(tags=["Startups & Industry Studio"])


@router.get(
    "/industries",
    response_model=list[IndustryConfigurationResponse],
    summary="List reusable industry configurations (FoodTech, SaaS, FinTech, EdTech, E-commerce, AgriTech, Custom)",
)
def list_industries(
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> list[IndustryConfigurationResponse]:
    return startup_service.list_industries(db)


@router.post(
    "/startups/analyze-idea",
    response_model=StartupDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit a startup idea for AI Business Model generation (creates editable draft requiring approval)",
)
def analyze_startup_idea(
    payload: StartupIdeaAnalyzeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
    provider: AIProvider = Depends(get_ai_provider),
) -> StartupDetailResponse:
    return startup_service.analyze_and_create_draft_startup(db, current_user, payload, provider=provider)


@router.get(
    "/startups",
    response_model=list[StartupDetailResponse],
    summary="List all startups owned by or shared with the authenticated user",
)
def list_my_startups(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> list[StartupDetailResponse]:
    return startup_service.list_user_startups(db, current_user)


@router.get(
    "/startups/{startup_id}",
    response_model=StartupDetailResponse,
    summary="Retrieve full details, business model, and active session for an owned startup",
)
def get_startup_detail(
    startup_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> StartupDetailResponse:
    return startup_service.get_startup_detail(db, current_user, startup_id)


@router.patch(
    "/startups/{startup_id}",
    response_model=StartupDetailResponse,
    summary="Edit business model, assumptions, capital, or operating configuration for an owned startup",
)
def update_startup_config(
    startup_id: uuid.UUID,
    payload: StartupConfigUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> StartupDetailResponse:
    return startup_service.update_startup_config(db, current_user, startup_id, payload)


@router.post(
    "/startups/{startup_id}/approve",
    response_model=StartupApproveResponse,
    summary="Explicitly approve business model and initialize an independent playable startup simulation session",
)
def approve_and_launch_startup(
    startup_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> StartupApproveResponse:
    return startup_service.approve_and_launch_startup(db, current_user, startup_id)


@router.patch(
    "/startups/{startup_id}/status",
    response_model=StartupDetailResponse,
    summary="Archive or reopen an owned startup safely",
)
def update_startup_status(
    startup_id: uuid.UUID,
    payload: StartupStatusUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> StartupDetailResponse:
    return startup_service.update_startup_status(db, current_user, startup_id, payload.status)


@router.post(
    "/ai/sessions/{session_id}/advisors",
    response_model=SpecialistAdvisorResponse,
    summary="Consult one of the 6 specialist AI advisors (Strategy, Finance, Marketing, Operations, HR, Technology)",
)
def consult_specialist_advisor(
    session_id: uuid.UUID,
    payload: SpecialistAdvisorRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
    provider: AIProvider = Depends(get_ai_provider),
) -> SpecialistAdvisorResponse:
    return startup_service.consult_specialist_advisor(db, current_user, session_id, payload, provider=provider)


@router.get(
    "/ai/sessions/{session_id}/advisors",
    response_model=list[AdvisorRecommendationRecordResponse],
    summary="List persisted specialist AI advisor recommendations for an owned session",
)
def list_advisor_recommendations(
    session_id: uuid.UUID,
    advisor_role: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> list[AdvisorRecommendationRecordResponse]:
    return startup_service.list_advisor_recommendations(db, current_user, session_id, advisor_role=advisor_role)
