"""Pydantic v2 schemas for Marketing Arena campaigns, budgets, performance, and insights."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.session import BusinessStateResponse, MetricSnapshotResponse


class MarketingAudienceResponse(BaseModel):
    """Configurable target audience segment."""

    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID
    slug: str
    name: str
    description: str
    estimated_market_size: int
    avg_order_value: Decimal
    orders_per_customer: Decimal
    response_multiplier: Decimal
    channel_affinities: dict[str, Any]


class MarketingChannelResponse(BaseModel):
    """Configurable marketing channel specification."""

    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID
    slug: str
    name: str
    description: str
    cpm_inr: Decimal
    base_ctr_percent: Decimal
    base_conversion_rate_percent: Decimal
    reach_ratio: Decimal
    min_allocation_inr: Decimal
    max_allocation_inr: Decimal


class ChannelAllocationInput(BaseModel):
    """Per-channel budget allocation supplied by the learner."""

    model_config = ConfigDict(extra="forbid")

    channel: str = Field(min_length=2, max_length=60)
    allocated_amount: Decimal


class BudgetValidationRequest(BaseModel):
    """Request to validate campaign budget & channel allocations and preview estimates."""

    model_config = ConfigDict(extra="forbid")

    objective: Literal["awareness", "acquisition", "retention", "reactivation", "crisis_recovery"] = "acquisition"
    audience_slug: str = Field(min_length=2, max_length=60)
    total_budget: Decimal = Field(default=Decimal("100000.00"))
    allocations: list[ChannelAllocationInput] = Field(min_length=1)


class ChannelEstimatePreviewResponse(BaseModel):
    """Estimated pre-launch metrics for a single channel."""

    model_config = ConfigDict(extra="forbid")

    channel: str
    channel_name: str
    allocated_amount: Decimal
    allocation_percentage: Decimal
    affinity_multiplier: Decimal
    estimated_impressions: int
    estimated_reach: int
    estimated_clicks: int
    estimated_conversion_rate_percent: Decimal
    estimated_conversions: int
    estimated_cac: Decimal | None
    estimated_demand_orders: int


class BudgetValidationResponse(BaseModel):
    """Budget validation verdict and deterministic pre-launch projections."""

    model_config = ConfigDict(extra="forbid")

    is_valid: bool
    currency_code: str = "INR"
    max_campaign_budget: Decimal
    total_budget: Decimal
    total_allocated: Decimal
    remaining_budget: Decimal
    available_business_cash: Decimal
    errors: list[str]
    estimated_summary: dict[str, Any] | None = None
    channel_estimates: list[ChannelEstimatePreviewResponse] = Field(default_factory=list)


class CampaignCreateRequest(BaseModel):
    """Create a draft marketing campaign for an active game session."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=3, max_length=150)
    objective: Literal["awareness", "acquisition", "retention", "reactivation", "crisis_recovery"] = "acquisition"
    audience_slug: str = Field(min_length=2, max_length=60)
    total_budget: Decimal = Field(default=Decimal("100000.00"))
    allocations: list[ChannelAllocationInput] = Field(min_length=1)


class CampaignUpdateDraftRequest(BaseModel):
    """Edit fields or channel allocations on an unlaunched draft campaign."""

    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=3, max_length=150)
    objective: Literal["awareness", "acquisition", "retention", "reactivation", "crisis_recovery"] | None = None
    audience_slug: str | None = Field(default=None, min_length=2, max_length=60)
    total_budget: Decimal | None = None
    allocations: list[ChannelAllocationInput] | None = Field(default=None, min_length=1)


class CampaignLaunchRequest(BaseModel):
    """Optional launch parameters (idempotency key & rationale)."""

    model_config = ConfigDict(extra="forbid")

    idempotency_key: str | None = Field(default=None, min_length=4, max_length=128)
    rationale: str | None = Field(default=None, max_length=2000)


class CampaignAllocationResponse(BaseModel):
    """Channel allocation showing estimated pre-launch metrics separately from actual simulated outcomes."""

    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID
    campaign_id: uuid.UUID
    channel: str
    allocated_amount: Decimal
    allocation_percentage: Decimal
    estimated_impressions: int
    estimated_reach: int
    estimated_clicks: int
    estimated_conversions: int
    actual_impressions: int
    actual_clicks: int
    actual_conversions: int
    conversion_rate_percent: Decimal
    actual_cac: Decimal | None
    actual_revenue: Decimal
    actual_roi: Decimal | None


class CampaignExecutionResultResponse(BaseModel):
    """Authoritative post-launch performance metrics and factual business intelligence insights."""

    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID
    campaign_id: uuid.UUID
    session_id: uuid.UUID
    user_id: uuid.UUID
    executed_turn: int
    total_spent: Decimal
    total_impressions: int
    total_reach: int
    total_clicks: int
    blended_conversion_rate: Decimal
    customers_acquired: int
    blended_cac: Decimal
    demand_generated: int
    orders_fulfilled: int
    unfulfilled_orders: int
    attributable_revenue: Decimal
    marketing_roi: Decimal
    cash_before: Decimal
    cash_after: Decimal
    satisfaction_before: Decimal
    satisfaction_after: Decimal
    capacity_constrained: bool
    insights_json: dict[str, Any]
    created_at: datetime


class CampaignDetailResponse(BaseModel):
    """Complete campaign detail including budget summary, allocations, and optional execution result."""

    model_config = ConfigDict(extra="forbid")

    id: uuid.UUID
    session_id: uuid.UUID
    user_id: uuid.UUID | None
    name: str
    objective: str
    target_segment: str
    currency_code: str = "INR"
    total_budget: Decimal
    total_allocated: Decimal
    remaining_budget: Decimal
    spent_budget: Decimal
    start_turn: int
    end_turn: int | None
    status: str
    launched_at: datetime | None
    decision_id: uuid.UUID | None
    allocations: list[CampaignAllocationResponse]
    execution_result: CampaignExecutionResultResponse | None = None
    created_at: datetime
    updated_at: datetime


class CampaignLaunchResponse(BaseModel):
    """Response returned upon launching a campaign and updating the QuickBite business state."""

    model_config = ConfigDict(extra="forbid")

    campaign: CampaignDetailResponse
    performance: CampaignExecutionResultResponse
    channels: list[CampaignAllocationResponse]
    business_state: BusinessStateResponse
    snapshot: MetricSnapshotResponse
