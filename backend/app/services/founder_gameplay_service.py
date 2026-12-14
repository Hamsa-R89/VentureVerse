"""Founder Gameplay Service: 15-stage guided journey, real delegation, boardroom negotiation, multi-dept crises & 7-department work."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import Any

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.core.exceptions import AuthorizationError, BadRequestError, ConflictError, NotFoundError
from app.models.company import (
    CompanyAssignment,
    CompanyEmployee,
    CompanyMessage,
    DelegatedTask,
    FounderJourneyProgress,
    MultiDeptCrisis,
    NaturalLanguageDecision,
    StakeholderMeeting,
)
from app.models.marketing import Campaign
from app.models.session import BusinessState
from app.models.user import User
from app.schemas.founder_gameplay import (
    AdvanceDelegationRequest,
    AdvanceJourneyStageRequest,
    BoardroomFinalizeRequest,
    BoardroomRespondRequest,
    CreateDelegationRequest,
    DelegatedTaskResponse,
    DepartmentActionRequest,
    DepartmentActionResponse,
    FounderJourneyResponse,
    FounderStageItem,
    MultiDeptCrisisResponse,
    ProjectBudgetRequest,
    ResolveMultiDeptCrisisRequest,
    StakeholderMeetingResponse,
)
from app.services.company_life_service import (
    DEPT_TO_ROOM,
    _ensure_company_seeded,
    _resolve_active_session,
)
from app.services.game_service import _compute_level, _get_or_create_progress

TWO_DP = Decimal("0.01")


def _q(val: Decimal) -> Decimal:
    return val.quantize(TWO_DP, rounding=ROUND_HALF_UP)


def _clamp_pct(val: Decimal) -> Decimal:
    return _q(min(Decimal("100.00"), max(Decimal("5.00"), val)))


# 15 Progressive, Beginner-Friendly Founder Journey Stages
FOUNDER_STAGES_CATALOG: list[dict[str, Any]] = [
    {
        "stage_number": 1,
        "title": "Become a Founder & Choose Your Idea",
        "simple_goal": "Start your own business adventure with QuickBite or your own custom startup idea.",
        "why_it_matters": "Every real company begins with one clear problem you want to solve for customers.",
        "target_tab": "journey",
        "target_room": "hq",
    },
    {
        "stage_number": 2,
        "title": "Establish Your Company Headquarters",
        "simple_goal": "Open your 3D office and check your starting bank balance.",
        "why_it_matters": "Knowing how much money you have keeps your company safe from running out of cash.",
        "target_tab": "journey",
        "target_room": "hq",
    },
    {
        "stage_number": 3,
        "title": "Meet Your Team & Managers",
        "simple_goal": "Say hello to your Chief of Staff, Finance Manager, Marketing Manager, and team.",
        "why_it_matters": "A founder cannot do every job alone—each manager helps you run a key part of the company.",
        "target_tab": "messages",
        "target_room": "hq",
    },
    {
        "stage_number": 4,
        "title": "Receive Your First Work Assignment",
        "simple_goal": "Check your company inbox and open your first manager assignment.",
        "why_it_matters": "Real companies react to real problems every week instead of guessing.",
        "target_tab": "assignments",
        "target_room": "finance",
    },
    {
        "stage_number": 5,
        "title": "Delegate Work to an Employee",
        "simple_goal": "Assign a real task with a deadline to the right department employee.",
        "why_it_matters": "Good delegation matches the right person to the right job—late work hurts your team and customers.",
        "target_tab": "delegate",
        "target_room": "operations",
    },
    {
        "stage_number": 6,
        "title": "Understand Project Costs with Finance",
        "simple_goal": "Talk to your Finance Manager about operating costs and cash safety.",
        "why_it_matters": "If costs grow faster than sales, even a popular company can run out of money.",
        "target_tab": "messages",
        "target_room": "finance",
    },
    {
        "stage_number": 7,
        "title": "Prepare Your Project Budget",
        "simple_goal": "Split your budget across Marketing, Operations, Product, and HR without overspending.",
        "why_it_matters": "A budget is your spending map so every rupee helps grow the business.",
        "target_tab": "journey",
        "target_room": "finance",
    },
    {
        "stage_number": 8,
        "title": "Present to Stakeholders in the Boardroom",
        "simple_goal": "Accept your Boardroom invite, explain your budget & expected revenue, and answer investor questions.",
        "why_it_matters": "Investors only fund founders who understand their numbers and have a clear backup plan.",
        "target_tab": "boardroom",
        "target_room": "boardroom",
    },
    {
        "stage_number": 9,
        "title": "Approve & Execute Your Project",
        "simple_goal": "Make your final Boardroom decision (raise funding or self-fund lean) and lock it in.",
        "why_it_matters": "Funding gives faster growth, while self-funding keeps full ownership—both have real trade-offs.",
        "target_tab": "boardroom",
        "target_room": "boardroom",
    },
    {
        "stage_number": 10,
        "title": "Launch a Marketing Campaign",
        "simple_goal": "Run a Marketing department campaign or open the Marketing Arena to reach new customers.",
        "why_it_matters": "Great products still need smart marketing so customers discover you.",
        "target_tab": "departments",
        "target_room": "marketing",
    },
    {
        "stage_number": 11,
        "title": "Acquire & Serve Customers",
        "simple_goal": "Close customer deals in Sales and keep service quality high.",
        "why_it_matters": "Happy customers buy again and tell friends, which lowers your future marketing cost.",
        "target_tab": "departments",
        "target_room": "sales",
    },
    {
        "stage_number": 12,
        "title": "Manage Sales, Product & Operations",
        "simple_goal": "Keep product quality and delivery operations running smoothly as orders grow.",
        "why_it_matters": "Selling more than you can deliver creates delays and unhappy customers.",
        "target_tab": "departments",
        "target_room": "operations",
    },
    {
        "stage_number": 13,
        "title": "Handle Employee & Customer Problems",
        "simple_goal": "Support your team in HR and resolve customer escalations in Customer Support.",
        "why_it_matters": "Caring for both employees and customers protects morale and brand trust.",
        "target_tab": "departments",
        "target_room": "hr",
    },
    {
        "stage_number": 14,
        "title": "Lead a Multi-Department Crisis Response",
        "simple_goal": "Coordinate Finance, Operations, Marketing, Sales, Product, and HR to solve a real crisis.",
        "why_it_matters": "Big emergencies require departments working together—not one team acting alone.",
        "target_tab": "crisis",
        "target_room": "crisis",
    },
    {
        "stage_number": 15,
        "title": "Review Performance & Grow Your Company",
        "simple_goal": "Inspect your company results, upgrade your headquarters, and plan your next expansion.",
        "why_it_matters": "Reviewing real outcomes helps you make smarter decisions every turn.",
        "target_tab": "arenas",
        "target_room": "hq",
    },
]


def _get_or_create_journey(db: Session, user: User, session_id: uuid.UUID) -> FounderJourneyProgress:
    prog = db.scalar(select(FounderJourneyProgress).where(FounderJourneyProgress.session_id == session_id))
    if prog is None:
        prog = FounderJourneyProgress(
            user_id=user.id,
            session_id=session_id,
            current_stage=3,
            completed_stages_json=[1, 2],
            stage_outcomes_json={
                "1": "Founded startup and selected business direction.",
                "2": "Opened 3D Company Headquarters with starting capital.",
            },
        )
        db.add(prog)
        db.flush()
    return prog


def _mark_stage_done(prog: FounderJourneyProgress, stage_num: int, outcome: str) -> None:
    completed = set(int(x) for x in (prog.completed_stages_json or []))
    completed.add(stage_num)
    prog.completed_stages_json = sorted(completed)
    outcomes = dict(prog.stage_outcomes_json or {})
    outcomes[str(stage_num)] = outcome
    prog.stage_outcomes_json = outcomes
    # Advance current_stage to first uncompleted stage
    next_stage = 15
    for s in range(1, 16):
        if s not in completed:
            next_stage = s
            break
    prog.current_stage = next_stage


def _award_xp(db: Session, user: User, amount: int) -> None:
    gprog = _get_or_create_progress(db, user)
    gprog.xp += amount
    lvl, _, _ = _compute_level(gprog.xp)
    gprog.level = lvl


def get_founder_journey(
    db: Session, user: User, session_id: uuid.UUID | None = None
) -> FounderJourneyResponse:
    """Return the synchronized 15-stage guided founder journey derived from actual PostgreSQL records."""
    game_session, state, startup_name, _ = _resolve_active_session(db, user, session_id)
    _ensure_company_seeded(db, user, game_session, state, startup_name)
    prog = _get_or_create_journey(db, user, game_session.id)

    # Auto-sync real milestones from PostgreSQL records
    founder_msgs = db.scalars(
        select(CompanyMessage.id).where(
            CompanyMessage.session_id == game_session.id,
            CompanyMessage.sender_type == "founder",
        )
    ).all()
    if founder_msgs:
        _mark_stage_done(prog, 3, "Met and messaged company managers.")
        _mark_stage_done(prog, 4, "Reviewed first manager assignment.")

    delegations = db.scalars(
        select(DelegatedTask).where(DelegatedTask.session_id == game_session.id)
    ).all()
    if delegations:
        _mark_stage_done(prog, 5, f"Delegated {len(delegations)} real task(s) to team members.")

    nl_exec = db.scalars(
        select(NaturalLanguageDecision.id).where(
            NaturalLanguageDecision.session_id == game_session.id,
            NaturalLanguageDecision.status == "executed",
        )
    ).all()
    if nl_exec:
        _mark_stage_done(prog, 6, "Reviewed and acted on operating costs with Finance Manager.")

    if prog.project_budget_json:
        _mark_stage_done(prog, 7, f"Prepared validated project budget for '{prog.project_name}'.")

    meetings = db.scalars(
        select(StakeholderMeeting).where(StakeholderMeeting.session_id == game_session.id)
    ).all()
    for m in meetings:
        if m.status in ("in_progress", "approved", "negotiated", "rejected"):
            _mark_stage_done(prog, 8, f"Presented proposal & budget to {m.stakeholder_name} in Boardroom.")
        if m.status in ("approved", "negotiated"):
            _mark_stage_done(prog, 9, f"Finalized Boardroom decision: {m.final_decision}.")

    campaigns = db.scalars(select(Campaign.id).where(Campaign.session_id == game_session.id)).all()
    if campaigns:
        _mark_stage_done(prog, 10, "Launched Marketing Arena campaign.")

    resolved_crises = db.scalars(
        select(MultiDeptCrisis.id).where(
            MultiDeptCrisis.session_id == game_session.id,
            MultiDeptCrisis.status == "resolved",
        )
    ).all()
    if resolved_crises:
        _mark_stage_done(prog, 14, "Coordinated multi-department crisis response.")

    db.commit()

    completed_set = set(int(x) for x in (prog.completed_stages_json or []))
    outcomes = prog.stage_outcomes_json or {}
    stages = [
        FounderStageItem(
            stage_number=item["stage_number"],
            title=item["title"],
            simple_goal=item["simple_goal"],
            why_it_matters=item["why_it_matters"],
            target_tab=item["target_tab"],
            target_room=item["target_room"],
            completed=(item["stage_number"] in completed_set),
            current=(item["stage_number"] == prog.current_stage),
            outcome_note=outcomes.get(str(item["stage_number"])),
        )
        for item in FOUNDER_STAGES_CATALOG
    ]

    return FounderJourneyResponse(
        session_id=game_session.id,
        startup_name=startup_name,
        current_stage=prog.current_stage,
        completed_count=len(completed_set),
        total_stages=15,
        project_name=prog.project_name,
        project_budget=prog.project_budget_json,
        stages=stages,
    )


def save_project_budget(
    db: Session, user: User, payload: ProjectBudgetRequest
) -> FounderJourneyResponse:
    """Validate and save the founder's project budget with Finance Manager checks."""
    game_session, state, startup_name, _ = _resolve_active_session(db, user, payload.session_id)
    _ensure_company_seeded(db, user, game_session, state, startup_name)
    prog = _get_or_create_journey(db, user, game_session.id)

    total = _q(
        payload.marketing_budget_inr
        + payload.operations_budget_inr
        + payload.product_budget_inr
        + payload.hr_budget_inr
    )
    if total <= Decimal("0.00"):
        raise BadRequestError("Project budget total must be greater than ₹0.", code="empty_budget")
    if total > state.cash_balance:
        raise BadRequestError(
            f"Budget total (₹{total:,.2f}) is higher than your available cash (₹{state.cash_balance:,.2f}). "
            "Reduce one category so your company stays safe!",
            code="budget_exceeds_cash",
        )

    projected_profit = _q(payload.expected_revenue_inr - total)
    cash_reserve_after = _q(state.cash_balance - total)
    prog.project_name = payload.project_name.strip()
    prog.project_budget_json = {
        "marketing_budget_inr": str(payload.marketing_budget_inr),
        "operations_budget_inr": str(payload.operations_budget_inr),
        "product_budget_inr": str(payload.product_budget_inr),
        "hr_budget_inr": str(payload.hr_budget_inr),
        "total_budget_inr": str(total),
        "expected_revenue_inr": str(payload.expected_revenue_inr),
        "projected_profit_inr": str(projected_profit),
        "cash_reserve_after_inr": str(cash_reserve_after),
    }
    _mark_stage_done(prog, 6, f"Reviewed project costs (total ₹{total:,.2f}) with Finance Manager.")
    _mark_stage_done(
        prog,
        7,
        f"Prepared budget for '{prog.project_name}': ₹{total:,.2f} cost vs ₹{payload.expected_revenue_inr:,.2f} expected revenue.",
    )
    _award_xp(db, user, 70)

    fin_mgr = db.scalar(
        select(CompanyEmployee).where(
            CompanyEmployee.session_id == game_session.id,
            CompanyEmployee.role_key == "finance_manager",
        )
    )
    db.add(
        CompanyMessage(
            user_id=user.id,
            session_id=game_session.id,
            startup_id=game_session.startup_id,
            employee_id=fin_mgr.id if fin_mgr else None,
            sender_type="employee",
            sender_name=fin_mgr.name if fin_mgr else "Finance Manager",
            sender_role=fin_mgr.role_title if fin_mgr else "Finance Manager",
            department="Finance",
            room_id="finance",
            body=(
                f"Great work on the '{prog.project_name}' budget! Total planned spend is ₹{total:,.2f}, leaving "
                f"₹{cash_reserve_after:,.2f} safety reserve. Expected revenue is ₹{payload.expected_revenue_inr:,.2f} "
                f"(projected net: ₹{projected_profit:,.2f}). You're ready to present this in the Boardroom!"
            ),
            ai_source="system",
            is_read=False,
        )
    )
    db.commit()
    return get_founder_journey(db, user, game_session.id)


def advance_journey_stage(
    db: Session, user: User, payload: AdvanceJourneyStageRequest
) -> FounderJourneyResponse:
    """Explicitly mark a milestone stage complete (e.g., meeting staff or reviewing performance)."""
    game_session, state, startup_name, _ = _resolve_active_session(db, user, payload.session_id)
    _ensure_company_seeded(db, user, game_session, state, startup_name)
    prog = _get_or_create_journey(db, user, game_session.id)
    _mark_stage_done(
        prog,
        payload.stage_number,
        payload.note or f"Completed Stage {payload.stage_number} milestone.",
    )
    _award_xp(db, user, 40)
    db.commit()
    return get_founder_journey(db, user, game_session.id)


# ---------------------------------------------------------------------------
# REAL DELEGATION ENGINE
# ---------------------------------------------------------------------------

def list_delegated_tasks(
    db: Session, user: User, session_id: uuid.UUID | None = None
) -> list[DelegatedTaskResponse]:
    game_session, state, startup_name, _ = _resolve_active_session(db, user, session_id)
    _ensure_company_seeded(db, user, game_session, state, startup_name)

    tasks = list(
        db.scalars(
            select(DelegatedTask)
            .where(DelegatedTask.session_id == game_session.id)
            .order_by(desc(DelegatedTask.created_at))
        ).all()
    )
    emps = {
        e.id: e
        for e in db.scalars(select(CompanyEmployee).where(CompanyEmployee.session_id == game_session.id)).all()
    }
    out: list[DelegatedTaskResponse] = []
    for t in tasks:
        emp = emps.get(t.employee_id)
        item = DelegatedTaskResponse.model_validate(t)
        item.employee_name = emp.name if emp else None
        item.employee_role = emp.role_title if emp else None
        out.append(item)
    return out


def create_delegated_task(
    db: Session, user: User, payload: CreateDelegationRequest
) -> DelegatedTaskResponse:
    """Delegate real work to a company employee with department/responsibility validation."""
    game_session, state, startup_name, _ = _resolve_active_session(db, user, payload.session_id)
    _ensure_company_seeded(db, user, game_session, state, startup_name)

    emp = db.get(CompanyEmployee, payload.employee_id)
    if emp is None or emp.session_id != game_session.id or emp.user_id != user.id:
        raise NotFoundError("Selected employee was not found in your company.")

    # Department & responsibility validation (teaches matching the right role!)
    if emp.department.lower() != payload.department.strip().lower():
        raise BadRequestError(
            f"{emp.name} works in {emp.department} ({emp.role_title}), not {payload.department}. "
            f"Please assign {payload.department} work to a {payload.department} team member!",
            code="department_mismatch",
        )

    active_for_emp = db.scalars(
        select(DelegatedTask.id).where(
            DelegatedTask.employee_id == emp.id,
            DelegatedTask.status.in_(["assigned", "in_progress"]),
        )
    ).all()
    if len(active_for_emp) >= 3:
        raise BadRequestError(
            f"{emp.name} already has {len(active_for_emp)} active tasks! Complete one or hire more staff in HR first.",
            code="employee_overloaded",
        )

    emp_reply = (
        f"Got it, Founder! I've accepted '{payload.title}' (priority: {payload.priority}, due Turn {payload.due_turn}). "
        f"I am starting work right away in {emp.department} and will report progress."
    )
    task = DelegatedTask(
        user_id=user.id,
        session_id=game_session.id,
        employee_id=emp.id,
        department=emp.department,
        title=payload.title.strip(),
        instructions=payload.instructions.strip(),
        priority=payload.priority,
        due_turn=payload.due_turn,
        status="in_progress",
        progress_percent=35,
        employee_response=emp_reply,
    )
    db.add(task)
    emp.work_status = "working"
    emp.current_task = f"Delegated: {payload.title.strip()[:160]}"

    db.add(
        CompanyMessage(
            user_id=user.id,
            session_id=game_session.id,
            startup_id=game_session.startup_id,
            employee_id=emp.id,
            sender_type="employee",
            sender_name=emp.name,
            sender_role=emp.role_title,
            department=emp.department,
            room_id=emp.room_id,
            body=emp_reply,
            ai_source="system",
            is_read=False,
        )
    )

    prog = _get_or_create_journey(db, user, game_session.id)
    _mark_stage_done(prog, 5, f"Delegated '{payload.title.strip()}' to {emp.name} ({emp.department}).")
    _award_xp(db, user, 45)
    db.commit()
    db.refresh(task)

    resp = DelegatedTaskResponse.model_validate(task)
    resp.employee_name = emp.name
    resp.employee_role = emp.role_title
    return resp


def advance_delegated_task(
    db: Session, user: User, task_id: uuid.UUID, payload: AdvanceDelegationRequest
) -> DelegatedTaskResponse:
    """Advance, complete, or evaluate late/failed consequences on a delegated task."""
    task = db.get(DelegatedTask, task_id)
    if task is None:
        raise NotFoundError("Delegated task not found.")
    if task.user_id != user.id:
        raise AuthorizationError("You do not have permission to update this delegated task.")
    if task.status in ("completed", "failed"):
        raise ConflictError(f"Task is already '{task.status}'.")

    game_session, state, _, _ = _resolve_active_session(db, user, task.session_id)
    emp = db.get(CompanyEmployee, task.employee_id)
    extra = dict(state.extra_metrics or {})
    sat = Decimal(str(extra.get("customer_satisfaction", "72.00")))

    if payload.action == "progress":
        task.progress_percent = min(90, task.progress_percent + 35)
        task.status = "in_progress"
        task.employee_response = (
            f"Progress update: '{task.title}' is now {task.progress_percent}% complete. Ready for your review soon."
        )
    elif payload.action == "mark_late_failed" or state.turn_number > task.due_turn:
        task.status = "late" if payload.action == "complete" else "failed"
        task.progress_percent = 100 if task.status == "late" else task.progress_percent
        task.completed_at = datetime.now(timezone.utc)
        state.team_morale = _clamp_pct(state.team_morale - Decimal("4.00"))
        new_sat = _clamp_pct(sat - Decimal("3.00"))
        extra["customer_satisfaction"] = str(new_sat)
        state.extra_metrics = extra
        task.outcome_summary = (
            f"Missed deadline (due Turn {task.due_turn}, resolved Turn {state.turn_number}). "
            "Team morale dropped -4% and customer satisfaction dipped -3%."
        )
        task.consequence_json = {"morale_delta": "-4.00", "satisfaction_delta": "-3.00", "xp_awarded": 10}
        if emp:
            emp.morale = max(20, emp.morale - 5)
            emp.current_task = "Recovering from missed deadline"
    else:
        task.status = "completed"
        task.progress_percent = 100
        task.completed_at = datetime.now(timezone.utc)
        state.team_morale = _clamp_pct(state.team_morale + Decimal("2.50"))
        state.brand_reputation = _clamp_pct(state.brand_reputation + Decimal("2.00"))
        new_sat = _clamp_pct(sat + Decimal("2.00"))
        extra["customer_satisfaction"] = str(new_sat)
        state.extra_metrics = extra
        task.outcome_summary = (
            f"Completed on time! Team morale +2.5%, brand reputation +2%, customer satisfaction +2%. (+60 XP)"
        )
        task.consequence_json = {
            "morale_delta": "+2.50",
            "reputation_delta": "+2.00",
            "satisfaction_delta": "+2.00",
            "xp_awarded": 60,
        }
        if emp:
            emp.morale = min(100, emp.morale + 4)
            emp.work_status = "available"
            emp.current_task = f"Completed: {task.title[:140]}"
        _award_xp(db, user, 60)

    db.commit()
    db.refresh(task)
    resp = DelegatedTaskResponse.model_validate(task)
    resp.employee_name = emp.name if emp else None
    resp.employee_role = emp.role_title if emp else None
    return resp


# ---------------------------------------------------------------------------
# INTERACTIVE STAKEHOLDER BOARDROOM GAMEPLAY
# ---------------------------------------------------------------------------

def get_or_create_boardroom_meeting(
    db: Session, user: User, session_id: uuid.UUID | None = None
) -> StakeholderMeetingResponse:
    """Return active/latest Boardroom stakeholder meeting or auto-issue an invitation."""
    game_session, state, startup_name, _ = _resolve_active_session(db, user, session_id)
    _ensure_company_seeded(db, user, game_session, state, startup_name)
    prog = _get_or_create_journey(db, user, game_session.id)

    meeting = db.scalar(
        select(StakeholderMeeting)
        .where(StakeholderMeeting.session_id == game_session.id)
        .order_by(desc(StakeholderMeeting.created_at))
        .limit(1)
    )
    if meeting is None:
        pb = prog.project_budget_json or {}
        budget = Decimal(str(pb.get("total_budget_inr", "120000.00")))
        exp_rev = Decimal(str(pb.get("expected_revenue_inr", "210000.00")))
        meeting = StakeholderMeeting(
            user_id=user.id,
            session_id=game_session.id,
            title=f"{startup_name} — Seed Investment & Project Approval Boardroom",
            stakeholder_name="Siddharth Verma",
            stakeholder_role="Seed Investor Partner & Board Advisor",
            project_proposal_summary=(
                f"Present your project plan ({prog.project_name or 'Growth Launch'}), budget, expected revenue, "
                "and risk controls to win board approval or seed funding."
            ),
            proposed_budget_inr=budget,
            expected_revenue_inr=exp_rev,
            funding_requested_inr=Decimal("150000.00"),
            status="invited",
            questions_json=[
                {
                    "id": "q_customers",
                    "question": "How will you attract your next 100 paying customers without overspending?",
                },
                {
                    "id": "q_profit",
                    "question": "Why do you expect your revenue to beat your project budget?",
                },
                {
                    "id": "q_risk",
                    "question": "What is your backup plan if sales are slower than expected next turn?",
                },
            ],
            founder_responses_json={},
            negotiated_terms_json={},
        )
        db.add(meeting)
        db.commit()
        db.refresh(meeting)

    return StakeholderMeetingResponse.model_validate(meeting)


def respond_to_boardroom_meeting(
    db: Session, user: User, meeting_id: uuid.UUID, payload: BoardroomRespondRequest
) -> StakeholderMeetingResponse:
    """Submit proposal, budget, expected revenue, stakeholder Q&A answers, and negotiate terms."""
    meeting = db.get(StakeholderMeeting, meeting_id)
    if meeting is None:
        raise NotFoundError("Boardroom meeting not found.")
    if meeting.user_id != user.id:
        raise AuthorizationError("You do not have permission to access this boardroom meeting.")
    if meeting.status in ("approved", "rejected"):
        raise ConflictError("This boardroom meeting has already been finalized.")

    meeting.project_proposal_summary = payload.project_proposal_summary.strip()
    meeting.proposed_budget_inr = payload.proposed_budget_inr
    meeting.expected_revenue_inr = payload.expected_revenue_inr
    meeting.funding_requested_inr = payload.funding_requested_inr
    meeting.founder_responses_json = {
        "equity_offered_percent": str(payload.equity_offered_percent),
        "answers": payload.answers,
    }

    # Evaluate ROI & completeness to compute realistic negotiated terms
    roi_ratio = payload.expected_revenue_inr / payload.proposed_budget_inr
    answered_count = sum(1 for v in payload.answers.values() if len(str(v).strip()) >= 8)
    confidence_score = min(100, 45 + answered_count * 15 + (15 if roi_ratio >= Decimal("1.30") else 0))

    if confidence_score >= 70:
        offered_funding = _q(min(Decimal("250000.00"), payload.funding_requested_inr))
        counter_equity = _q(max(Decimal("5.00"), payload.equity_offered_percent))
        verdict = (
            f"Strong presentation ({confidence_score}/100)! Your numbers show a {roi_ratio:.2f}x revenue-to-budget "
            f"ratio. I'm ready to invest ₹{offered_funding:,.2f} for {counter_equity}% equity—or you can self-fund lean."
        )
    else:
        offered_funding = _q(min(Decimal("125000.00"), payload.funding_requested_inr * Decimal("0.75")))
        counter_equity = _q(min(Decimal("25.00"), payload.equity_offered_percent + Decimal("4.00")))
        verdict = (
            f"Promising idea ({confidence_score}/100), but I see higher risk. I can offer ₹{offered_funding:,.2f} "
            f"for {counter_equity}% equity, or you may self-fund lean to keep 100% ownership."
        )

    meeting.negotiated_terms_json = {
        "confidence_score": confidence_score,
        "roi_ratio": f"{roi_ratio:.2f}x",
        "offered_funding_inr": str(offered_funding),
        "counter_equity_percent": str(counter_equity),
        "stakeholder_verdict": verdict,
    }
    meeting.status = "in_progress"

    prog = _get_or_create_journey(db, user, meeting.session_id)
    _mark_stage_done(prog, 8, f"Presented proposal & negotiated terms ({confidence_score}/100) in Boardroom.")
    _award_xp(db, user, 55)
    db.commit()
    db.refresh(meeting)
    return StakeholderMeetingResponse.model_validate(meeting)


def finalize_boardroom_meeting(
    db: Session, user: User, meeting_id: uuid.UUID, payload: BoardroomFinalizeRequest
) -> StakeholderMeetingResponse:
    """Execute the founder's final Boardroom decision with real BusinessState consequences."""
    meeting = db.get(StakeholderMeeting, meeting_id)
    if meeting is None:
        raise NotFoundError("Boardroom meeting not found.")
    if meeting.user_id != user.id:
        raise AuthorizationError("You do not have permission to finalize this meeting.")
    if meeting.status in ("approved", "negotiated", "rejected"):
        raise ConflictError("This boardroom meeting is already finalized.")

    game_session, state, _, _ = _resolve_active_session(db, user, meeting.session_id)
    cash_before = state.cash_balance
    terms = meeting.negotiated_terms_json or {}
    offered = Decimal(str(terms.get("offered_funding_inr", str(meeting.funding_requested_inr))))

    if payload.decision == "approve_with_investment":
        state.cash_balance = _q(state.cash_balance + offered)
        state.brand_reputation = _clamp_pct(state.brand_reputation + Decimal("5.00"))
        meeting.status = "approved"
        meeting.final_decision = "approve_with_investment"
        summary = (
            f"Deal signed! ₹{offered:,.2f} seed funding added to company bank account "
            f"(₹{cash_before:,.2f} → ₹{state.cash_balance:,.2f}), Brand Reputation +5%."
        )
    elif payload.decision == "self_fund_lean":
        state.brand_reputation = _clamp_pct(state.brand_reputation + Decimal("3.00"))
        state.team_morale = _clamp_pct(state.team_morale + Decimal("3.00"))
        meeting.status = "negotiated"
        meeting.final_decision = "self_fund_lean"
        summary = (
            f"Approved lean self-funded execution! Kept 100% founder equity with ₹{state.cash_balance:,.2f} cash "
            "and boosted team morale +3%."
        )
    else:
        meeting.status = "rejected"
        meeting.final_decision = "defer"
        summary = "Deferred project approval to refine numbers before committing capital."

    meeting.completed_at = datetime.now(timezone.utc)
    meeting.simulation_impact_json = {
        "cash_before": str(cash_before),
        "cash_after": str(state.cash_balance),
        "brand_reputation": str(state.brand_reputation),
        "team_morale": str(state.team_morale),
        "summary": summary,
    }

    inv = db.scalar(
        select(CompanyEmployee).where(
            CompanyEmployee.session_id == game_session.id,
            CompanyEmployee.role_key == "investor_partner",
        )
    )
    if inv:
        inv.work_status = "available"
        inv.current_task = f"Boardroom finalized: {meeting.final_decision}"

    db.add(
        CompanyMessage(
            user_id=user.id,
            session_id=game_session.id,
            startup_id=game_session.startup_id,
            employee_id=inv.id if inv else None,
            sender_type="employee",
            sender_name=meeting.stakeholder_name,
            sender_role=meeting.stakeholder_role,
            department="Boardroom",
            room_id="boardroom",
            body=f"Boardroom Minutes: {summary}",
            ai_source="system",
            is_read=False,
        )
    )

    prog = _get_or_create_journey(db, user, game_session.id)
    if meeting.status in ("approved", "negotiated"):
        _mark_stage_done(prog, 8, "Completed Boardroom stakeholder presentation.")
        _mark_stage_done(prog, 9, summary)
    _award_xp(db, user, 95)
    db.commit()
    db.refresh(meeting)
    return StakeholderMeetingResponse.model_validate(meeting)


# ---------------------------------------------------------------------------
# STATE-DRIVEN MULTI-DEPARTMENT CRISIS GAMEPLAY
# ---------------------------------------------------------------------------

def evaluate_or_get_multi_dept_crisis(
    db: Session, user: User, session_id: uuid.UUID | None = None
) -> MultiDeptCrisisResponse:
    """Detect a real business crisis from live BusinessState and gather 6-department contributions."""
    game_session, state, startup_name, _ = _resolve_active_session(db, user, session_id)
    _ensure_company_seeded(db, user, game_session, state, startup_name)

    existing = db.scalar(
        select(MultiDeptCrisis)
        .where(
            MultiDeptCrisis.session_id == game_session.id,
            MultiDeptCrisis.status.in_(["active", "responding"]),
        )
        .order_by(desc(MultiDeptCrisis.created_at))
        .limit(1)
    )
    if existing is not None:
        return MultiDeptCrisisResponse.model_validate(existing)

    extra = dict(state.extra_metrics or {})
    sat = Decimal(str(extra.get("customer_satisfaction", "72.00")))

    if state.cash_balance < Decimal("350000.00"):
        ctype = "cash_shortage"
        severity = "critical"
        title = "Cash Runway Pressure Alert"
        desc_text = (
            f"{startup_name}'s cash balance fell to ₹{state.cash_balance:,.2f}. Multiple departments must coordinate "
            "to protect runway without collapsing customer orders."
        )
    elif sat < Decimal("70.00"):
        ctype = "customer_complaints"
        severity = "high"
        title = "Spike in Customer Complaints & Delays"
        desc_text = (
            f"Customer satisfaction dropped to {sat}% across {state.active_customers} active customers. "
            "Without a multi-department fix, churn will rise next turn."
        )
    elif state.team_morale < Decimal("70.00"):
        ctype = "employee_shortage"
        severity = "high"
        title = "Team Overload & Morale Drop"
        desc_text = f"Team morale is down to {state.team_morale}%. Staff burnout risks order errors and departures."
    else:
        ctype = "supplier_failure"
        severity = "high"
        title = "Key Supplier Delay & Peak Demand Crunch"
        desc_text = (
            f"A core vendor delayed shipments during peak demand ({state.active_customers} customers, capacity "
            f"{state.operational_capacity}). Coordinate at least 2 departments to resolve it cleanly."
        )

    contributions = [
        {
            "department": "Finance",
            "manager": "Rohan Deshmukh",
            "proposal": "Release ₹18,000 emergency reserve & pause non-essential overhead to protect cash.",
            "cost_inr": "18000.00",
            "impact": "Stabilizes cash control & +3% reputation",
        },
        {
            "department": "Operations",
            "manager": "Karthik Nair",
            "proposal": "Activate backup local suppliers and reroute peak-hour dispatch (+60 capacity).",
            "cost_inr": "15000.00",
            "impact": "+60 operational capacity & +5% satisfaction",
        },
        {
            "department": "Marketing",
            "manager": "Ananya Iyer",
            "proposal": "Send transparent founder apology & loyalty voucher to affected customers.",
            "cost_inr": "10000.00",
            "impact": "+5% brand reputation & retains customers",
        },
        {
            "department": "Sales",
            "manager": "Vikram Malhotra",
            "proposal": "Proactively call top corporate accounts with priority SLA guarantee.",
            "cost_inr": "5000.00",
            "impact": "+12 retained/new customers",
        },
        {
            "department": "Product",
            "manager": "Divya Menon",
            "proposal": "Ship live order-tracking status banner & quality checklist in the app.",
            "cost_inr": "12000.00",
            "impact": "+4% customer satisfaction",
        },
        {
            "department": "HR",
            "manager": "Priya Kulkarni",
            "proposal": "Arrange shift rotation & overtime recognition so staff stay energized.",
            "cost_inr": "8000.00",
            "impact": "+6% team morale",
        },
    ]

    crisis = MultiDeptCrisis(
        user_id=user.id,
        session_id=game_session.id,
        crisis_type=ctype,
        severity=severity,
        title=title,
        description=desc_text,
        trigger_metrics_json={
            "cash_balance": str(state.cash_balance),
            "customer_satisfaction": str(sat),
            "team_morale": str(state.team_morale),
            "active_customers": state.active_customers,
            "operational_capacity": state.operational_capacity,
        },
        status="active",
        department_contributions_json=contributions,
        selected_actions_json=[],
        delegated_task_ids_json=[],
    )
    db.add(crisis)

    crisis_dir = db.scalar(
        select(CompanyEmployee).where(
            CompanyEmployee.session_id == game_session.id,
            CompanyEmployee.role_key == "crisis_director",
        )
    )
    if crisis_dir:
        crisis_dir.work_status = "crisis_response"
        crisis_dir.current_task = f"CRISIS: {title}"

    db.commit()
    db.refresh(crisis)
    return MultiDeptCrisisResponse.model_validate(crisis)


def resolve_multi_dept_crisis(
    db: Session, user: User, crisis_id: uuid.UUID, payload: ResolveMultiDeptCrisisRequest
) -> MultiDeptCrisisResponse:
    """Execute confirmed multi-department crisis response, delegate follow-ups, and apply real BusinessState changes."""
    crisis = db.get(MultiDeptCrisis, crisis_id)
    if crisis is None:
        raise NotFoundError("Multi-department crisis not found.")
    if crisis.user_id != user.id:
        raise AuthorizationError("You do not have permission to resolve this crisis.")
    if crisis.status == "resolved":
        raise ConflictError("This crisis has already been resolved.")

    game_session, state, _, _ = _resolve_active_session(db, user, crisis.session_id)
    contrib_map = {c["department"]: c for c in (crisis.department_contributions_json or [])}

    chosen: list[dict[str, Any]] = []
    total_cost = Decimal("0.00")
    for dept in payload.selected_departments:
        c = contrib_map.get(dept)
        if c is None:
            raise BadRequestError(f"Unknown crisis department '{dept}'.", code="invalid_crisis_department")
        chosen.append(c)
        total_cost += Decimal(str(c["cost_inr"]))

    if total_cost > state.cash_balance:
        raise BadRequestError(
            f"Combined crisis response cost (₹{total_cost:,.2f}) exceeds available cash (₹{state.cash_balance:,.2f}). "
            "Choose a leaner combination of departments.",
            code="insufficient_cash_for_crisis",
        )

    cash_before = state.cash_balance
    state.cash_balance = _q(state.cash_balance - total_cost)
    state.cumulative_expenses = _q(state.cumulative_expenses + total_cost)

    extra = dict(state.extra_metrics or {})
    sat = Decimal(str(extra.get("customer_satisfaction", "72.00")))

    selected_set = set(payload.selected_departments)
    if "Operations" in selected_set:
        state.operational_capacity += 60
        sat = _clamp_pct(sat + Decimal("5.00"))
    if "Marketing" in selected_set:
        state.brand_reputation = _clamp_pct(state.brand_reputation + Decimal("5.00"))
    if "Sales" in selected_set:
        state.active_customers += 12
    if "Product" in selected_set:
        sat = _clamp_pct(sat + Decimal("4.00"))
    if "HR" in selected_set:
        state.team_morale = _clamp_pct(state.team_morale + Decimal("6.00"))
    if "Finance" in selected_set:
        state.brand_reputation = _clamp_pct(state.brand_reputation + Decimal("3.00"))

    extra["customer_satisfaction"] = str(sat)
    state.extra_metrics = extra

    # Optionally auto-delegate follow-up tasks to selected department managers
    delegated_ids: list[str] = []
    if payload.delegate_to_managers:
        for dept in payload.selected_departments:
            mgr = db.scalar(
                select(CompanyEmployee).where(
                    CompanyEmployee.session_id == game_session.id,
                    CompanyEmployee.department == dept,
                )
            )
            if mgr:
                dt = DelegatedTask(
                    user_id=user.id,
                    session_id=game_session.id,
                    employee_id=mgr.id,
                    department=dept,
                    title=f"Crisis Follow-Up: {crisis.title[:100]}",
                    instructions=str(contrib_map[dept]["proposal"]),
                    priority="high",
                    due_turn=state.turn_number + 1,
                    status="completed",
                    progress_percent=100,
                    employee_response=f"Executed {dept} emergency response immediately.",
                    outcome_summary=str(contrib_map[dept]["impact"]),
                    completed_at=datetime.now(timezone.utc),
                )
                db.add(dt)
                db.flush()
                delegated_ids.append(str(dt.id))

    crisis.status = "resolved"
    crisis.selected_actions_json = chosen
    crisis.delegated_task_ids_json = delegated_ids
    crisis.resolved_at = datetime.now(timezone.utc)
    crisis.final_outcome_json = {
        "cash_before": str(cash_before),
        "cash_after": str(state.cash_balance),
        "total_cost_inr": str(total_cost),
        "departments_coordinated": payload.selected_departments,
        "founder_plan": payload.founder_plan_summary,
        "customer_satisfaction": str(sat),
        "team_morale": str(state.team_morale),
        "brand_reputation": str(state.brand_reputation),
    }

    crisis_dir = db.scalar(
        select(CompanyEmployee).where(
            CompanyEmployee.session_id == game_session.id,
            CompanyEmployee.role_key == "crisis_director",
        )
    )
    if crisis_dir:
        crisis_dir.work_status = "working"
        crisis_dir.current_task = "All systems green — crisis resolved"

    db.add(
        CompanyMessage(
            user_id=user.id,
            session_id=game_session.id,
            startup_id=game_session.startup_id,
            employee_id=crisis_dir.id if crisis_dir else None,
            sender_type="employee",
            sender_name=crisis_dir.name if crisis_dir else "Risk & Crisis Director",
            sender_role="Risk & Crisis Director",
            department="Crisis",
            room_id="crisis",
            body=(
                f"Crisis Resolved! Coordinated {', '.join(payload.selected_departments)} for ₹{total_cost:,.2f}. "
                f"Cash: ₹{state.cash_balance:,.2f}, Morale: {state.team_morale}%, Satisfaction: {sat}%."
            ),
            ai_source="system",
            is_read=False,
        )
    )

    prog = _get_or_create_journey(db, user, game_session.id)
    _mark_stage_done(
        prog,
        14,
        f"Resolved '{crisis.title}' with {', '.join(payload.selected_departments)} (cost ₹{total_cost:,.2f}).",
    )
    _award_xp(db, user, 110)
    db.commit()
    db.refresh(crisis)
    return MultiDeptCrisisResponse.model_validate(crisis)


# ---------------------------------------------------------------------------
# REAL WORKFLOW ACTIONS ACROSS ALL 7 DEPARTMENTS
# ---------------------------------------------------------------------------

def execute_department_action(
    db: Session, user: User, payload: DepartmentActionRequest
) -> DepartmentActionResponse:
    """Execute a real validated department operation across Finance, Marketing, Sales, Product, Operations, HR, or Support."""
    game_session, state, startup_name, _ = _resolve_active_session(db, user, payload.session_id)
    _ensure_company_seeded(db, user, game_session, state, startup_name)
    prog = _get_or_create_journey(db, user, game_session.id)

    spend = _q(payload.budget_inr)
    if spend > state.cash_balance:
        raise BadRequestError(
            f"Requested spend (₹{spend:,.2f}) exceeds available cash (₹{state.cash_balance:,.2f}).",
            code="insufficient_cash_for_department_action",
        )

    cash_before = state.cash_balance
    extra = dict(state.extra_metrics or {})
    sat = Decimal(str(extra.get("customer_satisfaction", "72.00")))

    dept = payload.department
    if dept == "Finance":
        # Audit & optimize vendor leakage
        cost = spend if spend > Decimal("0.00") else Decimal("5000.00")
        if cost > state.cash_balance:
            cost = Decimal("0.00")
        savings = Decimal("12000.00")
        state.cash_balance = _q(state.cash_balance - cost + savings)
        summary = f"Finance Audit completed: trimmed ₹{savings:,.2f} in duplicate vendor fees (net +₹{savings - cost:,.2f})."
        lesson = "Small recurring leaks add up fast—regular finance audits protect your cash runway."
        _mark_stage_done(prog, 6, summary)
    elif dept == "Marketing":
        cost = spend if spend > Decimal("0.00") else Decimal("20000.00")
        if cost > state.cash_balance:
            raise BadRequestError("Not enough cash for this marketing sprint.", code="insufficient_cash")
        new_cust = max(15, int(cost / Decimal("500")))
        state.cash_balance = _q(state.cash_balance - cost)
        state.cumulative_expenses = _q(state.cumulative_expenses + cost)
        state.active_customers += new_cust
        state.brand_reputation = _clamp_pct(state.brand_reputation + Decimal("3.50"))
        summary = f"Marketing Sprint launched for ₹{cost:,.2f}: acquired +{new_cust} new customers & +3.5% brand awareness."
        lesson = "Spending ₹500 per new customer works well as long as each customer brings more than ₹500 in profit!"
        _mark_stage_done(prog, 10, summary)
    elif dept == "Sales":
        cost = spend if spend > Decimal("0.00") else Decimal("8000.00")
        if cost > state.cash_balance:
            raise BadRequestError("Not enough cash for this sales outreach.", code="insufficient_cash")
        deals_rev = Decimal("32000.00")
        state.cash_balance = _q(state.cash_balance - cost + deals_rev)
        state.cumulative_revenue = _q(state.cumulative_revenue + deals_rev)
        state.cumulative_expenses = _q(state.cumulative_expenses + cost)
        state.active_customers += 22
        summary = f"Sales Team closed corporate orders: +₹{deals_rev:,.2f} revenue and +22 paying customers."
        lesson = "Turning leads into paying customers brings real cash into your bank account."
        _mark_stage_done(prog, 11, summary)
    elif dept == "Product":
        cost = spend if spend > Decimal("0.00") else Decimal("15000.00")
        if cost > state.cash_balance:
            raise BadRequestError("Not enough cash for this product quality sprint.", code="insufficient_cash")
        state.cash_balance = _q(state.cash_balance - cost)
        state.cumulative_expenses = _q(state.cumulative_expenses + cost)
        sat = _clamp_pct(sat + Decimal("5.00"))
        state.brand_reputation = _clamp_pct(state.brand_reputation + Decimal("3.00"))
        summary = f"Product & Tech shipped checkout speed & quality fixes for ₹{cost:,.2f}: Satisfaction +5%, Reputation +3%."
        lesson = "Investing in product quality prevents customer complaints and boosts repeat orders."
        _mark_stage_done(prog, 12, summary)
    elif dept == "Operations":
        cost = spend if spend > Decimal("0.00") else Decimal("18000.00")
        if cost > state.cash_balance:
            raise BadRequestError("Not enough cash for operations expansion.", code="insufficient_cash")
        state.cash_balance = _q(state.cash_balance - cost)
        state.cumulative_expenses = _q(state.cumulative_expenses + cost)
        state.operational_capacity += 75
        sat = _clamp_pct(sat + Decimal("3.00"))
        summary = f"Operations upgraded logistics & supplier SLAs for ₹{cost:,.2f}: Capacity +75 orders/turn, Satisfaction +3%."
        lesson = "Growing delivery capacity before demand spikes keeps orders on time."
        _mark_stage_done(prog, 12, summary)
    elif dept == "HR":
        cost = spend if spend > Decimal("0.00") else Decimal("10000.00")
        if cost > state.cash_balance:
            raise BadRequestError("Not enough cash for HR team workshop.", code="insufficient_cash")
        state.cash_balance = _q(state.cash_balance - cost)
        state.cumulative_expenses = _q(state.cumulative_expenses + cost)
        state.team_morale = _clamp_pct(state.team_morale + Decimal("6.00"))
        summary = f"HR resolved team workload issues & ran skills coaching for ₹{cost:,.2f}: Team Morale +6%."
        lesson = "Motivated employees work faster, make fewer mistakes, and stay with your company."
        _mark_stage_done(prog, 13, summary)
    else:  # Support
        cost = spend if spend > Decimal("0.00") else Decimal("6000.00")
        if cost > state.cash_balance:
            raise BadRequestError("Not enough cash for customer support recovery.", code="insufficient_cash")
        state.cash_balance = _q(state.cash_balance - cost)
        state.cumulative_expenses = _q(state.cumulative_expenses + cost)
        sat = _clamp_pct(sat + Decimal("6.00"))
        state.brand_reputation = _clamp_pct(state.brand_reputation + Decimal("2.50"))
        summary = f"Customer Support cleared open escalations & refunded delayed orders for ₹{cost:,.2f}: Satisfaction +6%."
        lesson = "Fast, honest customer support turns unhappy buyers into loyal fans."
        _mark_stage_done(prog, 13, summary)

    extra["customer_satisfaction"] = str(sat)
    state.extra_metrics = extra

    room_id = DEPT_TO_ROOM.get(dept, "hq")
    mgr = db.scalar(
        select(CompanyEmployee).where(
            CompanyEmployee.session_id == game_session.id,
            CompanyEmployee.room_id == room_id,
        )
    )
    if mgr:
        mgr.current_task = f"Completed: {payload.action_key.replace('_', ' ')}"

    db.add(
        CompanyMessage(
            user_id=user.id,
            session_id=game_session.id,
            startup_id=game_session.startup_id,
            employee_id=mgr.id if mgr else None,
            sender_type="employee",
            sender_name=mgr.name if mgr else f"{dept} Lead",
            sender_role=mgr.role_title if mgr else f"{dept} Manager",
            department=dept,
            room_id=room_id,
            body=f"{summary} Lesson: {lesson}",
            ai_source="system",
            is_read=False,
        )
    )

    xp = 55
    _award_xp(db, user, xp)
    db.commit()

    return DepartmentActionResponse(
        department=dept,
        action_key=payload.action_key,
        summary=summary,
        lesson_learned=lesson,
        cash_before=cash_before,
        cash_after=state.cash_balance,
        active_customers=state.active_customers,
        team_morale=state.team_morale,
        customer_satisfaction=sat,
        brand_reputation=state.brand_reputation,
        xp_awarded=xp,
    )
