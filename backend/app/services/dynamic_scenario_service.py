"""Dynamic Startup-Specific Questions, Conversations, Unexpected Problems & Decision Engine.

Enriches VentureVerse with living company activity without modifying frontend visuals:
- Industry-specific scenario & question templates (FoodTech, FinTech, Fashion/E-commerce, SaaS, EdTech, HealthTech, AgriTech, Logistics).
- 16 unexpected real-world business problem categories.
- 8 customer personalities with contextual conversations.
- 7 investor & boardroom deep-dive questions with adaptive follow-ups.
- All 8 business departments & 10 stakeholder roles.
- Multi-turn Gemini AI discussion with transparent deterministic fallback.
- Real deterministic Decimal consequences persisted directly into BusinessState and HQ Inbox.
"""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import Any

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.agents.provider import GeminiProvider, is_gemini_configured
from app.core.config import get_settings
from app.core.exceptions import (
    AIProviderRateLimitError,
    AIProviderResponseError,
    AIProviderUnavailableError,
    AuthorizationError,
    BadRequestError,
    ConflictError,
    NotFoundError,
)
from app.models.company import CompanyEmployee, CompanyMessage, CompanyScenarioEvent
from app.models.session import BusinessState, GameSession
from app.models.startup import Startup
from app.models.user import User
from app.schemas.dynamic_scenarios import (
    CompanyScenarioEventResponse,
    DiscussScenarioRequest,
    DiscussScenarioResponse,
    EscalationCheckResponse,
    GenerateScenarioRequest,
    RecommendedLearningActivity,
    ResolveScenarioRequest,
    ResolveScenarioResponse,
)
from app.services.company_life_service import (
    DEPT_TO_ROOM,
    _ensure_company_seeded,
    _resolve_active_session,
)
from app.services.game_service import _compute_level, _get_or_create_progress

logger = logging.getLogger(__name__)
TWO_DP = Decimal("0.01")


def _q(val: Decimal) -> Decimal:
    return val.quantize(TWO_DP, rounding=ROUND_HALF_UP)


def _clamp_pct(val: Decimal) -> Decimal:
    return _q(min(Decimal("100.00"), max(Decimal("5.00"), val)))


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class ScenarioDiscussionAIOutput(BaseModel):
    """Gemini structured output for contextual stakeholder follow-up & reasoning critique."""

    model_config = ConfigDict(extra="forbid")

    stakeholder_reply: str = Field(min_length=15, max_length=1200)
    follow_up_question: str = Field(min_length=10, max_length=400)
    reasoning_feedback: str = Field(min_length=10, max_length=500)


def _opt(
    key: str,
    label: str,
    description: str,
    approach: str,
    cash: str = "0.00",
    rev: str = "0.00",
    exp: str = "0.00",
    cust: int = 0,
    morale: int = 0,
    rep: int = 0,
    sat: int = 0,
    quality: int = 75,
    takeaway: str = "",
) -> dict[str, Any]:
    return {
        "option_key": key,
        "label": label,
        "description": description,
        "approach_type": approach,
        "estimated_cash_delta_inr": cash,
        "estimated_revenue_delta_inr": rev,
        "estimated_expense_delta_inr": exp,
        "customer_delta": cust,
        "morale_delta": morale,
        "reputation_delta": rep,
        "satisfaction_delta": sat,
        "quality_score": quality,
        "learning_takeaway": takeaway,
    }


# =============================================================================
# 1. RICH SCENARIO & QUESTION CATALOG (48+ distinct parameterized templates)
# =============================================================================
# Covers:
# - Industry-specific questions (foodtech, fintech, fashion, saas, edtech, healthtech, agritech, logistics)
# - All 16 unexpected business problems
# - All 8 customer personalities
# - All 7 investor & boardroom deep-dive questions
# - All 8 departments (Finance, Marketing, Sales, HR, Operations, Support, Technology, Management)

SCENARIO_CATALOG: list[dict[str, Any]] = [
    # --- FOODTECH INDUSTRY-SPECIFIC (3) ---
    {
        "template_key": "foodtech_delivery_cost_surge",
        "industries": ["foodtech"],
        "category": "expense_spike",
        "department": "Operations",
        "stakeholder_type": "manager",
        "stakeholder_name": "Karthik Nair",
        "stakeholder_role": "Operations Manager",
        "severity": "high",
        "min_difficulty": "beginner",
        "title": "Delivery Cost Per Order Surged by 24%",
        "situation": "Founder, fuel surcharges and single-order dispatches at {startup_name} pushed delivery cost per order up 24% while cash sits at ₹{cash}.",
        "why_it_matters": "If delivery cost exceeds contribution margin, scaling order volume actually accelerates cash burn.",
        "founder_prompt": "Why are delivery costs increasing, and how should we fix unit economics without hurting delivery speed?",
        "options": [
            _opt("batch_routes", "Enable Smart Order Batching", "Cluster nearby orders within 6-minute windows to cut per-order cost.", "analytical", cash="-12000.00", rev="18000.00", exp="-14000.00", cust=14, rep=4, sat=3, quality=92, takeaway="Order batching lowers last-mile unit cost while preserving delivery SLAs."),
            _opt("raise_fee", "Raise Delivery Fee by ₹15", "Pass fuel costs immediately to customers on all orders.", "defensive", cash="9000.00", rev="9000.00", cust=-12, rep=-5, sat=-6, quality=62, takeaway="Abrupt fee hikes protect short-term margin but trigger price-sensitive churn."),
            _opt("absorb_all", "Absorb All Costs Temporarily", "Keep fees unchanged and subsidize riders from cash reserves.", "passive", cash="-28000.00", exp="28000.00", cust=5, sat=2, quality=45, takeaway="Subsidizing negative unit economics drains runway without fixing root causes."),
        ],
    },
    {
        "template_key": "foodtech_restaurant_onboarding",
        "industries": ["foodtech"],
        "category": "declining_sales",
        "department": "Sales",
        "stakeholder_type": "partner",
        "stakeholder_name": "Chef Raghu Shetty",
        "stakeholder_role": "Restaurant Partner Owner",
        "severity": "medium",
        "min_difficulty": "beginner",
        "title": "Top Local Restaurants Hesitating to Join Platform",
        "situation": "Three popular Bengaluru kitchens declined {startup_name}'s onboarding pitch citing 25% commission fees and slow weekly payouts.",
        "why_it_matters": "Restaurant selection drives repeat food-delivery demand; weak supply limits customer acquisition.",
        "founder_prompt": "How will you attract more restaurants while keeping {startup_name}'s take-rate sustainable?",
        "options": [
            _opt("tiered_commission", "Offer Tiered Commission + 48h Payouts", "Start at 16% commission for 60 days with faster settlement for high-rated kitchens.", "collaborative", cash="-10000.00", rev="26000.00", cust=22, rep=7, sat=5, quality=94, takeaway="Aligning partner incentives (faster payouts + volume tiers) builds durable marketplace supply."),
            _opt("zero_commission", "Zero Commission Forever", "Waive all partner commissions to sign kitchens quickly.", "aggressive", cash="-18000.00", rev="-6000.00", cust=18, rep=4, quality=52, takeaway="Giving away core monetization creates unsustainable marketplace economics."),
            _opt("hold_firm", "Insist on 25% Standard Commission", "Refuse concessions and wait for kitchens to come around.", "rigid", cust=-6, rep=-4, quality=48, takeaway="Early marketplaces lack leverage to enforce incumbent commission rates."),
        ],
    },
    {
        "template_key": "foodtech_late_deliveries",
        "industries": ["foodtech"],
        "category": "customer_complaint",
        "department": "Operations",
        "stakeholder_type": "customer",
        "stakeholder_name": "Sneha Rao",
        "stakeholder_role": "Peak-Hour Customer",
        "customer_personality": "angry_escalated",
        "severity": "high",
        "min_difficulty": "beginner",
        "title": "Peak Dinner Late Deliveries Triggering Escalations",
        "situation": "18 dinner orders at {startup_name} arrived 35+ minutes late during rain, and angry customers are posting 1-star ratings.",
        "why_it_matters": "Food delivery lives on reliability; repeated late orders destroy retention and brand trust.",
        "founder_prompt": "What will you do about late deliveries tonight and structurally for next week?",
        "options": [
            _opt("proactive_sla", "Issue Proactive Credits + Dynamic ETA + Rain Rider Bonus", "Auto-credit affected customers, update realistic ETAs, and add ₹40 rain surge incentives for riders.", "customer_first", cash="-16000.00", rev="12000.00", exp="16000.00", cust=10, morale=5, rep=8, sat=9, quality=93, takeaway="Honest ETAs plus targeted rider incentives recover customer trust faster than silent delays."),
            _opt("template_apology", "Send Automated Apology Only", "Email a generic apology without refunds or operational changes.", "passive", cust=-14, rep=-9, sat=-10, quality=40, takeaway="Empty apologies without operational fixes accelerate customer churn."),
            _opt("pause_zone", "Shut Down High-Rain Zones", "Stop accepting orders in congested areas during rain.", "defensive", rev="-12000.00", cust=-5, rep=-2, sat=1, quality=68, takeaway="Capping demand protects SLA quality short-term but forfeits peak revenue."),
        ],
    },
    {
        "template_key": "foodtech_food_quality_complaint",
        "industries": ["foodtech"],
        "category": "product_quality",
        "department": "Support",
        "stakeholder_type": "customer",
        "stakeholder_name": "Pranav Kulkarni",
        "stakeholder_role": "Repeat Dinner Customer",
        "customer_personality": "defect_reporter",
        "severity": "high",
        "min_difficulty": "beginner",
        "title": "Spilled & Cold Meals Reported from Two Partner Kitchens",
        "situation": "11 customers at {startup_name} reported cold, leaking packaging from two high-volume partner kitchens tonight.",
        "why_it_matters": "Even when partner kitchens cause packaging defects, customers blame your delivery brand.",
        "founder_prompt": "How will you recover affected customers and enforce quality standards with partner kitchens?",
        "options": [
            _opt("tamper_seal_audit", "Refund Affected Orders + Mandate Tamper-Proof Insulated Packaging", "Credit impacted customers immediately and co-fund leak-proof packaging standards for top kitchens.", "quality_first", cash="-11000.00", rev="16000.00", exp="11000.00", cust=12, rep=8, sat=9, quality=95, takeaway="Owning end-to-end customer quality protects marketplace retention even when partners slip."),
            _opt("blame_restaurant", "Tell Customers to Contact the Restaurant Directly", "Deflect responsibility onto the partner kitchen.", "defensive", cust=-12, rep=-10, sat=-11, quality=32, takeaway="Deflecting blame onto marketplace partners destroys platform trust."),
        ],
    },

    # --- FINTECH INDUSTRY-SPECIFIC (3) ---
    {
        "template_key": "fintech_customer_trust",
        "industries": ["fintech"],
        "category": "declining_sales",
        "department": "Marketing",
        "stakeholder_type": "customer",
        "stakeholder_name": "Arvind Menon",
        "stakeholder_role": "Prospective SMB FinTech User",
        "customer_personality": "competitor_comparer",
        "severity": "high",
        "min_difficulty": "beginner",
        "title": "Prospective Users Hesitate to Link Bank Accounts",
        "situation": "71% of signups at {startup_name} drop off at the KYC & bank-linking screen because they do not recognize the brand yet.",
        "why_it_matters": "In FinTech, trust is the primary conversion funnel bottleneck—no trust means zero active transactions.",
        "founder_prompt": "How will you build customer trust so users confidently complete onboarding?",
        "options": [
            _opt("trust_transparency", "Publish Security Audit + Sandbox Mode + RBI-Compliant Badges", "Let users preview dashboards with sample data first and clearly explain read-only bank permissions.", "trust_first", cash="-15000.00", rev="28000.00", cust=24, rep=10, sat=8, quality=95, takeaway="Reducing perceived risk with transparency and try-before-linking lifts FinTech activation."),
            _opt("cashback_bribe", "Offer ₹500 Signup Cashback", "Pay users heavily to complete KYC regardless of retention.", "aggressive", cash="-35000.00", exp="35000.00", cust=15, rep=-2, quality=54, takeaway="Cashback attracts bonus-hunters rather than solving underlying trust barriers."),
            _opt("skip_kyc", "Remove Security Verification Steps", "Make onboarding faster by skipping verification prompts.", "reckless", cash="-20000.00", rep=-12, sat=-8, quality=25, takeaway="Weakening compliance in FinTech creates severe regulatory and fraud exposure."),
        ],
    },
    {
        "template_key": "fintech_financial_risk",
        "industries": ["fintech"],
        "category": "compliance_issue",
        "department": "Finance",
        "stakeholder_type": "manager",
        "stakeholder_name": "Rohan Deshmukh",
        "stakeholder_role": "Finance & Risk Manager",
        "severity": "high",
        "min_difficulty": "intermediate",
        "title": "Rising Chargeback & Settlement Exposure",
        "situation": "Unverified merchant payouts at {startup_name} caused a 4.2% chargeback rate, threatening ₹{cash} in operating reserves.",
        "why_it_matters": "Uncontrolled settlement risk can freeze payment gateway partnerships and wipe out seed capital.",
        "founder_prompt": "How will you reduce financial risk without freezing legitimate customers?",
        "options": [
            _opt("tiered_limits", "Implement Risk-Tiered Payout Limits & Automated Velocity Checks", "Keep instant payouts for verified accounts while holding T+2 settlement on new high-value transfers.", "analytical", cash="-10000.00", rev="20000.00", exp="-8000.00", cust=8, rep=7, sat=4, quality=94, takeaway="Risk-tiered controls protect capital while preserving frictionless UX for trusted users."),
            _opt("freeze_all", "Freeze All Payouts for 7 Days", "Hold every customer transfer manually.", "defensive", cust=-18, rep=-10, sat=-11, quality=46, takeaway="Blanket freezes punish good customers and cause immediate reputational damage."),
            _opt("ignore_spike", "Keep Instant Payouts Unrestricted", "Hope chargebacks stabilize as volume grows.", "reckless", cash="-42000.00", exp="42000.00", rep=-8, quality=22, takeaway="Fraud scales faster than organic volume when velocity limits are absent."),
        ],
    },
    {
        "template_key": "fintech_suspicious_transactions",
        "industries": ["fintech"],
        "category": "cybersecurity_incident",
        "department": "Technology",
        "stakeholder_type": "employee",
        "stakeholder_name": "Divya Menon",
        "stakeholder_role": "Product & Security Lead",
        "severity": "critical",
        "min_difficulty": "intermediate",
        "title": "Cluster of Suspicious Midnight Transactions Detected",
        "situation": "Security logs at {startup_name} flagged 47 rapid micro-transfers from newly created accounts using rotating IP addresses.",
        "why_it_matters": "Money-laundering or card-testing attacks trigger bank fines, gateway suspension, and regulatory penalties.",
        "founder_prompt": "How will you handle these suspicious transactions right now?",
        "options": [
            _opt("isolate_audit", "Quarantine Flagged Accounts + Enforce Step-Up MFA + File Risk Log", "Freeze only anomalous accounts, require OTP/MFA re-verification, and audit gateway rules.", "structured", cash="-12000.00", exp="12000.00", rep=9, sat=4, morale=4, quality=96, takeaway="Targeted containment plus MFA stops fraud rings cleanly while preserving regulator trust."),
            _opt("silent_refund", "Quietly Reverse Transactions Without Logging", "Hide the incident to avoid alerting partners.", "risky", cash="-25000.00", rep=-11, quality=30, takeaway="Concealing suspicious activity violates financial compliance and invites heavier penalties."),
            _opt("shut_platform", "Take Entire Platform Offline for 48 Hours", "Disable all user access during manual investigation.", "defensive", rev="-22000.00", cust=-15, rep=-7, sat=-9, quality=52, takeaway="Full downtime should be a last resort when account-level isolation suffices."),
        ],
    },

    # --- FASHION / ECOMMERCE INDUSTRY-SPECIFIC (3) ---
    {
        "template_key": "fashion_unsold_inventory",
        "industries": ["fashion", "ecommerce"],
        "category": "inventory_shortage",
        "department": "Operations",
        "stakeholder_type": "manager",
        "stakeholder_name": "Karthik Nair",
        "stakeholder_role": "Operations & Inventory Manager",
        "severity": "high",
        "min_difficulty": "beginner",
        "title": "Seasonal Unsold Inventory Locking Up Cash",
        "situation": "42% of last season's SKUs at {startup_name} remain unsold in the warehouse, tying up working capital while cash is ₹{cash}.",
        "why_it_matters": "Dead inventory consumes storage fees and prevents funding new high-demand collections.",
        "founder_prompt": "How will you reduce unsold inventory without permanently cheapening your brand?",
        "options": [
            _opt("curated_bundles", "Launch Curated Style Bundles & Private VIP Archive Sale", "Pair slow-moving pieces with bestsellers and offer members-only clearance.", "strategic", cash="24000.00", rev="32000.00", exp="-6000.00", cust=16, rep=5, sat=6, quality=93, takeaway="Bundling and VIP archive sales convert dead stock into cash while protecting brand equity."),
            _opt("flat_70_off", "Slash Everything 70% Sitewide", "Run an emergency public fire sale.", "aggressive", cash="15000.00", rev="15000.00", cust=10, rep=-8, quality=58, takeaway="Deep public discounting trains customers never to pay full price."),
            _opt("hold_warehouse", "Hold Stock Until Next Year", "Keep paying storage fees and wait.", "passive", cash="-16000.00", exp="16000.00", quality=38, takeaway="Seasonal fashion depreciates rapidly while warehouse costs compound."),
        ],
    },
    {
        "template_key": "fashion_brand_competition",
        "industries": ["fashion", "ecommerce"],
        "category": "competitor_price_cut",
        "department": "Marketing",
        "stakeholder_type": "manager",
        "stakeholder_name": "Ananya Iyer",
        "stakeholder_role": "Marketing Manager",
        "severity": "medium",
        "min_difficulty": "beginner",
        "title": "Established Fashion Brands Undercutting Prices",
        "situation": "Two major retail chains launched lookalike collections 20% cheaper than {startup_name}, slowing weekly orders.",
        "why_it_matters": "Competing solely on price against incumbents with scale advantages is a losing game for a startup.",
        "founder_prompt": "Why are sales declining, and how will you compete with established brands?",
        "options": [
            _opt("niche_story", "Double Down on Niche Craftsmanship, Fit Guarantee & Creator Collabs", "Differentiate via fabric quality, free size exchange, and micro-influencer storytelling.", "differentiation", cash="-14000.00", rev="30000.00", cust=20, rep=9, sat=7, quality=94, takeaway="Startups beat incumbents through sharp differentiation, community trust, and superior service."),
            _opt("price_war", "Cut Prices 25% Below Incumbents", "Match and beat big-brand pricing despite thinner margins.", "reactive", cash="-22000.00", rev="10000.00", exp="12000.00", cust=8, rep=-3, quality=50, takeaway="Price wars favor whichever competitor has the deepest balance sheet."),
            _opt("cut_ads", "Pause All Marketing Until Season Ends", "Stop spending and hope organic traffic recovers.", "passive", rev="-15000.00", cust=-10, quality=42, takeaway="Disappearing from customer awareness accelerates market share loss."),
        ],
    },

    # --- SAAS / EDTECH / HEALTHTECH / AGRITECH / LOGISTICS INDUSTRY-SPECIFIC (4) ---
    {
        "template_key": "saas_enterprise_churn_risk",
        "industries": ["saas", "technology"],
        "category": "declining_sales",
        "department": "Sales",
        "stakeholder_type": "customer",
        "stakeholder_name": "Nikhil Verma",
        "stakeholder_role": "VP Operations (Key B2B Account)",
        "customer_personality": "competitor_comparer",
        "severity": "high",
        "min_difficulty": "intermediate",
        "title": "Anchor B2B Account Threatening Non-Renewal",
        "situation": "A key subscriber at {startup_name} says their team barely uses 30% of features and is evaluating a cheaper SaaS rival.",
        "why_it_matters": "B2B churn erodes recurring revenue and raises net customer acquisition costs dramatically.",
        "founder_prompt": "How will you save this account and fix product adoption across similar customers?",
        "options": [
            _opt("csm_onboarding", "Run Dedicated Onboarding Workshop + Usage Playbook", "Assign product & support to configure workflows and track weekly activation.", "customer_success", cash="-8000.00", rev="34000.00", cust=6, rep=8, sat=9, quality=95, takeaway="Proactive onboarding solves adoption churn far better than panic discounting."),
            _opt("50_discount", "Give 50% Renewal Discount", "Cut subscription price in half without fixing low usage.", "reactive", rev="-12000.00", quality=55, takeaway="Discounting an unused product only delays churn by one billing cycle."),
            _opt("let_churn", "Accept Cancellation Without Exit Interview", "Move on and focus only on new leads.", "passive", rev="-26000.00", cust=-5, rep=-4, quality=38, takeaway="Ignoring churn reasons leaves a leaky bucket in recurring revenue."),
        ],
    },
    {
        "template_key": "saas_server_cost_spike",
        "industries": ["saas", "technology"],
        "category": "expense_spike",
        "department": "Technology",
        "stakeholder_type": "employee",
        "stakeholder_name": "Divya Menon",
        "stakeholder_role": "Product & Cloud Lead",
        "severity": "high",
        "min_difficulty": "intermediate",
        "title": "Cloud & API Infrastructure Bill Doubled This Month",
        "situation": "Unoptimized analytics queries and idle staging clusters pushed {startup_name}'s cloud bill up 95% while cash is ₹{cash}.",
        "why_it_matters": "High SaaS gross margins (75%+) collapse quickly if cloud unit costs grow faster than ARR.",
        "founder_prompt": "How will you bring cloud infrastructure expenses back under control without hurting uptime?",
        "options": [
            _opt("cache_rightsize", "Add Redis Query Caching + Auto-Scale Down Idle Clusters", "Optimize top 5 heavy SQL queries and schedule non-prod auto-shutdown.", "finops", cash="14000.00", exp="-18000.00", morale=4, rep=4, quality=95, takeaway="FinOps discipline (caching + right-sizing) protects SaaS gross margins at scale."),
            _opt("throttle_users", "Hard-Throttle Paid Customer APIs", "Cut server spend by restricting active paying users.", "harmful", cust=-10, rep=-8, sat=-10, quality=38, takeaway="Degrading paid customer experience to save cloud costs triggers costly churn."),
        ],
    },
    {
        "template_key": "edtech_completion_drop",
        "industries": ["edtech"],
        "category": "product_quality",
        "department": "Product",
        "stakeholder_type": "customer",
        "stakeholder_name": "Kavya Nair",
        "stakeholder_role": "Enrolled Student",
        "customer_personality": "feature_suggester",
        "severity": "medium",
        "min_difficulty": "beginner",
        "title": "Course Completion Rate Dropped Below 35%",
        "situation": "Learners at {startup_name} love Module 1 but drop out halfway due to long passive videos and lack of practical feedback.",
        "why_it_matters": "Low completion kills word-of-mouth referrals and institutional renewals.",
        "founder_prompt": "How should we redesign the learning experience to boost completion and outcomes?",
        "options": [
            _opt("micro_projects", "Break Lessons into 8-Minute Interactive Challenges + Peer Check-ins", "Add hands-on milestones and automated progress nudges.", "product_led", cash="-10000.00", rev="24000.00", cust=18, rep=8, sat=10, quality=94, takeaway="Active bite-sized practice drives dramatically higher learner retention."),
            _opt("longer_videos", "Add More Lecture Hours", "Record 20 extra hours of theoretical lectures.", "misaligned", cash="-14000.00", sat=-4, quality=44, takeaway="More passive content worsens cognitive fatigue instead of improving engagement."),
        ],
    },
    {
        "template_key": "healthtech_privacy_audit",
        "industries": ["healthtech"],
        "category": "compliance_issue",
        "department": "Technology",
        "stakeholder_type": "partner",
        "stakeholder_name": "Dr. Sunita Deshpande",
        "stakeholder_role": "Clinic Network Director",
        "severity": "high",
        "min_difficulty": "intermediate",
        "title": "Partner Clinics Demand Patient Data Encryption Proof",
        "situation": "A 12-clinic hospital group wants to sign with {startup_name} but requires role-based access logs and encrypted patient records.",
        "why_it_matters": "Healthcare buyers cannot legally deploy software without verifiable data protection.",
        "founder_prompt": "How will you address the clinic network's security & compliance requirements?",
        "options": [
            _opt("hipaa_grade", "Ship Audit Logging + Encryption-at-Rest Verification", "Prioritize a 2-week security sprint and share the verification report.", "compliant", cash="-16000.00", rev="48000.00", cust=15, rep=11, sat=7, quality=96, takeaway="Investing early in healthcare compliance unlocks high-value enterprise partnerships."),
            _opt("delay_security", "Ask Clinics to Waive Security Clauses", "Push sales without engineering compliance upgrades.", "risky", rep=-8, quality=35, takeaway="Enterprise healthcare partners never waive patient privacy mandates."),
        ],
    },
    {
        "template_key": "healthtech_patient_trust",
        "industries": ["healthtech"],
        "category": "customer_complaint",
        "department": "Support",
        "stakeholder_type": "customer",
        "stakeholder_name": "Meena Krishnan",
        "stakeholder_role": "Telehealth Patient",
        "customer_personality": "angry_escalated",
        "severity": "high",
        "min_difficulty": "beginner",
        "title": "Patients Report Missed Doctor Tele-Consultation Slots",
        "situation": "Several patients on {startup_name} waited 40 minutes for scheduled doctor consultations that were rescheduled without notice.",
        "why_it_matters": "Patient trust and clinical reliability are non-negotiable in healthcare startups.",
        "founder_prompt": "How will you restore patient trust and fix doctor slot reliability?",
        "options": [
            _opt("backup_clinician", "Add On-Call Backup Doctor Pool + Automated SMS Reschedule & Fee Waiver", "Guarantee <10 min handoff to an on-call clinician and waive fees for affected patients.", "patient_first", cash="-12000.00", rev="20000.00", cust=14, rep=10, sat=10, quality=96, takeaway="Backup clinical coverage and transparent communication build lasting healthcare trust."),
            _opt("no_refund_policy", "Keep Consultation Fees and Tell Patients to Rebook", "Enforce a strict no-refund policy despite clinician no-shows.", "harmful", cust=-14, rep=-12, sat=-12, quality=25, takeaway="Penalizing patients for platform reliability failures permanently destroys clinical credibility."),
        ],
    },
    {
        "template_key": "logistics_fleet_bottleneck",
        "industries": ["logistics", "cleantech", "agritech"],
        "category": "supplier_delay",
        "department": "Operations",
        "stakeholder_type": "supplier",
        "stakeholder_name": "Mahesh Gowda",
        "stakeholder_role": "Fleet & Cold-Chain Vendor",
        "severity": "high",
        "min_difficulty": "beginner",
        "title": "EV Charging & Cold-Chain Supplier Delay",
        "situation": "Your primary vendor at {startup_name} delayed 5 battery-swap units by 10 days, threatening daily fulfillment capacity.",
        "why_it_matters": "Single-supplier dependency creates operational paralysis when demand spikes.",
        "founder_prompt": "How will you protect customer deliveries while resolving the vendor bottleneck?",
        "options": [
            _opt("dual_vendor", "Contract Backup Local Vendor + Shift Staggered Dispatch", "Split fleet charging across a secondary vendor and stagger peak routes.", "resilient", cash="-14000.00", rev="18000.00", cust=10, rep=6, sat=5, quality=93, takeaway="Multi-sourcing critical suppliers protects operational continuity."),
            _opt("wait_vendor", "Wait 10 Days for Original Supplier", "Delay customer orders until equipment arrives.", "passive", rev="-20000.00", cust=-14, rep=-8, sat=-9, quality=38, takeaway="Passive waiting converts a supplier issue into permanent customer loss."),
        ],
    },

    # --- UNIVERSAL UNEXPECTED BUSINESS PROBLEMS (ALL 16 CATEGORIES COVERED) ---
    {
        "template_key": "prob_marketing_clicks_low_conv",
        "industries": ["all"],
        "category": "marketing_failure",
        "department": "Marketing",
        "stakeholder_type": "employee",
        "stakeholder_name": "Ananya Iyer",
        "stakeholder_role": "Marketing Manager",
        "severity": "medium",
        "min_difficulty": "beginner",
        "title": "High Ad Clicks, Very Low Conversions",
        "situation": "Sir, our marketing campaign for {startup_name} is generating strong clicks, but conversions are very low (1.1%) while expenses are ₹{expenses}.",
        "why_it_matters": "Paying for traffic that fails to convert burns marketing budget and inflates CAC.",
        "founder_prompt": "Should we change the ad campaign targeting, improve the landing page checkout, or run a split diagnostic?",
        "options": [
            _opt("funnel_audit", "Audit Checkout Funnel + A/B Test Landing Page & Targeting", "Pause lowest-converting ad sets, simplify onboarding copy, and test a clearer value proposition.", "analytical", cash="-8000.00", rev="28000.00", exp="-6000.00", cust=22, rep=6, sat=5, quality=95, takeaway="High clicks + low conversion signals a landing-page, pricing, or audience-message mismatch—diagnose before scaling spend."),
            _opt("double_budget", "Double Ad Spend Immediately", "Spend ₹40,000 more hoping volume fixes conversion.", "reckless", cash="-40000.00", exp="40000.00", cust=6, quality=35, takeaway="Scaling broken funnels multiplies cash burn instead of revenue."),
            _opt("kill_marketing", "Shut Down All Campaigns Completely", "Stop every marketing channel for the rest of the month.", "defensive", rev="-12000.00", cust=-8, quality=52, takeaway="Stopping all acquisition halts growth learning; iterate rather than quit."),
        ],
    },
    {
        "template_key": "prob_sudden_cash_shortage",
        "industries": ["all"],
        "category": "cash_shortage",
        "department": "Finance",
        "stakeholder_type": "manager",
        "stakeholder_name": "Rohan Deshmukh",
        "stakeholder_role": "Finance Manager",
        "severity": "critical",
        "min_difficulty": "beginner",
        "title": "Sudden Cash Flow Crunch Before Payroll",
        "situation": "Founder, two B2B invoices worth ₹85,000 are overdue and {startup_name}'s available cash is ₹{cash} with payroll due in 9 days.",
        "why_it_matters": "Profitable startups still die from cash-timing mismatches if payroll cannot be met.",
        "founder_prompt": "How will you bridge this cash shortage immediately and prevent future liquidity crunches?",
        "options": [
            _opt("collect_trim", "Accelerate Receivable Collection (3% Early-Pay Discount) + Defer Non-Essential Spend", "Call overdue clients today, offer a small early-settlement incentive, and pause non-core subscriptions.", "disciplined", cash="42000.00", rev="12000.00", exp="-18000.00", morale=4, rep=5, quality=95, takeaway="Working-capital discipline (faster collections + variable cost control) saves runway without dilution."),
            _opt("delay_payroll", "Delay Employee Salaries by 2 Weeks", "Conserve cash by postponing payroll.", "harmful", morale=-18, rep=-8, quality=32, takeaway="Missing payroll destroys team trust and triggers key resignations."),
            _opt("high_interest_loan", "Take Emergency 36% Short-Term Loan", "Borrow expensive emergency cash with no spending cuts.", "risky", cash="50000.00", exp="24000.00", quality=55, takeaway="Predatory debt masks cash-management problems and compounds burn."),
        ],
    },
    {
        "template_key": "prob_key_employee_resignation",
        "industries": ["all"],
        "category": "employee_resignation",
        "department": "HR",
        "stakeholder_type": "manager",
        "stakeholder_name": "Priya Kulkarni",
        "stakeholder_role": "HR Manager",
        "severity": "high",
        "min_difficulty": "intermediate",
        "title": "Lead Engineer & Operations Specialist Considering Resignation",
        "situation": "A top performer at {startup_name} received a competing offer citing 65-hour weeks and unclear career growth (current team morale: {morale}%).",
        "why_it_matters": "Losing core institutional knowledge delays product launches and lowers morale across the entire team.",
        "founder_prompt": "How will you respond to this resignation risk while keeping compensation sustainable?",
        "options": [
            _opt("growth_plan", "1-on-1 Retention Meeting: Rebalance Workload + Performance Equity/Bonus Path", "Listen to burnout drivers, delegate repetitive tasks, and tie a structured bonus to clear milestones.", "empathetic", cash="-10000.00", exp="10000.00", morale=12, rep=4, quality=94, takeaway="People stay for autonomy, manageable workload, and clear growth—not just reactive cash."),
            _opt("guilt_trip", "Remind Them of Startup Loyalty Without Changes", "Refuse any workload or compensation adjustment.", "dismissive", morale=-14, rep=-5, quality=34, takeaway="Ignoring burnout leads to attrition and word-of-mouth hiring damage."),
            _opt("overpay_panic", "Double Their Salary Overnight", "Match 2x salary without team alignment.", "reactive", cash="-35000.00", exp="35000.00", morale=-4, quality=52, takeaway="Panic counter-offers distort pay equity and strain startup runway."),
        ],
    },
    {
        "template_key": "prob_product_quality_defect",
        "industries": ["all"],
        "category": "product_quality",
        "department": "Technology",
        "stakeholder_type": "employee",
        "stakeholder_name": "Divya Menon",
        "stakeholder_role": "Product & Technology Lead",
        "severity": "high",
        "min_difficulty": "beginner",
        "title": "Critical Release Bug Causing Checkout Failures",
        "situation": "Our latest deployment at {startup_name} introduced a bug failing 19% of mobile checkouts across {customers} active customers.",
        "why_it_matters": "Broken checkout flows directly destroy revenue and waste marketing spend.",
        "founder_prompt": "Should we roll back immediately, hotfix live in production, or wait for Monday's sprint?",
        "options": [
            _opt("rollback_qa", "Immediate Rollback + Automated Regression Test + Customer Notice", "Restore the last stable build in 10 minutes, add test coverage, and notify affected users.", "engineering_discipline", cash="-6000.00", rev="16000.00", cust=8, morale=5, rep=7, sat=7, quality=96, takeaway="Fast rollbacks plus automated regression tests protect revenue and engineering reliability."),
            _opt("hotfix_untested", "Push Untested Hotfix Directly to Production", "Patch live code under pressure without staging tests.", "risky", cash="-12000.00", rep=-6, sat=-6, quality=46, takeaway="Untested production patches frequently introduce secondary outages."),
            _opt("wait_monday", "Wait Until Next Week's Scheduled Release", "Leave checkout broken over the weekend.", "negligent", rev="-28000.00", cust=-16, rep=-11, sat=-12, quality=24, takeaway="Ignoring revenue-blocking defects compounds both financial and brand damage."),
        ],
    },
    {
        "template_key": "prob_supplier_delay_universal",
        "industries": ["all"],
        "category": "supplier_delay",
        "department": "Operations",
        "stakeholder_type": "supplier",
        "stakeholder_name": "Ramesh Agarwal",
        "stakeholder_role": "Key Vendor Account Manager",
        "severity": "medium",
        "min_difficulty": "beginner",
        "title": "Core Vendor Announces 7-Day Supply Delay",
        "situation": "Your key supplier notified {startup_name} that port congestion will delay critical fulfillment inputs by 7 days.",
        "why_it_matters": "Unmitigated supply delays break customer promises and force costly order cancellations.",
        "founder_prompt": "How will you handle this supplier delay to protect customer commitments?",
        "options": [
            _opt("backup_supplier", "Activate Secondary Local Supplier + Proactive Customer Updates", "Pay a small premium for partial backup inventory and inform customers early.", "proactive", cash="-11000.00", rev="14000.00", cust=6, rep=6, sat=5, quality=92, takeaway="Backup vendors and transparent communication turn supply shocks into trust builders."),
            _opt("silent_delay", "Say Nothing and Let Orders Arrive Late", "Avoid difficult customer emails.", "passive", cust=-12, rep=-9, sat=-10, quality=36, takeaway="Silence during fulfillment delays creates far more anger than honest updates."),
        ],
    },
    {
        "template_key": "prob_competitor_price_cut_universal",
        "industries": ["all"],
        "category": "competitor_price_cut",
        "department": "Sales",
        "stakeholder_type": "manager",
        "stakeholder_name": "Vikram Malhotra",
        "stakeholder_role": "Sales Manager",
        "severity": "high",
        "min_difficulty": "intermediate",
        "title": "Funded Competitor Slashed Prices by 30%",
        "situation": "A well-funded rival just launched a 30% discount campaign targeting {startup_name}'s exact customer segment.",
        "why_it_matters": "Knee-jerk discounting destroys margins, while ignoring the threat risks losing price-sensitive deals.",
        "founder_prompt": "How should Sales respond to the competitor's 30% price cut?",
        "options": [
            _opt("value_bundle", "Defend Value with Annual Bundles, SLA Guarantee & Loyalty Perks", "Keep headline pricing intact while offering bundled onboarding and faster support.", "strategic", cash="-8000.00", rev="26000.00", cust=15, rep=8, sat=6, quality=94, takeaway="Competing on total delivered value preserves unit margins better than matching price cuts."),
            _opt("match_30", "Slash Prices 30% Across All Plans", "Engage in a direct price war immediately.", "reactive", cash="-18000.00", rev="-10000.00", cust=10, quality=50, takeaway="Direct price wars drain seed capital against better-funded incumbents."),
        ],
    },
    {
        "template_key": "prob_investor_rejection",
        "industries": ["all"],
        "category": "investor_rejection",
        "department": "Boardroom",
        "stakeholder_type": "investor",
        "stakeholder_name": "Siddharth Verma",
        "stakeholder_role": "Seed Investor Partner",
        "severity": "high",
        "min_difficulty": "intermediate",
        "title": "Lead Seed Investor Passed on Term Sheet",
        "situation": "After reviewing {startup_name}'s deck, a target VC passed citing high customer acquisition cost relative to ₹{revenue} revenue.",
        "why_it_matters": "Fundraising rejections test founder resilience and often contain valuable diagnostic signals.",
        "founder_prompt": "How will you respond to this investor rejection and strengthen your next pitch?",
        "options": [
            _opt("extract_feedback", "Ask for Specific Metric Benchmarks + Run 30-Day Unit Economics Sprint", "Thank the investor, tighten CAC payback, and approach 5 targeted angels with improved traction.", "resilient", cash="-5000.00", rev="22000.00", cust=14, rep=8, morale=5, quality=95, takeaway="Treating investor rejections as metric feedback accelerates product-market fit and fundraising readiness."),
            _opt("ignore_metrics", "Blame the Market and Pitch 30 More VCs Unchanged", "Send the exact same deck without fixing unit economics.", "stubborn", morale=-5, rep=-4, quality=42, takeaway="Repeating an unvalidated pitch wastes founder time and burns investor goodwill."),
        ],
    },
    {
        "template_key": "prob_missed_deadline",
        "industries": ["all"],
        "category": "missed_deadline",
        "department": "Management",
        "stakeholder_type": "secretary",
        "stakeholder_name": "Meera Kapoor",
        "stakeholder_role": "Virtual Secretary & Chief of Staff",
        "severity": "medium",
        "min_difficulty": "beginner",
        "title": "Major Launch Milestone Missed by 5 Days",
        "situation": "Founder, the Q2 launch milestone at {startup_name} slipped by 5 days due to unclear cross-department handoffs between Product and Marketing.",
        "why_it_matters": "Missed deadlines erode team accountability and waste pre-scheduled launch campaigns.",
        "founder_prompt": "How will you reset execution discipline without demoralizing your team?",
        "options": [
            _opt("blameless_retro", "Run Blameless Post-Mortem + Weekly Owner Checkpoints + Scoped MVP Launch", "Ship the core 80% milestone immediately and assign single owners per deliverable.", "leadership", rev="18000.00", morale=8, rep=5, quality=94, takeaway="Clear ownership and tight scope prevent recurring schedule slips while keeping morale high."),
            _opt("public_blame", "Reprimand Department Leads Publicly", "Escalate pressure without fixing handoff processes.", "toxic", morale=-15, rep=-4, quality=30, takeaway="Blame cultures hide risks earlier rather than improving execution speed."),
        ],
    },
    {
        "template_key": "prob_negative_reviews",
        "industries": ["all"],
        "category": "negative_reviews",
        "department": "Support",
        "stakeholder_type": "manager",
        "stakeholder_name": "Neha Joshi",
        "stakeholder_role": "Customer Support Lead",
        "severity": "high",
        "min_difficulty": "beginner",
        "title": "Viral Social Media Thread of Negative Reviews",
        "situation": "A frustrated customer thread about slow support tickets at {startup_name} reached 14,000 views overnight.",
        "why_it_matters": "Public review sentiment directly impacts organic conversion rates and partner credibility.",
        "founder_prompt": "How will you respond publicly and fix the underlying support backlog?",
        "options": [
            _opt("transparent_fix", "Publish Honest Founder Response + Clear Ticket Backlog in 24h", "Acknowledge the gap publicly without defensiveness, resolve every open ticket, and share the fix.", "authentic", cash="-9000.00", rev="15000.00", cust=10, rep=10, sat=9, quality=95, takeaway="Fast, humble accountability often converts public critics into loyal advocates."),
            _opt("delete_comments", "Delete Comments and Threaten Legal Action", "Attempt to silence critics online.", "defensive", rep=-16, sat=-12, cust=-15, quality=20, takeaway="Censoring legitimate customer feedback triggers severe backlash (Streisand effect)."),
        ],
    },
    {
        "template_key": "prob_inventory_capacity_crunch",
        "industries": ["all"],
        "category": "inventory_shortage",
        "department": "Operations",
        "stakeholder_type": "manager",
        "stakeholder_name": "Karthik Nair",
        "stakeholder_role": "Operations Manager",
        "severity": "high",
        "min_difficulty": "intermediate",
        "title": "Sudden Demand Surge Exceeding 100% Capacity",
        "situation": "A local newsletter featured {startup_name}, causing a 2.5x order spike that exceeds current fulfillment/inventory capacity.",
        "why_it_matters": "Unmanaged growth spikes cause fulfillment collapse and convert excited new buyers into angry detractors.",
        "founder_prompt": "How will you manage this sudden capacity crunch?",
        "options": [
            _opt("waitlist_overtime", "Enable Priority Waitlist + Temporary Shift Capacity + Honest Lead Times", "Capture every lead transparently while scaling fulfillment smoothly over 72 hours.", "controlled_scale", cash="-12000.00", rev="38000.00", cust=28, rep=8, sat=6, quality=94, takeaway="Controlled waitlists preserve customer delight while turning demand spikes into retained growth."),
            _opt("overpromise", "Accept Every Order with Standard 24h Promise", "Take money upfront knowing half the orders will fail.", "reckless", cash="20000.00", rev="20000.00", cust=-10, rep=-12, sat=-14, quality=35, takeaway="Overpromising during a stockout destroys long-term lifetime value."),
        ],
    },
    {
        "template_key": "prob_cybersecurity_phishing",
        "industries": ["all"],
        "category": "cybersecurity_incident",
        "department": "Technology",
        "stakeholder_type": "employee",
        "stakeholder_name": "Divya Menon",
        "stakeholder_role": "Product & Technology Lead",
        "severity": "critical",
        "min_difficulty": "advanced",
        "title": "Phishing Attempt Targeted Finance Credentials",
        "situation": "An attacker impersonated a vendor and attempted to access {startup_name}'s billing dashboard; no funds moved yet, but an employee clicked the link.",
        "why_it_matters": "Credential compromise can drain startup bank accounts and expose customer data within minutes.",
        "founder_prompt": "What immediate security containment and prevention steps will you authorize?",
        "options": [
            _opt("rotate_mfa", "Force Session Revocation + Hardware/App MFA + Security Drill", "Rotate all credentials immediately, enforce mandatory MFA, and run a 20-minute team phishing drill.", "security_first", cash="-9000.00", exp="9000.00", rep=7, morale=3, quality=96, takeaway="Immediate credential rotation plus mandatory MFA neutralizes phishing risks cheaply."),
            _opt("ignore_no_loss", "Do Nothing Since No Money Was Stolen", "Resume normal work without rotating passwords.", "negligent", cash="-35000.00", rep=-12, quality=20, takeaway="Stolen credentials are often exploited days later if sessions are not revoked immediately."),
        ],
    },
    {
        "template_key": "prob_compliance_gst_notice",
        "industries": ["all"],
        "category": "compliance_issue",
        "department": "Finance",
        "stakeholder_type": "manager",
        "stakeholder_name": "Rohan Deshmukh",
        "stakeholder_role": "Finance Manager",
        "severity": "high",
        "min_difficulty": "intermediate",
        "title": "Tax & Regulatory Filing Discrepancy Notice",
        "situation": "An automated GST/tax reconciliation check flagged ₹18,500 in mismatched vendor invoices for {startup_name} due within 10 days.",
        "why_it_matters": "Late statutory compliance triggers compounding penalties and blocks institutional due diligence.",
        "founder_prompt": "How will you resolve this compliance notice cleanly?",
        "options": [
            _opt("ca_reconcile", "Engage CA Reconciliation + Automate Monthly Invoice Audits", "Reconcile and file the corrected return within 5 days and add pre-filing checks.", "compliant", cash="-11000.00", exp="11000.00", rep=6, quality=95, takeaway="Clean books and timely statutory compliance protect startups during investor due diligence."),
            _opt("delay_filing", "Postpone Filing Until Next Quarter", "Focus only on sales and absorb late fines later.", "risky", cash="-26000.00", exp="26000.00", rep=-7, quality=34, takeaway="Deferred compliance accumulates penalties and raises red flags for investors."),
        ],
    },
    {
        "template_key": "prob_unexpected_enterprise_opportunity",
        "industries": ["all"],
        "category": "unexpected_opportunity",
        "department": "Sales",
        "stakeholder_type": "partner",
        "stakeholder_name": "Vikramaditya Rao",
        "stakeholder_role": "Corporate Innovation Head",
        "severity": "medium",
        "min_difficulty": "beginner",
        "title": "Unexpected Enterprise Pilot Worth ₹1,20,000!",
        "situation": "A 600-employee Bengaluru tech park loved {startup_name} and wants a paid 60-day pilot worth ₹1,20,000 if you can deliver a custom onboarding report.",
        "why_it_matters": "Strategic enterprise pilots validate product-market fit and inject non-dilutive revenue.",
        "founder_prompt": "Will you accept this opportunity, negotiate staged milestones, or decline to stay focused?",
        "options": [
            _opt("staged_pilot", "Accept with 50% Upfront Payment & Clear Success KPIs", "Collect ₹60,000 upfront to fund onboarding capacity and define clear conversion criteria.", "strategic", cash="60000.00", rev="90000.00", exp="18000.00", cust=30, rep=10, morale=7, quality=96, takeaway="Staged upfront payments turn enterprise pilots into self-funding growth engines."),
            _opt("free_pilot", "Offer the Entire 60-Day Pilot Free", "Deliver custom work for ₹0 hoping they convert later.", "weak", cash="-18000.00", exp="18000.00", cust=10, quality=54, takeaway="Unpaid custom pilots strain startup resources without proving real willingness to pay."),
        ],
    },

    # --- ALL 8 CUSTOMER PERSONALITIES (contextual customer conversations) ---
    {
        "template_key": "cust_happy_advocate",
        "industries": ["all"],
        "category": "unexpected_opportunity",
        "department": "Marketing",
        "stakeholder_type": "customer",
        "stakeholder_name": "Riya Sharma",
        "stakeholder_role": "Delighted Customer",
        "customer_personality": "happy_advocate",
        "severity": "low",
        "min_difficulty": "beginner",
        "title": "Happy Customer Offers Referral & Testimonial",
        "situation": "Customer Riya wrote: 'I love {startup_name}! My whole office asked where I got this—do you have a referral program?'",
        "why_it_matters": "Word-of-mouth referrals are the lowest-CAC growth channel any startup can build.",
        "founder_prompt": "How will you turn this happy advocate into a repeatable referral flywheel?",
        "options": [
            _opt("launch_referral", "Launch Give-₹100-Get-₹100 Referral Loop + Feature Testimonial", "Reward both referrer and friend after first completed order.", "growth_loop", cash="-5000.00", rev="24000.00", cust=24, rep=8, sat=7, quality=95, takeaway="Double-sided referral incentives convert customer love into low-CAC compounding growth."),
            _opt("just_thanks", "Reply 'Thank You' Only", "Acknowledge politely without capturing a testimonial or referral.", "passive", sat=2, quality=62, takeaway="Failing to activate promoters leaves free organic growth on the table."),
        ],
    },
    {
        "template_key": "cust_price_sensitive",
        "industries": ["all"],
        "category": "declining_sales",
        "department": "Sales",
        "stakeholder_type": "customer",
        "stakeholder_name": "Deepak Kumar",
        "stakeholder_role": "Price-Sensitive Buyer",
        "customer_personality": "price_sensitive",
        "severity": "medium",
        "min_difficulty": "beginner",
        "title": "Price-Sensitive Customer Asking for 40% Off",
        "situation": "Buyer Deepak messaged {startup_name}: 'Your product looks solid, but I will only buy if you knock 40% off right now.'",
        "why_it_matters": "Handling price objections separates healthy margin discipline from margin erosion.",
        "founder_prompt": "How will you respond to this price-sensitive prospect?",
        "options": [
            _opt("starter_tier", "Offer a Lean Starter Tier or 10% Annual-Prepay Discount", "Protect unit margin by matching lower price with smaller scope or upfront commitment.", "value_pricing", cash="12000.00", rev="16000.00", cust=10, rep=4, sat=4, quality=92, takeaway="Never discount without a give-get trade-off (lower scope, longer commitment, or upfront payment)."),
            _opt("cave_40", "Give 40% Discount Immediately", "Accept unprofitable margin just to close one order.", "weak", cash="-4000.00", rev="6000.00", cust=4, quality=48, takeaway="Unconditional discounting erodes profitability and word-of-mouth pricing power."),
        ],
    },
    {
        "template_key": "cust_refund_requester",
        "industries": ["all"],
        "category": "customer_complaint",
        "department": "Support",
        "stakeholder_type": "customer",
        "stakeholder_name": "Pooja Mehta",
        "stakeholder_role": "Customer Requesting Refund",
        "customer_personality": "refund_requester",
        "severity": "medium",
        "min_difficulty": "beginner",
        "title": "Customer Requesting Full Refund Over Mismatched Expectations",
        "situation": "Customer Pooja says {startup_name}'s order did not match the product description and wants a full refund today.",
        "why_it_matters": "Fair, fast refund resolution prevents chargebacks and uncovers unclear product copy.",
        "founder_prompt": "How will you resolve Pooja's refund request and prevent repeat misunderstandings?",
        "options": [
            _opt("fast_refund_fix", "Issue Prompt Refund/Replacement + Clarify Product Description", "Refund immediately, apologize sincerely, and fix the confusing product copy.", "trust_building", cash="-4500.00", rev="8000.00", cust=4, rep=7, sat=8, quality=94, takeaway="Generous refund policies paired with root-cause copy fixes raise conversion and trust."),
            _opt("deny_refund", "Refuse Refund Citing Fine Print", "Point to hidden terms and close the ticket.", "hostile", cust=-8, rep=-10, sat=-11, quality=28, takeaway="Hiding behind fine print turns small refunds into expensive chargebacks and 1-star reviews."),
        ],
    },
    {
        "template_key": "cust_defect_reporter",
        "industries": ["all"],
        "category": "product_quality",
        "department": "Support",
        "stakeholder_type": "customer",
        "stakeholder_name": "Suresh Babu",
        "stakeholder_role": "Customer Reporting Defect",
        "customer_personality": "defect_reporter",
        "severity": "medium",
        "min_difficulty": "beginner",
        "title": "Detailed Defect Report from Early Adopter",
        "situation": "Early adopter Suresh sent screenshots showing a recurring billing calculation glitch at {startup_name}.",
        "why_it_matters": "Detailed bug reporters are free QA partners who catch issues before they hit hundreds of users.",
        "founder_prompt": "How will you respond to Suresh and route this defect internally?",
        "options": [
            _opt("fix_and_thank", "Log Priority Bug Fix + Thank Customer with Loyalty Credit", "Route directly to Product/Tech for same-day fix and reward Suresh with a thank-you credit.", "customer_led", cash="-3000.00", rev="12000.00", cust=6, rep=7, sat=9, quality=95, takeaway="Closing the feedback loop with defect reporters turns bugs into fierce customer loyalty."),
            _opt("backlog_indefinitely", "Put in Low-Priority Backlog Without Reply", "Leave the customer waiting indefinitely.", "passive", cust=-6, rep=-5, sat=-7, quality=40, takeaway="Unacknowledged bug reports teach customers to churn silently."),
        ],
    },
    {
        "template_key": "cust_returning_loyal",
        "industries": ["all"],
        "category": "unexpected_opportunity",
        "department": "Sales",
        "stakeholder_type": "customer",
        "stakeholder_name": "Anjali Deshmukh",
        "stakeholder_role": "Returning VIP Customer",
        "customer_personality": "returning_loyal",
        "severity": "low",
        "min_difficulty": "beginner",
        "title": "Returning Customer Wants Monthly Subscription Plan",
        "situation": "Repeat buyer Anjali has ordered 6 times from {startup_name} and asks: 'Can I subscribe monthly so I do not have to reorder every week?'",
        "why_it_matters": "Recurring subscriptions dramatically increase LTV and make cash flow predictable.",
        "founder_prompt": "How will you design an offer for returning customers like Anjali?",
        "options": [
            _opt("launch_sub", "Launch VIP Monthly Pass (8% Loyalty Savings + Priority Service)", "Convert top repeat buyers into predictable monthly recurring revenue.", "ltv_expansion", cash="22000.00", rev="32000.00", cust=14, rep=7, sat=9, quality=96, takeaway="Listening to repeat buyers unlocks high-margin recurring revenue models."),
            _opt("manual_only", "Keep One-Off Orders Only", "Decline to build a recurring option.", "passive", quality=55, takeaway="Ignoring recurring-demand signals caps customer lifetime value."),
        ],
    },
    {
        "template_key": "cust_feature_suggester",
        "industries": ["all"],
        "category": "product_quality",
        "department": "Product",
        "stakeholder_type": "customer",
        "stakeholder_name": "Farhan Siddiqui",
        "stakeholder_role": "Power User",
        "customer_personality": "feature_suggester",
        "severity": "low",
        "min_difficulty": "intermediate",
        "title": "Power User Requests Custom Feature Suite",
        "situation": "Power user Farhan suggested 5 complex niche features for {startup_name} that would take 4 weeks of engineering.",
        "why_it_matters": "Startups must balance listening to users against roadmap bloat and focus.",
        "founder_prompt": "How will you prioritize Farhan's feature requests?",
        "options": [
            _opt("validate_top_one", "Survey 20 Users First & Build Only the Highest-Impact Feature", "Validate whether broader demand exists before committing engineering sprints.", "product_discipline", cash="-6000.00", rev="18000.00", cust=12, rep=6, sat=7, quality=95, takeaway="Great product founders validate demand across segments before building custom requests."),
            _opt("build_all_5", "Drop Roadmap and Build All 5 Custom Features", "Spend 4 weeks building for one user.", "unfocused", cash="-24000.00", exp="24000.00", morale=-5, quality=46, takeaway="Building bespoke features for one loud user stalls core product growth."),
        ],
    },

    # --- ALL 7 INVESTOR & BOARDROOM DEEP-DIVE QUESTIONS ---
    {
        "template_key": "inv_q1_why_invest",
        "industries": ["all"],
        "category": "investor_rejection",
        "department": "Boardroom",
        "stakeholder_type": "investor",
        "stakeholder_name": "Siddharth Verma",
        "stakeholder_role": "Seed Investor Partner",
        "severity": "medium",
        "min_difficulty": "beginner",
        "title": "Investor Pitch Q1: Why Should We Invest in Your Company?",
        "situation": "In the Boardroom, Seed Partner Siddharth asks: 'With ₹{revenue} revenue and {customers} active customers, why should we invest in {startup_name} right now?'",
        "why_it_matters": "Investors back clear traction, urgent market pain, and disciplined founder execution.",
        "founder_prompt": "Explain why {startup_name} is a compelling investment right now.",
        "options": [
            _opt("traction_moat", "Lead with Validated Pain, Improving Unit Economics & Clear Market Pull", "Present real customer metrics, retention trends, and capital-efficient growth milestones.", "data_driven", cash="35000.00", rev="15000.00", rep=9, morale=5, quality=95, takeaway="Specific traction evidence and unit economics persuade investors far better than hype."),
            _opt("pure_hype", "Promise 100x Growth Without Backing Numbers", "Claim zero competition and guaranteed unicorn status.", "weak", rep=-6, quality=38, takeaway="Experienced investors immediately distrust founders who ignore risks and numbers."),
        ],
    },
    {
        "template_key": "inv_q2_differentiation",
        "industries": ["all"],
        "category": "investor_rejection",
        "department": "Boardroom",
        "stakeholder_type": "investor",
        "stakeholder_name": "Meenakshi Iyer",
        "stakeholder_role": "Angel Syndicate Lead",
        "severity": "medium",
        "min_difficulty": "beginner",
        "title": "Investor Pitch Q2: What Makes Your Business Different?",
        "situation": "Angel Lead Meenakshi asks: 'Big incumbents already serve this space. What makes {startup_name} genuinely different and defensible?'",
        "why_it_matters": "Without a clear wedge or moat, funded competitors will copy and outspend you.",
        "founder_prompt": "Articulate {startup_name}'s unfair advantage and sustainable differentiation.",
        "options": [
            _opt("sharp_wedge", "Highlight Niche Focus, Superior Workflow Speed & Local Network Effects", "Demonstrate a 10x better experience for an underserved wedge before expanding.", "strategic", cash="25000.00", rep=8, quality=94, takeaway="Defensible startups win a focused wedge first and compound network or data advantages."),
            _opt("just_cheaper", "Say 'We Are Just Cheaper Than Everyone Else'", "Position solely as a discount clone.", "weak", rep=-4, quality=46, takeaway="Low price alone is not a durable moat—incumbents can temporarily match it."),
        ],
    },
    {
        "template_key": "inv_q3_revenue_model",
        "industries": ["all"],
        "category": "investor_rejection",
        "department": "Boardroom",
        "stakeholder_type": "investor",
        "stakeholder_name": "Siddharth Verma",
        "stakeholder_role": "Seed Investor Partner",
        "severity": "medium",
        "min_difficulty": "beginner",
        "title": "Investor Pitch Q3: How Will You Generate Sustainable Revenue?",
        "situation": "Siddharth reviews your ledger (Revenue: ₹{revenue}, Expenses: ₹{expenses}) and asks: 'How will {startup_name} generate high-margin, repeatable revenue?'",
        "why_it_matters": "Clear pricing power and gross margin determine whether growth creates profit or deeper losses.",
        "founder_prompt": "Detail your pricing tiers, gross margin, and path to positive contribution margin.",
        "options": [
            _opt("tiered_margin", "Present Tiered Pricing + Repeat Retention + Clear Gross Margin Math", "Show exact order/subscription unit economics and upsell path.", "analytical", cash="25000.00", rev="20000.00", rep=8, quality=95, takeaway="Investors fund repeatable gross margins with clear payback periods."),
            _opt("monetize_later", "Say 'We Will Figure Out Monetization After 1 Million Users'", "Defer revenue design indefinitely.", "weak", rep=-6, quality=40, takeaway="Without early willingness-to-pay proof, user growth can mask zero business viability."),
        ],
    },
    {
        "template_key": "inv_q4_cac_strategy",
        "industries": ["all"],
        "category": "investor_rejection",
        "department": "Boardroom",
        "stakeholder_type": "investor",
        "stakeholder_name": "Meenakshi Iyer",
        "stakeholder_role": "Angel Syndicate Lead",
        "severity": "medium",
        "min_difficulty": "intermediate",
        "title": "Investor Pitch Q4: What Is Your Customer Acquisition Strategy?",
        "situation": "Meenakshi asks: 'Paid ads are getting expensive. How will {startup_name} acquire customers scalably with healthy LTV:CAC?'",
        "why_it_matters": "Startups that rely solely on paid ads stall as soon as ad auctions get crowded.",
        "founder_prompt": "Outline your repeatable acquisition channels and target CAC payback period.",
        "options": [
            _opt("multi_channel", "Combine Referral Loops, B2B Partnerships & Measured Paid Channels", "Track CAC by channel and shift budget toward highest-LTV cohorts.", "growth_disciplined", cash="20000.00", rev="22000.00", cust=18, rep=8, quality=94, takeaway="Balanced organic + partnership + measured paid channels keep LTV:CAC above 3:1."),
            _opt("ads_only", "Spend 100% of Funding on Broad Social Ads", "Rely exclusively on untargeted paid reach.", "weak", cash="-15000.00", rep=-4, quality=46, takeaway="Single-channel paid dependence makes unit economics fragile."),
        ],
    },
    {
        "template_key": "inv_q5_funding_and_use",
        "industries": ["all"],
        "category": "investor_rejection",
        "department": "Boardroom",
        "stakeholder_type": "investor",
        "stakeholder_name": "Siddharth Verma",
        "stakeholder_role": "Seed Investor Partner",
        "severity": "high",
        "min_difficulty": "intermediate",
        "title": "Investor Pitch Q5 & Q6: How Much Funding Do You Need & How Will You Use It?",
        "situation": "Siddharth asks: 'How much funding does {startup_name} need right now, and exactly what milestones will that capital unlock over 12 months?'",
        "why_it_matters": "Milestone-linked capital allocation proves executive maturity and protects equity.",
        "founder_prompt": "Specify your funding ask, runway months, and department allocation plan.",
        "options": [
            _opt("milestone_tranche", "Raise Targeted 18-Month Runway Tied to 40% Product, 35% Growth, 25% Ops", "Connect every rupee raised to specific revenue and retention milestones.", "disciplined", cash="75000.00", rev="20000.00", rep=10, morale=6, quality=96, takeaway="Milestone-driven fundraising maximizes valuation and minimizes unnecessary dilution."),
            _opt("vague_ask", "Ask for Maximum Cash Possible With No Breakdown", "Say 'As much as you can give us for general expenses.'", "weak", rep=-7, quality=36, takeaway="Unstructured funding asks signal weak financial planning to investors."),
        ],
    },
    {
        "template_key": "inv_q7_biggest_risks",
        "industries": ["all"],
        "category": "investor_rejection",
        "department": "Boardroom",
        "stakeholder_type": "investor",
        "stakeholder_name": "Meenakshi Iyer",
        "stakeholder_role": "Angel Syndicate Lead",
        "severity": "high",
        "min_difficulty": "advanced",
        "title": "Investor Pitch Q7: What Are Your Biggest Business Risks?",
        "situation": "Meenakshi challenges you: 'Every startup has blind spots. What are {startup_name}'s top two operational or market risks, and how are you mitigating them?'",
        "why_it_matters": "Self-aware founders who proactively hedge risks inspire much higher investor confidence.",
        "founder_prompt": "Identify your biggest real risks and present concrete mitigation triggers.",
        "options": [
            _opt("candid_mitigation", "Name Top 2 Risks (Unit Margin & Supply Reliability) + Pre-Built Contingencies", "Show real monitoring thresholds and backup operational plans.", "executive", cash="30000.00", rep=10, morale=4, quality=96, takeaway="Candor paired with measurable risk mitigation builds deep boardroom credibility."),
            _opt("deny_risks", "Claim 'We Have Zero Risks Because Our Idea Is Perfect'", "Dismiss all operational and market threats.", "naive", rep=-8, quality=30, takeaway="Denying obvious business risks is one of the fastest ways to lose investor trust."),
        ],
    },
]

# Helper lookup by template_key
SCENARIO_BY_KEY: dict[str, dict[str, Any]] = {t["template_key"]: t for t in SCENARIO_CATALOG}


def _compute_difficulty(state: BusinessState, resolved_count: int) -> str:
    if state.turn_number >= 4 or resolved_count >= 5 or state.active_customers >= 120:
        return "advanced"
    if state.turn_number >= 2 or resolved_count >= 2 or state.active_customers >= 45:
        return "intermediate"
    return "beginner"


def _normalize_industry(industry_code: str) -> str:
    raw = (industry_code or "general").strip().lower()
    if any(k in raw for k in ("food", "delivery", "restaurant", "quickbite")):
        return "foodtech"
    if any(k in raw for k in ("fin", "pay", "bank", "credit", "insur")):
        return "fintech"
    if any(k in raw for k in ("fashion", "apparel", "cloth", "retail", "ecom", "commerce")):
        return "fashion"
    if any(k in raw for k in ("health", "med", "clinic", "pharma")):
        return "healthtech"
    if any(k in raw for k in ("edtech", "edu", "learn", "school")):
        return "edtech"
    if any(k in raw for k in ("agri", "farm", "clean", "green", "logist", "supply")):
        return "logistics"
    if any(k in raw for k in ("saas", "software", "ai", "cloud", "tech")):
        return "saas"
    return raw


def _render_text(template_str: str, ctx: dict[str, Any]) -> str:
    try:
        return template_str.format(**ctx)
    except Exception:
        return template_str


def _pick_best_template(
    db: Session,
    session_id: uuid.UUID,
    industry_norm: str,
    state: BusinessState,
    payload: GenerateScenarioRequest,
) -> dict[str, Any]:
    """Select the highest-relevance non-repeating scenario template based on startup industry & live state."""
    existing_keys = set(
        db.scalars(
            select(CompanyScenarioEvent.template_key).where(CompanyScenarioEvent.session_id == session_id)
        ).all()
    )

    candidates = list(SCENARIO_CATALOG)
    if payload.category:
        filtered = [t for t in candidates if t["category"] == payload.category]
        if filtered:
            candidates = filtered
    if payload.department:
        filtered = [t for t in candidates if t["department"].lower() == payload.department.lower()]
        if filtered:
            candidates = filtered
    if payload.stakeholder_type:
        filtered = [t for t in candidates if t["stakeholder_type"].lower() == payload.stakeholder_type.lower()]
        if filtered:
            candidates = filtered
    if payload.customer_personality:
        filtered = [
            t for t in candidates if (t.get("customer_personality") or "").lower() == payload.customer_personality.lower()
        ]
        if filtered:
            candidates = filtered

    # Prefer unseen templates to avoid repeating identical questions across playthroughs
    unseen = [t for t in candidates if t["template_key"] not in existing_keys]
    pool = unseen if unseen else candidates

    def _score_template(tpl: dict[str, Any]) -> int:
        score = 0
        inds = tpl.get("industries", ["all"])
        if industry_norm in inds:
            score += 40
        elif "all" in inds:
            score += 15
        else:
            score -= 20

        # State-driven relevance boosts!
        cat = tpl["category"]
        if state.cash_balance < Decimal("200000.00") and cat in ("cash_shortage", "expense_spike"):
            score += 35
        if state.team_morale < Decimal("65.00") and cat == "employee_resignation":
            score += 30
        if state.active_customers < 40 and cat in ("marketing_failure", "declining_sales"):
            score += 22
        if state.brand_reputation < Decimal("65.00") and cat in ("negative_reviews", "customer_complaint"):
            score += 25
        if state.cumulative_revenue > Decimal("150000.00") and cat == "unexpected_opportunity":
            score += 20
        return score

    pool.sort(key=_score_template, reverse=True)
    return pool[0]


def list_scenario_events(
    db: Session,
    user: User,
    session_id: uuid.UUID | None = None,
    status_filter: str | None = None,
    category: str | None = None,
    department: str | None = None,
) -> list[CompanyScenarioEventResponse]:
    """List persisted dynamic scenario events for the user's active session."""
    game_session, state, startup_name, _ = _resolve_active_session(db, user, session_id)
    _ensure_company_seeded(db, user, game_session, state, startup_name)

    stmt = select(CompanyScenarioEvent).where(
        CompanyScenarioEvent.session_id == game_session.id,
        CompanyScenarioEvent.user_id == user.id,
    )
    if status_filter:
        stmt = stmt.where(CompanyScenarioEvent.status == status_filter)
    if category:
        stmt = stmt.where(CompanyScenarioEvent.category == category)
    if department:
        stmt = stmt.where(CompanyScenarioEvent.department == department)

    rows = list(db.scalars(stmt.order_by(desc(CompanyScenarioEvent.created_at))).all())
    # Auto-seed 1 industry-specific opening business situation when listing unfiltered on a brand-new session
    if not rows and not status_filter and not category and not department:
        initial_ev = generate_dynamic_scenario_event(
            db, user, GenerateScenarioRequest(session_id=game_session.id)
        )
        return [initial_ev]
    return [CompanyScenarioEventResponse.model_validate(r) for r in rows]


def generate_dynamic_scenario_event(
    db: Session,
    user: User,
    payload: GenerateScenarioRequest,
) -> CompanyScenarioEventResponse:
    """Dynamically generate a startup-specific, state-aware, non-repeating scenario event & notify HQ Inbox."""
    game_session, state, startup_name, industry_code = _resolve_active_session(db, user, payload.session_id)
    employees = _ensure_company_seeded(db, user, game_session, state, startup_name)
    industry_norm = _normalize_industry(industry_code)

    resolved_count = len(
        list(
            db.scalars(
                select(CompanyScenarioEvent.id).where(
                    CompanyScenarioEvent.session_id == game_session.id,
                    CompanyScenarioEvent.status == "resolved",
                )
            ).all()
        )
    )
    difficulty = _compute_difficulty(state, resolved_count)
    tpl = _pick_best_template(db, game_session.id, industry_norm, state, payload)

    ctx = {
        "startup_name": startup_name,
        "industry": industry_norm,
        "cash": f"{state.cash_balance:,.0f}",
        "revenue": f"{state.cumulative_revenue:,.0f}",
        "expenses": f"{state.cumulative_expenses:,.0f}",
        "customers": state.active_customers,
        "employees": len(employees),
        "morale": int(state.team_morale),
        "turn": state.turn_number,
    }

    title = _render_text(tpl["title"], ctx)
    situation = _render_text(tpl["situation"], ctx)
    why_it_matters = _render_text(tpl["why_it_matters"], ctx)
    founder_prompt = _render_text(tpl["founder_prompt"], ctx)

    opening_turn = {
        "speaker_type": "stakeholder",
        "speaker_name": tpl["stakeholder_name"],
        "speaker_role": tpl["stakeholder_role"],
        "message": f"{situation} {founder_prompt}",
        "follow_up_question": founder_prompt,
        "ai_source": "deterministic_engine",
        "timestamp": _now_iso(),
    }

    event = CompanyScenarioEvent(
        user_id=user.id,
        session_id=game_session.id,
        startup_id=game_session.startup_id,
        template_key=tpl["template_key"],
        industry_code=industry_norm,
        category=tpl["category"],
        department=tpl["department"],
        stakeholder_type=tpl["stakeholder_type"],
        stakeholder_name=tpl["stakeholder_name"],
        stakeholder_role=tpl["stakeholder_role"],
        customer_personality=tpl.get("customer_personality"),
        severity=tpl["severity"],
        difficulty=difficulty,
        status="open",
        turn_triggered=state.turn_number,
        title=title,
        situation=situation,
        why_it_matters=why_it_matters,
        founder_prompt=founder_prompt,
        options_json=tpl["options"],
        conversation_json=[opening_turn],
        ai_source="deterministic_engine",
    )
    db.add(event)
    db.flush()

    # Also surface this live business event directly in the existing HQ Inbox (CompanyMessage)
    # and sync the department manager's live 3D HQ work_status!
    room_id = DEPT_TO_ROOM.get(tpl["department"], "hq")
    matching_emp = next((e for e in employees if e.department == tpl["department"]), employees[0] if employees else None)
    if matching_emp is not None:
        matching_emp.work_status = "crisis_response" if tpl["severity"] == "critical" else "waiting_for_founder"
        matching_emp.current_task = title[:200]
    inbox_msg = CompanyMessage(
        user_id=user.id,
        session_id=game_session.id,
        startup_id=game_session.startup_id,
        employee_id=matching_emp.id if matching_emp else None,
        sender_type="employee",
        sender_name=tpl["stakeholder_name"],
        sender_role=tpl["stakeholder_role"],
        department=tpl["department"],
        room_id=room_id,
        body=f"[{title}] {situation} Why it matters: {why_it_matters} — {founder_prompt}",
        ai_source="deterministic_engine",
        is_read=False,
    )
    db.add(inbox_msg)
    db.commit()
    db.refresh(event)
    return CompanyScenarioEventResponse.model_validate(event)


def _generate_discussion_reply(
    event: CompanyScenarioEvent,
    startup_name: str,
    state: BusinessState,
    founder_message: str,
) -> tuple[str, str, str, str]:
    """Generate a contextual stakeholder reply + follow-up question + reasoning critique (Gemini or transparent fallback)."""
    settings = get_settings()
    history_lines = "\n".join(
        f"- {t.get('speaker_name')} ({t.get('speaker_role')}): {t.get('message')}"
        for t in (event.conversation_json or [])[-6:]
    )

    if is_gemini_configured(settings):
        try:
            chat_settings = settings.model_copy(
                update={"gemini_timeout_seconds": max(12.0, min(settings.gemini_timeout_seconds, 15.0)), "gemini_max_retries": 0}
            )
            provider = GeminiProvider(chat_settings)
            system_prompt = (
                f"You are {event.stakeholder_name}, {event.stakeholder_role} ({event.stakeholder_type}) "
                f"interacting with the founder of {startup_name} ({event.industry_code}). "
                f"Difficulty level: {event.difficulty}. "
                "Stay strictly grounded in the real company numbers provided. "
                "Challenge vague or weak reasoning constructively, explain business concepts in plain English, "
                "and ask one sharp, practical follow-up question tailored to the founder's exact reply."
            )
            user_prompt = (
                f"Scenario: {event.title}\n"
                f"Situation: {event.situation}\n"
                f"Why it matters: {event.why_it_matters}\n"
                f"Live Metrics: Cash=₹{state.cash_balance:,.2f}, Revenue=₹{state.cumulative_revenue:,.2f}, "
                f"Expenses=₹{state.cumulative_expenses:,.2f}, Customers={state.active_customers}, "
                f"Morale={state.team_morale}%, Reputation={state.brand_reputation}%.\n"
                f"Conversation so far:\n{history_lines}\n"
                f"Founder's latest reply: {founder_message}\n"
                "Respond as the stakeholder with a grounded reply, a specific follow-up question, and concise reasoning feedback."
            )
            ai_res = provider.generate_structured(
                system_instruction=system_prompt,
                user_prompt=user_prompt,
                response_schema=ScenarioDiscussionAIOutput,
            )
            parsed = ai_res.parsed
            if isinstance(parsed, ScenarioDiscussionAIOutput):
                return (
                    parsed.stakeholder_reply,
                    parsed.follow_up_question,
                    parsed.reasoning_feedback,
                    "gemini",
                )
        except (AIProviderUnavailableError, AIProviderRateLimitError, AIProviderResponseError, Exception) as exc:
            logger.info("Dynamic scenario discussion falling back deterministically: %s", exc)

    # Honest, contextual deterministic fallback (never claims "gemini")
    low = founder_message.lower()
    is_vague = len(founder_message.strip().split()) < 6
    if any(k in low for k in ("discount", "free", "cut price", "cheaper")):
        reply = (
            f"Understood—lowering price can move quickly for {startup_name}, but with ₹{state.cash_balance:,.0f} cash "
            f"and ₹{state.cumulative_expenses:,.0f} expenses, we must watch contribution margin carefully."
        )
        follow_up = "What concrete give-get condition (such as annual prepay or bundle minimum) will protect our unit margin?"
        feedback = "Watch margin erosion: pairing price concessions with a commitment or scope trade-off protects profitability."
    elif any(k in low for k in ("investigate", "audit", "data", "analyze", "test", "experiment", "measure")):
        reply = (
            f"Good diagnostic mindset! Looking at {startup_name}'s {state.active_customers} active customers and "
            f"₹{state.cumulative_revenue:,.0f} revenue, we can isolate the bottleneck before committing heavy spend."
        )
        follow_up = "Between fixing the root operational/UX bottleneck first or running a small ₹10,000 split test, which do you authorize?"
        feedback = "Strong analytical reasoning: diagnosing root causes before scaling spend prevents wasted runway."
    elif any(k in low for k in ("hire", "team", "delegate", "bonus", "morale")):
        reply = (
            f"Focusing on team execution makes sense—our current morale is {int(state.team_morale)}%. "
            "Clear ownership and realistic scope will keep everyone aligned."
        )
        follow_up = "Which specific KPI and deadline should we attach so the team knows what success looks like?"
        feedback = "Good leadership instinct: pair empowerment with clear ownership and measurable outcomes."
    elif is_vague:
        reply = (
            f"I hear your direction on '{event.title}', Founder, but the team at {startup_name} needs specifics "
            f"before acting with ₹{state.cash_balance:,.0f} in the bank."
        )
        follow_up = "Which concrete trade-off are you choosing—speed, cost control, or customer retention—and what is step one?"
        feedback = "Challenge: your response was brief. Strong founder decisions name the trade-off, budget limit, and owner."
    else:
        reply = (
            f"Thanks for the clear guidance on '{event.title}', Founder. Given {startup_name}'s ₹{state.cash_balance:,.0f} "
            f"cash and {state.active_customers} active customers, I can prepare an execution plan around your approach."
        )
        follow_up = "Are you ready to lock in one of the decision options (or confirm your custom plan) so we can execute today?"
        feedback = "Clear, contextual reasoning grounded in your startup's current operational priorities."

    return reply, follow_up, feedback, "deterministic_fallback"


def discuss_scenario_event(
    db: Session,
    user: User,
    event_id: uuid.UUID,
    payload: DiscussScenarioRequest,
) -> DiscussScenarioResponse:
    """Add a founder discussion turn and receive a contextual stakeholder reply + follow-up question."""
    event = db.get(CompanyScenarioEvent, event_id)
    if event is None:
        raise NotFoundError("Business scenario event not found.")
    if event.user_id != user.id:
        raise AuthorizationError("You do not have permission to discuss this scenario event.")
    if event.status == "resolved":
        raise ConflictError("This scenario event has already been resolved.")

    _, state, startup_name, _ = _resolve_active_session(db, user, event.session_id)

    founder_turn = {
        "speaker_type": "founder",
        "speaker_name": user.full_name,
        "speaker_role": "Founder & CEO",
        "message": payload.message.strip(),
        "follow_up_question": None,
        "ai_source": "user",
        "timestamp": _now_iso(),
    }

    reply, follow_up, feedback, ai_source = _generate_discussion_reply(
        event=event,
        startup_name=startup_name,
        state=state,
        founder_message=payload.message.strip(),
    )

    stakeholder_turn = {
        "speaker_type": "stakeholder",
        "speaker_name": event.stakeholder_name,
        "speaker_role": event.stakeholder_role,
        "message": reply,
        "follow_up_question": follow_up,
        "ai_source": ai_source,
        "timestamp": _now_iso(),
    }

    updated_convo = list(event.conversation_json or [])
    updated_convo.append(founder_turn)
    updated_convo.append(stakeholder_turn)
    event.conversation_json = updated_convo
    event.status = "in_discussion"
    event.ai_source = ai_source

    db.commit()
    db.refresh(event)
    return DiscussScenarioResponse(
        event=CompanyScenarioEventResponse.model_validate(event),
        stakeholder_reply=reply,
        follow_up_question=follow_up,
        reasoning_feedback=feedback,
        ai_source=ai_source,
    )


def resolve_scenario_event(
    db: Session,
    user: User,
    event_id: uuid.UUID,
    payload: ResolveScenarioRequest,
) -> ResolveScenarioResponse:
    """Evaluate founder decision (option or custom), apply real Decimal consequences to BusinessState, and unlock opportunities."""
    event = db.get(CompanyScenarioEvent, event_id)
    if event is None:
        raise NotFoundError("Business scenario event not found.")
    if event.user_id != user.id:
        raise AuthorizationError("You do not have permission to resolve this scenario event.")
    if event.status == "resolved":
        raise ConflictError("This scenario event has already been resolved.")
    if not payload.option_key and not (payload.custom_response and payload.custom_response.strip()):
        raise BadRequestError("Provide either option_key or a custom_response to resolve this business issue.")

    game_session, state, startup_name, _ = _resolve_active_session(db, user, event.session_id)
    employees = _ensure_company_seeded(db, user, game_session, state, startup_name)

    chosen_opt: dict[str, Any] | None = None
    if payload.option_key:
        chosen_opt = next(
            (o for o in (event.options_json or []) if o.get("option_key") == payload.option_key),
            None,
        )
        if chosen_opt is None:
            raise BadRequestError(f"Unknown option_key '{payload.option_key}' for this scenario.")

    if chosen_opt is not None:
        cash_delta = _q(Decimal(str(chosen_opt.get("estimated_cash_delta_inr", "0.00"))))
        rev_delta = _q(Decimal(str(chosen_opt.get("estimated_revenue_delta_inr", "0.00"))))
        exp_delta = _q(Decimal(str(chosen_opt.get("estimated_expense_delta_inr", "0.00"))))
        cust_delta = int(chosen_opt.get("customer_delta", 0))
        morale_delta = int(chosen_opt.get("morale_delta", 0))
        rep_delta = int(chosen_opt.get("reputation_delta", 0))
        sat_delta = int(chosen_opt.get("satisfaction_delta", 0))
        quality_score = int(chosen_opt.get("quality_score", 75))
        takeaway = str(chosen_opt.get("learning_takeaway", "Decision evaluated and applied to live company metrics."))
    else:
        # Deterministic evaluation of custom natural-language response
        text_low = (payload.custom_response or "").lower()
        strong_signals = sum(
            1
            for kw in (
                "audit", "budget", "margin", "customer", "mfa", "backup", "pilot",
                "tiered", "batch", "milestone", "owner", "validate", "transparent", "retention",
            )
            if kw in text_low
        )
        if strong_signals >= 2:
            cash_delta, rev_delta, exp_delta = Decimal("10000.00"), Decimal("18000.00"), Decimal("8000.00")
            cust_delta, morale_delta, rep_delta, sat_delta, quality_score = 10, 4, 6, 5, 90
            takeaway = (
                "Strong custom executive plan: balancing measurable customer impact, margin discipline, and clear execution."
            )
        elif strong_signals == 1:
            cash_delta, rev_delta, exp_delta = Decimal("-4000.00"), Decimal("8000.00"), Decimal("6000.00")
            cust_delta, morale_delta, rep_delta, sat_delta, quality_score = 4, 2, 3, 2, 76
            takeaway = (
                "Solid practical response. Next time, pair your action with an explicit budget cap and measurable KPI."
            )
        else:
            cash_delta, rev_delta, exp_delta = Decimal("-10000.00"), Decimal("0.00"), Decimal("10000.00")
            cust_delta, morale_delta, rep_delta, sat_delta, quality_score = -2, -2, -2, -2, 55
            takeaway = (
                "Your custom plan lacked concrete financial or operational safeguards—specific metrics and owners improve outcomes."
            )

    # Apply real deterministic consequences directly to BusinessState
    state.cash_balance = _q(max(Decimal("0.00"), state.cash_balance + cash_delta))
    state.cumulative_revenue = _q(max(Decimal("0.00"), state.cumulative_revenue + rev_delta))
    state.cumulative_expenses = _q(max(Decimal("0.00"), state.cumulative_expenses + max(Decimal("0.00"), exp_delta)))
    state.active_customers = max(0, state.active_customers + cust_delta)
    state.team_morale = _clamp_pct(state.team_morale + Decimal(str(morale_delta)))
    state.brand_reputation = _clamp_pct(state.brand_reputation + Decimal(str(rep_delta)))

    extra = dict(state.extra_metrics or {})
    cur_sat = Decimal(str(extra.get("customer_satisfaction", "72.00")))
    new_sat = _clamp_pct(cur_sat + Decimal(str(sat_delta)))
    extra["customer_satisfaction"] = str(new_sat)
    extra["scenarios_resolved_count"] = int(extra.get("scenarios_resolved_count", 0)) + 1
    extra["last_decision_quality"] = quality_score
    if quality_score < 70:
        extra["weak_decisions_count"] = int(extra.get("weak_decisions_count", 0)) + 1
    else:
        extra["strong_decisions_count"] = int(extra.get("strong_decisions_count", 0)) + 1
    practiced = list(extra.get("concepts_practiced") or [])
    if event.category not in practiced:
        practiced.append(event.category)
    extra["concepts_practiced"] = practiced
    state.extra_metrics = extra

    # Update department employee morale and restore active work status
    for emp in employees:
        if emp.department == event.department:
            emp.morale = max(10, min(100, emp.morale + morale_delta))
            emp.work_status = "working"

    # Build contextual learning recommendation (especially helpful after weak decisions)
    dept_routes: dict[str, tuple[str, str, str]] = {
        "Finance": ("Cash Flow & Unit Economics", "Open Finance Control", f"/sessions/{game_session.id}/finance"),
        "Marketing": ("Customer Acquisition & Conversion", "Open Marketing Arena", f"/sessions/{game_session.id}/marketing-arena"),
        "Sales": ("Pricing & Value Strategy", "Open Decision Arena", f"/sessions/{game_session.id}/decision-arena"),
        "Boardroom": ("Investor Readiness & Governance", "Open Boardroom & Crisis", f"/sessions/{game_session.id}/boardroom-crisis"),
        "Operations": ("Fulfillment & Operational Scaling", "Open Concept Connector", f"/sessions/{game_session.id}/connect-the-dots"),
        "Support": ("Customer Retention & Service Recovery", "Open AI Business Mentor", f"/sessions/{game_session.id}/mentor"),
        "Technology": ("Product Reliability & Security", "Open Business Frameworks", f"/sessions/{game_session.id}/frameworks"),
        "HR": ("Team Leadership & Delegation", "Open Concept Connector", f"/sessions/{game_session.id}/connect-the-dots"),
    }
    concept_name, route_label, route_path = dept_routes.get(
        event.department,
        ("Strategic Management", "Open Concept Connector", f"/sessions/{game_session.id}/connect-the-dots"),
    )
    recommended_learning = RecommendedLearningActivity(
        concept=concept_name,
        reason=(
            f"Your decision scored {quality_score}/100. Practice {concept_name} to strengthen future outcomes."
            if quality_score < 70
            else f"Strong execution ({quality_score}/100)! Deepen {concept_name} in the workspace to compound mastery."
        ),
        route_label=route_label,
        route_path=route_path,
    )

    # Award XP based on decision quality
    xp_awarded = 85 if quality_score >= 90 else (55 if quality_score >= 70 else 25)
    progress = _get_or_create_progress(db, user)
    progress.xp += xp_awarded
    new_level, _, _ = _compute_level(progress.xp)
    progress.level = new_level

    consequences = {
        "cash_delta_inr": str(cash_delta),
        "revenue_delta_inr": str(rev_delta),
        "expense_delta_inr": str(exp_delta),
        "customer_delta": cust_delta,
        "morale_delta": morale_delta,
        "reputation_delta": rep_delta,
        "satisfaction_delta": sat_delta,
        "quality_score": quality_score,
        "xp_awarded": xp_awarded,
    }

    event.selected_option_key = payload.option_key
    event.custom_response = payload.custom_response.strip() if payload.custom_response else None
    event.cash_delta_inr = cash_delta
    event.revenue_delta_inr = rev_delta
    event.expense_delta_inr = exp_delta
    event.consequences_json = consequences
    event.learning_feedback = takeaway
    event.status = "resolved"
    event.resolved_at = datetime.now(timezone.utc)

    # Record outcome in HQ Inbox so existing frontend shows the consequence immediately
    room_id = DEPT_TO_ROOM.get(event.department, "hq")
    matching_emp = next((e for e in employees if e.department == event.department), employees[0] if employees else None)
    db.add(
        CompanyMessage(
            user_id=user.id,
            session_id=game_session.id,
            startup_id=game_session.startup_id,
            employee_id=matching_emp.id if matching_emp else None,
            sender_type="employee",
            sender_name=event.stakeholder_name,
            sender_role=event.stakeholder_role,
            department=event.department,
            room_id=room_id,
            body=(
                f"[Resolved: {event.title}] Outcome applied — Cash delta: ₹{cash_delta:+,.0f}, "
                f"Revenue delta: ₹{rev_delta:+,.0f}, Customers: {cust_delta:+d}. "
                f"Learning takeaway: {takeaway} (+{xp_awarded} XP)"
            ),
            ai_source="deterministic_engine",
            is_read=False,
        )
    )

    # Unlock a follow-up business opportunity when founder scores >= 90 on a non-opportunity problem!
    unlocked_opp_response: CompanyScenarioEventResponse | None = None
    if quality_score >= 90 and event.category != "unexpected_opportunity":
        already_has_opp = db.scalar(
            select(CompanyScenarioEvent.id).where(
                CompanyScenarioEvent.session_id == game_session.id,
                CompanyScenarioEvent.template_key == "prob_unexpected_enterprise_opportunity",
            )
        )
        if already_has_opp is None:
            event.unlocked_opportunity_key = "prob_unexpected_enterprise_opportunity"
            db.commit()
            db.refresh(event)
            unlocked_opp_response = generate_dynamic_scenario_event(
                db,
                user,
                GenerateScenarioRequest(session_id=game_session.id, category="unexpected_opportunity"),
            )
        else:
            db.commit()
            db.refresh(event)
    else:
        db.commit()
        db.refresh(event)

    db.refresh(state)
    return ResolveScenarioResponse(
        event=CompanyScenarioEventResponse.model_validate(event),
        updated_cash_balance=state.cash_balance,
        updated_revenue=state.cumulative_revenue,
        updated_expenses=state.cumulative_expenses,
        updated_active_customers=state.active_customers,
        updated_team_morale=state.team_morale,
        updated_brand_reputation=state.brand_reputation,
        xp_awarded=xp_awarded,
        learning_feedback=takeaway,
        recommended_learning_activity=recommended_learning,
        unlocked_opportunity=unlocked_opp_response,
    )


def check_and_escalate_unresolved_scenarios(
    db: Session,
    user: User,
    session_id: uuid.UUID | None = None,
) -> EscalationCheckResponse:
    """Escalate unresolved high/critical business problems with real consequences if left unaddressed."""
    game_session, state, startup_name, _ = _resolve_active_session(db, user, session_id)
    employees = _ensure_company_seeded(db, user, game_session, state, startup_name)

    unresolved = list(
        db.scalars(
            select(CompanyScenarioEvent).where(
                CompanyScenarioEvent.session_id == game_session.id,
                CompanyScenarioEvent.user_id == user.id,
                CompanyScenarioEvent.status.in_(["open", "in_discussion"]),
                CompanyScenarioEvent.severity.in_(["high", "critical"]),
            )
        ).all()
    )

    escalated: list[CompanyScenarioEvent] = []
    for ev in unresolved:
        ev.status = "escalated"
        ev.escalation_count += 1
        penalty_cash = Decimal("8000.00") if ev.severity == "critical" else Decimal("4000.00")
        state.cash_balance = _q(max(Decimal("0.00"), state.cash_balance - penalty_cash))
        state.cumulative_expenses = _q(state.cumulative_expenses + penalty_cash)
        state.brand_reputation = _clamp_pct(state.brand_reputation - Decimal("3.00"))
        ev.conversation_json = list(ev.conversation_json or []) + [
            {
                "speaker_type": "stakeholder",
                "speaker_name": ev.stakeholder_name,
                "speaker_role": ev.stakeholder_role,
                "message": (
                    f"ESCALATION: '{ev.title}' remained unresolved at {startup_name}, costing ₹{penalty_cash:,.0f} "
                    "in friction and -3% brand reputation. Immediate founder action is required!"
                ),
                "follow_up_question": ev.founder_prompt,
                "ai_source": "deterministic_engine",
                "timestamp": _now_iso(),
            }
        ]
        room_id = DEPT_TO_ROOM.get(ev.department, "crisis")
        matching_emp = next((e for e in employees if e.department == ev.department), employees[0] if employees else None)
        db.add(
            CompanyMessage(
                user_id=user.id,
                session_id=game_session.id,
                startup_id=game_session.startup_id,
                employee_id=matching_emp.id if matching_emp else None,
                sender_type="employee",
                sender_name=ev.stakeholder_name,
                sender_role=ev.stakeholder_role,
                department=ev.department,
                room_id=room_id,
                body=(
                    f"[ESCALATED: {ev.title}] Because this issue was left unresolved, {startup_name} incurred "
                    f"₹{penalty_cash:,.0f} in extra costs and -3% reputation. Please resolve it now!"
                ),
                ai_source="deterministic_engine",
                is_read=False,
            )
        )
        escalated.append(ev)

    db.commit()
    for ev in escalated:
        db.refresh(ev)
    db.refresh(state)

    return EscalationCheckResponse(
        escalated_count=len(escalated),
        escalated_events=[CompanyScenarioEventResponse.model_validate(e) for e in escalated],
        updated_cash_balance=state.cash_balance,
        updated_brand_reputation=state.brand_reputation,
    )
