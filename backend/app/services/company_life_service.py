"""Company-Life Simulator service: persistent AI employees, threaded messaging, assignments, and NL decisions."""

from __future__ import annotations

import logging
import re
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
from app.models.company import (
    CompanyAssignment,
    CompanyEmployee,
    CompanyMessage,
    CompanyScenarioEvent,
    MultiDeptCrisis,
    NaturalLanguageDecision,
)
from app.models.crisis import CrisisEvent
from app.models.game import GamePlayerProgress
from app.models.scenario import Scenario
from app.models.session import BusinessState, GameSession
from app.models.startup import Startup
from app.models.user import User
from app.schemas.company import (
    CompanyAssignmentResponse,
    CompanyEmployeeResponse,
    CompanyMessageResponse,
    CompanyStateResponse,
    ConfirmDecisionResponse,
    HireEmployeeRequest,
    NaturalLanguageDecisionResponse,
    ProposeNaturalDecisionRequest,
    RoomActivityStatus,
    SendCompanyMessageRequest,
    SendCompanyMessageResponse,
    StoryChapterInfo,
)
from app.schemas.session import DecisionSubmissionRequest
from app.services.game_service import _compute_level, _get_or_create_progress
from app.services.seed_service import seed_quickbite_scenario
from app.services.session_service import create_game_session, submit_decision

logger = logging.getLogger(__name__)
TWO_DP = Decimal("0.01")


def _q(val: Decimal) -> Decimal:
    return val.quantize(TWO_DP, rounding=ROUND_HALF_UP)


class ManagerReplyOutput(BaseModel):
    """Gemini-compatible structured output for an in-game manager/employee reply."""

    model_config = ConfigDict(extra="forbid")

    reply_text: str = Field(min_length=10, max_length=1200)
    recommended_next_step: str = Field(min_length=5, max_length=300)


# 11 Distinct In-Game Company Roles mapped to Miniature & Full 3D HQ Rooms
INITIAL_ROSTER_TEMPLATES: list[dict[str, Any]] = [
    {
        "role_key": "ceo_advisor",
        "name": "Meera Kapoor",
        "role_title": "Chief of Staff & Strategy Lead",
        "department": "Executive",
        "room_id": "hq",
        "responsibilities": "Coordinates executive priorities, quarterly OKRs, and cross-department alignment.",
        "work_status": "waiting_for_founder",
        "current_task": "Preparing Founder Week-1 launch briefing",
        "salary_inr": Decimal("75000.00"),
        "avatar_color": "#8B7CFF",
    },
    {
        "role_key": "finance_manager",
        "name": "Rohan Deshmukh",
        "role_title": "Finance Manager",
        "department": "Finance",
        "room_id": "finance",
        "responsibilities": "Controls cash flow, burn rate, operating expenses, budgets, and unit economics.",
        "work_status": "waiting_for_founder",
        "current_task": "Auditing 18% operating expense spike",
        "salary_inr": Decimal("68000.00"),
        "avatar_color": "#39D9A5",
    },
    {
        "role_key": "marketing_manager",
        "name": "Ananya Iyer",
        "role_title": "Marketing Manager",
        "department": "Marketing",
        "room_id": "marketing",
        "responsibilities": "Leads customer acquisition campaigns, channel ROI, brand positioning, and growth.",
        "work_status": "waiting_for_founder",
        "current_task": "Drafting ₹50,000 customer acquisition sprint",
        "salary_inr": Decimal("62000.00"),
        "avatar_color": "#37D6C0",
    },
    {
        "role_key": "sales_manager",
        "name": "Vikram Malhotra",
        "role_title": "Sales Manager",
        "department": "Sales",
        "room_id": "sales",
        "responsibilities": "Manages B2B/B2C conversion pipeline, pricing negotiations, and enterprise accounts.",
        "work_status": "working",
        "current_task": "Following up with 24 corporate lunch leads",
        "salary_inr": Decimal("58000.00"),
        "avatar_color": "#F6B94B",
    },
    {
        "role_key": "operations_manager",
        "name": "Karthik Nair",
        "role_title": "Operations Manager",
        "department": "Operations",
        "room_id": "operations",
        "responsibilities": "Oversees fulfillment capacity, supplier reliability, SLAs, and delivery logistics.",
        "work_status": "working",
        "current_task": "Balancing peak-hour order capacity",
        "salary_inr": Decimal("60000.00"),
        "avatar_color": "#FB923C",
    },
    {
        "role_key": "product_lead",
        "name": "Divya Menon",
        "role_title": "Product & Technology Lead",
        "department": "Product",
        "room_id": "technology",
        "responsibilities": "Drives product roadmap, engineering reliability, uptime, and UX velocity.",
        "work_status": "working",
        "current_task": "Optimizing checkout latency & app stability",
        "salary_inr": Decimal("72000.00"),
        "avatar_color": "#38BDF8",
    },
    {
        "role_key": "hr_manager",
        "name": "Priya Kulkarni",
        "role_title": "HR Manager",
        "department": "HR",
        "room_id": "hr",
        "responsibilities": "Handles hiring, compensation fairness, team morale, and organizational culture.",
        "work_status": "available",
        "current_task": "Reviewing candidate pipeline for Ops & Sales",
        "salary_inr": Decimal("52000.00"),
        "avatar_color": "#F472B6",
    },
    {
        "role_key": "investor_partner",
        "name": "Siddharth Verma",
        "role_title": "Seed Investor Partner",
        "department": "Boardroom",
        "room_id": "boardroom",
        "responsibilities": "Evaluates runway discipline, growth traction, governance, and Series-A readiness.",
        "work_status": "in_meeting",
        "current_task": "Waiting in Boardroom for quarterly traction review",
        "salary_inr": Decimal("0.00"),
        "avatar_color": "#F6C453",
    },
    {
        "role_key": "crisis_director",
        "name": "Arjun Rao",
        "role_title": "Risk & Crisis Director",
        "department": "Crisis",
        "room_id": "crisis",
        "responsibilities": "Monitors operational bottlenecks, PR incidents, compliance alerts, and contingency plans.",
        "work_status": "working",
        "current_task": "Monitoring live SLA & cash runway indicators",
        "salary_inr": Decimal("64000.00"),
        "avatar_color": "#FF647C",
    },
    {
        "role_key": "support_lead",
        "name": "Neha Joshi",
        "role_title": "Customer Support Lead",
        "department": "Support",
        "room_id": "support",
        "responsibilities": "Resolves customer escalations, tracks CSAT/NPS, and reduces churn.",
        "work_status": "working",
        "current_task": "Tracking customer satisfaction & retention feedback",
        "salary_inr": Decimal("44000.00"),
        "avatar_color": "#60A5FA",
    },
    {
        "role_key": "mentor_coach",
        "name": "Prof. Nova",
        "role_title": "Startup Mentor & Learning Coach",
        "department": "Learning",
        "room_id": "learning",
        "responsibilities": "Guides founders on strategic frameworks, unit economics, and post-decision reflection.",
        "work_status": "available",
        "current_task": "Available in Learning & Mentoring Center",
        "salary_inr": Decimal("0.00"),
        "avatar_color": "#A78BFA",
    },
]

DEPT_TO_ROOM: dict[str, str] = {
    "Executive": "hq",
    "Finance": "finance",
    "Marketing": "marketing",
    "Sales": "sales",
    "Operations": "operations",
    "Product": "technology",
    "HR": "hr",
    "Boardroom": "boardroom",
    "Crisis": "crisis",
    "Support": "support",
    "Learning": "learning",
}


def _resolve_active_session(
    db: Session, user: User, session_id: uuid.UUID | None = None
) -> tuple[GameSession, BusinessState, str, str]:
    """Return owned GameSession + BusinessState, auto-creating a starter QuickBite session if none exists."""
    game_session: GameSession | None = None
    if session_id is not None:
        game_session = db.get(GameSession, session_id)
        if game_session is None:
            raise NotFoundError("Game session not found.")
        if game_session.user_id != user.id:
            raise AuthorizationError("You do not have permission to access this company session.")
    else:
        game_session = db.scalar(
            select(GameSession)
            .where(GameSession.user_id == user.id)
            .order_by(desc(GameSession.updated_at))
            .limit(1)
        )
        if game_session is None:
            # Auto-bootstrap starter session so new founders can enter 3D Company HQ immediately
            seed_quickbite_scenario(db)
            created = create_game_session(db, user, scenario_slug="quickbite-bengaluru")
            game_session = db.get(GameSession, created.id)
            assert game_session is not None

    state = db.scalar(select(BusinessState).where(BusinessState.session_id == game_session.id))
    if state is None:
        raise NotFoundError("Business state not found for this session.")

    startup_name = "QuickBite Bengaluru"
    industry_code = str((state.extra_metrics or {}).get("industry_code", "foodtech"))
    if game_session.startup_id is not None:
        st = db.get(Startup, game_session.startup_id)
        if st is not None:
            startup_name = st.name
            industry_code = (
                getattr(st, "industry_code", None)
                or getattr(st, "industry_name", None)
                or industry_code
            )
    else:
        sc = db.get(Scenario, game_session.scenario_id)
        if sc is not None:
            startup_name = sc.title

    return game_session, state, startup_name, industry_code


def _ensure_company_seeded(
    db: Session,
    user: User,
    game_session: GameSession,
    state: BusinessState,
    startup_name: str,
) -> list[CompanyEmployee]:
    """Ensure the session has its persistent employee roster, initial work assignments, and inbox messages."""
    employees = list(
        db.scalars(
            select(CompanyEmployee)
            .where(CompanyEmployee.session_id == game_session.id)
            .order_by(CompanyEmployee.created_at)
        ).all()
    )
    if employees:
        return employees

    by_key: dict[str, CompanyEmployee] = {}
    for tpl in INITIAL_ROSTER_TEMPLATES:
        emp = CompanyEmployee(
            user_id=user.id,
            session_id=game_session.id,
            startup_id=game_session.startup_id,
            name=tpl["name"],
            role_key=tpl["role_key"],
            role_title=tpl["role_title"],
            department=tpl["department"],
            room_id=tpl["room_id"],
            responsibilities=tpl["responsibilities"],
            work_status=tpl["work_status"],
            current_task=tpl["current_task"],
            salary_inr=tpl["salary_inr"],
            morale=int(state.team_morale),
            avatar_color=tpl["avatar_color"],
        )
        db.add(emp)
        by_key[tpl["role_key"]] = emp
    db.flush()

    fin_emp = by_key["finance_manager"]
    mkt_emp = by_key["marketing_manager"]
    inv_emp = by_key["investor_partner"]
    ops_emp = by_key["operations_manager"]

    fin_assign = CompanyAssignment(
        user_id=user.id,
        session_id=game_session.id,
        startup_id=game_session.startup_id,
        employee_id=fin_emp.id,
        department="Finance",
        room_id="finance",
        title="Control 18% Operating Expense Increase",
        context=(
            f"{startup_name} currently holds ₹{state.cash_balance:,.2f} in cash with fixed overhead at "
            f"₹{(state.extra_metrics or {}).get('fixed_expenses', '65000.00')}. Operating expenses rose 18%."
        ),
        objective="Decide whether to trim non-salary operating overhead or grow revenue without hurting morale.",
        budget_limit_inr=Decimal("50000.00"),
        status="open",
        due_turn=game_session.current_turn + 1,
        reward_xp=90,
    )
    mkt_assign = CompanyAssignment(
        user_id=user.id,
        session_id=game_session.id,
        startup_id=game_session.startup_id,
        employee_id=mkt_emp.id,
        department="Marketing",
        room_id="marketing",
        title="Acquire 100 New Customers This Week",
        context=(
            f"Current active customers: {state.active_customers}. We have ₹50,000 earmarked for a focused "
            f"acquisition sprint across social, search, and referrals."
        ),
        objective="Reply with your marketing spend & channel direction, or launch a campaign in Marketing Arena.",
        budget_limit_inr=Decimal("50000.00"),
        status="open",
        due_turn=game_session.current_turn + 1,
        reward_xp=85,
    )
    board_assign = CompanyAssignment(
        user_id=user.id,
        session_id=game_session.id,
        startup_id=game_session.startup_id,
        employee_id=inv_emp.id,
        department="Boardroom",
        room_id="boardroom",
        title="Seed Investor Traction & Runway Review",
        context="Siddharth Verma (Seed Partner) is in the Boardroom reviewing burn discipline and growth plan.",
        objective="Present a balanced pricing/capacity strategy and confirm your Turn 1 executive decision.",
        budget_limit_inr=Decimal("100000.00"),
        status="open",
        due_turn=game_session.current_turn + 2,
        reward_xp=100,
    )
    db.add_all([fin_assign, mkt_assign, board_assign])
    db.flush()

    initial_messages = [
        CompanyMessage(
            user_id=user.id,
            session_id=game_session.id,
            startup_id=game_session.startup_id,
            employee_id=fin_emp.id,
            assignment_id=fin_assign.id,
            sender_type="employee",
            sender_name=fin_emp.name,
            sender_role=fin_emp.role_title,
            department="Finance",
            room_id="finance",
            body=(
                f"Welcome to {startup_name}, Founder. Our operating expenses have increased by 18% while our cash "
                f"balance sits at ₹{state.cash_balance:,.2f}. Should we reduce unnecessary operating costs or push "
                f"for higher revenue? Tell me your exact instruction and I will validate the numbers before execution."
            ),
            ai_source="system",
            is_read=False,
        ),
        CompanyMessage(
            user_id=user.id,
            session_id=game_session.id,
            startup_id=game_session.startup_id,
            employee_id=mkt_emp.id,
            assignment_id=mkt_assign.id,
            sender_type="employee",
            sender_name=mkt_emp.name,
            sender_role=mkt_emp.role_title,
            department="Marketing",
            room_id="marketing",
            body=(
                "We need to acquire 100 new customers this week. Our marketing budget is ₹50,000. "
                "What strategy should we follow? You can reply with a budget instruction right here or walk into the Marketing Arena."
            ),
            ai_source="system",
            is_read=False,
        ),
        CompanyMessage(
            user_id=user.id,
            session_id=game_session.id,
            startup_id=game_session.startup_id,
            employee_id=inv_emp.id,
            assignment_id=board_assign.id,
            sender_type="employee",
            sender_name=inv_emp.name,
            sender_role=inv_emp.role_title,
            department="Boardroom",
            room_id="boardroom",
            body=(
                f"I'm in the Boardroom reviewing {startup_name}'s opening metrics. Before our next milestone, "
                "show me disciplined unit economics—protect cash runway while growing active customers."
            ),
            ai_source="system",
            is_read=False,
        ),
        CompanyMessage(
            user_id=user.id,
            session_id=game_session.id,
            startup_id=game_session.startup_id,
            employee_id=ops_emp.id,
            sender_type="employee",
            sender_name=ops_emp.name,
            sender_role=ops_emp.role_title,
            department="Operations",
            room_id="operations",
            body=(
                f"Operations floor is live with delivery capacity at {state.operational_capacity} orders/turn. "
                "If marketing ramps demand sharply, let's expand capacity so customer satisfaction stays above 75%."
            ),
            ai_source="system",
            is_read=False,
        ),
    ]
    db.add_all(initial_messages)
    db.commit()

    return list(by_key.values())


def _parse_rupee_amount(text: str) -> Decimal | None:
    """Extract an INR amount like '₹50,000', '50000', '45k', '1.5 lakh' from natural language."""
    lowered = text.lower()
    lakh_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:lakh|lac)s?", lowered)
    if lakh_match:
        return _q(Decimal(lakh_match.group(1)) * Decimal("100000"))

    k_match = re.search(r"(?:₹|rs\.?|inr)?\s*(\d+(?:\.\d+)?)\s*k\b", lowered)
    if k_match:
        return _q(Decimal(k_match.group(1)) * Decimal("1000"))

    curr_match = re.search(r"(?:₹|rs\.?|inr)\s*([\d,]+(?:\.\d{1,2})?)", lowered)
    if curr_match:
        return _q(Decimal(curr_match.group(1).replace(",", "")))

    # Bare 4+ digit numbers (e.g. "spend 30000 on marketing")
    num_match = re.search(r"\b(\d{1,3}(?:,\d{2,3})+|\d{4,7})\b", text)
    if num_match:
        return _q(Decimal(num_match.group(1).replace(",", "")))

    return None


def _parse_percent(text: str) -> Decimal | None:
    m = re.search(r"(\d+(?:\.\d+)?)\s*%", text)
    if m:
        return _q(Decimal(m.group(1)))
    return None


def _parse_natural_language_operation(
    raw_text: str,
    department: str,
    state: BusinessState,
) -> tuple[str, dict[str, Any], str, str] | None:
    """Parse a natural-language instruction into a validated structured simulation operation.

    Returns (parsed_intent, proposed_operation_json, validation_status, validation_notes) or None if purely conversational.
    """
    lowered = raw_text.lower()
    pct = _parse_percent(raw_text)
    amount = _parse_rupee_amount(raw_text)

    # 1. Cost / Expense Reduction (e.g., "Reduce unnecessary operating costs by 10%, don't reduce salaries")
    if any(k in lowered for k in ("reduce", "cut", "trim", "lower", "save")) and any(
        k in lowered for k in ("cost", "expense", "overhead", "burn", "spending")
    ):
        cut_pct = min(Decimal("35.00"), max(Decimal("5.00"), pct or Decimal("10.00")))
        protect_salaries = any(
            k in lowered for k in ("salary", "salaries", "payroll", "employee", "staff", "don't cut", "not reduce")
        )
        base_fixed = Decimal(str((state.extra_metrics or {}).get("fixed_expenses", "65000.00")))
        estimated_savings = _q(base_fixed * (cut_pct / Decimal("100.00")))
        new_fixed = _q(max(Decimal("25000.00"), base_fixed - estimated_savings))

        if pct is not None and pct > Decimal("40.00"):
            return (
                "reduce_operating_costs",
                {
                    "decision_type": "strategy",
                    "summary": f"Attempted {pct}% operating cost cut",
                    "overhead_reduction_percent": str(pct),
                    "protect_salaries": protect_salaries,
                    "estimated_monthly_savings_inr": str(estimated_savings),
                    "new_fixed_expenses_inr": str(new_fixed),
                    "marketing_spend": "0.00",
                    "delivery_capacity_investment": "0.00",
                    "team_investment": "0.00",
                    "tech_investment": "0.00",
                    "price_per_order": str(state.average_order_value),
                    "discount_percent": "0.00",
                },
                "rejected",
                f"Cutting {pct}% of operating overhead in one turn exceeds the safe operational limit (max 40%). Try 5%–30%.",
            )

        return (
            "reduce_operating_costs",
            {
                "decision_type": "strategy",
                "summary": (
                    f"Reduce non-salary operating overhead by {cut_pct}% (protecting employee salaries)"
                    if protect_salaries
                    else f"Reduce operating overhead by {cut_pct}%"
                ),
                "overhead_reduction_percent": str(cut_pct),
                "protect_salaries": protect_salaries,
                "estimated_monthly_savings_inr": str(estimated_savings),
                "new_fixed_expenses_inr": str(new_fixed),
                "marketing_spend": "0.00",
                "delivery_capacity_investment": "0.00",
                "team_investment": "0.00",
                "tech_investment": "0.00",
                "price_per_order": str(state.average_order_value),
                "discount_percent": "0.00",
            },
            "valid",
            (
                f"Validated against ₹{state.cash_balance:,.2f} cash balance. Trimming non-salary overhead by {cut_pct}% "
                f"lowers fixed expenses from ₹{base_fixed:,.2f} to ₹{new_fixed:,.2f} (saving ~₹{estimated_savings:,.2f}/turn) "
                f"while preserving team salaries and morale."
            ),
        )

    # 2. Marketing Spend / Campaign Execution
    if any(k in lowered for k in ("marketing", "campaign", "acquire", "customers", "ads", "social media")) and (
        amount is not None or any(k in lowered for k in ("spend", "allocate", "invest", "launch", "budget"))
    ):
        spend = amount if amount is not None else Decimal("35000.00")
        valid = spend > Decimal("0.00") and spend <= state.cash_balance
        notes = (
            f"Validated: ₹{spend:,.2f} marketing allocation is within available cash (₹{state.cash_balance:,.2f})."
            if valid
            else f"Rejected: ₹{spend:,.2f} exceeds available cash balance (₹{state.cash_balance:,.2f})."
        )
        return (
            "marketing_allocation",
            {
                "decision_type": "marketing",
                "summary": f"Allocate ₹{spend:,.2f} to customer acquisition marketing",
                "marketing_spend": str(spend),
                "delivery_capacity_investment": "0.00",
                "team_investment": "0.00",
                "tech_investment": "0.00",
                "price_per_order": str(state.average_order_value),
                "discount_percent": "0.00",
            },
            "valid" if valid else "rejected",
            notes,
        )

    # 3. Operations / Delivery Capacity Investment
    if any(k in lowered for k in ("delivery", "capacity", "logistics", "operations", "supplier", "fleet")) and (
        amount is not None or any(k in lowered for k in ("invest", "expand", "increase", "add", "upgrade"))
    ):
        spend = amount if amount is not None else Decimal("30000.00")
        valid = spend > Decimal("0.00") and spend <= state.cash_balance
        notes = (
            f"Validated: ₹{spend:,.2f} operations capacity upgrade is within cash balance (₹{state.cash_balance:,.2f})."
            if valid
            else f"Rejected: ₹{spend:,.2f} exceeds available cash balance (₹{state.cash_balance:,.2f})."
        )
        return (
            "operations_capacity_upgrade",
            {
                "decision_type": "operations",
                "summary": f"Invest ₹{spend:,.2f} into operations & delivery capacity",
                "marketing_spend": "0.00",
                "delivery_capacity_investment": str(spend),
                "team_investment": "0.00",
                "tech_investment": "0.00",
                "price_per_order": str(state.average_order_value),
                "discount_percent": "0.00",
            },
            "valid" if valid else "rejected",
            notes,
        )

    # 4. Hiring / Team Investment
    if any(k in lowered for k in ("hire", "team", "training", "morale", "staff", "employees")) and (
        amount is not None or any(k in lowered for k in ("invest", "hire", "expand", "boost", "raise"))
    ):
        spend = amount if amount is not None else Decimal("25000.00")
        valid = spend > Decimal("0.00") and spend <= state.cash_balance
        notes = (
            f"Validated: ₹{spend:,.2f} team & hiring investment is within cash balance (₹{state.cash_balance:,.2f})."
            if valid
            else f"Rejected: ₹{spend:,.2f} exceeds available cash balance (₹{state.cash_balance:,.2f})."
        )
        return (
            "team_hiring_investment",
            {
                "decision_type": "hiring",
                "summary": f"Invest ₹{spend:,.2f} in team hiring & productivity",
                "marketing_spend": "0.00",
                "delivery_capacity_investment": "0.00",
                "team_investment": str(spend),
                "tech_investment": "0.00",
                "price_per_order": str(state.average_order_value),
                "discount_percent": "0.00",
            },
            "valid" if valid else "rejected",
            notes,
        )

    # 5. Product / Tech Investment
    if any(k in lowered for k in ("product", "tech", "engineering", "feature", "quality", "app")) and (
        amount is not None or any(k in lowered for k in ("invest", "build", "upgrade", "allocate"))
    ):
        spend = amount if amount is not None else Decimal("30000.00")
        valid = spend > Decimal("0.00") and spend <= state.cash_balance
        notes = (
            f"Validated: ₹{spend:,.2f} product/tech investment is within cash balance (₹{state.cash_balance:,.2f})."
            if valid
            else f"Rejected: ₹{spend:,.2f} exceeds available cash balance (₹{state.cash_balance:,.2f})."
        )
        return (
            "product_tech_investment",
            {
                "decision_type": "product",
                "summary": f"Invest ₹{spend:,.2f} in product & engineering quality",
                "marketing_spend": "0.00",
                "delivery_capacity_investment": "0.00",
                "team_investment": "0.00",
                "tech_investment": str(spend),
                "price_per_order": str(state.average_order_value),
                "discount_percent": "0.00",
            },
            "valid" if valid else "rejected",
            notes,
        )

    # 6. Pricing / Discount Adjustment
    if any(k in lowered for k in ("price", "pricing", "discount")) and (amount is not None or pct is not None):
        current_price = state.average_order_value
        new_price = current_price
        discount = Decimal("0.00")
        if "discount" in lowered and pct is not None:
            discount = min(Decimal("40.00"), max(Decimal("0.00"), pct))
        elif amount is not None and amount >= Decimal("10.00"):
            new_price = amount
        elif pct is not None:
            delta = (pct / Decimal("100.00")) * current_price
            if any(k in lowered for k in ("lower", "reduce", "cut", "decrease")):
                new_price = _q(max(Decimal("50.00"), current_price - delta))
            else:
                new_price = _q(current_price + delta)
        return (
            "pricing_adjustment",
            {
                "decision_type": "pricing",
                "summary": f"Adjust price to ₹{new_price:,.2f} (discount {discount}%)",
                "marketing_spend": "0.00",
                "delivery_capacity_investment": "0.00",
                "team_investment": "0.00",
                "tech_investment": "0.00",
                "price_per_order": str(new_price),
                "discount_percent": str(discount),
            },
            "valid",
            f"Validated pricing update: order price ₹{new_price:,.2f} with {discount}% discount.",
        )

    return None


def _generate_manager_reply(
    *,
    employee: CompanyEmployee,
    startup_name: str,
    industry_code: str,
    state: BusinessState,
    founder_text: str,
    recent_history: list[CompanyMessage],
    proposed_decision: NaturalLanguageDecision | None,
) -> tuple[str, str]:
    """Generate a role-authentic manager reply using real Gemini when available, else honest grounded fallback."""
    settings = get_settings()
    history_snippet = "\n".join(
        f"- {m.sender_name} ({m.sender_role}): {m.body}" for m in recent_history[-6:]
    )
    proposal_note = (
        f"A validated decision proposal has been prepared ({proposed_decision.parsed_intent}, "
        f"status={proposed_decision.validation_status}): {proposed_decision.validation_notes}"
        if proposed_decision is not None
        else "No financial execution proposal was triggered yet; give concrete department guidance."
    )

    if is_gemini_configured(settings):
        try:
            # Gemini API enforces a minimum 10s deadline; use 12s with 0 retries for responsive in-game chat
            chat_settings = settings.model_copy(
                update={"gemini_timeout_seconds": max(12.0, min(settings.gemini_timeout_seconds, 15.0)), "gemini_max_retries": 0}
            )
            provider = GeminiProvider(chat_settings)
            system_instruction = (
                f"You are {employee.name}, the {employee.role_title} ({employee.department} department) "
                f"at {startup_name} (industry: {industry_code}). "
                f"Responsibilities: {employee.responsibilities} "
                "Respond in-character as a realistic startup manager speaking directly to the Founder inside the company. "
                "Cite ONLY the real PostgreSQL business metrics provided below. Never invent metrics or execute SQL. "
                "Keep reply concise (2–4 sentences), actionable, and distinct to your role."
            )
            user_prompt = (
                f"Live Company Metrics (Turn {state.turn_number}):\n"
                f"- Cash Balance: ₹{state.cash_balance:,.2f}\n"
                f"- Cumulative Revenue: ₹{state.cumulative_revenue:,.2f}\n"
                f"- Cumulative Expenses: ₹{state.cumulative_expenses:,.2f}\n"
                f"- Active Customers: {state.active_customers}\n"
                f"- Operational Capacity: {state.operational_capacity}\n"
                f"- Team Morale: {state.team_morale}%\n"
                f"- Brand Reputation: {state.brand_reputation}%\n\n"
                f"Recent Conversation:\n{history_snippet}\n\n"
                f"Founder just said: {founder_text}\n\n"
                f"Backend Proposal Status: {proposal_note}"
            )
            result = provider.generate_structured(
                system_instruction=system_instruction,
                user_prompt=user_prompt,
                response_schema=ManagerReplyOutput,
            )
            return f"{result.parsed.reply_text} Next step: {result.parsed.recommended_next_step}", "gemini"
        except (AIProviderUnavailableError, AIProviderRateLimitError, AIProviderResponseError, Exception) as exc:
            logger.warning("Gemini manager reply fallback for role=%s: %s", employee.role_key, exc)

    # Honest grounded fallback using live PostgreSQL metrics (clearly tagged deterministic_fallback)
    if proposed_decision is not None:
        if proposed_decision.validation_status == "valid":
            return (
                f"Understood, Founder. As your {employee.role_title}, I've checked our live cash balance "
                f"(₹{state.cash_balance:,.2f}) and prepared a validated proposal: {proposed_decision.validation_notes} "
                "Please click 'Confirm & Execute Decision' to run this through the deterministic business simulation.",
                "deterministic_fallback",
            )
        return (
            f"Founder, as {employee.role_title} I had to flag this request: {proposed_decision.validation_notes} "
            "Please adjust the figure within our current runway and reply again.",
            "deterministic_fallback",
        )

    dept_followups: dict[str, str] = {
        "Marketing": "Should we tighten campaign targeting first or improve the landing-page conversion flow before scaling spend?",
        "Finance": "Would you like to cap discretionary spend, accelerate receivable collection, or allocate a specific rupee budget?",
        "Operations": "Should we add peak-hour fulfillment capacity or introduce smart batching to protect delivery SLAs?",
        "Sales": "Should we defend pricing with bundled value or offer a time-bound introductory tier for new accounts?",
        "HR": "Would you like to authorize a targeted hire or rebalance workloads across the existing team?",
        "Support": "Should we issue proactive customer credits for delayed tickets or publish an updated SLA promise?",
        "Product": "Should we prioritize checkout stability fixes this sprint or ship the top customer-requested feature?",
        "Boardroom": "What key traction metric and 12-month milestone will anchor your investor update?",
    }
    followup = dept_followups.get(
        employee.department,
        "Which concrete rupee allocation, percentage target, or operational priority should we execute next?",
    )
    return (
        f"Got it, Founder. Looking at {startup_name}'s live Turn {state.turn_number} numbers "
        f"(Cash ₹{state.cash_balance:,.2f}, Revenue ₹{state.cumulative_revenue:,.2f}, "
        f"{state.active_customers} active customers, morale {state.team_morale}%), "
        f"from the {employee.department} desk ({industry_code}): {followup}",
        "deterministic_fallback",
    )


def get_room_activity_map(db: Session, user: User, session_id: uuid.UUID) -> dict[str, RoomActivityStatus]:
    """Compute live per-room activity metrics shared between Full 3D HQ and Realistic Miniature 3D Campus."""
    employees = list(
        db.scalars(select(CompanyEmployee).where(CompanyEmployee.session_id == session_id)).all()
    )
    assignments = list(
        db.scalars(select(CompanyAssignment).where(CompanyAssignment.session_id == session_id)).all()
    )
    messages = list(
        db.scalars(
            select(CompanyMessage).where(
                CompanyMessage.session_id == session_id,
                CompanyMessage.is_read.is_(False),
                CompanyMessage.sender_type == "employee",
            )
        ).all()
    )
    active_crises = list(
        db.scalars(
            select(CrisisEvent).where(
                CrisisEvent.session_id == session_id,
                CrisisEvent.status.in_(["active", "escalated"]),
            )
        ).all()
    )
    active_multi_crises = list(
        db.scalars(
            select(MultiDeptCrisis).where(
                MultiDeptCrisis.session_id == session_id,
                MultiDeptCrisis.status.in_(["active", "responding"]),
            )
        ).all()
    )
    active_scenarios = list(
        db.scalars(
            select(CompanyScenarioEvent).where(
                CompanyScenarioEvent.session_id == session_id,
                CompanyScenarioEvent.status.in_(["open", "in_discussion", "escalated"]),
            )
        ).all()
    )
    total_active_crises = len(active_crises) + len(active_multi_crises)

    rooms = [
        ("hq", "Executive HQ"),
        ("boardroom", "Boardroom"),
        ("crisis", "Crisis Room"),
        ("operations", "Decision & Operations Arena"),
        ("finance", "Finance Arena"),
        ("marketing", "Marketing Arena"),
        ("sales", "Sales Department"),
        ("technology", "Product & Technology"),
        ("hr", "Human Resources"),
        ("support", "Customer Support"),
        ("learning", "Learning & Mentoring Center"),
    ]

    result: dict[str, RoomActivityStatus] = {}
    for room_id, dept in rooms:
        emp_count = sum(1 for e in employees if e.room_id == room_id)
        unread = sum(1 for m in messages if m.room_id == room_id)
        room_scenarios = [s for s in active_scenarios if DEPT_TO_ROOM.get(s.department, "hq") == room_id]
        open_a = sum(1 for a in assignments if a.room_id == room_id and a.status != "completed") + len(room_scenarios)
        meeting_active = any(e.room_id == room_id and e.work_status == "in_meeting" for e in employees) or (
            room_id == "boardroom" and open_a > 0
        )
        escalated_in_room = [s for s in room_scenarios if s.status == "escalated" or s.severity == "critical"]
        crisis_active = (room_id == "crisis" and total_active_crises > 0) or len(escalated_in_room) > 0
        if crisis_active and escalated_in_room:
            status_label = f"ALERT: {escalated_in_room[0].title[:30]}"
        elif crisis_active:
            status_label = f"ALERT: {total_active_crises} Active Crisis"
        elif room_scenarios:
            status_label = f"Live Event: {room_scenarios[0].title[:28]}"
        elif meeting_active:
            status_label = "Executive Meeting Active"
        elif open_a > 0:
            status_label = f"{open_a} Active Assignment"
        elif unread > 0:
            status_label = f"{unread} Unread Message"
        else:
            status_label = "Operating Normally"

        result[room_id] = RoomActivityStatus(
            room_id=room_id,
            department=dept,
            unread_messages=unread,
            open_assignments=open_a,
            employee_count=emp_count,
            meeting_active=meeting_active,
            crisis_active=crisis_active,
            status_label=status_label,
        )
    return result


def get_company_state(
    db: Session, user: User, session_id: uuid.UUID | None = None
) -> CompanyStateResponse:
    """Return full synchronized Company-Life state for the user's active startup session."""
    game_session, state, startup_name, industry_code = _resolve_active_session(db, user, session_id)
    employees = _ensure_company_seeded(db, user, game_session, state, startup_name)

    assignments = list(
        db.scalars(
            select(CompanyAssignment)
            .where(CompanyAssignment.session_id == game_session.id)
            .order_by(CompanyAssignment.created_at)
        ).all()
    )
    messages = list(
        db.scalars(
            select(CompanyMessage)
            .where(CompanyMessage.session_id == game_session.id)
            .order_by(CompanyMessage.created_at)
        ).all()
    )
    pending_decisions = list(
        db.scalars(
            select(NaturalLanguageDecision)
            .where(
                NaturalLanguageDecision.session_id == game_session.id,
                NaturalLanguageDecision.status == "pending_confirmation",
            )
            .order_by(desc(NaturalLanguageDecision.created_at))
        ).all()
    )
    active_crises = list(
        db.scalars(
            select(CrisisEvent).where(
                CrisisEvent.session_id == game_session.id,
                CrisisEvent.status.in_(["active", "escalated"]),
            )
        ).all()
    )

    room_activity = get_room_activity_map(db, user, game_session.id)
    completed_assignments = sum(1 for a in assignments if a.status == "completed")
    story_chapter = min(5, 1 + completed_assignments + (1 if game_session.current_turn >= 2 else 0))

    chapters = [
        StoryChapterInfo(
            chapter_number=1,
            title="Founding & Office Launch",
            objective="Enter your 3D Headquarters, meet department managers, and inspect opening cash.",
            completed=story_chapter > 1,
            current=story_chapter == 1,
        ),
        StoryChapterInfo(
            chapter_number=2,
            title="Financial Discipline & First Customers",
            objective="Respond to Finance & Marketing managers and confirm your first validated decision.",
            completed=story_chapter > 2,
            current=story_chapter == 2,
        ),
        StoryChapterInfo(
            chapter_number=3,
            title="Boardroom & Operational Scaling",
            objective="Meet your Seed Investor in the Boardroom and expand operations capacity.",
            completed=story_chapter > 3,
            current=story_chapter == 3,
        ),
        StoryChapterInfo(
            chapter_number=4,
            title="Crisis Command & Team Growth",
            objective="Resolve executive crises in the Crisis Room and grow your department roster.",
            completed=story_chapter > 4,
            current=story_chapter == 4,
        ),
        StoryChapterInfo(
            chapter_number=5,
            title="Series-A Expansion",
            objective="Sustain profitability across turns and expand your Headquarters Tier.",
            completed=False,
            current=story_chapter == 5,
        ),
    ]

    sat = Decimal(str((state.extra_metrics or {}).get("customer_satisfaction", "72.00")))

    return CompanyStateResponse(
        session_id=game_session.id,
        startup_id=game_session.startup_id,
        startup_name=startup_name,
        industry_code=industry_code,
        turn_number=state.turn_number,
        cash_balance=state.cash_balance,
        cumulative_revenue=state.cumulative_revenue,
        cumulative_expenses=state.cumulative_expenses,
        active_customers=state.active_customers,
        team_morale=state.team_morale,
        brand_reputation=state.brand_reputation,
        customer_satisfaction=sat,
        unread_count=sum(1 for m in messages if not m.is_read and m.sender_type == "employee"),
        open_assignments_count=sum(1 for a in assignments if a.status != "completed"),
        active_crises_count=len(active_crises),
        story_chapter=story_chapter,
        story_chapters=chapters,
        employees=[CompanyEmployeeResponse.model_validate(e) for e in employees],
        assignments=[CompanyAssignmentResponse.model_validate(a) for a in assignments],
        messages=[CompanyMessageResponse.model_validate(m) for m in messages],
        pending_decisions=[NaturalLanguageDecisionResponse.model_validate(d) for d in pending_decisions],
        room_activity=room_activity,
    )


def send_company_message(
    db: Session, user: User, payload: SendCompanyMessageRequest
) -> SendCompanyMessageResponse:
    """Persist founder reply, parse any NL business decision, and generate a grounded manager reply."""
    game_session, state, startup_name, industry_code = _resolve_active_session(db, user, payload.session_id)
    _ensure_company_seeded(db, user, game_session, state, startup_name)

    employee = db.get(CompanyEmployee, payload.employee_id)
    if employee is None or employee.session_id != game_session.id or employee.user_id != user.id:
        raise NotFoundError("Company employee not found in your active startup.")

    # Mark prior unread messages from this employee as read
    prior_unread = db.scalars(
        select(CompanyMessage).where(
            CompanyMessage.session_id == game_session.id,
            CompanyMessage.employee_id == employee.id,
            CompanyMessage.is_read.is_(False),
        )
    ).all()
    for pm in prior_unread:
        pm.is_read = True

    founder_msg = CompanyMessage(
        user_id=user.id,
        session_id=game_session.id,
        startup_id=game_session.startup_id,
        employee_id=employee.id,
        assignment_id=payload.assignment_id,
        sender_type="founder",
        sender_name=user.full_name,
        sender_role="Founder & CEO",
        department=employee.department,
        room_id=employee.room_id,
        body=payload.body.strip(),
        ai_source="user",
        is_read=True,
    )
    db.add(founder_msg)

    # Check if the founder's message contains an actionable natural-language business decision
    proposed_decision: NaturalLanguageDecision | None = None
    parsed = _parse_natural_language_operation(payload.body, employee.department, state)
    if parsed is not None:
        intent, op_json, val_status, val_notes = parsed
        idem_key = payload.idempotency_key or f"nl-{uuid.uuid4().hex[:16]}"
        existing_nl = db.scalar(
            select(NaturalLanguageDecision).where(
                NaturalLanguageDecision.user_id == user.id,
                NaturalLanguageDecision.idempotency_key == idem_key,
            )
        )
        if existing_nl is not None:
            raise ConflictError("This business decision proposal has already been submitted.")

        # Auto-link open assignment in this department if not explicitly supplied
        linked_assignment_id = payload.assignment_id
        if linked_assignment_id is None:
            open_assign = db.scalar(
                select(CompanyAssignment).where(
                    CompanyAssignment.session_id == game_session.id,
                    CompanyAssignment.room_id == employee.room_id,
                    CompanyAssignment.status != "completed",
                )
            )
            if open_assign is not None:
                linked_assignment_id = open_assign.id

        proposed_decision = NaturalLanguageDecision(
            user_id=user.id,
            session_id=game_session.id,
            startup_id=game_session.startup_id,
            assignment_id=linked_assignment_id,
            idempotency_key=idem_key,
            raw_text=payload.body.strip(),
            parsed_intent=intent,
            department=employee.department,
            proposed_operation_json=op_json,
            validation_status=val_status,
            validation_notes=val_notes,
            requires_confirmation=True,
            status="pending_confirmation" if val_status == "valid" else "rejected",
        )
        db.add(proposed_decision)
        db.flush()

    recent_history = list(
        db.scalars(
            select(CompanyMessage)
            .where(
                CompanyMessage.session_id == game_session.id,
                CompanyMessage.employee_id == employee.id,
            )
            .order_by(CompanyMessage.created_at)
        ).all()
    )

    reply_text, ai_source = _generate_manager_reply(
        employee=employee,
        startup_name=startup_name,
        industry_code=industry_code,
        state=state,
        founder_text=payload.body.strip(),
        recent_history=recent_history,
        proposed_decision=proposed_decision,
    )

    reply_msg = CompanyMessage(
        user_id=user.id,
        session_id=game_session.id,
        startup_id=game_session.startup_id,
        employee_id=employee.id,
        assignment_id=proposed_decision.assignment_id if proposed_decision else payload.assignment_id,
        proposed_decision_id=proposed_decision.id if proposed_decision else None,
        sender_type="employee",
        sender_name=employee.name,
        sender_role=employee.role_title,
        department=employee.department,
        room_id=employee.room_id,
        body=reply_text,
        ai_source=ai_source,
        is_read=True,
    )
    db.add(reply_msg)
    db.commit()
    db.refresh(founder_msg)
    db.refresh(reply_msg)
    if proposed_decision is not None:
        db.refresh(proposed_decision)

    return SendCompanyMessageResponse(
        founder_message=CompanyMessageResponse.model_validate(founder_msg),
        reply_message=CompanyMessageResponse.model_validate(reply_msg),
        proposed_decision=(
            NaturalLanguageDecisionResponse.model_validate(proposed_decision)
            if proposed_decision is not None
            else None
        ),
    )


def propose_natural_decision(
    db: Session, user: User, payload: ProposeNaturalDecisionRequest
) -> NaturalLanguageDecisionResponse:
    """Directly parse and validate a natural-language business decision without executing it yet."""
    game_session, state, startup_name, _ = _resolve_active_session(db, user, payload.session_id)
    _ensure_company_seeded(db, user, game_session, state, startup_name)

    existing = db.scalar(
        select(NaturalLanguageDecision).where(
            NaturalLanguageDecision.user_id == user.id,
            NaturalLanguageDecision.idempotency_key == payload.idempotency_key,
        )
    )
    if existing is not None:
        raise ConflictError("This business decision proposal has already been submitted.")

    dept = "Executive"
    if payload.employee_id is not None:
        emp = db.get(CompanyEmployee, payload.employee_id)
        if emp and emp.user_id == user.id:
            dept = emp.department

    parsed = _parse_natural_language_operation(payload.raw_text, dept, state)
    if parsed is None:
        raise BadRequestError(
            "Could not extract a concrete financial or operational action. Include an amount (e.g. ₹30,000) or percentage (e.g. 10%).",
            code="unrecognized_business_instruction",
        )

    intent, op_json, val_status, val_notes = parsed
    rec = NaturalLanguageDecision(
        user_id=user.id,
        session_id=game_session.id,
        startup_id=game_session.startup_id,
        assignment_id=payload.assignment_id,
        idempotency_key=payload.idempotency_key,
        raw_text=payload.raw_text.strip(),
        parsed_intent=intent,
        department=dept,
        proposed_operation_json=op_json,
        validation_status=val_status,
        validation_notes=val_notes,
        requires_confirmation=True,
        status="pending_confirmation" if val_status == "valid" else "rejected",
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return NaturalLanguageDecisionResponse.model_validate(rec)


def confirm_natural_decision(
    db: Session, user: User, decision_id: uuid.UUID
) -> ConfirmDecisionResponse:
    """Explicit confirmation gate: execute a validated NL decision through the real deterministic simulation engine."""
    rec = db.get(NaturalLanguageDecision, decision_id)
    if rec is None:
        raise NotFoundError("Natural-language decision proposal not found.")
    if rec.user_id != user.id:
        raise AuthorizationError("You do not have permission to confirm this decision.")
    if rec.status == "executed":
        raise ConflictError("This business decision has already been executed.")
    if rec.status != "pending_confirmation" or rec.validation_status != "valid":
        raise BadRequestError(
            f"Decision cannot be executed in status '{rec.status}'.",
            code="invalid_decision_state",
        )

    game_session, state, _, _ = _resolve_active_session(db, user, rec.session_id)
    cash_before = state.cash_balance
    op = rec.proposed_operation_json or {}

    # Apply validated non-salary overhead reduction before running the deterministic turn
    if rec.parsed_intent == "reduce_operating_costs" and op.get("new_fixed_expenses_inr"):
        updated_extra = dict(state.extra_metrics or {})
        updated_extra["fixed_expenses"] = str(op["new_fixed_expenses_inr"])
        state.extra_metrics = updated_extra
        db.flush()

    decision_req = DecisionSubmissionRequest(
        idempotency_key=f"nl-exec-{rec.id}",
        decision_type=op.get("decision_type", "strategy"),
        summary=str(op.get("summary", rec.raw_text))[:290],
        rationale=rec.raw_text[:1900],
        marketing_spend=Decimal(str(op.get("marketing_spend", "0.00"))),
        delivery_capacity_investment=Decimal(str(op.get("delivery_capacity_investment", "0.00"))),
        team_investment=Decimal(str(op.get("team_investment", "0.00"))),
        tech_investment=Decimal(str(op.get("tech_investment", "0.00"))),
        price_per_order=Decimal(str(op.get("price_per_order", state.average_order_value))),
        discount_percent=Decimal(str(op.get("discount_percent", "0.00"))),
    )
    exec_resp = submit_decision(db, user, game_session.id, decision_req)

    # Mark NL decision executed
    rec.status = "executed"
    rec.confirmed_at = datetime.now(timezone.utc)
    rec.executed_decision_id = exec_resp.decision.id
    rec.simulation_outcome_json = {
        "cash_before": str(cash_before),
        "cash_after": str(exec_resp.business_state.cash_balance),
        "turn_after": exec_resp.business_state.turn_number,
        "cumulative_revenue": str(exec_resp.business_state.cumulative_revenue),
        "active_customers": exec_resp.business_state.active_customers,
        "financial_impact": str(exec_resp.decision.financial_impact),
    }

    # Complete linked work assignment & reward Founder XP (never mutates startup cash!)
    xp_awarded = 60
    assignment_completed = False
    if rec.assignment_id is not None:
        assign = db.get(CompanyAssignment, rec.assignment_id)
        if assign is not None and assign.user_id == user.id and assign.status != "completed":
            assign.status = "completed"
            assign.completed_at = datetime.now(timezone.utc)
            assign.result_summary = (
                f"Executed '{decision_req.summary}'. Cash moved from ₹{cash_before:,.2f} to "
                f"₹{exec_resp.business_state.cash_balance:,.2f} (Turn {exec_resp.business_state.turn_number})."
            )
            xp_awarded += assign.reward_xp
            assignment_completed = True

    prog: GamePlayerProgress = _get_or_create_progress(db, user)
    prog.xp += xp_awarded
    new_level, _, _ = _compute_level(prog.xp)
    prog.level = new_level

    # Update department manager status & send real result follow-up message
    room_id = DEPT_TO_ROOM.get(rec.department, "finance")
    manager = db.scalar(
        select(CompanyEmployee).where(
            CompanyEmployee.session_id == game_session.id,
            CompanyEmployee.room_id == room_id,
        )
    )
    if manager is not None:
        manager.work_status = "working"
        manager.current_task = f"Monitoring results of: {decision_req.summary[:120]}"

    followup = CompanyMessage(
        user_id=user.id,
        session_id=game_session.id,
        startup_id=game_session.startup_id,
        employee_id=manager.id if manager else None,
        assignment_id=rec.assignment_id,
        proposed_decision_id=rec.id,
        sender_type="employee",
        sender_name=manager.name if manager else "Operations Control",
        sender_role=manager.role_title if manager else "Company System",
        department=rec.department,
        room_id=room_id,
        body=(
            f"Decision executed through the simulation engine! '{decision_req.summary}' completed for Turn "
            f"{exec_resp.business_state.turn_number}. Cash moved from ₹{cash_before:,.2f} to "
            f"₹{exec_resp.business_state.cash_balance:,.2f}, active customers: {exec_resp.business_state.active_customers}. "
            f"(+{xp_awarded} Founder XP)"
        ),
        ai_source="system",
        is_read=False,
    )
    db.add(followup)
    db.commit()
    db.refresh(rec)
    db.refresh(followup)

    return ConfirmDecisionResponse(
        decision=NaturalLanguageDecisionResponse.model_validate(rec),
        manager_followup=CompanyMessageResponse.model_validate(followup),
        cash_before=cash_before,
        cash_after=exec_resp.business_state.cash_balance,
        turn_after=exec_resp.business_state.turn_number,
        xp_awarded=xp_awarded,
        assignment_completed=assignment_completed,
    )


def cancel_natural_decision(
    db: Session, user: User, decision_id: uuid.UUID
) -> NaturalLanguageDecisionResponse:
    rec = db.get(NaturalLanguageDecision, decision_id)
    if rec is None:
        raise NotFoundError("Natural-language decision proposal not found.")
    if rec.user_id != user.id:
        raise AuthorizationError("You do not have permission to cancel this decision.")
    if rec.status != "pending_confirmation":
        raise BadRequestError("Only pending proposals can be cancelled.", code="invalid_decision_state")
    rec.status = "cancelled"
    db.commit()
    db.refresh(rec)
    return NaturalLanguageDecisionResponse.model_validate(rec)


def hire_company_employee(
    db: Session, user: User, payload: HireEmployeeRequest
) -> CompanyEmployeeResponse:
    """Hire a new employee into a department after validating startup cash runway."""
    game_session, state, startup_name, _ = _resolve_active_session(db, user, payload.session_id)
    _ensure_company_seeded(db, user, game_session, state, startup_name)

    if state.cash_balance < payload.salary_inr * Decimal("2"):
        raise BadRequestError(
            f"Insufficient runway to hire at ₹{payload.salary_inr:,.2f}/month (require at least 2 months salary in cash).",
            code="insufficient_runway_for_hire",
        )

    room_id = DEPT_TO_ROOM.get(payload.department, "hr")
    emp = CompanyEmployee(
        user_id=user.id,
        session_id=game_session.id,
        startup_id=game_session.startup_id,
        name=payload.name.strip(),
        role_key=f"hire_{uuid.uuid4().hex[:10]}",
        role_title=payload.role_title.strip(),
        department=payload.department,
        room_id=room_id,
        responsibilities=f"Supports {payload.department} execution as {payload.role_title.strip()}.",
        work_status="working",
        current_task=f"Onboarding into {payload.department} department",
        salary_inr=payload.salary_inr,
        morale=82,
        avatar_color="#39D9A5",
    )
    db.add(emp)
    db.flush()

    # Apply real deterministic financial & operational hiring consequences in the same transaction
    salary_dec = _q(payload.salary_inr)
    state.cash_balance = _q(max(Decimal("0.00"), state.cash_balance - salary_dec))
    state.cumulative_expenses = _q(state.cumulative_expenses + salary_dec)
    state.operational_capacity = int(state.operational_capacity) + 40
    state.team_morale = _q(min(Decimal("100.00"), state.team_morale + Decimal("3.00")))

    db.add(
        CompanyMessage(
            user_id=user.id,
            session_id=game_session.id,
            startup_id=game_session.startup_id,
            employee_id=emp.id,
            sender_type="employee",
            sender_name="Priya Kulkarni",
            sender_role="HR Manager",
            department="HR",
            room_id="hr",
            body=(
                f"[New Hire Onboarded] {emp.name} joined {payload.department} as {emp.role_title} "
                f"(₹{salary_dec:,.2f}/mo). First-month payroll deducted from cash (now ₹{state.cash_balance:,.2f}), "
                f"operational capacity increased to {state.operational_capacity}, and team morale rose to {state.team_morale}%."
            ),
            ai_source="deterministic_engine",
            is_read=False,
        )
    )
    db.commit()
    db.refresh(emp)
    return CompanyEmployeeResponse.model_validate(emp)


def mark_message_read(db: Session, user: User, message_id: uuid.UUID) -> CompanyMessageResponse:
    msg = db.get(CompanyMessage, message_id)
    if msg is None:
        raise NotFoundError("Message not found.")
    if msg.user_id != user.id:
        raise AuthorizationError("You do not have permission to update this message.")
    msg.is_read = True
    db.commit()
    db.refresh(msg)
    return CompanyMessageResponse.model_validate(msg)
