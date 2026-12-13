"""Reusable industry configuration catalog and deterministic seeding service."""

from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.models.startup import IndustryConfiguration

DEFAULT_INDUSTRY_CONFIGS: list[dict[str, Any]] = [
    {
        "code": "foodtech",
        "name": "FoodTech & Hyperlocal Delivery",
        "description": "Commission and delivery-fee food delivery marketplace (used by QuickBite Bengaluru beginner tutorial).",
        "revenue_model": "commission_delivery",
        "default_currency": "INR",
        "pricing_unit_label": "Average Order Value (₹)",
        "capacity_unit_label": "Delivery Fleet Capacity (Orders)",
        "default_departments_json": [
            {"slug": "marketing", "name": "Marketing", "description": "Customer acquisition, campaigns, CAC and ROI.", "kpis": ["active_customers", "cac", "marketing_roi"]},
            {"slug": "finance", "name": "Finance", "description": "Cash balance, revenue, expenses, burn rate and runway.", "kpis": ["cash_balance", "net_profit", "monthly_burn_rate"]},
            {"slug": "operations", "name": "Operations", "description": "Delivery fleet capacity, order fulfilment and satisfaction.", "kpis": ["orders_fulfilled", "fulfilment_rate", "delivery_performance"]},
            {"slug": "hr", "name": "HR", "description": "Team capacity, workload utilization and morale.", "kpis": ["team_capacity", "team_utilization", "team_morale"]},
            {"slug": "technology", "name": "Technology", "description": "Dispatch routing efficiency and variable delivery cost reduction.", "kpis": ["tech_efficiency_score", "variable_cost_per_order"]},
        ],
        "simulation_defaults_json": {
            "industry_code": "foodtech",
            "revenue_model": "commission_delivery",
            "base_fixed_overhead": "65000.00",
            "default_average_order_value": "320.00",
            "min_price_per_unit": "150.00",
            "max_price_per_unit": "800.00",
            "platform_commission_rate": "0.22",
            "delivery_fee_per_order": "25.00",
            "base_variable_delivery_cost": "38.00",
            "min_variable_delivery_cost": "24.00",
            "orders_per_active_customer": "2.20",
            "total_addressable_orders_per_turn": 15000,
            "delivery_capacity_cost_per_unit": "250.00",
            "team_capacity_cost_per_unit": "300.00",
            "base_cac": "220.00",
            "min_cac": "120.00",
            "initial_active_customers": 150,
            "initial_delivery_capacity": 350,
            "initial_team_capacity": 400,
            "initial_customer_retention_rate": "68.00",
            "initial_customer_satisfaction": "72.00",
            "initial_brand_reputation": "55.00",
            "initial_team_morale": "75.00",
            "initial_tech_efficiency_score": "50.00",
            "allow_negative_cash": False,
        },
        "kpi_definitions_json": [
            {"key": "orders_fulfilled", "label": "Orders Fulfilled", "unit": "orders"},
            {"key": "fulfilment_rate", "label": "Fulfilment Rate", "unit": "%"},
            {"key": "delivery_performance", "label": "Delivery Performance", "unit": "score"},
            {"key": "customer_satisfaction", "label": "Customer Satisfaction", "unit": "score"},
        ],
        "crisis_rules_json": [
            {"code": "CRISIS_DELIVERY_CAPACITY_OVERFLOW", "category": "operational"},
            {"code": "CRISIS_CASH_RUNWAY_PRESSURE", "category": "financial"},
        ],
        "mission_templates_json": [
            {"code": "M1_LAUNCH_FOUNDATIONS", "title": "Launch Operations & Fulfilment Foundations", "mission_type": "operations", "target_turn": 1},
            {"code": "M2_MARKETING_ARENA", "title": "Marketing Arena Customer Acquisition", "mission_type": "marketing_arena", "target_turn": 2},
            {"code": "M3_SCALE_OPERATIONS", "title": "Scale Operations & Customer Satisfaction", "mission_type": "operations", "target_turn": 3},
            {"code": "M4_PROFITABLE_GROWTH", "title": "Profitable Growth & Strategic Reflection", "mission_type": "strategy_review", "target_turn": 4},
        ],
    },
    {
        "code": "saas",
        "name": "SaaS (Software as a Service)",
        "description": "Recurring subscription software model tracking MRR, ARR, churn, LTV, CAC, and cloud infrastructure.",
        "revenue_model": "subscription_saas",
        "default_currency": "INR",
        "pricing_unit_label": "Monthly Subscription Price (₹)",
        "capacity_unit_label": "Cloud & Support Seat Capacity",
        "default_departments_json": [
            {"slug": "product", "name": "Product", "description": "Feature roadmap, onboarding activation and product stickiness.", "kpis": ["customer_retention_rate", "customer_satisfaction"]},
            {"slug": "marketing", "name": "Marketing", "description": "Inbound/outbound demand generation, trials and CAC.", "kpis": ["active_customers", "cac", "marketing_roi"]},
            {"slug": "sales", "name": "Sales", "description": "Subscription conversion, expansion revenue and pricing tiers.", "kpis": ["mrr", "arr", "ltv"]},
            {"slug": "finance", "name": "Finance", "description": "ARR growth, burn multiple, cash runway and unit economics.", "kpis": ["cash_balance", "mrr", "ltv_cac_ratio"]},
            {"slug": "technology", "name": "Technology", "description": "Cloud infrastructure cost optimization, uptime and scalability.", "kpis": ["tech_efficiency_score", "variable_cost_per_order"]},
            {"slug": "customer_support", "name": "Customer Support", "description": "Ticket resolution capacity, churn prevention and NPS.", "kpis": ["monthly_churn_rate", "team_utilization", "team_morale"]},
        ],
        "simulation_defaults_json": {
            "industry_code": "saas",
            "revenue_model": "subscription_saas",
            "base_fixed_overhead": "85000.00",
            "default_average_order_value": "1499.00",
            "min_price_per_unit": "299.00",
            "max_price_per_unit": "25000.00",
            "platform_commission_rate": "1.00",
            "delivery_fee_per_order": "0.00",
            "base_variable_delivery_cost": "180.00",
            "min_variable_delivery_cost": "75.00",
            "orders_per_active_customer": "1.00",
            "total_addressable_orders_per_turn": 5000,
            "delivery_capacity_cost_per_unit": "400.00",
            "team_capacity_cost_per_unit": "500.00",
            "base_cac": "1200.00",
            "min_cac": "450.00",
            "gross_margin_rate": "0.82",
            "initial_active_customers": 60,
            "initial_delivery_capacity": 150,
            "initial_team_capacity": 180,
            "initial_customer_retention_rate": "88.00",
            "initial_customer_satisfaction": "76.00",
            "initial_brand_reputation": "55.00",
            "initial_team_morale": "78.00",
            "initial_tech_efficiency_score": "62.00",
            "allow_negative_cash": False,
        },
        "kpi_definitions_json": [
            {"key": "mrr", "label": "Monthly Recurring Revenue (MRR)", "unit": "INR"},
            {"key": "arr", "label": "Annual Recurring Revenue (ARR)", "unit": "INR"},
            {"key": "monthly_churn_rate", "label": "Monthly Churn Rate", "unit": "%"},
            {"key": "ltv", "label": "Customer Lifetime Value (LTV)", "unit": "INR"},
            {"key": "ltv_cac_ratio", "label": "LTV : CAC Ratio", "unit": "x"},
        ],
        "crisis_rules_json": [
            {"code": "CRISIS_CASH_RUNWAY_PRESSURE", "category": "financial"},
            {"code": "CRISIS_CUSTOMER_SATISFACTION_DROP", "category": "customer_satisfaction"},
        ],
        "mission_templates_json": [
            {"code": "M1_VALIDATE_UNIT_ECONOMICS", "title": "Validate Pricing & SaaS Unit Economics", "mission_type": "operations", "target_turn": 1},
            {"code": "M2_ACQUISITION_ENGINE", "title": "Build Repeatable Subscriber Acquisition", "mission_type": "marketing_arena", "target_turn": 2},
            {"code": "M3_RETENTION_SCALE", "title": "Scale Capacity & Control Churn", "mission_type": "operations", "target_turn": 3},
            {"code": "M4_SUSTAINABLE_ARR", "title": "Achieve Profitable ARR & Strategic Review", "mission_type": "strategy_review", "target_turn": 4},
        ],
    },
    {
        "code": "fintech",
        "name": "FinTech & Digital Payments",
        "description": "Transaction-volume financial platform tracking GMV, take-rate revenue, fraud exposure, and compliance.",
        "revenue_model": "transaction_fintech",
        "default_currency": "INR",
        "pricing_unit_label": "Average Transaction Value (₹)",
        "capacity_unit_label": "Transaction Processing Capacity",
        "default_departments_json": [
            {"slug": "finance", "name": "Finance & Risk", "description": "Take rate, liquidity, compliance cost and net profitability.", "kpis": ["cash_balance", "transaction_volume", "compliance_cost"]},
            {"slug": "technology", "name": "Technology & Security", "description": "Payment gateway uptime, transaction success rate and fraud controls.", "kpis": ["transaction_success_rate", "fraud_exposure_rate", "tech_efficiency_score"]},
            {"slug": "marketing", "name": "Marketing", "description": "Merchant/user acquisition, referral loops and CAC.", "kpis": ["active_customers", "cac", "marketing_roi"]},
            {"slug": "operations", "name": "Operations & Compliance", "description": "KYC throughput, dispute resolution and settlement reliability.", "kpis": ["orders_fulfilled", "fulfilment_rate"]},
            {"slug": "hr", "name": "HR", "description": "Risk & engineering staffing and workload balance.", "kpis": ["team_capacity", "team_morale"]},
        ],
        "simulation_defaults_json": {
            "industry_code": "fintech",
            "revenue_model": "transaction_fintech",
            "base_fixed_overhead": "95000.00",
            "default_average_order_value": "2500.00",
            "min_price_per_unit": "500.00",
            "max_price_per_unit": "25000.00",
            "platform_commission_rate": "0.025",
            "take_rate": "0.025",
            "delivery_fee_per_order": "12.00",
            "base_variable_delivery_cost": "18.00",
            "min_variable_delivery_cost": "8.00",
            "orders_per_active_customer": "4.50",
            "total_addressable_orders_per_turn": 30000,
            "delivery_capacity_cost_per_unit": "120.00",
            "team_capacity_cost_per_unit": "250.00",
            "base_cac": "450.00",
            "min_cac": "180.00",
            "initial_active_customers": 200,
            "initial_delivery_capacity": 1200,
            "initial_team_capacity": 1200,
            "initial_customer_retention_rate": "78.00",
            "initial_customer_satisfaction": "74.00",
            "initial_brand_reputation": "58.00",
            "initial_team_morale": "75.00",
            "initial_tech_efficiency_score": "65.00",
            "allow_negative_cash": False,
        },
        "kpi_definitions_json": [
            {"key": "transaction_volume", "label": "Gross Transaction Volume", "unit": "INR"},
            {"key": "transaction_success_rate", "label": "Transaction Success Rate", "unit": "%"},
            {"key": "fraud_exposure_rate", "label": "Estimated Fraud Exposure", "unit": "%"},
            {"key": "compliance_cost", "label": "Compliance & Risk Cost", "unit": "INR"},
        ],
        "crisis_rules_json": [
            {"code": "CRISIS_PLATFORM_TECH_DEGRADATION", "category": "technology"},
            {"code": "CRISIS_CASH_RUNWAY_PRESSURE", "category": "financial"},
        ],
        "mission_templates_json": [
            {"code": "M1_LAUNCH_FOUNDATIONS", "title": "Establish Reliable Transaction Operations", "mission_type": "operations", "target_turn": 1},
            {"code": "M2_ACQUISITION_ENGINE", "title": "Grow Active Transacting Users", "mission_type": "marketing_arena", "target_turn": 2},
            {"code": "M3_SCALE_OPERATIONS", "title": "Scale Processing Capacity & Trust", "mission_type": "operations", "target_turn": 3},
            {"code": "M4_PROFITABLE_GROWTH", "title": "Profitable Transaction Economics", "mission_type": "strategy_review", "target_turn": 4},
        ],
    },
    {
        "code": "edtech",
        "name": "EdTech & Online Learning",
        "description": "Course and subscription education platform tracking enrollments, completion rates, and instructor capacity.",
        "revenue_model": "course_edtech",
        "default_currency": "INR",
        "pricing_unit_label": "Course / Plan Price (₹)",
        "capacity_unit_label": "Instructor & Cohort Capacity",
        "default_departments_json": [
            {"slug": "product", "name": "Curriculum & Product", "description": "Course quality, completion outcomes and learner engagement.", "kpis": ["course_completion_rate", "customer_satisfaction"]},
            {"slug": "marketing", "name": "Marketing", "description": "Learner acquisition, referral campaigns and enrollment CAC.", "kpis": ["active_customers", "cac", "marketing_roi"]},
            {"slug": "operations", "name": "Academic Operations", "description": "Instructor scheduling, cohort capacity and student support.", "kpis": ["instructor_utilization", "fulfilment_rate"]},
            {"slug": "finance", "name": "Finance", "description": "Tuition revenue, instructor payroll and cash flow.", "kpis": ["cash_balance", "net_profit"]},
            {"slug": "technology", "name": "Technology", "description": "LMS streaming efficiency and interactive platform reliability.", "kpis": ["tech_efficiency_score", "variable_cost_per_order"]},
        ],
        "simulation_defaults_json": {
            "industry_code": "edtech",
            "revenue_model": "course_edtech",
            "base_fixed_overhead": "55000.00",
            "default_average_order_value": "1200.00",
            "min_price_per_unit": "250.00",
            "max_price_per_unit": "15000.00",
            "platform_commission_rate": "0.78",
            "delivery_fee_per_order": "0.00",
            "base_variable_delivery_cost": "160.00",
            "min_variable_delivery_cost": "70.00",
            "orders_per_active_customer": "1.10",
            "total_addressable_orders_per_turn": 6000,
            "delivery_capacity_cost_per_unit": "320.00",
            "team_capacity_cost_per_unit": "350.00",
            "base_cac": "420.00",
            "min_cac": "180.00",
            "gross_margin_rate": "0.78",
            "initial_active_customers": 90,
            "initial_delivery_capacity": 180,
            "initial_team_capacity": 200,
            "initial_customer_retention_rate": "76.00",
            "initial_customer_satisfaction": "75.00",
            "initial_brand_reputation": "56.00",
            "initial_team_morale": "77.00",
            "initial_tech_efficiency_score": "58.00",
            "allow_negative_cash": False,
        },
        "kpi_definitions_json": [
            {"key": "enrolled_learners", "label": "Active Enrolled Learners", "unit": "learners"},
            {"key": "course_completion_rate", "label": "Course Completion Rate", "unit": "%"},
            {"key": "instructor_utilization", "label": "Instructor Capacity Utilization", "unit": "%"},
        ],
        "crisis_rules_json": [
            {"code": "CRISIS_TEAM_CAPACITY_BURNOUT", "category": "human_resource"},
            {"code": "CRISIS_CUSTOMER_SATISFACTION_DROP", "category": "customer_satisfaction"},
        ],
        "mission_templates_json": [
            {"code": "M1_LAUNCH_FOUNDATIONS", "title": "Launch First Learning Cohorts", "mission_type": "operations", "target_turn": 1},
            {"code": "M2_ACQUISITION_ENGINE", "title": "Grow Learner Enrollments", "mission_type": "marketing_arena", "target_turn": 2},
            {"code": "M3_SCALE_OPERATIONS", "title": "Scale Instructor Capacity & Outcomes", "mission_type": "operations", "target_turn": 3},
            {"code": "M4_PROFITABLE_GROWTH", "title": "Sustainable EdTech Growth", "mission_type": "strategy_review", "target_turn": 4},
        ],
    },
    {
        "code": "ecommerce",
        "name": "E-commerce & D2C Retail",
        "description": "Direct-to-consumer commerce model tracking orders, gross margin, inventory fulfilment, and returns.",
        "revenue_model": "ecommerce_margin",
        "default_currency": "INR",
        "pricing_unit_label": "Average Basket Price (₹)",
        "capacity_unit_label": "Warehouse & Fulfilment Capacity",
        "default_departments_json": [
            {"slug": "supply_chain", "name": "Supply Chain", "description": "Inventory sourcing, warehousing and vendor reliability.", "kpis": ["fulfilment_rate", "gross_margin_percent"]},
            {"slug": "marketing", "name": "Marketing", "description": "Performance ads, conversion rate, ROAS and CAC.", "kpis": ["active_customers", "cac", "marketing_roi"]},
            {"slug": "operations", "name": "Operations", "description": "Order dispatch, shipping SLAs and returns management.", "kpis": ["orders_fulfilled", "return_rate_percent"]},
            {"slug": "finance", "name": "Finance", "description": "Gross margin, working capital and net cash flow.", "kpis": ["cash_balance", "gross_margin_percent", "net_profit"]},
            {"slug": "technology", "name": "Technology", "description": "Storefront conversion speed and logistics automation.", "kpis": ["tech_efficiency_score", "variable_cost_per_order"]},
        ],
        "simulation_defaults_json": {
            "industry_code": "ecommerce",
            "revenue_model": "ecommerce_margin",
            "base_fixed_overhead": "70000.00",
            "default_average_order_value": "950.00",
            "min_price_per_unit": "200.00",
            "max_price_per_unit": "15000.00",
            "platform_commission_rate": "0.42",
            "gross_margin_rate": "0.42",
            "delivery_fee_per_order": "0.00",
            "base_variable_delivery_cost": "110.00",
            "min_variable_delivery_cost": "60.00",
            "orders_per_active_customer": "1.60",
            "total_addressable_orders_per_turn": 12000,
            "delivery_capacity_cost_per_unit": "280.00",
            "team_capacity_cost_per_unit": "320.00",
            "base_cac": "360.00",
            "min_cac": "150.00",
            "initial_active_customers": 140,
            "initial_delivery_capacity": 320,
            "initial_team_capacity": 360,
            "initial_customer_retention_rate": "64.00",
            "initial_customer_satisfaction": "73.00",
            "initial_brand_reputation": "55.00",
            "initial_team_morale": "75.00",
            "initial_tech_efficiency_score": "54.00",
            "allow_negative_cash": False,
        },
        "kpi_definitions_json": [
            {"key": "gross_margin_percent", "label": "Gross Margin", "unit": "%"},
            {"key": "return_rate_percent", "label": "Estimated Return Rate", "unit": "%"},
            {"key": "orders_fulfilled", "label": "Orders Dispatched", "unit": "orders"},
        ],
        "crisis_rules_json": [
            {"code": "CRISIS_DELIVERY_CAPACITY_OVERFLOW", "category": "operational"},
            {"code": "CRISIS_INEFFICIENT_MARKETING_ROI", "category": "marketing_demand"},
        ],
        "mission_templates_json": [
            {"code": "M1_LAUNCH_FOUNDATIONS", "title": "Launch Storefront & Fulfilment", "mission_type": "operations", "target_turn": 1},
            {"code": "M2_ACQUISITION_ENGINE", "title": "Profitable D2C Customer Acquisition", "mission_type": "marketing_arena", "target_turn": 2},
            {"code": "M3_SCALE_OPERATIONS", "title": "Scale Logistics & Lower Returns", "mission_type": "operations", "target_turn": 3},
            {"code": "M4_PROFITABLE_GROWTH", "title": "Positive Unit Economics & Reflection", "mission_type": "strategy_review", "target_turn": 4},
        ],
    },
    {
        "code": "agritech",
        "name": "AgriTech & Farm-to-Market",
        "description": "Agricultural production and distribution model tracking yield efficiency, input costs, and distribution.",
        "revenue_model": "agri_yield_sales",
        "default_currency": "INR",
        "pricing_unit_label": "Selling Price per Unit Batch (₹)",
        "capacity_unit_label": "Harvest & Distribution Capacity",
        "default_departments_json": [
            {"slug": "operations", "name": "Farm & Field Operations", "description": "Production output, yield optimization and quality control.", "kpis": ["yield_efficiency_percent", "orders_fulfilled"]},
            {"slug": "supply_chain", "name": "Supply Chain & Cold Storage", "description": "Input procurement, storage and mandi/retail distribution.", "kpis": ["fulfilment_rate", "input_cost_ratio"]},
            {"slug": "finance", "name": "Finance", "description": "Working capital, input costs and seasonal cash runway.", "kpis": ["cash_balance", "net_profit"]},
            {"slug": "marketing", "name": "Market Linkages", "description": "Buyer contracts, B2B distribution and pricing.", "kpis": ["active_customers", "marketing_roi"]},
            {"slug": "technology", "name": "Agri-Technology", "description": "Soil sensors, precision irrigation and yield forecasting.", "kpis": ["tech_efficiency_score", "yield_efficiency_percent"]},
        ],
        "simulation_defaults_json": {
            "industry_code": "agritech",
            "revenue_model": "agri_yield_sales",
            "base_fixed_overhead": "50000.00",
            "default_average_order_value": "850.00",
            "min_price_per_unit": "200.00",
            "max_price_per_unit": "10000.00",
            "platform_commission_rate": "0.48",
            "gross_margin_rate": "0.48",
            "delivery_fee_per_order": "0.00",
            "base_variable_delivery_cost": "130.00",
            "min_variable_delivery_cost": "75.00",
            "orders_per_active_customer": "1.50",
            "total_addressable_orders_per_turn": 8000,
            "delivery_capacity_cost_per_unit": "260.00",
            "team_capacity_cost_per_unit": "280.00",
            "base_cac": "300.00",
            "min_cac": "130.00",
            "initial_active_customers": 110,
            "initial_delivery_capacity": 260,
            "initial_team_capacity": 280,
            "initial_customer_retention_rate": "72.00",
            "initial_customer_satisfaction": "74.00",
            "initial_brand_reputation": "55.00",
            "initial_team_morale": "76.00",
            "initial_tech_efficiency_score": "52.00",
            "allow_negative_cash": False,
        },
        "kpi_definitions_json": [
            {"key": "yield_efficiency_percent", "label": "Yield Efficiency", "unit": "%"},
            {"key": "input_cost_ratio", "label": "Input Cost Ratio", "unit": "%"},
            {"key": "fulfilment_rate", "label": "Distribution Fulfilment", "unit": "%"},
        ],
        "crisis_rules_json": [
            {"code": "CRISIS_DELIVERY_CAPACITY_OVERFLOW", "category": "operational"},
            {"code": "CRISIS_CASH_RUNWAY_PRESSURE", "category": "financial"},
        ],
        "mission_templates_json": [
            {"code": "M1_LAUNCH_FOUNDATIONS", "title": "Establish Production & Buyer Distribution", "mission_type": "operations", "target_turn": 1},
            {"code": "M2_ACQUISITION_ENGINE", "title": "Expand B2B/B2C Buyer Network", "mission_type": "marketing_arena", "target_turn": 2},
            {"code": "M3_SCALE_OPERATIONS", "title": "Scale Yield & Cold-Chain Capacity", "mission_type": "operations", "target_turn": 3},
            {"code": "M4_PROFITABLE_GROWTH", "title": "Profitable Harvest Cycle", "mission_type": "strategy_review", "target_turn": 4},
        ],
    },
    {
        "code": "custom",
        "name": "Custom / User-Defined Industry",
        "description": "Flexible generic unit-economics model for HealthTech, TravelTech, CleanTech, Manufacturing, Logistics, Services, or any custom venture.",
        "revenue_model": "generic_unit_sales",
        "default_currency": "INR",
        "pricing_unit_label": "Unit / Service Price (₹)",
        "capacity_unit_label": "Service / Production Capacity",
        "default_departments_json": [
            {"slug": "finance", "name": "Finance", "description": "Capital allocation, unit margins, burn rate and runway.", "kpis": ["cash_balance", "net_profit", "contribution_margin_percent"]},
            {"slug": "marketing", "name": "Marketing", "description": "Customer acquisition, positioning and campaign ROI.", "kpis": ["active_customers", "cac", "marketing_roi"]},
            {"slug": "operations", "name": "Operations", "description": "Service delivery capacity, quality and fulfilment.", "kpis": ["orders_fulfilled", "fulfilment_rate"]},
            {"slug": "hr", "name": "HR", "description": "Team hiring, productivity and morale.", "kpis": ["team_capacity", "team_morale"]},
            {"slug": "technology", "name": "Technology", "description": "Automation, platform efficiency and cost reduction.", "kpis": ["tech_efficiency_score", "variable_cost_per_order"]},
        ],
        "simulation_defaults_json": {
            "industry_code": "custom",
            "revenue_model": "generic_unit_sales",
            "base_fixed_overhead": "60000.00",
            "default_average_order_value": "800.00",
            "min_price_per_unit": "100.00",
            "max_price_per_unit": "50000.00",
            "platform_commission_rate": "0.55",
            "gross_margin_rate": "0.55",
            "delivery_fee_per_order": "0.00",
            "base_variable_delivery_cost": "100.00",
            "min_variable_delivery_cost": "45.00",
            "orders_per_active_customer": "1.50",
            "total_addressable_orders_per_turn": 10000,
            "delivery_capacity_cost_per_unit": "300.00",
            "team_capacity_cost_per_unit": "320.00",
            "base_cac": "320.00",
            "min_cac": "120.00",
            "initial_active_customers": 100,
            "initial_delivery_capacity": 250,
            "initial_team_capacity": 280,
            "initial_customer_retention_rate": "72.00",
            "initial_customer_satisfaction": "74.00",
            "initial_brand_reputation": "55.00",
            "initial_team_morale": "76.00",
            "initial_tech_efficiency_score": "55.00",
            "allow_negative_cash": False,
        },
        "kpi_definitions_json": [
            {"key": "unit_margin", "label": "Contribution per Unit", "unit": "INR"},
            {"key": "contribution_margin_percent", "label": "Contribution Margin", "unit": "%"},
            {"key": "fulfilment_rate", "label": "Delivery / Service Fulfilment", "unit": "%"},
        ],
        "crisis_rules_json": [
            {"code": "CRISIS_CASH_RUNWAY_PRESSURE", "category": "financial"},
            {"code": "CRISIS_DELIVERY_CAPACITY_OVERFLOW", "category": "operational"},
        ],
        "mission_templates_json": [
            {"code": "M1_LAUNCH_FOUNDATIONS", "title": "Validate Core Operations & Cash Discipline", "mission_type": "operations", "target_turn": 1},
            {"code": "M2_ACQUISITION_ENGINE", "title": "Launch Customer Acquisition Campaign", "mission_type": "marketing_arena", "target_turn": 2},
            {"code": "M3_SCALE_OPERATIONS", "title": "Scale Capacity & Customer Satisfaction", "mission_type": "operations", "target_turn": 3},
            {"code": "M4_PROFITABLE_GROWTH", "title": "Achieve Profitability & Reflect", "mission_type": "strategy_review", "target_turn": 4},
        ],
    },
]


def ensure_industry_configurations_seeded(db: Session) -> list[IndustryConfiguration]:
    """Idempotently seed all built-in reusable industry configurations."""
    existing = {row.code: row for row in db.scalars(select(IndustryConfiguration)).all()}
    created = False
    for spec in DEFAULT_INDUSTRY_CONFIGS:
        if spec["code"] not in existing:
            row = IndustryConfiguration(**spec)
            db.add(row)
            existing[spec["code"]] = row
            created = True
    if created:
        db.commit()
        for row in existing.values():
            db.refresh(row)
    return list(
        db.scalars(
            select(IndustryConfiguration)
            .where(IndustryConfiguration.is_active.is_(True))
            .order_by(IndustryConfiguration.name.asc())
        ).all()
    )


def get_industry_config_by_code(db: Session, code: str) -> IndustryConfiguration:
    """Resolve an active industry configuration by code (auto-seeding defaults if needed)."""
    ensure_industry_configurations_seeded(db)
    normalized = code.strip().lower()
    row = db.scalar(
        select(IndustryConfiguration).where(
            IndustryConfiguration.code == normalized,
            IndustryConfiguration.is_active.is_(True),
        )
    )
    if row is None:
        raise NotFoundError(f"Industry configuration '{code}' was not found.")
    return row


def infer_industry_code(industry_text: str) -> str:
    """Map free-text industry input cleanly to a supported reusable industry configuration code."""
    text = industry_text.strip().lower()
    if any(k in text for k in ("saas", "software", "b2b", "cloud", "subscription")):
        return "saas"
    if any(k in text for k in ("fintech", "finance", "payment", "banking", "lending", "wallet", "insurtech")):
        return "fintech"
    if any(k in text for k in ("edtech", "education", "learning", "course", "tutor", "school", "university")):
        return "edtech"
    if any(k in text for k in ("ecommerce", "e-commerce", "retail", "d2c", "marketplace", "shop", "commerce")):
        return "ecommerce"
    if any(k in text for k in ("agri", "farm", "crop", "agriculture", "dairy")):
        return "agritech"
    if any(k in text for k in ("food", "delivery", "restaurant", "cloud kitchen", "grocery")):
        return "foodtech"
    return "custom"
