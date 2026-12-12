"""Deterministic Decimal-based business simulation engine for VentureVerse."""

from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP

from app.core.exceptions import BadRequestError, InsufficientFundsError
from app.simulator.types import (
    SimulationConfig,
    SimulationState,
    TurnDecisionInput,
    TurnSimulationResult,
)

TWO_DP = Decimal("0.01")
ZERO = Decimal("0.00")
HUNDRED = Decimal("100.00")


def _q(value: Decimal) -> Decimal:
    """Quantize a Decimal cleanly to 2 decimal places using ROUND_HALF_UP."""
    return value.quantize(TWO_DP, rounding=ROUND_HALF_UP)


def _clamp(value: Decimal, lower: Decimal, upper: Decimal) -> Decimal:
    if value < lower:
        return lower
    if value > upper:
        return upper
    return value


def validate_decision_inputs(decision: TurnDecisionInput, state: SimulationState) -> None:
    """Validate financial bounds and business constraints before applying a turn."""
    for field_name, amount in (
        ("marketing_spend", decision.marketing_spend),
        ("delivery_capacity_investment", decision.delivery_capacity_investment),
        ("team_investment", decision.team_investment),
        ("tech_investment", decision.tech_investment),
    ):
        if amount < ZERO:
            raise BadRequestError(
                f"{field_name} cannot be negative.",
                code="invalid_decision",
            )

    if decision.price_per_order < Decimal("150.00") or decision.price_per_order > Decimal("800.00"):
        raise BadRequestError(
            "price_per_order must be between ₹150.00 and ₹800.00.",
            code="invalid_decision",
        )

    if decision.discount_percent < ZERO or decision.discount_percent > Decimal("40.00"):
        raise BadRequestError(
            "discount_percent must be between 0.00% and 40.00%.",
            code="invalid_decision",
        )

    discretionary_spend = _q(
        decision.marketing_spend
        + decision.delivery_capacity_investment
        + decision.team_investment
        + decision.tech_investment
    )
    if discretionary_spend > state.cash_balance:
        raise InsufficientFundsError(
            f"Total discretionary spend (₹{discretionary_spend}) exceeds available cash balance (₹{state.cash_balance}).",
            details={
                "discretionary_spend": str(discretionary_spend),
                "available_cash": str(state.cash_balance),
            },
        )


def simulate_turn(
    state: SimulationState,
    decision: TurnDecisionInput,
    config: SimulationConfig,
) -> TurnSimulationResult:
    """Execute one deterministic business simulation turn using exact Decimal arithmetic."""
    validate_decision_inputs(decision, state)

    # 1. Discretionary spend & capacity expansion
    discretionary_spend = _q(
        decision.marketing_spend
        + decision.delivery_capacity_investment
        + decision.team_investment
        + decision.tech_investment
    )
    added_delivery_capacity = int(decision.delivery_capacity_investment // config.delivery_capacity_cost_per_unit)
    added_team_capacity = int(decision.team_investment // config.team_capacity_cost_per_unit)

    new_delivery_capacity = state.delivery_capacity + added_delivery_capacity
    new_team_capacity = state.team_capacity + added_team_capacity
    effective_capacity = min(new_delivery_capacity, new_team_capacity)

    # Technology efficiency improves with tech investments (up to 100.00)
    tech_gain = _q(decision.tech_investment / Decimal("2500.00"))
    new_tech_efficiency = _clamp(_q(state.tech_efficiency_score + tech_gain), ZERO, HUNDRED)

    # 2. Customer acquisition & retention
    # Effective CAC improves with high customer satisfaction and promotional discounts (floor ₹120)
    cac_raw = (
        Decimal("220.00")
        - (state.customer_satisfaction - Decimal("50.00")) * Decimal("1.00")
        - decision.discount_percent * Decimal("1.50")
    )
    effective_cac = _q(max(Decimal("120.00"), cac_raw))
    if decision.external_acquired_customers is not None:
        acquired_customers = max(0, decision.external_acquired_customers)
        if acquired_customers > 0 and decision.marketing_spend > ZERO:
            effective_cac = _q(decision.marketing_spend / Decimal(acquired_customers))
    else:
        acquired_customers = int(decision.marketing_spend // effective_cac) if decision.marketing_spend > ZERO else 0

    retained_customers = int(
        (Decimal(state.active_customers) * (state.customer_retention_rate / HUNDRED)).to_integral_value(
            rounding=ROUND_HALF_UP
        )
    )
    new_active_customers = retained_customers + acquired_customers

    # 3. Demand generation (with deterministic price & discount elasticity)
    price_elasticity = (
        Decimal("1.00")
        + (config.default_average_order_value - decision.price_per_order) / Decimal("640.00")
        + (decision.discount_percent / HUNDRED) * Decimal("0.60")
    )
    price_factor = max(Decimal("0.50"), price_elasticity)
    if decision.external_campaign_demand is not None:
        retained_demand = max(
            0,
            int(
                (Decimal(retained_customers) * config.orders_per_active_customer * price_factor).to_integral_value(
                    rounding=ROUND_HALF_UP
                )
            ),
        )
        demand_orders = retained_demand + max(0, decision.external_campaign_demand)
    else:
        demand_orders = max(
            0,
            int(
                (Decimal(new_active_customers) * config.orders_per_active_customer * price_factor).to_integral_value(
                    rounding=ROUND_HALF_UP
                )
            ),
        )

    # 4. Order fulfilment bounded by both delivery capacity and team capacity
    orders_fulfilled = min(demand_orders, effective_capacity)
    unfulfilled_orders = max(0, demand_orders - orders_fulfilled)

    fulfilment_rate = (
        _q((Decimal(orders_fulfilled) / Decimal(demand_orders)) * HUNDRED)
        if demand_orders > 0
        else HUNDRED
    )
    delivery_utilization = (
        _q((Decimal(orders_fulfilled) / Decimal(new_delivery_capacity)) * HUNDRED)
        if new_delivery_capacity > 0
        else HUNDRED
    )
    team_utilization = (
        _q((Decimal(orders_fulfilled) / Decimal(new_team_capacity)) * HUNDRED)
        if new_team_capacity > 0
        else HUNDRED
    )
    delivery_performance = _clamp(
        _q(fulfilment_rate * Decimal("0.75") + new_tech_efficiency * Decimal("0.25")),
        ZERO,
        HUNDRED,
    )

    # 5. Revenue, operating expenses, profit, and cash flow
    net_aov = _q(decision.price_per_order * (Decimal("1.00") - decision.discount_percent / HUNDRED))
    gmv = _q(Decimal(orders_fulfilled) * net_aov)
    turn_revenue = _q(gmv * config.platform_commission_rate + Decimal(orders_fulfilled) * config.delivery_fee_per_order)

    # Technology efficiency lowers variable delivery cost per order down to floor
    tech_cost_reduction = _q((new_tech_efficiency - Decimal("50.00")) * Decimal("0.20"))
    var_cost_per_order = _q(
        max(
            config.min_variable_delivery_cost,
            config.base_variable_delivery_cost - max(ZERO, tech_cost_reduction),
        )
    )
    fixed_expenses = _q(config.base_fixed_overhead)
    variable_expenses = _q(Decimal(orders_fulfilled) * var_cost_per_order)
    operating_expenses = _q(fixed_expenses + variable_expenses)
    total_expenses = _q(operating_expenses + discretionary_spend)
    net_profit = _q(turn_revenue - total_expenses)
    ending_cash = _q(state.cash_balance + net_profit)

    if not config.allow_negative_cash and ending_cash < ZERO:
        raise InsufficientFundsError(
            f"Decision would result in negative cash balance (₹{ending_cash}). "
            f"Reduce spend or increase revenue capacity.",
            details={
                "starting_cash": str(state.cash_balance),
                "projected_revenue": str(turn_revenue),
                "projected_total_expenses": str(total_expenses),
                "projected_ending_cash": str(ending_cash),
            },
        )

    marketing_roi = (
        _q(((turn_revenue - decision.marketing_spend) / decision.marketing_spend) * HUNDRED)
        if decision.marketing_spend > ZERO
        else ZERO
    )
    monthly_burn_rate = _q(max(ZERO, -net_profit))

    # 6. Customer satisfaction, retention, reputation, morale, and market share
    if fulfilment_rate >= Decimal("95.00"):
        sat_delta = Decimal("3.00")
    else:
        sat_delta = -_q((HUNDRED - fulfilment_rate) * Decimal("0.35"))

    if decision.tech_investment >= Decimal("10000.00"):
        sat_delta += Decimal("2.00")

    new_satisfaction = _clamp(_q(state.customer_satisfaction + sat_delta), ZERO, HUNDRED)
    new_retention_rate = _clamp(_q(Decimal("35.00") + new_satisfaction * Decimal("0.55")), Decimal("20.00"), Decimal("95.00"))
    new_brand_reputation = _clamp(
        _q(state.brand_reputation + (new_satisfaction - Decimal("65.00")) * Decimal("0.15")),
        ZERO,
        HUNDRED,
    )

    morale_delta = ZERO
    if decision.team_investment >= Decimal("10000.00"):
        morale_delta += Decimal("4.00")
    if team_utilization >= Decimal("95.00"):
        morale_delta -= Decimal("5.00")
    new_team_morale = _clamp(_q(state.team_morale + morale_delta), ZERO, HUNDRED)

    new_market_share = _clamp(
        _q((Decimal(orders_fulfilled) / Decimal(config.total_addressable_orders_per_turn)) * HUNDRED),
        ZERO,
        HUNDRED,
    )

    return TurnSimulationResult(
        new_turn_number=state.turn_number + 1,
        starting_cash=_q(state.cash_balance),
        ending_cash=ending_cash,
        turn_revenue=turn_revenue,
        fixed_expenses=fixed_expenses,
        variable_expenses=variable_expenses,
        operating_expenses=operating_expenses,
        discretionary_spend=discretionary_spend,
        total_expenses=total_expenses,
        net_profit=net_profit,
        cumulative_revenue=_q(state.cumulative_revenue + turn_revenue),
        cumulative_expenses=_q(state.cumulative_expenses + total_expenses),
        monthly_burn_rate=monthly_burn_rate,
        marketing_spend=_q(decision.marketing_spend),
        marketing_roi=marketing_roi,
        effective_cac=effective_cac,
        acquired_customers=acquired_customers,
        retained_customers=retained_customers,
        new_active_customers=new_active_customers,
        demand_orders=demand_orders,
        orders_fulfilled=orders_fulfilled,
        unfulfilled_orders=unfulfilled_orders,
        total_orders=state.total_orders + orders_fulfilled,
        delivery_capacity=new_delivery_capacity,
        team_capacity=new_team_capacity,
        fulfilment_rate=fulfilment_rate,
        delivery_utilization=delivery_utilization,
        team_utilization=team_utilization,
        delivery_performance=delivery_performance,
        customer_satisfaction=new_satisfaction,
        customer_retention_rate=new_retention_rate,
        brand_reputation=new_brand_reputation,
        team_morale=new_team_morale,
        market_share=new_market_share,
        net_average_order_value=net_aov,
        tech_efficiency_score=new_tech_efficiency,
        variable_cost_per_order=var_cost_per_order,
    )
