"""Database-backed Marketing Arena planning, validation, launch, and business intelligence service."""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import (
    AuthorizationError,
    BadRequestError,
    ConflictError,
    InsufficientFundsError,
    NotFoundError,
)
from app.models.crisis import StudentDecision
from app.models.marketing import (
    Campaign,
    CampaignAllocation,
    CampaignExecutionResult,
    MarketingAudience,
    MarketingChannel,
)
from app.models.scenario import Scenario
from app.models.session import BusinessMetricSnapshot, BusinessState, GameSession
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
    ChannelAllocationInput,
    ChannelEstimatePreviewResponse,
    MarketingAudienceResponse,
    MarketingChannelResponse,
)
from app.schemas.session import BusinessStateResponse, MetricSnapshotResponse
from app.simulator import SimulationConfig, SimulationState, TurnDecisionInput, simulate_turn
from app.simulator.marketing_engine import (
    MAX_CAMPAIGN_BUDGET_INR,
    AudienceSpec,
    ChannelSpec,
    compute_actual_channel_outcomes_and_insights,
    estimate_campaign_performance,
)

logger = logging.getLogger(__name__)
TWO_DP = Decimal("0.01")
ZERO = Decimal("0.00")


def _q(val: Decimal) -> Decimal:
    return val.quantize(TWO_DP, rounding=ROUND_HALF_UP)


def _get_owned_session(db: Session, session_id: uuid.UUID, user_id: uuid.UUID) -> GameSession:
    gs = db.get(GameSession, session_id)
    if gs is None:
        raise NotFoundError("Game session not found.")
    if gs.user_id != user_id:
        raise AuthorizationError("You do not have permission to access this game session.")
    return gs


def _get_owned_campaign(db: Session, campaign_id: uuid.UUID, user_id: uuid.UUID) -> Campaign:
    campaign = db.get(Campaign, campaign_id)
    if campaign is None:
        raise NotFoundError("Campaign not found.")
    gs = db.get(GameSession, campaign.session_id)
    owner_id = campaign.user_id or (gs.user_id if gs else None)
    if owner_id != user_id:
        raise AuthorizationError("You do not have permission to access this campaign.")
    return campaign


def _audience_to_spec(audience: MarketingAudience) -> AudienceSpec:
    affinities = {
        str(k): Decimal(str(v))
        for k, v in (audience.channel_affinities or {}).items()
    }
    return AudienceSpec(
        slug=audience.slug,
        name=audience.name,
        estimated_market_size=audience.estimated_market_size,
        avg_order_value=audience.avg_order_value,
        orders_per_customer=audience.orders_per_customer,
        response_multiplier=audience.response_multiplier,
        channel_affinities=affinities,
    )


def _channel_to_spec(ch: MarketingChannel) -> ChannelSpec:
    return ChannelSpec(
        slug=ch.slug,
        name=ch.name,
        cpm_inr=ch.cpm_inr,
        base_ctr_percent=ch.base_ctr_percent,
        base_conversion_rate_percent=ch.base_conversion_rate_percent,
        reach_ratio=ch.reach_ratio,
        min_allocation_inr=ch.min_allocation_inr,
        max_allocation_inr=ch.max_allocation_inr,
    )


def list_audiences(db: Session) -> list[MarketingAudienceResponse]:
    """Return all active Marketing Arena target audiences."""
    rows = db.scalars(
        select(MarketingAudience)
        .where(MarketingAudience.is_active.is_(True))
        .order_by(MarketingAudience.name)
    ).all()
    return [MarketingAudienceResponse.model_validate(r) for r in rows]


def list_channels(db: Session) -> list[MarketingChannelResponse]:
    """Return all active Marketing Arena channels."""
    rows = db.scalars(
        select(MarketingChannel)
        .where(MarketingChannel.is_active.is_(True))
        .order_by(MarketingChannel.name)
    ).all()
    return [MarketingChannelResponse.model_validate(r) for r in rows]


def _validate_and_resolve_plan(
    db: Session,
    *,
    audience_slug: str,
    total_budget: Decimal,
    allocations: list[ChannelAllocationInput],
    available_cash: Decimal,
    enforce_cash: bool = True,
) -> tuple[MarketingAudience, list[tuple[ChannelSpec, Decimal]], list[str]]:
    """Validate campaign budget, audience, and per-channel allocations strictly (no silent edits)."""
    errors: list[str] = []

    audience = db.scalar(
        select(MarketingAudience).where(
            MarketingAudience.slug == audience_slug.strip().lower(),
            MarketingAudience.is_active.is_(True),
        )
    )
    if audience is None:
        errors.append(f"Unknown or inactive audience '{audience_slug}'.")

    budget = _q(total_budget)
    if budget <= ZERO:
        errors.append("total_budget must be greater than ₹0.00.")
    if budget > MAX_CAMPAIGN_BUDGET_INR:
        errors.append(
            f"total_budget (₹{budget}) exceeds the maximum Marketing Arena campaign budget of ₹{MAX_CAMPAIGN_BUDGET_INR}."
        )

    if not allocations:
        errors.append("At least one marketing channel allocation is required.")

    channels_db = db.scalars(
        select(MarketingChannel).where(MarketingChannel.is_active.is_(True))
    ).all()
    channel_by_slug = {c.slug: c for c in channels_db}

    seen_channels: set[str] = set()
    resolved_allocations: list[tuple[ChannelSpec, Decimal]] = []
    total_allocated = ZERO

    for item in allocations:
        slug = item.channel.strip().lower()
        amt = _q(item.allocated_amount)

        if slug in seen_channels:
            errors.append(f"Duplicate channel allocation for '{slug}'.")
            continue
        seen_channels.add(slug)

        ch_row = channel_by_slug.get(slug)
        if ch_row is None:
            errors.append(f"Unknown or inactive marketing channel '{slug}'.")
            continue

        if amt <= ZERO:
            errors.append(f"Allocation for '{slug}' must be greater than ₹0.00 (received ₹{amt}).")
            continue

        if amt < ch_row.min_allocation_inr:
            errors.append(
                f"Allocation for '{slug}' (₹{amt}) is below the minimum channel allocation of ₹{ch_row.min_allocation_inr}."
            )
            continue

        if amt > ch_row.max_allocation_inr:
            errors.append(
                f"Allocation for '{slug}' (₹{amt}) exceeds the maximum channel allocation of ₹{ch_row.max_allocation_inr}."
            )
            continue

        total_allocated = _q(total_allocated + amt)
        resolved_allocations.append((_channel_to_spec(ch_row), amt))

    if total_allocated > budget:
        errors.append(
            f"Total channel allocations (₹{total_allocated}) exceed campaign total_budget (₹{budget})."
        )
    if total_allocated > MAX_CAMPAIGN_BUDGET_INR:
        errors.append(
            f"Total channel allocations (₹{total_allocated}) exceed maximum allowed budget of ₹{MAX_CAMPAIGN_BUDGET_INR}."
        )
    if enforce_cash and total_allocated > available_cash:
        errors.append(
            f"Total channel allocations (₹{total_allocated}) exceed available business cash (₹{available_cash})."
        )

    return audience, resolved_allocations, errors  # type: ignore[return-value]


def _build_campaign_detail(db: Session, campaign: Campaign) -> CampaignDetailResponse:
    allocs = db.scalars(
        select(CampaignAllocation)
        .where(CampaignAllocation.campaign_id == campaign.id)
        .order_by(CampaignAllocation.allocated_amount.desc())
    ).all()
    exec_result = db.scalar(
        select(CampaignExecutionResult).where(CampaignExecutionResult.campaign_id == campaign.id)
    )
    total_allocated = _q(sum((a.allocated_amount for a in allocs), ZERO))
    remaining_budget = _q(max(ZERO, campaign.total_budget - total_allocated))

    return CampaignDetailResponse(
        id=campaign.id,
        session_id=campaign.session_id,
        user_id=campaign.user_id,
        name=campaign.name,
        objective=campaign.objective,
        target_segment=campaign.target_segment,
        currency_code="INR",
        total_budget=campaign.total_budget,
        total_allocated=total_allocated,
        remaining_budget=remaining_budget,
        spent_budget=campaign.spent_budget,
        start_turn=campaign.start_turn,
        end_turn=campaign.end_turn,
        status=campaign.status,
        launched_at=campaign.launched_at,
        decision_id=campaign.decision_id,
        allocations=[CampaignAllocationResponse.model_validate(a) for a in allocs],
        execution_result=CampaignExecutionResultResponse.model_validate(exec_result) if exec_result else None,
        created_at=campaign.created_at,
        updated_at=campaign.updated_at,
    )


def validate_campaign_budget(
    db: Session,
    user: User,
    session_id: uuid.UUID,
    payload: BudgetValidationRequest,
) -> BudgetValidationResponse:
    """Validate campaign allocations against ₹1,00,000 limit and available cash, returning estimates."""
    gs = _get_owned_session(db, session_id, user.id)
    state = db.scalar(select(BusinessState).where(BusinessState.session_id == gs.id))
    if state is None:
        raise NotFoundError("Business state not found for this session.")

    audience, resolved_allocs, errors = _validate_and_resolve_plan(
        db,
        audience_slug=payload.audience_slug,
        total_budget=payload.total_budget,
        allocations=payload.allocations,
        available_cash=state.cash_balance,
        enforce_cash=True,
    )
    total_allocated = _q(sum((_q(a.allocated_amount) for a in payload.allocations), ZERO))
    remaining = _q(payload.total_budget - total_allocated)

    if errors or audience is None:
        return BudgetValidationResponse(
            is_valid=False,
            max_campaign_budget=MAX_CAMPAIGN_BUDGET_INR,
            total_budget=_q(payload.total_budget),
            total_allocated=total_allocated,
            remaining_budget=remaining,
            available_business_cash=state.cash_balance,
            errors=errors,
        )

    satisfaction = Decimal(str((state.extra_metrics or {}).get("customer_satisfaction", "72.00")))
    est = estimate_campaign_performance(
        objective=payload.objective,
        total_budget=_q(payload.total_budget),
        allocations=resolved_allocs,
        audience=_audience_to_spec(audience),
        customer_satisfaction=satisfaction,
    )
    return BudgetValidationResponse(
        is_valid=True,
        max_campaign_budget=MAX_CAMPAIGN_BUDGET_INR,
        total_budget=_q(payload.total_budget),
        total_allocated=est.total_allocated,
        remaining_budget=_q(_q(payload.total_budget) - est.total_allocated),
        available_business_cash=state.cash_balance,
        errors=[],
        estimated_summary={
            "estimated_impressions": est.total_estimated_impressions,
            "estimated_reach": est.total_estimated_reach,
            "estimated_clicks": est.total_estimated_clicks,
            "estimated_conversions": est.total_estimated_conversions,
            "estimated_blended_cac": str(est.estimated_blended_cac),
            "estimated_demand_orders": est.estimated_demand_orders,
        },
        channel_estimates=[
            ChannelEstimatePreviewResponse(
                channel=c.channel_slug,
                channel_name=c.channel_name,
                allocated_amount=c.allocated_amount,
                allocation_percentage=c.allocation_percentage,
                affinity_multiplier=c.affinity_multiplier,
                estimated_impressions=c.estimated_impressions,
                estimated_reach=c.estimated_reach,
                estimated_clicks=c.estimated_clicks,
                estimated_conversion_rate_percent=c.estimated_conversion_rate_percent,
                estimated_conversions=c.estimated_conversions,
                estimated_cac=c.estimated_cac,
                estimated_demand_orders=c.estimated_demand_orders,
            )
            for c in est.channels
        ],
    )


def create_campaign_draft(
    db: Session,
    user: User,
    session_id: uuid.UUID,
    payload: CampaignCreateRequest,
) -> CampaignDetailResponse:
    """Create and persist a validated draft campaign with estimated channel metrics."""
    gs = _get_owned_session(db, session_id, user.id)
    if gs.status != "in_progress":
        raise BadRequestError(
            f"Cannot create a campaign for a session with status '{gs.status}'.",
            code="session_not_active",
        )
    state = db.scalar(select(BusinessState).where(BusinessState.session_id == gs.id))
    if state is None:
        raise NotFoundError("Business state not found for this session.")

    audience, resolved_allocs, errors = _validate_and_resolve_plan(
        db,
        audience_slug=payload.audience_slug,
        total_budget=payload.total_budget,
        allocations=payload.allocations,
        available_cash=state.cash_balance,
        enforce_cash=False,  # Drafts validate ₹1,00,000 budget rules; cash is enforced strictly at launch too
    )
    if errors or audience is None:
        raise BadRequestError("; ".join(errors), code="invalid_campaign_budget", details={"errors": errors})

    satisfaction = Decimal(str((state.extra_metrics or {}).get("customer_satisfaction", "72.00")))
    est = estimate_campaign_performance(
        objective=payload.objective,
        total_budget=_q(payload.total_budget),
        allocations=resolved_allocs,
        audience=_audience_to_spec(audience),
        customer_satisfaction=satisfaction,
    )

    campaign = Campaign(
        session_id=gs.id,
        user_id=user.id,
        mission_id=gs.current_mission_id,
        audience_id=audience.id,
        name=payload.name.strip(),
        objective=payload.objective,
        target_segment=audience.slug,
        total_budget=_q(payload.total_budget),
        spent_budget=ZERO,
        start_turn=gs.current_turn,
        status="draft",
        performance_summary={
            "estimated": {
                "impressions": est.total_estimated_impressions,
                "reach": est.total_estimated_reach,
                "clicks": est.total_estimated_clicks,
                "conversions": est.total_estimated_conversions,
                "blended_cac": str(est.estimated_blended_cac),
                "demand_orders": est.estimated_demand_orders,
            }
        },
    )
    db.add(campaign)
    db.flush()

    for ch in est.channels:
        db.add(
            CampaignAllocation(
                campaign_id=campaign.id,
                channel=ch.channel_slug,
                allocated_amount=ch.allocated_amount,
                allocation_percentage=ch.allocation_percentage,
                estimated_impressions=ch.estimated_impressions,
                estimated_reach=ch.estimated_reach,
                estimated_clicks=ch.estimated_clicks,
                estimated_conversions=ch.estimated_conversions,
                conversion_rate_percent=ch.estimated_conversion_rate_percent,
            )
        )

    db.commit()
    db.refresh(campaign)
    logger.info("Created draft campaign_id=%s session_id=%s user_id=%s", campaign.id, gs.id, user.id)
    return _build_campaign_detail(db, campaign)


def update_campaign_draft(
    db: Session,
    user: User,
    campaign_id: uuid.UUID,
    payload: CampaignUpdateDraftRequest,
) -> CampaignDetailResponse:
    """Edit an unlaunched draft campaign and recompute pre-launch estimates."""
    campaign = _get_owned_campaign(db, campaign_id, user.id)
    if campaign.status != "draft":
        raise BadRequestError(
            f"Only draft campaigns can be edited (current status: '{campaign.status}').",
            code="campaign_not_editable",
        )

    state = db.scalar(select(BusinessState).where(BusinessState.session_id == campaign.session_id))
    if state is None:
        raise NotFoundError("Business state not found.")

    existing_allocs = db.scalars(
        select(CampaignAllocation).where(CampaignAllocation.campaign_id == campaign.id)
    ).all()

    new_name = payload.name.strip() if payload.name is not None else campaign.name
    new_objective = payload.objective or campaign.objective
    new_audience_slug = payload.audience_slug or campaign.target_segment
    new_budget = _q(payload.total_budget) if payload.total_budget is not None else campaign.total_budget
    new_alloc_inputs = (
        payload.allocations
        if payload.allocations is not None
        else [
            ChannelAllocationInput(channel=a.channel, allocated_amount=a.allocated_amount)
            for a in existing_allocs
        ]
    )

    audience, resolved_allocs, errors = _validate_and_resolve_plan(
        db,
        audience_slug=new_audience_slug,
        total_budget=new_budget,
        allocations=new_alloc_inputs,
        available_cash=state.cash_balance,
        enforce_cash=False,
    )
    if errors or audience is None:
        raise BadRequestError("; ".join(errors), code="invalid_campaign_budget", details={"errors": errors})

    satisfaction = Decimal(str((state.extra_metrics or {}).get("customer_satisfaction", "72.00")))
    est = estimate_campaign_performance(
        objective=new_objective,
        total_budget=new_budget,
        allocations=resolved_allocs,
        audience=_audience_to_spec(audience),
        customer_satisfaction=satisfaction,
    )

    campaign.name = new_name
    campaign.objective = new_objective
    campaign.audience_id = audience.id
    campaign.target_segment = audience.slug
    campaign.total_budget = new_budget
    campaign.performance_summary = {
        "estimated": {
            "impressions": est.total_estimated_impressions,
            "reach": est.total_estimated_reach,
            "clicks": est.total_estimated_clicks,
            "conversions": est.total_estimated_conversions,
            "blended_cac": str(est.estimated_blended_cac),
            "demand_orders": est.estimated_demand_orders,
        }
    }

    for old_alloc in existing_allocs:
        db.delete(old_alloc)
    db.flush()

    for ch in est.channels:
        db.add(
            CampaignAllocation(
                campaign_id=campaign.id,
                channel=ch.channel_slug,
                allocated_amount=ch.allocated_amount,
                allocation_percentage=ch.allocation_percentage,
                estimated_impressions=ch.estimated_impressions,
                estimated_reach=ch.estimated_reach,
                estimated_clicks=ch.estimated_clicks,
                estimated_conversions=ch.estimated_conversions,
                conversion_rate_percent=ch.estimated_conversion_rate_percent,
            )
        )

    db.commit()
    db.refresh(campaign)
    return _build_campaign_detail(db, campaign)


def launch_campaign(
    db: Session,
    user: User,
    campaign_id: uuid.UUID,
    payload: CampaignLaunchRequest,
    *,
    header_idempotency_key: str | None = None,
) -> CampaignLaunchResponse:
    """Launch a draft campaign atomically, feeding deterministic results into the simulation engine."""
    campaign = db.scalar(
        select(Campaign).where(Campaign.id == campaign_id).with_for_update()
    )
    if campaign is None:
        raise NotFoundError("Marketing campaign not found.")
    gs = db.scalar(
        select(GameSession).where(GameSession.id == campaign.session_id).with_for_update()
    )
    if gs is None:
        raise NotFoundError("Game session not found.")
    if gs.user_id != user.id or (campaign.user_id is not None and campaign.user_id != user.id):
        raise AuthorizationError("You do not have permission to access this marketing campaign.")

    effective_key = (payload.idempotency_key or header_idempotency_key or "").strip() or None
    if effective_key is not None:
        dup_campaign = db.scalar(
            select(Campaign).where(
                Campaign.session_id == gs.id,
                Campaign.launch_idempotency_key == effective_key,
            )
        )
        if dup_campaign is not None:
            raise ConflictError("This campaign launch has already been processed (duplicate idempotency key).")

    if campaign.status != "draft":
        raise ConflictError(f"Campaign has already been launched (status: '{campaign.status}').")

    if gs.status != "in_progress":
        raise BadRequestError(
            f"Cannot launch a campaign in a session with status '{gs.status}'.",
            code="session_not_active",
        )

    scenario = db.get(Scenario, gs.scenario_id)
    state = db.scalar(
        select(BusinessState)
        .where(BusinessState.session_id == gs.id)
        .with_for_update()
    )
    if scenario is None or state is None:
        raise NotFoundError("Session scenario or business state not found.")

    if gs.current_turn > scenario.total_turns:
        raise BadRequestError(
            f"Session has reached the maximum of {scenario.total_turns} turns.",
            code="session_turn_limit_reached",
        )

    allocs = db.scalars(
        select(CampaignAllocation).where(CampaignAllocation.campaign_id == campaign.id)
    ).all()
    alloc_inputs = [
        ChannelAllocationInput(channel=a.channel, allocated_amount=a.allocated_amount)
        for a in allocs
    ]

    audience, resolved_allocs, errors = _validate_and_resolve_plan(
        db,
        audience_slug=campaign.target_segment,
        total_budget=campaign.total_budget,
        allocations=alloc_inputs,
        available_cash=state.cash_balance,
        enforce_cash=True,
    )
    if errors or audience is None:
        # Distinguish insufficient funds cleanly
        if any("exceed available business cash" in e for e in errors):
            raise InsufficientFundsError("; ".join(errors), details={"errors": errors})
        raise BadRequestError("; ".join(errors), code="invalid_campaign_budget", details={"errors": errors})

    extra = state.extra_metrics or {}
    satisfaction_before = Decimal(str(extra.get("customer_satisfaction", "72.00")))
    cash_before = state.cash_balance
    audience_spec = _audience_to_spec(audience)

    # 1. Compute deterministic campaign acquisition & demand
    estimate = estimate_campaign_performance(
        objective=campaign.objective,
        total_budget=campaign.total_budget,
        allocations=resolved_allocs,
        audience=audience_spec,
        customer_satisfaction=satisfaction_before,
    )

    # 2. Integrate directly with the authoritative Phase 4 simulation engine (no double-counting!)
    sim_config = SimulationConfig.from_dict(gs.settings_snapshot or scenario.initial_state_config)
    sim_state = SimulationState(
        turn_number=gs.current_turn,
        cash_balance=state.cash_balance,
        cumulative_revenue=state.cumulative_revenue,
        cumulative_expenses=state.cumulative_expenses,
        active_customers=state.active_customers,
        total_orders=state.total_orders,
        average_order_value=state.average_order_value,
        customer_acquisition_cost=state.customer_acquisition_cost,
        customer_retention_rate=state.customer_retention_rate,
        brand_reputation=state.brand_reputation,
        market_share=state.market_share,
        delivery_capacity=int(extra.get("delivery_capacity", state.operational_capacity)),
        team_capacity=int(extra.get("team_capacity", state.operational_capacity)),
        team_morale=state.team_morale,
        customer_satisfaction=satisfaction_before,
        tech_efficiency_score=Decimal(str(extra.get("tech_efficiency_score", "50.00"))),
    )
    decision_input = TurnDecisionInput(
        marketing_spend=estimate.total_allocated,
        price_per_order=audience_spec.avg_order_value,
        discount_percent=ZERO,
        external_acquired_customers=estimate.total_estimated_conversions,
        external_campaign_demand=estimate.estimated_demand_orders,
    )

    executed_turn = gs.current_turn
    sim_result = simulate_turn(sim_state, decision_input, sim_config)

    # 3. Attribute actual fulfilled orders, revenue, ROI, and Business Intelligence insights
    (
        channel_outcomes,
        attributable_orders,
        campaign_unfulfilled,
        attributable_revenue,
        campaign_roi,
        insights,
    ) = compute_actual_channel_outcomes_and_insights(
        estimate=estimate,
        audience=audience_spec,
        sim_result=sim_result,
        sim_config=sim_config,
        satisfaction_before=satisfaction_before,
    )

    # 4. Atomically update BusinessState, GameSession, StudentDecision, Snapshot, Campaign, Allocations & Result
    new_extra = sim_result.to_extra_metrics()
    new_extra["launched_campaign_id"] = str(campaign.id)
    new_extra["campaign_attributable_revenue"] = str(attributable_revenue)

    state.turn_number = sim_result.new_turn_number
    state.cash_balance = sim_result.ending_cash
    state.cumulative_revenue = sim_result.cumulative_revenue
    state.cumulative_expenses = sim_result.cumulative_expenses
    state.monthly_burn_rate = sim_result.monthly_burn_rate
    state.active_customers = sim_result.new_active_customers
    state.total_orders = sim_result.total_orders
    state.average_order_value = sim_result.net_average_order_value
    state.customer_acquisition_cost = estimate.estimated_blended_cac
    state.customer_retention_rate = sim_result.customer_retention_rate
    state.brand_reputation = sim_result.brand_reputation
    state.market_share = sim_result.market_share
    state.operational_capacity = sim_result.delivery_capacity
    state.team_morale = sim_result.team_morale
    state.extra_metrics = new_extra

    gs.current_turn = sim_result.new_turn_number

    decision_record = StudentDecision(
        session_id=gs.id,
        user_id=user.id,
        mission_id=gs.current_mission_id,
        turn_number=executed_turn,
        idempotency_key=f"campaign:{effective_key}" if effective_key else f"campaign:{campaign.id}",
        decision_type="marketing",
        summary=f"Launched Marketing Arena campaign: {campaign.name}",
        rationale=payload.rationale,
        financial_impact=sim_result.net_profit,
        decision_payload={
            "campaign_id": str(campaign.id),
            "audience": audience_spec.slug,
            "total_allocated": str(estimate.total_allocated),
            "channels": {c.channel_slug: str(c.allocated_amount) for c in channel_outcomes},
        },
        outcome_payload={
            "starting_cash": str(cash_before),
            "ending_cash": str(sim_result.ending_cash),
            "turn_revenue": str(sim_result.turn_revenue),
            "attributable_revenue": str(attributable_revenue),
            "marketing_roi": str(campaign_roi),
            "customers_acquired": estimate.total_estimated_conversions,
            **new_extra,
        },
    )
    snapshot = BusinessMetricSnapshot(
        session_id=gs.id,
        turn_number=executed_turn,
        cash_balance=sim_result.ending_cash,
        period_revenue=sim_result.turn_revenue,
        period_expenses=sim_result.total_expenses,
        net_profit=sim_result.net_profit,
        active_customers=sim_result.new_active_customers,
        orders_fulfilled=sim_result.orders_fulfilled,
        customer_acquisition_cost=estimate.estimated_blended_cac,
        customer_retention_rate=sim_result.customer_retention_rate,
        brand_reputation=sim_result.brand_reputation,
        market_share=sim_result.market_share,
        metrics_payload=new_extra,
    )
    db.add_all([decision_record, snapshot])
    db.flush()

    now = datetime.now(timezone.utc)
    campaign.status = "completed"
    campaign.spent_budget = estimate.total_allocated
    campaign.start_turn = executed_turn
    campaign.end_turn = executed_turn
    campaign.launched_at = now
    campaign.launch_idempotency_key = effective_key
    campaign.decision_id = decision_record.id
    campaign.performance_summary = {
        "estimated": {
            "impressions": estimate.total_estimated_impressions,
            "reach": estimate.total_estimated_reach,
            "clicks": estimate.total_estimated_clicks,
            "conversions": estimate.total_estimated_conversions,
            "blended_cac": str(estimate.estimated_blended_cac),
            "demand_orders": estimate.estimated_demand_orders,
        },
        "actual": {
            "orders_fulfilled": attributable_orders,
            "unfulfilled_orders": campaign_unfulfilled,
            "attributable_revenue": str(attributable_revenue),
            "marketing_roi": str(campaign_roi),
            "capacity_constrained": sim_result.unfulfilled_orders > 0,
        },
    }

    outcome_by_channel = {o.channel_slug: o for o in channel_outcomes}
    for alloc_row in allocs:
        out = outcome_by_channel[alloc_row.channel]
        alloc_row.actual_impressions = out.actual_impressions
        alloc_row.actual_clicks = out.actual_clicks
        alloc_row.actual_conversions = out.actual_conversions
        alloc_row.conversion_rate_percent = out.actual_conversion_rate_percent
        alloc_row.actual_cac = out.actual_cac
        alloc_row.actual_revenue = out.actual_revenue
        alloc_row.actual_roi = out.actual_roi

    blended_conv_rate = (
        _q((Decimal(estimate.total_estimated_conversions) / Decimal(estimate.total_estimated_clicks)) * Decimal("100.00"))
        if estimate.total_estimated_clicks > 0
        else ZERO
    )
    exec_result = CampaignExecutionResult(
        campaign_id=campaign.id,
        session_id=gs.id,
        user_id=user.id,
        executed_turn=executed_turn,
        total_spent=estimate.total_allocated,
        total_impressions=estimate.total_estimated_impressions,
        total_reach=estimate.total_estimated_reach,
        total_clicks=estimate.total_estimated_clicks,
        blended_conversion_rate=blended_conv_rate,
        customers_acquired=estimate.total_estimated_conversions,
        blended_cac=estimate.estimated_blended_cac,
        demand_generated=estimate.estimated_demand_orders,
        orders_fulfilled=attributable_orders,
        unfulfilled_orders=campaign_unfulfilled,
        attributable_revenue=attributable_revenue,
        marketing_roi=campaign_roi,
        cash_before=cash_before,
        cash_after=sim_result.ending_cash,
        satisfaction_before=satisfaction_before,
        satisfaction_after=sim_result.customer_satisfaction,
        capacity_constrained=sim_result.unfulfilled_orders > 0,
        insights_json=insights,
    )
    db.add(exec_result)

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError("Duplicate campaign launch rejected by database constraint.") from exc

    db.refresh(campaign)
    db.refresh(state)
    db.refresh(snapshot)
    db.refresh(exec_result)
    for alloc_row in allocs:
        db.refresh(alloc_row)

    logger.info(
        "Launched campaign_id=%s session_id=%s turn=%s spent=%s roi=%s",
        campaign.id,
        gs.id,
        executed_turn,
        estimate.total_allocated,
        campaign_roi,
    )
    return CampaignLaunchResponse(
        campaign=_build_campaign_detail(db, campaign),
        performance=CampaignExecutionResultResponse.model_validate(exec_result),
        channels=[CampaignAllocationResponse.model_validate(a) for a in allocs],
        business_state=BusinessStateResponse.model_validate(state),
        snapshot=MetricSnapshotResponse.model_validate(snapshot),
    )


def get_campaign_detail(db: Session, user: User, campaign_id: uuid.UUID) -> CampaignDetailResponse:
    """Retrieve an owned campaign with allocations and optional execution results."""
    campaign = _get_owned_campaign(db, campaign_id, user.id)
    return _build_campaign_detail(db, campaign)


def list_session_campaigns(
    db: Session,
    user: User,
    session_id: uuid.UUID,
) -> list[CampaignDetailResponse]:
    """List all campaigns (drafts and launched) for an owned game session."""
    gs = _get_owned_session(db, session_id, user.id)
    rows = db.scalars(
        select(Campaign)
        .where(Campaign.session_id == gs.id)
        .order_by(Campaign.created_at.desc())
    ).all()
    return [_build_campaign_detail(db, c) for c in rows]


def get_campaign_performance(
    db: Session,
    user: User,
    campaign_id: uuid.UUID,
) -> CampaignExecutionResultResponse:
    """Retrieve post-launch performance and business intelligence insights for an owned campaign."""
    campaign = _get_owned_campaign(db, campaign_id, user.id)
    result = db.scalar(
        select(CampaignExecutionResult).where(CampaignExecutionResult.campaign_id == campaign.id)
    )
    if result is None:
        raise BadRequestError(
            "Campaign has not been launched yet; no execution performance is available.",
            code="campaign_not_launched",
        )
    return CampaignExecutionResultResponse.model_validate(result)


def get_campaign_channel_results(
    db: Session,
    user: User,
    campaign_id: uuid.UUID,
) -> list[CampaignAllocationResponse]:
    """Retrieve channel-level estimated and actual outcomes for an owned campaign."""
    campaign = _get_owned_campaign(db, campaign_id, user.id)
    allocs = db.scalars(
        select(CampaignAllocation)
        .where(CampaignAllocation.campaign_id == campaign.id)
        .order_by(CampaignAllocation.allocated_amount.desc())
    ).all()
    return [CampaignAllocationResponse.model_validate(a) for a in allocs]


def list_session_campaign_history(
    db: Session,
    user: User,
    session_id: uuid.UUID,
) -> list[CampaignExecutionResultResponse]:
    """Retrieve ordered execution history of launched campaigns for an owned session."""
    gs = _get_owned_session(db, session_id, user.id)
    rows = db.scalars(
        select(CampaignExecutionResult)
        .where(CampaignExecutionResult.session_id == gs.id)
        .order_by(CampaignExecutionResult.executed_turn.asc(), CampaignExecutionResult.created_at.asc())
    ).all()
    return [CampaignExecutionResultResponse.model_validate(r) for r in rows]
