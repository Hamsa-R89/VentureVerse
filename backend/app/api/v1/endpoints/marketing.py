"""Authenticated Marketing Arena endpoints under /api/v1/marketing."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Body, Depends, Header, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db_session
from app.models.user import User
from app.schemas.marketing import (
    BudgetValidationRequest,
    BudgetValidationResponse,
    CampaignAllocationResponse,
    CampaignCreateRequest,
    CampaignDetailResponse,
    CampaignExecutionResultResponse,
    CampaignLaunchRequest,
    CampaignLaunchResponse,
    CampaignUpdateDraftRequest,
    MarketingAudienceResponse,
    MarketingChannelResponse,
)
from app.services import marketing_service

router = APIRouter(prefix="/marketing", tags=["Marketing Arena"])


@router.get(
    "/audiences",
    response_model=list[MarketingAudienceResponse],
    status_code=status.HTTP_200_OK,
    summary="List available target audiences",
)
def get_audiences(
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> list[MarketingAudienceResponse]:
    """Return all active Marketing Arena target audience segments."""
    return marketing_service.list_audiences(db)


@router.get(
    "/channels",
    response_model=list[MarketingChannelResponse],
    status_code=status.HTTP_200_OK,
    summary="List available marketing channels",
)
def get_channels(
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> list[MarketingChannelResponse]:
    """Return all active Marketing Arena channels with CPM, CTR, and conversion assumptions."""
    return marketing_service.list_channels(db)


@router.post(
    "/sessions/{session_id}/campaigns/validate-budget",
    response_model=BudgetValidationResponse,
    status_code=status.HTTP_200_OK,
    summary="Validate campaign budget and preview estimated performance",
)
def validate_budget(
    session_id: uuid.UUID,
    payload: BudgetValidationRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> BudgetValidationResponse:
    """Validate ₹1,00,000 budget rules and available cash without mutating state."""
    return marketing_service.validate_campaign_budget(db, current_user, session_id, payload)


@router.post(
    "/sessions/{session_id}/campaigns",
    response_model=CampaignDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a draft marketing campaign",
)
def create_campaign(
    session_id: uuid.UUID,
    payload: CampaignCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> CampaignDetailResponse:
    """Create and save a draft campaign with channel allocations for an active session."""
    return marketing_service.create_campaign_draft(db, current_user, session_id, payload)


@router.get(
    "/sessions/{session_id}/campaigns",
    response_model=list[CampaignDetailResponse],
    status_code=status.HTTP_200_OK,
    summary="List campaigns for a game session",
)
def list_campaigns(
    session_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> list[CampaignDetailResponse]:
    """List all draft and launched campaigns owned by the authenticated learner in a session."""
    return marketing_service.list_session_campaigns(db, current_user, session_id)


@router.get(
    "/sessions/{session_id}/history",
    response_model=list[CampaignExecutionResultResponse],
    status_code=status.HTTP_200_OK,
    summary="Retrieve launched campaign performance history for a session",
)
def get_campaign_history(
    session_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> list[CampaignExecutionResultResponse]:
    """Return ordered execution outcomes for all launched campaigns in an owned session."""
    return marketing_service.list_session_campaign_history(db, current_user, session_id)


@router.get(
    "/campaigns/{campaign_id}",
    response_model=CampaignDetailResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve a campaign by ID",
)
def get_campaign(
    campaign_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> CampaignDetailResponse:
    """Retrieve campaign configuration, channel allocations, and execution results (owner only)."""
    return marketing_service.get_campaign_detail(db, current_user, campaign_id)


@router.patch(
    "/campaigns/{campaign_id}",
    response_model=CampaignDetailResponse,
    status_code=status.HTTP_200_OK,
    summary="Update a draft marketing campaign",
)
def update_campaign(
    campaign_id: uuid.UUID,
    payload: CampaignUpdateDraftRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> CampaignDetailResponse:
    """Update an unlaunched draft campaign (owner only)."""
    return marketing_service.update_campaign_draft(db, current_user, campaign_id, payload)


@router.post(
    "/campaigns/{campaign_id}/launch",
    response_model=CampaignLaunchResponse,
    status_code=status.HTTP_200_OK,
    summary="Launch a draft campaign and execute its simulation impact",
)
def launch_campaign(
    campaign_id: uuid.UUID,
    payload: CampaignLaunchRequest | None = Body(default=None),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> CampaignLaunchResponse:
    """Launch a campaign atomically with idempotency protection and update QuickBite business state."""
    return marketing_service.launch_campaign(
        db,
        current_user,
        campaign_id,
        payload or CampaignLaunchRequest(),
        header_idempotency_key=idempotency_key,
    )


@router.get(
    "/campaigns/{campaign_id}/performance",
    response_model=CampaignExecutionResultResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve campaign performance and business intelligence insights",
)
def get_campaign_performance(
    campaign_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> CampaignExecutionResultResponse:
    """Return authoritative post-launch performance metrics and factual insights (owner only)."""
    return marketing_service.get_campaign_performance(db, current_user, campaign_id)


@router.get(
    "/campaigns/{campaign_id}/channels",
    response_model=list[CampaignAllocationResponse],
    status_code=status.HTTP_200_OK,
    summary="Retrieve channel-level estimated and actual campaign results",
)
def get_campaign_channels(
    campaign_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> list[CampaignAllocationResponse]:
    """Return per-channel allocations, pre-launch estimates, and post-launch simulated results."""
    return marketing_service.get_campaign_channel_results(db, current_user, campaign_id)
