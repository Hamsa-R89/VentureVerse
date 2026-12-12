"""Deterministic Boardroom Crisis detection, reporting, stakeholder perspectives, and consequence engine."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import Any

from app.core.exceptions import InsufficientFundsError

TWO_DP = Decimal("0.01")
ZERO = Decimal("0.00")
HUNDRED = Decimal("100.00")


def _q(val: Decimal) -> Decimal:
    return val.quantize(TWO_DP, rounding=ROUND_HALF_UP)


def _clamp(val: Decimal, low: Decimal, high: Decimal) -> Decimal:
    if val < low:
        return low
    if val > high:
        return high
    return val


@dataclass(frozen=True)
class CrisisEvaluationSnapshot:
    """Factual business state & recent campaign metrics evaluated for crisis triggers."""

    turn_number: int
    initial_capital: Decimal
    cash_balance: Decimal
    cumulative_revenue: Decimal
    cumulative_expenses: Decimal
    monthly_burn_rate: Decimal
    active_customers: int
    total_orders: int
    customer_acquisition_cost: Decimal
    customer_retention_rate: Decimal
    brand_reputation: Decimal
    market_share: Decimal
    delivery_capacity: int
    team_capacity: int
    team_morale: Decimal
    customer_satisfaction: Decimal
    tech_efficiency_score: Decimal
    demand_orders: int
    orders_fulfilled: int
    unfulfilled_orders: int
    fulfilment_rate: Decimal
    delivery_performance: Decimal
    team_utilization: Decimal
    latest_marketing_spend: Decimal
    latest_campaign_roi: Decimal | None
    latest_campaign_cac: Decimal | None


@dataclass(frozen=True)
class ResponseOptionSpec:
    """Crisis-specific response option with deterministic Decimal effects."""

    option_code: str
    title: str
    description: str
    strategy_type: str
    estimated_cost: Decimal
    risk_level: str
    resolution_outcome: str  # 'resolved' | 'mitigated' | 'escalated'
    effects: dict[str, Any]


@dataclass(frozen=True)
class DetectedCrisisSpec:
    """Triggered crisis specification derived strictly from factual thresholds."""

    crisis_code: str
    category: str
    title: str
    description: str
    severity: str
    trigger_metrics: dict[str, Any]
    department_impact: dict[str, str]
    business_risks: list[str]
    options: list[ResponseOptionSpec]


@dataclass(frozen=True)
class StakeholderPerspectiveSpec:
    """Structured executive perspective (CFO, COO, CMO, HR, Technology — not an AI agent)."""

    role: str
    name: str
    title: str
    content: str
    sentiment: str


def detect_eligible_crises(snap: CrisisEvaluationSnapshot) -> list[DetectedCrisisSpec]:
    """Deterministically evaluate all 6 crisis categories against documented thresholds."""
    triggered: list[DetectedCrisisSpec] = []

    # 1. Financial Crisis: Cash < 40% of initial capital OR runway < 3.0 turns
    cash_threshold = _q(snap.initial_capital * Decimal("0.40"))
    runway_turns = (
        _q(snap.cash_balance / snap.monthly_burn_rate)
        if snap.monthly_burn_rate > ZERO
        else Decimal("99.00")
    )
    if snap.cash_balance < cash_threshold or runway_turns < Decimal("3.00"):
        severity = "critical" if snap.cash_balance < _q(snap.initial_capital * Decimal("0.25")) else "high"
        triggered.append(
            DetectedCrisisSpec(
                crisis_code="CRISIS_CASH_RUNWAY_PRESSURE",
                category="financial",
                title="Cash Runway Compression & Burn-Rate Alert",
                description=(
                    f"QuickBite's cash balance (₹{snap.cash_balance}) has fallen below the 40% safety threshold "
                    f"(₹{cash_threshold}) or runway has dropped to {runway_turns} turns at current burn (₹{snap.monthly_burn_rate}/turn)."
                ),
                severity=severity,
                trigger_metrics={
                    "rule": "cash_balance < 40% of initial_capital OR runway_turns < 3.0",
                    "cash_balance": str(snap.cash_balance),
                    "cash_threshold": str(cash_threshold),
                    "monthly_burn_rate": str(snap.monthly_burn_rate),
                    "runway_turns": str(runway_turns),
                },
                department_impact={
                    "finance": "High — immediate cash preservation required to avoid insolvency.",
                    "marketing": "High — discretionary campaign budgets face freeze.",
                    "operations": "Medium — fleet expansion delayed until burn stabilizes.",
                    "hr": "Medium — hiring paused.",
                    "technology": "Low — defer non-critical platform upgrades.",
                },
                business_risks=[
                    "Inability to fund fixed monthly overhead (₹65,000/turn) within 2–3 turns.",
                    "Forced cancellation of growth campaigns and vendor payment delays.",
                ],
                options=[
                    ResponseOptionSpec(
                        option_code="FIN_COST_DISCIPLINE",
                        title="Enact Operating Cost Restructuring & Margin Focus",
                        description="Eliminate non-essential spend, tighten unit economics, and negotiate hub discounts.",
                        strategy_type="cost_restructuring",
                        estimated_cost=Decimal("10000.00"),
                        risk_level="low",
                        resolution_outcome="resolved",
                        effects={
                            "cash_recovery_credit": "25000.00",
                            "brand_reputation_delta": "2.00",
                            "team_morale_delta": "-2.00",
                        },
                    ),
                    ResponseOptionSpec(
                        option_code="FIN_FREEZE_DISCRETIONARY",
                        title="Temporary Discretionary Spend Freeze",
                        description="Freeze discretionary spend for the current cycle to slow cash burn.",
                        strategy_type="budget_freeze",
                        estimated_cost=Decimal("0.00"),
                        risk_level="medium",
                        resolution_outcome="mitigated",
                        effects={
                            "cash_recovery_credit": "10000.00",
                            "brand_reputation_delta": "-1.00",
                        },
                    ),
                    ResponseOptionSpec(
                        option_code="FIN_IGNORE_BURN",
                        title="Maintain Aggressive Spend Without Adjustments",
                        description="Continue high burn hoping organic revenue catches up automatically.",
                        strategy_type="status_quo_risk",
                        estimated_cost=Decimal("0.00"),
                        risk_level="high",
                        resolution_outcome="escalated",
                        effects={
                            "brand_reputation_delta": "-5.00",
                            "team_morale_delta": "-4.00",
                        },
                    ),
                ],
            )
        )

    # 2. Operational Crisis: Unfulfilled orders > 0 AND fulfilment_rate < 85%
    if snap.unfulfilled_orders > 0 and snap.fulfilment_rate < Decimal("85.00"):
        severity = "critical" if snap.fulfilment_rate < Decimal("60.00") else "high"
        triggered.append(
            DetectedCrisisSpec(
                crisis_code="CRISIS_DELIVERY_CAPACITY_OVERFLOW",
                category="operational",
                title="Bengaluru Delivery Capacity Bottleneck",
                description=(
                    f"Order demand ({snap.demand_orders}) overwhelmed QuickBite's delivery capacity ({snap.delivery_capacity}), "
                    f"leaving {snap.unfulfilled_orders} orders unfulfilled ({snap.fulfilment_rate}% fulfilment rate)."
                ),
                severity=severity,
                trigger_metrics={
                    "rule": "unfulfilled_orders > 0 AND fulfilment_rate < 85.00%",
                    "demand_orders": snap.demand_orders,
                    "orders_fulfilled": snap.orders_fulfilled,
                    "unfulfilled_orders": snap.unfulfilled_orders,
                    "delivery_capacity": snap.delivery_capacity,
                    "fulfilment_rate": str(snap.fulfilment_rate),
                },
                department_impact={
                    "operations": "Critical — rider fleet cannot meet current peak dinner/lunch demand.",
                    "marketing": "High — newly acquired customers face cancelled or delayed orders.",
                    "finance": "Medium — lost revenue from unfulfilled orders.",
                    "hr": "Medium — support queue overloaded with delivery complaints.",
                    "technology": "Medium — dispatch routing under peak load.",
                },
                business_risks=[
                    "Sustained unfulfilled demand permanently erodes customer retention and brand reputation.",
                    "Wasted marketing spend when acquired users churn after their first failed order.",
                ],
                options=[
                    ResponseOptionSpec(
                        option_code="OPS_EXPAND_FLEET",
                        title="Emergency Rider Fleet Expansion & Surge Incentives",
                        description="Invest ₹30,000 to onboard additional Bengaluru riders (+120 delivery capacity) and restore SLAs.",
                        strategy_type="capacity_expansion",
                        estimated_cost=Decimal("30000.00"),
                        risk_level="low",
                        resolution_outcome="resolved",
                        effects={
                            "delivery_capacity_delta": 120,
                            "customer_satisfaction_delta": "6.00",
                            "brand_reputation_delta": "3.00",
                        },
                    ),
                    ResponseOptionSpec(
                        option_code="OPS_THROTTLE_DEMAND",
                        title="Temporarily Throttle Demand & Prioritize Core Zones",
                        description="Limit delivery radius to Indiranagar and Koramangala while adding +40 capacity.",
                        strategy_type="demand_throttling",
                        estimated_cost=Decimal("10000.00"),
                        risk_level="medium",
                        resolution_outcome="mitigated",
                        effects={
                            "delivery_capacity_delta": 40,
                            "customer_satisfaction_delta": "2.00",
                            "brand_reputation_delta": "-1.00",
                        },
                    ),
                    ResponseOptionSpec(
                        option_code="OPS_DEFER_EXPANSION",
                        title="Defer Fleet Additions & Absorb Delivery Delays",
                        description="Avoid spending cash now and let riders work through the backlog unassisted.",
                        strategy_type="status_quo_risk",
                        estimated_cost=Decimal("0.00"),
                        risk_level="high",
                        resolution_outcome="escalated",
                        effects={
                            "customer_satisfaction_delta": "-8.00",
                            "brand_reputation_delta": "-6.00",
                            "team_morale_delta": "-5.00",
                        },
                    ),
                ],
            )
        )

    # 3. Customer Satisfaction Crisis: satisfaction < 65 OR retention < 60%
    if snap.customer_satisfaction < Decimal("65.00") or snap.customer_retention_rate < Decimal("60.00"):
        severity = "high" if snap.customer_satisfaction < Decimal("55.00") else "medium"
        triggered.append(
            DetectedCrisisSpec(
                crisis_code="CRISIS_CUSTOMER_SATISFACTION_DROP",
                category="customer_satisfaction",
                title="Customer Satisfaction & Retention Erosion",
                description=(
                    f"Customer satisfaction dropped to {snap.customer_satisfaction}/100 "
                    f"(retention {snap.customer_retention_rate}%), threatening repeat order volume."
                ),
                severity=severity,
                trigger_metrics={
                    "rule": "customer_satisfaction < 65.00 OR customer_retention_rate < 60.00%",
                    "customer_satisfaction": str(snap.customer_satisfaction),
                    "customer_retention_rate": str(snap.customer_retention_rate),
                    "brand_reputation": str(snap.brand_reputation),
                },
                department_impact={
                    "operations": "High — service quality issues driving negative ratings.",
                    "marketing": "High — word-of-mouth weakened and CAC rising.",
                    "finance": "Medium — declining repeat orders lower lifetime value.",
                    "hr": "Medium — customer support escalation pressure.",
                    "technology": "Low — app reviews declining.",
                },
                business_risks=[
                    "Accelerating customer churn forces higher acquisition spend just to stay flat.",
                    "Public rating drop damages QuickBite's Bengaluru brand equity.",
                ],
                options=[
                    ResponseOptionSpec(
                        option_code="CS_SERVICE_RECOVERY",
                        title="Proactive Service Recovery Credits & Quality Audit",
                        description="Issue targeted apology credits and audit restaurant packaging & delivery times.",
                        strategy_type="service_recovery",
                        estimated_cost=Decimal("20000.00"),
                        risk_level="low",
                        resolution_outcome="resolved",
                        effects={
                            "customer_satisfaction_delta": "10.00",
                            "brand_reputation_delta": "5.00",
                        },
                    ),
                    ResponseOptionSpec(
                        option_code="CS_SUPPORT_OUTREACH",
                        title="Targeted Customer Support Outreach",
                        description="Reach out to impacted customers with modest vouchers.",
                        strategy_type="service_mitigation",
                        estimated_cost=Decimal("8000.00"),
                        risk_level="medium",
                        resolution_outcome="mitigated",
                        effects={
                            "customer_satisfaction_delta": "4.00",
                            "brand_reputation_delta": "2.00",
                        },
                    ),
                    ResponseOptionSpec(
                        option_code="CS_NO_ACTION",
                        title="No Customer Recovery Action",
                        description="Avoid recovery costs and rely on discounts later.",
                        strategy_type="status_quo_risk",
                        estimated_cost=Decimal("0.00"),
                        risk_level="high",
                        resolution_outcome="escalated",
                        effects={
                            "customer_satisfaction_delta": "-6.00",
                            "brand_reputation_delta": "-5.00",
                        },
                    ),
                ],
            )
        )

    # 4. Marketing & Demand Crisis: latest campaign ROI < -25% OR high spend with unfulfilled orders
    roi_triggered = snap.latest_campaign_roi is not None and snap.latest_campaign_roi < Decimal("-25.00")
    spend_waste_triggered = snap.latest_marketing_spend > Decimal("50000.00") and snap.unfulfilled_orders > 0
    if roi_triggered or spend_waste_triggered:
        severity = (
            "high"
            if (snap.latest_campaign_roi is not None and snap.latest_campaign_roi < Decimal("-50.00"))
            else "medium"
        )
        triggered.append(
            DetectedCrisisSpec(
                crisis_code="CRISIS_INEFFICIENT_MARKETING_ROI",
                category="marketing_demand",
                title="Unsustainable Marketing ROI & Demand Mismatch",
                description=(
                    f"Recent marketing expenditure (₹{snap.latest_marketing_spend}) produced inefficient single-turn ROI "
                    f"({snap.latest_campaign_roi}% ) or generated demand beyond operational fulfilment."
                ),
                severity=severity,
                trigger_metrics={
                    "rule": "latest_campaign_roi < -25.00% OR (marketing_spend > 50000 AND unfulfilled_orders > 0)",
                    "latest_marketing_spend": str(snap.latest_marketing_spend),
                    "latest_campaign_roi": str(snap.latest_campaign_roi) if snap.latest_campaign_roi is not None else None,
                    "unfulfilled_orders": snap.unfulfilled_orders,
                },
                department_impact={
                    "marketing": "Critical — channel mix and pacing misaligned with capacity.",
                    "finance": "High — poor capital efficiency burning seed funds.",
                    "operations": "High — marketing spikes straining fleet.",
                    "hr": "Low — minimal direct impact.",
                    "technology": "Low — attribution review needed.",
                },
                business_risks=[
                    "Continued negative-ROI acquisition burns runway without building profitable cohorts.",
                ],
                options=[
                    ResponseOptionSpec(
                        option_code="MKT_REALLOCATE_CHANNELS",
                        title="Re-optimize Channel Mix & Align Spend With Capacity",
                        description="Audit underperforming channels and shift focus to high-intent referral & retention.",
                        strategy_type="marketing_reallocation",
                        estimated_cost=Decimal("12000.00"),
                        risk_level="low",
                        resolution_outcome="resolved",
                        effects={
                            "brand_reputation_delta": "4.00",
                            "customer_satisfaction_delta": "3.00",
                        },
                    ),
                    ResponseOptionSpec(
                        option_code="MKT_PAUSE_PAID_ADS",
                        title="Pause Paid Ads Temporarily",
                        description="Halt paid channels for one cycle while operations catches up.",
                        strategy_type="spend_pause",
                        estimated_cost=Decimal("0.00"),
                        risk_level="medium",
                        resolution_outcome="mitigated",
                        effects={"brand_reputation_delta": "-1.00"},
                    ),
                    ResponseOptionSpec(
                        option_code="MKT_DOUBLE_DOWN_UNOPTIMIZED",
                        title="Continue Unoptimized High-Spend Ads",
                        description="Keep pushing the same inefficient channel mix without fixing bottlenecks.",
                        strategy_type="status_quo_risk",
                        estimated_cost=Decimal("0.00"),
                        risk_level="high",
                        resolution_outcome="escalated",
                        effects={
                            "brand_reputation_delta": "-4.00",
                            "customer_satisfaction_delta": "-4.00",
                        },
                    ),
                ],
            )
        )

    # 5. Human Resource Crisis: team_utilization >= 95% OR team_morale < 65
    if snap.team_utilization >= Decimal("95.00") or snap.team_morale < Decimal("65.00"):
        severity = "high" if snap.team_morale < Decimal("55.00") else "medium"
        triggered.append(
            DetectedCrisisSpec(
                crisis_code="CRISIS_TEAM_CAPACITY_BURNOUT",
                category="human_resource",
                title="Operations & Support Team Burnout Risk",
                description=(
                    f"Team utilization reached {snap.team_utilization}% with morale at {snap.team_morale}/100, "
                    f"creating attrition and throughput risk."
                ),
                severity=severity,
                trigger_metrics={
                    "rule": "team_utilization >= 95.00% OR team_morale < 65.00",
                    "team_capacity": snap.team_capacity,
                    "team_utilization": str(snap.team_utilization),
                    "team_morale": str(snap.team_morale),
                },
                department_impact={
                    "hr": "Critical — staff overwork and attrition risk.",
                    "operations": "High — dispatch coordination slows under burnout.",
                    "finance": "Medium — overtime and replacement hiring costs.",
                    "marketing": "Low — indirect service quality impact.",
                    "technology": "Low — support tooling pressure.",
                },
                business_risks=[
                    "Key dispatch and support staff attrition caps order fulfilment capacity.",
                ],
                options=[
                    ResponseOptionSpec(
                        option_code="HR_HIRE_AND_SUPPORT",
                        title="Expand Support Team & Introduce Shift Relief",
                        description="Invest ₹24,000 to hire additional staff (+80 team capacity) and restore morale.",
                        strategy_type="team_expansion",
                        estimated_cost=Decimal("24000.00"),
                        risk_level="low",
                        resolution_outcome="resolved",
                        effects={
                            "team_capacity_delta": 80,
                            "team_morale_delta": "12.00",
                            "customer_satisfaction_delta": "3.00",
                        },
                    ),
                    ResponseOptionSpec(
                        option_code="HR_SHIFT_ROTATION",
                        title="Rebalance Shift Schedules & Spot Bonuses",
                        description="Provide modest bonuses and shift rotations (+25 team capacity).",
                        strategy_type="team_support",
                        estimated_cost=Decimal("10000.00"),
                        risk_level="medium",
                        resolution_outcome="mitigated",
                        effects={
                            "team_capacity_delta": 25,
                            "team_morale_delta": "6.00",
                        },
                    ),
                    ResponseOptionSpec(
                        option_code="HR_PUSH_OVERTIME",
                        title="Mandate Unpaid Overtime Without Hiring",
                        description="Demand higher output from the existing exhausted team.",
                        strategy_type="status_quo_risk",
                        estimated_cost=Decimal("0.00"),
                        risk_level="high",
                        resolution_outcome="escalated",
                        effects={
                            "team_morale_delta": "-10.00",
                            "customer_satisfaction_delta": "-4.00",
                        },
                    ),
                ],
            )
        )

    # 6. Technology & Service Disruption: delivery_performance < 75 AND tech_efficiency_score < 55
    if snap.delivery_performance < Decimal("75.00") and snap.tech_efficiency_score < Decimal("55.00"):
        severity = "high" if snap.delivery_performance < Decimal("60.00") else "medium"
        triggered.append(
            DetectedCrisisSpec(
                crisis_code="CRISIS_PLATFORM_TECH_DEGRADATION",
                category="technology",
                title="Dispatch Routing & Platform Reliability Degradation",
                description=(
                    f"Delivery performance fell to {snap.delivery_performance}/100 while platform tech efficiency "
                    f"remains at {snap.tech_efficiency_score}/100, slowing order routing and dispatch."
                ),
                severity=severity,
                trigger_metrics={
                    "rule": "delivery_performance < 75.00 AND tech_efficiency_score < 55.00",
                    "delivery_performance": str(snap.delivery_performance),
                    "tech_efficiency_score": str(snap.tech_efficiency_score),
                },
                department_impact={
                    "technology": "Critical — routing latency and dispatch errors.",
                    "operations": "High — riders receive suboptimal routes.",
                    "finance": "Medium — higher variable cost per order.",
                    "marketing": "Medium — checkout and tracking friction.",
                    "hr": "Low — support escalations.",
                },
                business_risks=[
                    "Suboptimal dispatch routing keeps variable delivery costs high and slows delivery times.",
                ],
                options=[
                    ResponseOptionSpec(
                        option_code="TECH_DISPATCH_UPGRADE",
                        title="Deploy Dispatch Routing & Reliability Upgrade",
                        description="Invest ₹20,000 in routing optimization (+15 tech efficiency, +5 satisfaction).",
                        strategy_type="tech_stabilization",
                        estimated_cost=Decimal("20000.00"),
                        risk_level="low",
                        resolution_outcome="resolved",
                        effects={
                            "tech_efficiency_delta": "15.00",
                            "customer_satisfaction_delta": "5.00",
                            "delivery_capacity_delta": 30,
                        },
                    ),
                    ResponseOptionSpec(
                        option_code="TECH_HOTFIX_PATCH",
                        title="Apply Targeted Hotfix Patch",
                        description="Stabilize core checkout and dispatch queues with minimal spend (+6 tech efficiency).",
                        strategy_type="tech_patch",
                        estimated_cost=Decimal("8000.00"),
                        risk_level="medium",
                        resolution_outcome="mitigated",
                        effects={
                            "tech_efficiency_delta": "6.00",
                            "customer_satisfaction_delta": "2.00",
                        },
                    ),
                    ResponseOptionSpec(
                        option_code="TECH_DEFER_MAINTENANCE",
                        title="Defer Platform Maintenance",
                        description="Skip reliability work to conserve immediate cash.",
                        strategy_type="status_quo_risk",
                        estimated_cost=Decimal("0.00"),
                        risk_level="high",
                        resolution_outcome="escalated",
                        effects={
                            "tech_efficiency_delta": "-5.00",
                            "customer_satisfaction_delta": "-5.00",
                        },
                    ),
                ],
            )
        )

    return triggered


def build_stakeholder_perspectives(
    crisis: DetectedCrisisSpec,
    snap: CrisisEvaluationSnapshot,
) -> list[StakeholderPerspectiveSpec]:
    """Generate the 5 structured executive boardroom perspectives from factual state metrics."""
    cfo_sentiment = "critical" if snap.cash_balance < _q(snap.initial_capital * Decimal("0.40")) else "concerned"
    coo_sentiment = "critical" if snap.unfulfilled_orders > 0 else "neutral"
    cmo_sentiment = "concerned" if (snap.latest_campaign_roi is not None and snap.latest_campaign_roi < ZERO) else "neutral"
    hr_sentiment = "critical" if snap.team_utilization >= Decimal("95.00") or snap.team_morale < Decimal("65.00") else "neutral"
    tech_sentiment = "concerned" if snap.tech_efficiency_score < Decimal("55.00") else "neutral"

    return [
        StakeholderPerspectiveSpec(
            role="cfo",
            name="Meera Krishnan (CFO)",
            title=f"Financial Risk Assessment — {crisis.title}",
            content=(
                f"Current cash balance stands at ₹{snap.cash_balance} against cumulative revenue of ₹{snap.cumulative_revenue} "
                f"and cumulative expenses of ₹{snap.cumulative_expenses} (burn rate ₹{snap.monthly_burn_rate}/turn). "
                f"Any crisis intervention must respect our zero-overdraft rule and preserve positive cash runway."
            ),
            sentiment=cfo_sentiment,
        ),
        StakeholderPerspectiveSpec(
            role="coo",
            name="Vikram Desai (COO)",
            title=f"Operations & Capacity Brief — {crisis.title}",
            content=(
                f"Delivery capacity is {snap.delivery_capacity} orders/turn. In the latest cycle we received {snap.demand_orders} "
                f"orders, fulfilled {snap.orders_fulfilled}, and left {snap.unfulfilled_orders} unfulfilled "
                f"({snap.fulfilment_rate}% fulfilment, delivery performance {snap.delivery_performance}/100)."
            ),
            sentiment=coo_sentiment,
        ),
        StakeholderPerspectiveSpec(
            role="cmo",
            name="Ananya Iyer (CMO)",
            title=f"Demand, Brand & Retention Impact — {crisis.title}",
            content=(
                f"Active customers: {snap.active_customers}, blended CAC: ₹{snap.customer_acquisition_cost}, "
                f"brand reputation: {snap.brand_reputation}/100, retention: {snap.customer_retention_rate}%. "
                f"Unresolved service friction will immediately raise acquisition costs and depress repeat orders."
            ),
            sentiment=cmo_sentiment,
        ),
        StakeholderPerspectiveSpec(
            role="hr_lead",
            name="Rohan Kulkarni (VP People & HR)",
            title=f"Team Workload & Capacity Brief — {crisis.title}",
            content=(
                f"Team capacity is {snap.team_capacity} orders/turn with {snap.team_utilization}% utilization "
                f"and team morale at {snap.team_morale}/100. Sustained utilization above 95% risks staff burnout and attrition."
            ),
            sentiment=hr_sentiment,
        ),
        StakeholderPerspectiveSpec(
            role="tech_lead",
            name="Siddharth Nair (CTO / Technology Lead)",
            title=f"Platform & Routing Reliability Brief — {crisis.title}",
            content=(
                f"Platform tech efficiency score is {snap.tech_efficiency_score}/100 with delivery performance at "
                f"{snap.delivery_performance}/100. Targeted routing and reliability upgrades lower per-order variable costs "
                f"and stabilize peak-hour dispatch."
            ),
            sentiment=tech_sentiment,
        ),
    ]


def apply_crisis_response_effects(
    *,
    snap: CrisisEvaluationSnapshot,
    estimated_cost: Decimal,
    effects: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Apply deterministic Decimal effects of a chosen response option, enforcing cash constraints.

    Returns ``(new_state_values, consequences_summary)``.
    """
    cost = _q(estimated_cost)
    if cost > snap.cash_balance:
        raise InsufficientFundsError(
            f"Crisis response cost (₹{cost}) exceeds available cash balance (₹{snap.cash_balance}).",
            details={"response_cost": str(cost), "available_cash": str(snap.cash_balance)},
        )

    cash_credit = _q(Decimal(str(effects.get("cash_recovery_credit", "0.00"))))
    net_cash_delta = _q(cash_credit - cost)
    new_cash = _q(snap.cash_balance + net_cash_delta)
    if new_cash < ZERO:
        raise InsufficientFundsError(
            f"Crisis response would result in negative cash balance (₹{new_cash}).",
            details={"projected_cash": str(new_cash)},
        )

    deliv_delta = int(effects.get("delivery_capacity_delta", 0))
    team_delta = int(effects.get("team_capacity_delta", 0))
    sat_delta = _q(Decimal(str(effects.get("customer_satisfaction_delta", "0.00"))))
    rep_delta = _q(Decimal(str(effects.get("brand_reputation_delta", "0.00"))))
    morale_delta = _q(Decimal(str(effects.get("team_morale_delta", "0.00"))))
    tech_delta = _q(Decimal(str(effects.get("tech_efficiency_delta", "0.00"))))

    new_delivery_cap = max(0, snap.delivery_capacity + deliv_delta)
    new_team_cap = max(0, snap.team_capacity + team_delta)
    new_satisfaction = _clamp(_q(snap.customer_satisfaction + sat_delta), ZERO, HUNDRED)
    new_retention = _clamp(_q(Decimal("35.00") + new_satisfaction * Decimal("0.55")), Decimal("20.00"), Decimal("95.00"))
    new_reputation = _clamp(_q(snap.brand_reputation + rep_delta), ZERO, HUNDRED)
    new_morale = _clamp(_q(snap.team_morale + morale_delta), ZERO, HUNDRED)
    new_tech = _clamp(_q(snap.tech_efficiency_score + tech_delta), ZERO, HUNDRED)
    new_cum_expenses = _q(snap.cumulative_expenses + cost)

    new_values = {
        "cash_balance": new_cash,
        "cumulative_expenses": new_cum_expenses,
        "delivery_capacity": new_delivery_cap,
        "team_capacity": new_team_cap,
        "customer_satisfaction": new_satisfaction,
        "customer_retention_rate": new_retention,
        "brand_reputation": new_reputation,
        "team_morale": new_morale,
        "tech_efficiency_score": new_tech,
    }
    consequences = {
        "cost_incurred": str(cost),
        "cash_recovery_credit": str(cash_credit),
        "net_cash_delta": str(net_cash_delta),
        "delivery_capacity_delta": new_delivery_cap - snap.delivery_capacity,
        "team_capacity_delta": new_team_cap - snap.team_capacity,
        "customer_satisfaction_delta": str(_q(new_satisfaction - snap.customer_satisfaction)),
        "customer_retention_rate_delta": str(_q(new_retention - snap.customer_retention_rate)),
        "brand_reputation_delta": str(_q(new_reputation - snap.brand_reputation)),
        "team_morale_delta": str(_q(new_morale - snap.team_morale)),
        "tech_efficiency_delta": str(_q(new_tech - snap.tech_efficiency_score)),
    }
    return new_values, consequences
