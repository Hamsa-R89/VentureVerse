"""QuickBite Bengaluru 9-Lesson Guided Beginner Tutorial service."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.models.crisis import StudentDecision
from app.models.learning import AgentInteraction, SessionMissionProgress
from app.models.scenario import Scenario
from app.models.session import BusinessMetricSnapshot, BusinessState, GameSession
from app.models.startup import TutorialProgress
from app.models.user import User
from app.schemas.startup import (
    TutorialDecisionGuideItem,
    TutorialLessonResponse,
    TutorialProgressResponse,
    TutorialProgressUpdateRequest,
    TutorialStateResponse,
)
from app.services import session_service

QUICKBITE_TUTORIAL_SLUG = "quickbite-bengaluru"

TUTORIAL_LESSONS: list[TutorialLessonResponse] = [
    TutorialLessonResponse(
        lesson_number=1,
        title="Lesson 1 — Understand Your Startup",
        summary="Meet QuickBite Bengaluru: a hyperlocal food-delivery startup launching with ₹5,00,000 in seed capital.",
        concepts_covered=["Business Model", "Seed Capital", "Revenue Drivers", "Starting Business State"],
        guidance_points=[
            "QuickBite connects hungry Bengaluru customers with local restaurants and earns a 22% platform commission plus ₹25 delivery fee per fulfilled order.",
            "Your starting capital is ₹5,00,000.00 with 150 active customers, 350 delivery fleet capacity, and 400 team capacity.",
            "Every metric on your Startup Hub comes directly from PostgreSQL—nothing is fabricated.",
        ],
        target_route_suffix="hub",
        target_action_label="Inspect Startup Hub",
    ),
    TutorialLessonResponse(
        lesson_number=2,
        title="Lesson 2 — Understand Departments",
        summary="Learn how Finance, Marketing, Operations, HR, and Technology depend on each other.",
        concepts_covered=["Finance", "Marketing", "Operations", "HR", "Technology"],
        guidance_points=[
            "Finance tracks cash balance, revenue, fixed & variable expenses, net profit, and cash runway.",
            "Marketing drives customer acquisition, CAC, and Marketing ROI—but unchecked demand strains Operations.",
            "Operations & HR control delivery capacity, team capacity, fulfilment rate, and customer satisfaction.",
            "Technology improves routing efficiency and lowers variable delivery cost per order.",
        ],
        target_route_suffix="hub",
        target_action_label="Explore 5 Departments",
    ),
    TutorialLessonResponse(
        lesson_number=3,
        title="Lesson 3 — First Business Decisions",
        summary="Understand every decision's meaning, cost, risk, affected metrics, and verification before acting.",
        concepts_covered=["Capital Allocation", "Pricing Elasticity", "Capacity Planning", "Cash Discipline"],
        guidance_points=[
            "You are always in control—VentureVerse never auto-executes business decisions for you.",
            "Review the 7-point guide below before allocating funds in Decision Arena.",
        ],
        target_route_suffix="decision-arena",
        target_action_label="Open Decision Arena",
        decision_guides=[
            TutorialDecisionGuideItem(
                decision_name="Marketing Spend & Pricing",
                meaning="Capital spent to acquire new customers plus the order price and promotional discount.",
                why_needed="Acquires new customers and sets demand volume and revenue per fulfilled order.",
                cost_impact="Directly deducted from cash balance in the current turn.",
                wrong_decision_risk="Overspending drains cash or creates more orders than your fleet can deliver, hurting satisfaction.",
                affected_metrics=["cash_balance", "active_customers", "demand_orders", "fulfilment_rate", "marketing_roi"],
                where_to_execute="Decision Arena (/decision-arena)",
                how_to_verify="Check Turn 1 vs Turn 0 snapshots in Finance and Decision History.",
            ),
            TutorialDecisionGuideItem(
                decision_name="Delivery & Team Capacity Investment",
                meaning="Expanding delivery riders (₹250/unit) and operations staff (₹300/unit) plus tech routing efficiency.",
                why_needed="Prevents unfulfilled orders when marketing demand grows.",
                cost_impact="Upfront capital expenditure deducted from cash balance.",
                wrong_decision_risk="Under-investing triggers fulfilment bottlenecks; over-investing wastes precious seed capital.",
                affected_metrics=["delivery_capacity", "team_capacity", "fulfilment_rate", "customer_satisfaction", "team_morale"],
                where_to_execute="Decision Arena (/decision-arena)",
                how_to_verify="Inspect delivery utilization and fulfilment rate after executing the turn.",
            ),
        ],
    ),
    TutorialLessonResponse(
        lesson_number=4,
        title="Lesson 4 — Execute a Simulation Turn",
        summary="Submit your Turn 1 decision and inspect the deterministic before-and-after financial snapshot.",
        concepts_covered=["Simulation Turns", "Decimal Ledger", "Before-and-After Snapshots"],
        guidance_points=[
            "Each turn represents one operating cycle executed deterministically on the backend.",
            "Compare your Turn 0 baseline snapshot against Turn 1 to see exact cash, revenue, expense, and fulfilment deltas.",
        ],
        target_route_suffix="finance",
        target_action_label="Inspect Before & After Snapshots",
    ),
    TutorialLessonResponse(
        lesson_number=5,
        title="Lesson 5 — Marketing Arena",
        summary="Plan and launch a segmented ₹1,00,000 campaign and measure real CAC and Marketing ROI.",
        concepts_covered=["Customer Segmentation", "Channel Allocation", "CAC", "Marketing ROI"],
        guidance_points=[
            "Choose a target Bengaluru audience and allocate across channels within the ₹1,00,000 budget cap.",
            "Validate your budget preview first, then launch to see real operational impact on cash, demand, and fulfilment.",
        ],
        target_route_suffix="marketing-arena",
        target_action_label="Open Marketing Arena",
    ),
    TutorialLessonResponse(
        lesson_number=6,
        title="Lesson 6 — Boardroom Crisis",
        summary="Detect metric-driven crises, review all 5 executive perspectives, and execute a recovery strategy.",
        concepts_covered=["Crisis Detection", "Stakeholder Analysis", "Risk Trade-Offs"],
        guidance_points=[
            "Crises trigger strictly from real persisted business metrics (never randomly).",
            "Compare CFO, COO, CMO, HR, and Tech briefings before choosing a response and documenting your rationale.",
        ],
        target_route_suffix="boardroom-crisis",
        target_action_label="Open Boardroom Crisis",
    ),
    TutorialLessonResponse(
        lesson_number=7,
        title="Lesson 7 — Concept Connector",
        summary="Map causal business relationships and get grounded Concept Connector AI feedback.",
        concepts_covered=[
            "Customer Acquisition -> Delivery Capacity",
            "Marketing ROI -> Profit",
            "Operating Costs -> Cash Flow",
            "Customer Satisfaction -> Customer Retention",
        ],
        guidance_points=[
            "Select two connected concepts on the interactive graph and explain why one impacts the other in QuickBite.",
            "The Concept Connector AI evaluates your reasoning strictly against the persisted concept graph.",
        ],
        target_route_suffix="connect-the-dots",
        target_action_label="Open Concept Connector",
    ),
    TutorialLessonResponse(
        lesson_number=8,
        title="Lesson 8 — AI Business Mentor",
        summary="Ask Socratic business questions grounded in your live QuickBite metrics.",
        concepts_covered=["Socratic Coaching", "Actual Metrics vs Assumptions", "Strategic Trade-Offs"],
        guidance_points=[
            "Ask the Socratic Business Mentor about cash runway, pricing, or capacity trade-offs.",
            "Notice how the Mentor strictly separates Cited Actual Persisted Metrics from Educational Assumptions.",
        ],
        target_route_suffix="mentor",
        target_action_label="Ask AI Business Mentor",
    ),
    TutorialLessonResponse(
        lesson_number=9,
        title="Lesson 9 — Missions & Progression",
        summary="Review exact per-objective checklists and complete missions using verified PostgreSQL evidence.",
        concepts_covered=["Objective Checklists", "PostgreSQL Evidence Verification", "Ready for Your Own Startup"],
        guidance_points=[
            "Every mission displays each required objective, current observed evidence, and what is still missing.",
            "Complete Mission 1 by executing at least 1 decision in Decision Arena with positive cash and >= 90% fulfilment.",
            "Once comfortable, head to Startup Idea Studio to create and run your own startup in any industry!",
        ],
        target_route_suffix="missions",
        target_action_label="Verify Mission Checklist",
    ),
]


def _build_live_metrics_and_summary(
    db: Session,
    progress: TutorialProgress | None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    live_metrics: dict[str, Any] = {}
    decisions_count = 0
    missions_completed = 0
    concepts_explored = 0

    if progress is not None and progress.session_id is not None:
        state = db.scalar(select(BusinessState).where(BusinessState.session_id == progress.session_id))
        snaps = list(
            db.scalars(
                select(BusinessMetricSnapshot)
                .where(BusinessMetricSnapshot.session_id == progress.session_id)
                .order_by(BusinessMetricSnapshot.turn_number.asc())
            ).all()
        )
        decisions_count = int(
            db.scalar(select(func.count(StudentDecision.id)).where(StudentDecision.session_id == progress.session_id))
            or 0
        )
        missions_completed = int(
            db.scalar(
                select(func.count(SessionMissionProgress.id)).where(
                    SessionMissionProgress.session_id == progress.session_id,
                    SessionMissionProgress.status == "completed",
                )
            )
            or 0
        )
        concepts_explored = int(
            db.scalar(
                select(func.count(AgentInteraction.id)).where(
                    AgentInteraction.session_id == progress.session_id,
                    AgentInteraction.agent_type == "concept_connector",
                )
            )
            or 0
        )
        if state is not None:
            extra = state.extra_metrics or {}
            live_metrics = {
                "session_id": str(progress.session_id),
                "turn_number": state.turn_number,
                "cash_balance": str(state.cash_balance),
                "cumulative_revenue": str(state.cumulative_revenue),
                "cumulative_expenses": str(state.cumulative_expenses),
                "active_customers": state.active_customers,
                "total_orders": state.total_orders,
                "fulfilment_rate": str(extra.get("fulfilment_rate", "100.00")),
                "customer_satisfaction": str(extra.get("customer_satisfaction", "72.00")),
                "delivery_capacity": extra.get("delivery_capacity", state.operational_capacity),
                "team_capacity": extra.get("team_capacity", 400),
                "snapshots_count": len(snaps),
                "baseline_cash": str(snaps[0].cash_balance) if snaps else str(state.cash_balance),
                "latest_turn_net_profit": str(snaps[-1].net_profit) if len(snaps) > 1 else "0.00",
            }

    completed_lessons = list(progress.completed_lessons_json) if progress else []
    areas_needing_improvement: list[str] = []
    if decisions_count == 0:
        areas_needing_improvement.append("Execute at least one turn decision in Decision Arena to observe financial deltas.")
    if missions_completed == 0:
        areas_needing_improvement.append("Verify and complete Mission 1 on the Missions screen.")
    if concepts_explored == 0:
        areas_needing_improvement.append("Submit a causal concept connection in Connect the Dots.")

    completion_summary = {
        "lessons_completed_count": len(completed_lessons),
        "total_lessons": len(TUTORIAL_LESSONS),
        "completion_percent": round((len(completed_lessons) / len(TUTORIAL_LESSONS)) * 100),
        "missions_completed": missions_completed,
        "decisions_executed": decisions_count,
        "concepts_practiced": concepts_explored,
        "financial_metrics_understood": ["Cash Balance", "Revenue", "Operating Expenses", "Net Profit", "CAC & ROI"],
        "operational_metrics_understood": ["Delivery Capacity", "Team Capacity", "Fulfilment Rate", "Customer Satisfaction"],
        "areas_needing_improvement": areas_needing_improvement,
        "ready_for_own_startup": len(completed_lessons) >= 4 or decisions_count >= 1,
    }
    return live_metrics, completion_summary


def get_quickbite_tutorial_state(db: Session, user: User) -> TutorialStateResponse:
    """Return the QuickBite Bengaluru beginner tutorial curriculum and user's persisted progress."""
    progress = db.scalar(
        select(TutorialProgress).where(
            TutorialProgress.user_id == user.id,
            TutorialProgress.tutorial_slug == QUICKBITE_TUTORIAL_SLUG,
        )
    )
    live_metrics, summary = _build_live_metrics_and_summary(db, progress)
    return TutorialStateResponse(
        title="Beginner Tutorial — QuickBite Bengaluru",
        subtitle="Learn how startups operate across 9 guided lessons using real PostgreSQL simulation turns.",
        progress=TutorialProgressResponse.model_validate(progress) if progress else None,
        lessons=TUTORIAL_LESSONS,
        live_metrics=live_metrics,
        completion_summary=summary,
    )


def start_or_resume_quickbite_tutorial(db: Session, user: User) -> TutorialStateResponse:
    """Start or resume the user's independent QuickBite Bengaluru tutorial session."""
    scenario = db.scalar(select(Scenario).where(Scenario.slug == QUICKBITE_TUTORIAL_SLUG, Scenario.is_active.is_(True)))
    if scenario is None:
        from app.services.seed_service import seed_quickbite_scenario

        seed_quickbite_scenario(db)
        scenario = db.scalar(
            select(Scenario).where(Scenario.slug == QUICKBITE_TUTORIAL_SLUG, Scenario.is_active.is_(True))
        )
    if scenario is None:
        raise NotFoundError("QuickBite Bengaluru tutorial scenario is not seeded.")

    progress = db.scalar(
        select(TutorialProgress).where(
            TutorialProgress.user_id == user.id,
            TutorialProgress.tutorial_slug == QUICKBITE_TUTORIAL_SLUG,
        )
    )
    now = datetime.now(timezone.utc)
    if progress is None:
        session_detail = session_service.create_game_session(db, user, QUICKBITE_TUTORIAL_SLUG)
        progress = TutorialProgress(
            user_id=user.id,
            session_id=session_detail.id,
            tutorial_slug=QUICKBITE_TUTORIAL_SLUG,
            current_lesson=1,
            completed_lessons_json=[],
            skipped_lessons_json=[],
            status="in_progress",
            started_at=now,
            restart_count=0,
        )
        db.add(progress)
        db.commit()
        db.refresh(progress)
    else:
        if progress.session_id is None or db.get(GameSession, progress.session_id) is None:
            session_detail = session_service.create_game_session(db, user, QUICKBITE_TUTORIAL_SLUG)
            progress.session_id = session_detail.id
        if progress.status in ("not_started", "paused"):
            progress.status = "in_progress"
        if progress.started_at is None:
            progress.started_at = now
        db.commit()
        db.refresh(progress)

    return get_quickbite_tutorial_state(db, user)


def update_quickbite_tutorial_progress(
    db: Session,
    user: User,
    payload: TutorialProgressUpdateRequest,
) -> TutorialStateResponse:
    """Advance, complete, skip, pause, or resume tutorial lessons for the authenticated user."""
    progress = db.scalar(
        select(TutorialProgress).where(
            TutorialProgress.user_id == user.id,
            TutorialProgress.tutorial_slug == QUICKBITE_TUTORIAL_SLUG,
        )
    )
    if progress is None:
        start_or_resume_quickbite_tutorial(db, user)
        progress = db.scalar(
            select(TutorialProgress).where(
                TutorialProgress.user_id == user.id,
                TutorialProgress.tutorial_slug == QUICKBITE_TUTORIAL_SLUG,
            )
        )
    assert progress is not None

    completed = sorted(set(progress.completed_lessons_json or []))
    skipped = sorted(set(progress.skipped_lessons_json or []))

    if payload.complete_lesson is not None and payload.complete_lesson not in completed:
        completed.append(payload.complete_lesson)
        completed.sort()
        if payload.complete_lesson in skipped:
            skipped.remove(payload.complete_lesson)
        if payload.current_lesson is None and payload.complete_lesson < 9:
            progress.current_lesson = payload.complete_lesson + 1

    if payload.skip_lesson is not None and payload.skip_lesson not in skipped and payload.skip_lesson not in completed:
        skipped.append(payload.skip_lesson)
        skipped.sort()
        if payload.current_lesson is None and payload.skip_lesson < 9:
            progress.current_lesson = payload.skip_lesson + 1

    if payload.current_lesson is not None:
        progress.current_lesson = payload.current_lesson

    progress.completed_lessons_json = completed
    progress.skipped_lessons_json = skipped

    if payload.status is not None:
        progress.status = payload.status
        if payload.status == "completed" and progress.completed_at is None:
            progress.completed_at = datetime.now(timezone.utc)
    elif len(completed) >= len(TUTORIAL_LESSONS):
        progress.status = "completed"
        if progress.completed_at is None:
            progress.completed_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(progress)
    return get_quickbite_tutorial_state(db, user)


def restart_quickbite_tutorial(db: Session, user: User) -> TutorialStateResponse:
    """Safely restart the QuickBite tutorial with a brand-new session without deleting any prior user data."""
    new_session = session_service.create_game_session(db, user, QUICKBITE_TUTORIAL_SLUG)
    now = datetime.now(timezone.utc)

    progress = db.scalar(
        select(TutorialProgress).where(
            TutorialProgress.user_id == user.id,
            TutorialProgress.tutorial_slug == QUICKBITE_TUTORIAL_SLUG,
        )
    )
    if progress is None:
        progress = TutorialProgress(
            user_id=user.id,
            session_id=new_session.id,
            tutorial_slug=QUICKBITE_TUTORIAL_SLUG,
            current_lesson=1,
            completed_lessons_json=[],
            skipped_lessons_json=[],
            status="in_progress",
            started_at=now,
            restart_count=1,
        )
        db.add(progress)
    else:
        progress.session_id = new_session.id
        progress.current_lesson = 1
        progress.completed_lessons_json = []
        progress.skipped_lessons_json = []
        progress.status = "in_progress"
        progress.started_at = now
        progress.completed_at = None
        progress.restart_count = (progress.restart_count or 0) + 1

    db.commit()
    db.refresh(progress)
    return get_quickbite_tutorial_state(db, user)
