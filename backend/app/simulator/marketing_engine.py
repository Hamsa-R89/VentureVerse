"""Deterministic Decimal-based Marketing Arena performance & business intelligence engine."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import Any

from app.simulator.types import SimulationConfig, TurnSimulationResult

TWO_DP = Decimal("0.01")
ZERO = Decimal("0.00")
HUNDRED = Decimal("100.00")
THOUSAND = Decimal("1000.00")
MAX_CAMPAIGN_BUDGET_INR = Decimal("100000.00")

# Objective modifiers adjust impression reach vs conversion focus deterministically.
OBJECTIVE_MODIFIERS: dict[str, tuple[Decimal, Decimal]] = {
    # objective -> (ctr_multiplier, conversion_multiplier)
    "awareness": (Decimal("1.15"), Decimal("0.90")),
    "acquisition": (Decimal("1.00"), Decimal("1.10")),
    "retention": (Decimal("0.95"), Decimal("1.15")),
    "reactivation": (Decimal("1.05"), Decimal("1.05")),
    "crisis_recovery": (Decimal("1.10"), Decimal("0.95")),
}


def _q(value: Decimal) -> Decimal:
    return value.quantize(TWO_DP, rounding=ROUND_HALF_UP)


def _clamp(value: Decimal, lower: Decimal, upper: Decimal) -> Decimal:
    if value < lower:
        return lower
    if value > upper:
        return upper
    return value


@dataclass(frozen=True)
class AudienceSpec:
    """Audience economic & response parameters."""

    slug: str
    name: str
    estimated_market_size: int
    avg_order_value: Decimal
    orders_per_customer: Decimal
    response_multiplier: Decimal
    channel_affinities: dict[str, Decimal]


@dataclass(frozen=True)
class ChannelSpec:
    """Channel media efficiency parameters."""

    slug: str
    name: str
    cpm_inr: Decimal
    base_ctr_percent: Decimal
    base_conversion_rate_percent: Decimal
    reach_ratio: Decimal
    min_allocation_inr: Decimal
    max_allocation_inr: Decimal


@dataclass(frozen=True)
class ChannelEstimate:
    """Pre-launch deterministic estimate for a single channel allocation."""

    channel_slug: str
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


@dataclass(frozen=True)
class CampaignEstimateSummary:
    """Pre-launch deterministic estimate across all channels in a campaign."""

    total_allocated: Decimal
    total_estimated_impressions: int
    total_estimated_reach: int
    total_estimated_clicks: int
    total_estimated_conversions: int
    estimated_blended_cac: Decimal
    estimated_demand_orders: int
    channels: list[ChannelEstimate]


@dataclass(frozen=True)
class ChannelActualOutcome:
    """Post-launch authoritative simulated outcome for a single channel."""

    channel_slug: str
    channel_name: str
    allocated_amount: Decimal
    allocation_percentage: Decimal
    actual_impressions: int
    actual_reach: int
    actual_clicks: int
    actual_conversion_rate_percent: Decimal
    actual_conversions: int
    actual_cac: Decimal | None
    attributable_orders: int
    actual_revenue: Decimal
    actual_roi: Decimal


def estimate_campaign_performance(
    *,
    objective: str,
    total_budget: Decimal,
    allocations: list[tuple[ChannelSpec, Decimal]],
    audience: AudienceSpec,
    customer_satisfaction: Decimal,
) -> CampaignEstimateSummary:
    """Compute deterministic pre-launch channel and aggregate marketing projections."""
    ctr_mult, conv_mult = OBJECTIVE_MODIFIERS.get(objective, (Decimal("1.00"), Decimal("1.00")))
    # Brand/satisfaction health modifier: 72.00 satisfaction -> 1.04x; 50.00 -> 1.00x; 30.00 -> 0.90x
    satisfaction_mod = _clamp(
        Decimal("1.00") + (customer_satisfaction - Decimal("50.00")) * Decimal("0.004"),
        Decimal("0.75"),
        Decimal("1.20"),
    )

    total_allocated = _q(sum((amt for _, amt in allocations), ZERO))
    channel_estimates: list[ChannelEstimate] = []

    for channel, amount in allocations:
        affinity = audience.channel_affinities.get(channel.slug, Decimal("1.00"))
        alloc_pct = _q((amount / total_budget) * HUNDRED) if total_budget > ZERO else ZERO

        # Impressions = (Allocated INR / CPM) * 1000
        impressions = int(((amount / channel.cpm_inr) * THOUSAND).to_integral_value(rounding=ROUND_HALF_UP))
        reach = min(
            audience.estimated_market_size,
            int((Decimal(impressions) * channel.reach_ratio).to_integral_value(rounding=ROUND_HALF_UP)),
        )

        effective_ctr = _clamp(
            _q(channel.base_ctr_percent * ctr_mult * audience.response_multiplier * affinity),
            Decimal("0.10"),
            Decimal("35.00"),
        )
        clicks = int((Decimal(impressions) * (effective_ctr / HUNDRED)).to_integral_value(rounding=ROUND_HALF_UP))

        effective_conv = _clamp(
            _q(channel.base_conversion_rate_percent * conv_mult * affinity * satisfaction_mod),
            Decimal("0.10"),
            Decimal("40.00"),
        )
        conversions = int((Decimal(clicks) * (effective_conv / HUNDRED)).to_integral_value(rounding=ROUND_HALF_UP))
        est_cac = _q(amount / Decimal(conversions)) if conversions > 0 else None
        est_demand = int(
            (Decimal(conversions) * audience.orders_per_customer).to_integral_value(rounding=ROUND_HALF_UP)
        )

        channel_estimates.append(
            ChannelEstimate(
                channel_slug=channel.slug,
                channel_name=channel.name,
                allocated_amount=_q(amount),
                allocation_percentage=alloc_pct,
                affinity_multiplier=affinity,
                estimated_impressions=impressions,
                estimated_reach=reach,
                estimated_clicks=clicks,
                estimated_conversion_rate_percent=effective_conv,
                estimated_conversions=conversions,
                estimated_cac=est_cac,
                estimated_demand_orders=est_demand,
            )
        )

    tot_impr = sum(c.estimated_impressions for c in channel_estimates)
    tot_reach = min(audience.estimated_market_size, sum(c.estimated_reach for c in channel_estimates))
    tot_clicks = sum(c.estimated_clicks for c in channel_estimates)
    tot_conv = sum(c.estimated_conversions for c in channel_estimates)
    tot_demand = sum(c.estimated_demand_orders for c in channel_estimates)
    blended_cac = _q(total_allocated / Decimal(tot_conv)) if tot_conv > 0 else ZERO

    return CampaignEstimateSummary(
        total_allocated=total_allocated,
        total_estimated_impressions=tot_impr,
        total_estimated_reach=tot_reach,
        total_estimated_clicks=tot_clicks,
        total_estimated_conversions=tot_conv,
        estimated_blended_cac=blended_cac,
        estimated_demand_orders=tot_demand,
        channels=channel_estimates,
    )


def compute_actual_channel_outcomes_and_insights(
    *,
    estimate: CampaignEstimateSummary,
    audience: AudienceSpec,
    sim_result: TurnSimulationResult,
    sim_config: SimulationConfig,
    satisfaction_before: Decimal,
) -> tuple[list[ChannelActualOutcome], int, int, Decimal, Decimal, dict[str, Any]]:
    """Attribute simulated fulfilment and revenue back to each channel and build factual insights."""
    # Campaign-attributable fulfilled orders are bounded by the simulation's actual fulfilment rate
    fulfilment_fraction = sim_result.fulfilment_rate / HUNDRED
    campaign_demand = estimate.estimated_demand_orders
    attributable_orders = min(
        sim_result.orders_fulfilled,
        int((Decimal(campaign_demand) * fulfilment_fraction).to_integral_value(rounding=ROUND_HALF_UP)),
    )
    campaign_unfulfilled = max(0, campaign_demand - attributable_orders)

    revenue_per_order = _q(
        sim_result.net_average_order_value * sim_config.platform_commission_rate + sim_config.delivery_fee_per_order
    )
    attributable_revenue = _q(Decimal(attributable_orders) * revenue_per_order)
    campaign_roi = (
        _q(((attributable_revenue - estimate.total_allocated) / estimate.total_allocated) * HUNDRED)
        if estimate.total_allocated > ZERO
        else ZERO
    )

    total_est_conv = estimate.total_estimated_conversions
    channel_outcomes: list[ChannelActualOutcome] = []
    for ch in estimate.channels:
        share = (
            Decimal(ch.estimated_conversions) / Decimal(total_est_conv)
            if total_est_conv > 0
            else ZERO
        )
        ch_orders = int((Decimal(attributable_orders) * share).to_integral_value(rounding=ROUND_HALF_UP))
        ch_rev = _q(Decimal(ch_orders) * revenue_per_order)
        ch_roi = (
            _q(((ch_rev - ch.allocated_amount) / ch.allocated_amount) * HUNDRED)
            if ch.allocated_amount > ZERO
            else ZERO
        )
        channel_outcomes.append(
            ChannelActualOutcome(
                channel_slug=ch.channel_slug,
                channel_name=ch.channel_name,
                allocated_amount=ch.allocated_amount,
                allocation_percentage=ch.allocation_percentage,
                actual_impressions=ch.estimated_impressions,
                actual_reach=ch.estimated_reach,
                actual_clicks=ch.estimated_clicks,
                actual_conversion_rate_percent=ch.estimated_conversion_rate_percent,
                actual_conversions=ch.estimated_conversions,
                actual_cac=ch.estimated_cac,
                attributable_orders=ch_orders,
                actual_revenue=ch_rev,
                actual_roi=ch_roi,
            )
        )

    # Build strictly factual, deterministic Business Intelligence insights
    converting_channels = [c for c in channel_outcomes if c.actual_cac is not None]
    most_efficient = min(converting_channels, key=lambda c: c.actual_cac or Decimal("999999")) if converting_channels else None
    highest_roi = max(channel_outcomes, key=lambda c: c.actual_roi) if channel_outcomes else None
    capacity_constrained = sim_result.unfulfilled_orders > 0

    satisfaction_delta = _q(sim_result.customer_satisfaction - satisfaction_before)
    cash_delta = _q(sim_result.ending_cash - sim_result.starting_cash)

    insights: dict[str, Any] = {
        "most_efficient_channel": (
            {
                "channel": most_efficient.channel_slug,
                "channel_name": most_efficient.channel_name,
                "actual_cac": str(most_efficient.actual_cac),
                "customers_acquired": most_efficient.actual_conversions,
            }
            if most_efficient
            else None
        ),
        "highest_roi_channel": (
            {
                "channel": highest_roi.channel_slug,
                "channel_name": highest_roi.channel_name,
                "actual_roi": str(highest_roi.actual_roi),
            }
            if highest_roi
            else None
        ),
        "audience_response": {
            "audience_slug": audience.slug,
            "audience_name": audience.name,
            "response_multiplier": str(audience.response_multiplier),
            "customers_acquired": estimate.total_estimated_conversions,
            "blended_cac": str(estimate.estimated_blended_cac),
        },
        "cost_effectiveness": {
            "is_roi_positive": campaign_roi > ZERO,
            "marketing_roi_percent": str(campaign_roi),
            "verdict": (
                "Cost-effective: attributable revenue exceeded campaign spend."
                if campaign_roi > ZERO
                else "Net investment turn: attributable single-turn revenue was below campaign spend; retention must recover CAC."
            ),
        },
        "operational_capacity_impact": {
            "capacity_constrained": capacity_constrained,
            "total_demand_orders": sim_result.demand_orders,
            "total_orders_fulfilled": sim_result.orders_fulfilled,
            "total_unfulfilled_orders": sim_result.unfulfilled_orders,
            "summary": (
                f"Operations bottlenecked: {sim_result.unfulfilled_orders} orders went unfulfilled because demand ({sim_result.demand_orders}) exceeded effective capacity ({min(sim_result.delivery_capacity, sim_result.team_capacity)})."
                if capacity_constrained
                else f"Operations met 100% of demand ({sim_result.orders_fulfilled} orders fulfilled within capacity)."
            ),
        },
        "business_state_impact": {
            "cash_delta": str(cash_delta),
            "satisfaction_delta": str(satisfaction_delta),
            "net_assessment": (
                "Damaged customer satisfaction due to unfulfilled demand exceeding delivery/team capacity."
                if satisfaction_delta < ZERO
                else "Strengthened customer base and customer satisfaction while preserving positive cash runway."
            ),
        },
    }

    return (
        channel_outcomes,
        attributable_orders,
        campaign_unfulfilled,
        attributable_revenue,
        campaign_roi,
        insights,
    )
