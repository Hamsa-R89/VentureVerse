"""Idempotent database seeder for the QuickBite Bengaluru scenario, departments, concepts, and missions."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.database.session import DatabaseManager
from app.models.marketing import MarketingAudience, MarketingChannel
from app.models.scenario import (
    BusinessConcept,
    ConceptRelationship,
    Department,
    DepartmentRelationship,
    Mission,
    Scenario,
)

QUICKBITE_SLUG = "quickbite-bengaluru"

QUICKBITE_INITIAL_CONFIG: dict[str, Any] = {
    "starting_capital_inr": "500000.00",
    "base_fixed_overhead": "65000.00",
    "default_average_order_value": "320.00",
    "platform_commission_rate": "0.22",
    "delivery_fee_per_order": "25.00",
    "base_variable_delivery_cost": "38.00",
    "min_variable_delivery_cost": "24.00",
    "initial_active_customers": 150,
    "initial_delivery_capacity": 350,
    "initial_team_capacity": 400,
    "initial_customer_satisfaction": "72.00",
    "initial_customer_retention_rate": "68.00",
    "initial_brand_reputation": "55.00",
    "initial_team_morale": "75.00",
    "initial_tech_efficiency_score": "50.00",
    "orders_per_active_customer": "2.20",
    "total_addressable_orders_per_turn": 15000,
    "delivery_capacity_cost_per_unit": "250.00",
    "team_capacity_cost_per_unit": "300.00",
    "allow_negative_cash": False,
    "operational_assumptions": [
        "QuickBite operates across Indiranagar, Koramangala, HSR Layout, and Whitefield in Bengaluru.",
        "Platform earns 22% restaurant commission on net order value plus ₹25 delivery fee per fulfilled order.",
        "Base fixed overhead is ₹65,000 per turn covering cloud ops, core staff, and hub rent.",
        "Orders fulfilled are strictly bounded by min(demand, delivery_capacity, team_capacity).",
        "No overdraft facility is enabled: decisions causing negative cash are rejected.",
    ],
}

DEPARTMENTS_DATA: list[dict[str, Any]] = [
    {
        "slug": "marketing",
        "name": "Marketing",
        "display_order": 1,
        "description": "Drives customer acquisition, brand awareness, and promotional campaigns across Bengaluru neighborhoods.",
        "responsibilities": [
            "Plan and allocate customer acquisition budgets across channels.",
            "Design promotional discounts and retention offers.",
            "Monitor Customer Acquisition Cost (CAC) and Marketing ROI.",
        ],
        "kpis_owned": ["customer_acquisition_cost", "marketing_roi", "active_customers", "brand_reputation"],
    },
    {
        "slug": "finance",
        "name": "Finance",
        "display_order": 2,
        "description": "Safeguards cash runway, unit economics, pricing margins, and capital allocation across departments.",
        "responsibilities": [
            "Manage ₹5,00,000 startup capital and prevent cash insolvency.",
            "Track turn revenue, fixed and variable operating expenses, and net profit.",
            "Evaluate capital return on marketing, fleet, HR, and technology investments.",
        ],
        "kpis_owned": ["cash_balance", "revenue", "operating_costs", "net_profit"],
    },
    {
        "slug": "operations",
        "name": "Operations",
        "display_order": 3,
        "description": "Manages rider fleet capacity, restaurant dispatch coordination, and on-time order fulfilment.",
        "responsibilities": [
            "Scale delivery capacity ahead of marketing-driven demand spikes.",
            "Minimize unfulfilled orders and late deliveries.",
            "Control variable delivery cost per fulfilled order.",
        ],
        "kpis_owned": ["delivery_capacity", "orders_fulfilled", "fulfilment_rate", "delivery_performance"],
    },
    {
        "slug": "hr",
        "name": "HR",
        "display_order": 4,
        "description": "Builds support, dispatch, and operations team capacity while sustaining high employee productivity and morale.",
        "responsibilities": [
            "Hire and train operations and customer-support staff.",
            "Prevent team burnout when order utilization approaches capacity.",
            "Improve employee productivity and service quality.",
        ],
        "kpis_owned": ["team_capacity", "team_utilization", "team_morale", "employee_productivity"],
    },
    {
        "slug": "technology",
        "name": "Technology",
        "display_order": 5,
        "description": "Builds dispatch routing algorithms, mobile ordering reliability, and operational automation.",
        "responsibilities": [
            "Optimize route batching to lower variable delivery cost per order.",
            "Improve delivery performance and app checkout conversion.",
            "Provide reliable analytics and real-time order tracking.",
        ],
        "kpis_owned": ["tech_efficiency_score", "delivery_performance", "variable_cost_per_order"],
    },
]

DEPARTMENT_RELATIONSHIPS_DATA: list[tuple[str, str, str, str]] = [
    ("finance", "marketing", "funds", "Finance approves and funds customer acquisition budgets."),
    ("finance", "operations", "funds", "Finance funds rider fleet and hub capacity expansion."),
    ("finance", "hr", "funds", "Finance funds hiring and training budgets for team capacity."),
    ("finance", "technology", "funds", "Finance funds routing optimization and platform engineering."),
    ("marketing", "operations", "depends_on", "Marketing-generated order demand requires sufficient delivery capacity."),
    ("operations", "hr", "depends_on", "Operations fulfilment depends on trained dispatch and support staff."),
    ("technology", "operations", "enables", "Routing and dispatch automation lowers variable delivery costs and boosts fulfilment."),
    ("hr", "operations", "constrains", "Insufficient team capacity caps total orders fulfilled even if riders are available."),
]

CONCEPTS_DATA: list[dict[str, Any]] = [
    {
        "slug": "customer-acquisition",
        "name": "Customer Acquisition",
        "category": "marketing",
        "department_slug": "marketing",
        "summary": "Process and cost of bringing new ordering customers onto QuickBite.",
        "detailed_explanation": "Driven by marketing spend divided by effective Customer Acquisition Cost (CAC), which improves when customer satisfaction is high.",
        "formula_expression": "Acquired Customers = floor(Marketing Spend / Effective CAC)",
        "difficulty_level": "foundational",
    },
    {
        "slug": "customer-retention",
        "name": "Customer Retention",
        "category": "marketing",
        "department_slug": "marketing",
        "summary": "Percentage of existing customers who continue ordering in the next turn.",
        "detailed_explanation": "Higher retention compounds your active customer base without paying acquisition cost again, directly lowering blended CAC.",
        "formula_expression": "Retained Customers = Active Customers * (Retention Rate / 100)",
        "difficulty_level": "foundational",
    },
    {
        "slug": "revenue",
        "name": "Revenue",
        "category": "finance",
        "department_slug": "finance",
        "summary": "Total platform income generated from restaurant commissions and delivery fees.",
        "detailed_explanation": "Earned only on fulfilled orders: 22% commission on net order value plus ₹25 delivery fee per fulfilled order.",
        "formula_expression": "Revenue = Fulfilled Orders * (Net AOV * 0.22 + 25)",
        "difficulty_level": "foundational",
    },
    {
        "slug": "profit",
        "name": "Profit",
        "category": "finance",
        "department_slug": "finance",
        "summary": "Net financial surplus or deficit after deducting all operating and discretionary expenses from revenue.",
        "detailed_explanation": "Positive profit expands cash runway; negative profit burns startup capital.",
        "formula_expression": "Net Profit = Revenue - (Fixed Costs + Variable Costs + Discretionary Spend)",
        "difficulty_level": "foundational",
    },
    {
        "slug": "cash-flow",
        "name": "Cash Flow",
        "category": "finance",
        "department_slug": "finance",
        "summary": "Net movement of cash in and out of QuickBite during each simulation turn.",
        "detailed_explanation": "Even growing startups fail if they run out of cash. QuickBite starts with ₹5,00,000 and prohibits negative cash balances.",
        "formula_expression": "Ending Cash = Starting Cash + Net Profit",
        "difficulty_level": "foundational",
    },
    {
        "slug": "marketing-roi",
        "name": "Marketing ROI",
        "category": "marketing",
        "department_slug": "marketing",
        "summary": "Return generated relative to marketing expenditure in a turn.",
        "detailed_explanation": "Measures whether marketing spend translates into fulfilled revenue rather than wasted demand lost to capacity bottlenecks.",
        "formula_expression": "Marketing ROI (%) = ((Revenue - Marketing Spend) / Marketing Spend) * 100",
        "difficulty_level": "intermediate",
    },
    {
        "slug": "delivery-capacity",
        "name": "Delivery Capacity",
        "category": "operations",
        "department_slug": "operations",
        "summary": "Maximum number of food orders QuickBite's rider fleet can fulfil per turn.",
        "detailed_explanation": "If demand exceeds delivery capacity, excess orders go unfulfilled, hurting both revenue and customer satisfaction.",
        "formula_expression": "Fulfilled Orders = min(Demand, Delivery Capacity, Team Capacity)",
        "difficulty_level": "foundational",
    },
    {
        "slug": "customer-satisfaction",
        "name": "Customer Satisfaction",
        "category": "operations",
        "department_slug": "operations",
        "summary": "Composite score (0–100) reflecting fulfilment reliability and delivery quality.",
        "detailed_explanation": "Drops sharply when orders are unfulfilled due to capacity shortages, and improves with high fulfilment and technology efficiency.",
        "formula_expression": "Satisfaction(t) = clamp(Satisfaction(t-1) + FulfilmentDelta + TechBonus, 0, 100)",
        "difficulty_level": "intermediate",
    },
    {
        "slug": "employee-productivity",
        "name": "Employee Productivity",
        "category": "hr",
        "department_slug": "hr",
        "summary": "Effective order-handling throughput and morale of QuickBite's operations and support team.",
        "detailed_explanation": "Team capacity caps order fulfilment; running the team above 95% utilization degrades morale.",
        "formula_expression": "Team Utilization (%) = (Fulfilled Orders / Team Capacity) * 100",
        "difficulty_level": "intermediate",
    },
    {
        "slug": "operating-costs",
        "name": "Operating Costs",
        "category": "finance",
        "department_slug": "technology",
        "summary": "Combined fixed overhead and per-order variable fulfilment expenses.",
        "detailed_explanation": "Fixed overhead (₹65,000/turn) plus variable delivery costs per order, which can be reduced through Technology routing investments.",
        "formula_expression": "Operating Costs = Fixed Overhead + (Fulfilled Orders * Variable Cost Per Order)",
        "difficulty_level": "foundational",
    },
]

CONCEPT_RELATIONSHIPS_DATA: list[tuple[str, str, str, Decimal, str]] = [
    ("customer-acquisition", "revenue", "impacts", Decimal("0.90"), "Acquiring new customers expands order demand and revenue."),
    ("customer-retention", "revenue", "reinforces", Decimal("0.95"), "Retained customers generate recurring orders without repeat CAC."),
    ("customer-retention", "marketing-roi", "reinforces", Decimal("0.85"), "Higher retention increases lifetime revenue per marketing rupee spent."),
    ("customer-acquisition", "cash-flow", "tradeoff", Decimal("0.80"), "Upfront marketing spend consumes cash before order revenue arrives."),
    ("delivery-capacity", "revenue", "impacts", Decimal("0.90"), "Insufficient delivery capacity caps fulfilled orders and lost revenue."),
    ("delivery-capacity", "customer-satisfaction", "impacts", Decimal("0.92"), "Unfulfilled orders due to fleet bottlenecks directly lower satisfaction."),
    ("employee-productivity", "delivery-capacity", "reinforces", Decimal("0.80"), "Trained operations and support teams sustain reliable fulfilment throughput."),
    ("employee-productivity", "customer-satisfaction", "impacts", Decimal("0.75"), "Responsive support and healthy morale improve customer experience."),
    ("customer-satisfaction", "customer-retention", "impacts", Decimal("0.95"), "Satisfied customers reorder at a significantly higher retention rate."),
    ("customer-satisfaction", "customer-acquisition", "reinforces", Decimal("0.70"), "Strong word-of-mouth lowers effective Customer Acquisition Cost."),
    ("operating-costs", "profit", "impacts", Decimal("0.95"), "Higher fixed and variable operating costs directly reduce net profit."),
    ("revenue", "profit", "component_of", Decimal("1.00"), "Revenue is the top-line driver of net profit."),
    ("profit", "cash-flow", "impacts", Decimal("1.00"), "Turn net profit directly increases or decreases ending cash balance."),
    ("marketing-roi", "profit", "impacts", Decimal("0.85"), "Efficient marketing spend grows profit; wasteful spend erodes margins."),
]

MISSIONS_DATA: list[dict[str, Any]] = [
    {
        "code": "M1_LAUNCH_FOUNDATIONS",
        "title": "Bengaluru Launch Foundations",
        "description": "Balance initial marketing spend, pricing, and fleet capacity with your ₹5,00,000 seed capital.",
        "mission_type": "concept_discovery",
        "sequence_order": 1,
        "target_turn": 1,
        "primary_concept_slug": "cash-flow",
        "objectives_json": {"target_fulfilment_rate": 90, "maintain_positive_cash": True},
    },
    {
        "code": "M2_MARKETING_ARENA",
        "title": "Marketing Arena Sprint",
        "description": "Grow your active customer base while maintaining healthy Marketing ROI and CAC.",
        "mission_type": "marketing_arena",
        "sequence_order": 2,
        "target_turn": 3,
        "primary_concept_slug": "marketing-roi",
        "objectives_json": {"target_active_customers": 300},
    },
    {
        "code": "M3_SCALE_OPERATIONS",
        "title": "Scale Fleet & Team Capacity",
        "description": "Coordinate Operations, HR, and Technology investments so demand growth never causes fulfilment failures.",
        "mission_type": "operations",
        "sequence_order": 3,
        "target_turn": 6,
        "primary_concept_slug": "delivery-capacity",
        "objectives_json": {"target_satisfaction": 80, "target_orders_fulfilled": 500},
    },
    {
        "code": "M4_PROFITABLE_GROWTH",
        "title": "Path to Sustainable Unit Economics",
        "description": "Achieve positive net profit and strong market share across Bengaluru by turn 12.",
        "mission_type": "strategy_review",
        "sequence_order": 4,
        "target_turn": 9,
        "primary_concept_slug": "profit",
        "objectives_json": {"positive_net_profit": True},
    },
]


MARKETING_AUDIENCES_DATA: list[dict[str, Any]] = [
    {
        "slug": "students",
        "name": "College Students",
        "description": "Price-sensitive undergraduate and postgraduate students in Koramangala, BTM, and Indiranagar ordering late-night meals and group combos.",
        "estimated_market_size": 45000,
        "avg_order_value": Decimal("260.00"),
        "orders_per_customer": Decimal("2.40"),
        "response_multiplier": Decimal("1.10"),
        "channel_affinities": {
            "social_media": "1.25",
            "search_ads": "0.85",
            "influencer": "1.30",
            "referral": "1.25",
            "local_events": "1.10",
            "content_marketing": "0.95",
        },
    },
    {
        "slug": "working_professionals",
        "name": "Working Professionals",
        "description": "Tech-park and startup professionals in Indiranagar, Whitefield, and HSR Layout ordering weekday lunches and quick dinners.",
        "estimated_market_size": 65000,
        "avg_order_value": Decimal("350.00"),
        "orders_per_customer": Decimal("2.50"),
        "response_multiplier": Decimal("1.15"),
        "channel_affinities": {
            "social_media": "1.10",
            "search_ads": "1.25",
            "influencer": "1.05",
            "referral": "1.15",
            "local_events": "0.95",
            "content_marketing": "1.15",
        },
    },
    {
        "slug": "families",
        "name": "Urban Families",
        "description": "Residential households ordering weekend family dinners with higher basket values and strong emphasis on delivery reliability.",
        "estimated_market_size": 50000,
        "avg_order_value": Decimal("460.00"),
        "orders_per_customer": Decimal("1.80"),
        "response_multiplier": Decimal("1.00"),
        "channel_affinities": {
            "social_media": "1.00",
            "search_ads": "1.15",
            "influencer": "0.90",
            "referral": "1.20",
            "local_events": "1.20",
            "content_marketing": "1.10",
        },
    },
    {
        "slug": "corporate_customers",
        "name": "Corporate Customers",
        "description": "Office managers and teams in Bengaluru tech parks ordering recurring team lunches and meeting snacks.",
        "estimated_market_size": 18000,
        "avg_order_value": Decimal("520.00"),
        "orders_per_customer": Decimal("2.10"),
        "response_multiplier": Decimal("0.95"),
        "channel_affinities": {
            "social_media": "0.80",
            "search_ads": "1.30",
            "influencer": "0.70",
            "referral": "1.10",
            "local_events": "1.20",
            "content_marketing": "1.25",
        },
    },
    {
        "slug": "general_urban",
        "name": "General Urban Consumers",
        "description": "Broad Bengaluru food-delivery audience across all neighborhoods with balanced response across channels.",
        "estimated_market_size": 120000,
        "avg_order_value": Decimal("320.00"),
        "orders_per_customer": Decimal("2.10"),
        "response_multiplier": Decimal("1.00"),
        "channel_affinities": {
            "social_media": "1.05",
            "search_ads": "1.05",
            "influencer": "1.00",
            "referral": "1.05",
            "local_events": "1.00",
            "content_marketing": "1.00",
        },
    },
]

MARKETING_CHANNELS_DATA: list[dict[str, Any]] = [
    {
        "slug": "social_media",
        "name": "Social Media Advertising",
        "description": "Targeted Instagram and YouTube Shorts campaigns featuring QuickBite dishes and delivery speed.",
        "cpm_inr": Decimal("140.00"),
        "base_ctr_percent": Decimal("2.40"),
        "base_conversion_rate_percent": Decimal("3.80"),
        "reach_ratio": Decimal("0.72"),
        "min_allocation_inr": Decimal("1000.00"),
        "max_allocation_inr": Decimal("100000.00"),
    },
    {
        "slug": "search_ads",
        "name": "Search Advertising",
        "description": "High-intent food-delivery search ads capturing hungry customers actively searching nearby restaurants.",
        "cpm_inr": Decimal("220.00"),
        "base_ctr_percent": Decimal("4.20"),
        "base_conversion_rate_percent": Decimal("5.50"),
        "reach_ratio": Decimal("0.85"),
        "min_allocation_inr": Decimal("1000.00"),
        "max_allocation_inr": Decimal("100000.00"),
    },
    {
        "slug": "influencer",
        "name": "Influencer Marketing",
        "description": "Collaborations with Bengaluru food vloggers and neighborhood micro-creators.",
        "cpm_inr": Decimal("180.00"),
        "base_ctr_percent": Decimal("3.10"),
        "base_conversion_rate_percent": Decimal("4.10"),
        "reach_ratio": Decimal("0.78"),
        "min_allocation_inr": Decimal("2000.00"),
        "max_allocation_inr": Decimal("100000.00"),
    },
    {
        "slug": "referral",
        "name": "Referral Campaigns",
        "description": "Word-of-mouth invite incentives rewarding existing QuickBite users for bringing friends.",
        "cpm_inr": Decimal("110.00"),
        "base_ctr_percent": Decimal("3.60"),
        "base_conversion_rate_percent": Decimal("6.20"),
        "reach_ratio": Decimal("0.88"),
        "min_allocation_inr": Decimal("1000.00"),
        "max_allocation_inr": Decimal("100000.00"),
    },
    {
        "slug": "local_events",
        "name": "Local Promotions",
        "description": "On-ground QR flyers, tech-park food pop-ups, and college fest sponsorships across Bengaluru.",
        "cpm_inr": Decimal("160.00"),
        "base_ctr_percent": Decimal("2.10"),
        "base_conversion_rate_percent": Decimal("4.60"),
        "reach_ratio": Decimal("0.80"),
        "min_allocation_inr": Decimal("1000.00"),
        "max_allocation_inr": Decimal("100000.00"),
    },
    {
        "slug": "content_marketing",
        "name": "Content Marketing",
        "description": "SEO neighborhood food guides, curated menus, and culinary stories driving organic discovery.",
        "cpm_inr": Decimal("125.00"),
        "base_ctr_percent": Decimal("2.20"),
        "base_conversion_rate_percent": Decimal("3.50"),
        "reach_ratio": Decimal("0.82"),
        "min_allocation_inr": Decimal("1000.00"),
        "max_allocation_inr": Decimal("100000.00"),
    },
]


def seed_marketing_catalog(db: Session) -> tuple[list[MarketingAudience], list[MarketingChannel]]:
    """Idempotently seed target audiences and marketing channels for the Marketing Arena."""
    audiences: list[MarketingAudience] = []
    for data in MARKETING_AUDIENCES_DATA:
        aud = db.scalar(select(MarketingAudience).where(MarketingAudience.slug == data["slug"]))
        if aud is None:
            aud = MarketingAudience(**data)
            db.add(aud)
            db.flush()
        audiences.append(aud)

    channels: list[MarketingChannel] = []
    for data in MARKETING_CHANNELS_DATA:
        ch = db.scalar(select(MarketingChannel).where(MarketingChannel.slug == data["slug"]))
        if ch is None:
            ch = MarketingChannel(**data)
            db.add(ch)
            db.flush()
        channels.append(ch)

    db.commit()
    return audiences, channels


def seed_quickbite_scenario(db: Session) -> Scenario:
    """Idempotently seed QuickBite Bengaluru scenario, 5 departments, 10 concepts, relationships, and missions."""
    scenario = db.scalar(select(Scenario).where(Scenario.slug == QUICKBITE_SLUG))
    if scenario is None:
        scenario = Scenario(
            slug=QUICKBITE_SLUG,
            title="QuickBite: Hyperlocal Food Delivery in Bengaluru",
            subtitle="Scale a food-delivery startup from ₹5,00,000 seed capital to sustainable profitability.",
            description=(
                "You are the founder of QuickBite, a fast-growing hyperlocal food-delivery startup "
                "launching across Bengaluru's tech corridors (Indiranagar, Koramangala, HSR Layout, and Whitefield). "
                "Starting with ₹5,00,000 in capital, you must coordinate Marketing, Finance, Operations, HR, and Technology "
                "decisions each turn to grow demand, fulfil orders reliably, delight customers, and achieve profitability."
            ),
            industry="Food Delivery",
            city="Bengaluru",
            currency_code="INR",
            initial_capital=Decimal("500000.00"),
            total_turns=12,
            difficulty_level="standard",
            is_active=True,
            initial_state_config=QUICKBITE_INITIAL_CONFIG,
        )
        db.add(scenario)
        db.flush()

    # 1. Seed 5 departments
    dept_by_slug: dict[str, Department] = {}
    for dept_data in DEPARTMENTS_DATA:
        dept = db.scalar(
            select(Department).where(
                Department.scenario_id == scenario.id,
                Department.slug == dept_data["slug"],
            )
        )
        if dept is None:
            dept = Department(
                scenario_id=scenario.id,
                slug=dept_data["slug"],
                name=dept_data["name"],
                description=dept_data["description"],
                responsibilities=dept_data["responsibilities"],
                kpis_owned=dept_data["kpis_owned"],
                display_order=dept_data["display_order"],
            )
            db.add(dept)
            db.flush()
        dept_by_slug[dept.slug] = dept

    # 2. Seed department relationships
    for src_slug, tgt_slug, rel_type, desc in DEPARTMENT_RELATIONSHIPS_DATA:
        src = dept_by_slug[src_slug]
        tgt = dept_by_slug[tgt_slug]
        existing_rel = db.scalar(
            select(DepartmentRelationship).where(
                DepartmentRelationship.source_department_id == src.id,
                DepartmentRelationship.target_department_id == tgt.id,
                DepartmentRelationship.relationship_type == rel_type,
            )
        )
        if existing_rel is None:
            db.add(
                DepartmentRelationship(
                    source_department_id=src.id,
                    target_department_id=tgt.id,
                    relationship_type=rel_type,
                    description=desc,
                )
            )

    # 3. Seed 10 business concepts linked to departments
    concept_by_slug: dict[str, BusinessConcept] = {}
    for concept_data in CONCEPTS_DATA:
        concept = db.scalar(select(BusinessConcept).where(BusinessConcept.slug == concept_data["slug"]))
        dept = dept_by_slug[concept_data["department_slug"]]
        if concept is None:
            concept = BusinessConcept(
                scenario_id=scenario.id,
                department_id=dept.id,
                slug=concept_data["slug"],
                name=concept_data["name"],
                category=concept_data["category"],
                summary=concept_data["summary"],
                detailed_explanation=concept_data["detailed_explanation"],
                formula_expression=concept_data["formula_expression"],
                difficulty_level=concept_data["difficulty_level"],
            )
            db.add(concept)
            db.flush()
        elif concept.department_id is None:
            concept.department_id = dept.id
        concept_by_slug[concept.slug] = concept

    # 4. Seed concept relationships
    for src_slug, tgt_slug, rel_type, strength, explanation in CONCEPT_RELATIONSHIPS_DATA:
        src_c = concept_by_slug[src_slug]
        tgt_c = concept_by_slug[tgt_slug]
        existing_crel = db.scalar(
            select(ConceptRelationship).where(
                ConceptRelationship.source_concept_id == src_c.id,
                ConceptRelationship.target_concept_id == tgt_c.id,
                ConceptRelationship.relationship_type == rel_type,
            )
        )
        if existing_crel is None:
            db.add(
                ConceptRelationship(
                    source_concept_id=src_c.id,
                    target_concept_id=tgt_c.id,
                    relationship_type=rel_type,
                    strength=strength,
                    explanation=explanation,
                )
            )

    # 5. Seed missions
    for mission_data in MISSIONS_DATA:
        mission = db.scalar(
            select(Mission).where(
                Mission.scenario_id == scenario.id,
                Mission.code == mission_data["code"],
            )
        )
        if mission is None:
            primary_concept = concept_by_slug.get(mission_data["primary_concept_slug"])
            db.add(
                Mission(
                    scenario_id=scenario.id,
                    primary_concept_id=primary_concept.id if primary_concept else None,
                    code=mission_data["code"],
                    title=mission_data["title"],
                    description=mission_data["description"],
                    mission_type=mission_data["mission_type"],
                    sequence_order=mission_data["sequence_order"],
                    target_turn=mission_data["target_turn"],
                    objectives_json=mission_data["objectives_json"],
                )
            )

    db.commit()
    seed_marketing_catalog(db)
    db.refresh(scenario)
    return scenario


if __name__ == "__main__":
    settings = Settings()
    manager = DatabaseManager.from_settings(settings)
    try:
        with manager.session_factory() as session:
            seeded = seed_quickbite_scenario(session)
            print(f"Seeded scenario: {seeded.slug} (initial_capital={seeded.initial_capital} {seeded.currency_code})")
    finally:
        manager.dispose()
