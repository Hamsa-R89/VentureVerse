"""Session results, learner progress dashboard, and replay strategy comparison service."""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from decimal import Decimal, ROUND_HALF_UP
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import AuthorizationError, BadRequestError, NotFoundError
from app.models.crisis import CrisisEvent, CrisisResponse, StudentDecision
from app.models.learning import (
    LearnerReflection,
    LearningEvaluation,
    SessionMissionProgress,
    SessionResult,
)
from app.models.marketing import CampaignExecutionResult
from app.models.scenario import BusinessConcept, Scenario
from app.models.session import BusinessMetricSnapshot, BusinessState, GameSession
from app.models.user import User
from app.schemas.ai import LearningEvaluationRecordResponse
from app.schemas.analytics import (
    ComparedSessionSummary,
    ConceptMasteryItem,
    LearnerProgressDashboardResponse,
    LearningTrendPoint,
    MetricDelta,
    ReflectionResponse,
    SessionComparisonResponse,
    SessionFullResultResponse,
    SessionPairDelta,
)
from app.schemas.crisis import CrisisEventSummaryResponse
from app.schemas.marketing import CampaignExecutionResultResponse
from app.schemas.session import (
    BusinessStateResponse,
    GameSessionSummaryResponse,
    MetricSnapshotResponse,
    SessionResultResponse,
    StudentDecisionResponse,
)
from app.services import mission_service

TWO_DP = Decimal("0.01")
ZERO = Decimal("0.00")
HUNDRED = Decimal("100.00")

SIMULATION_DISCLAIMER = (
    "Educational simulation comparison only: all metrics reflect deterministic fictional QuickBite "
    "simulation rules and are not real-world business forecasts or universal claims of strategy superiority."
)


def _q(val: Decimal) -> Decimal:
    return val.quantize(TWO_DP, rounding=ROUND_HALF_UP)


def _metric_delta(baseline: Decimal, compared: Decimal) -> MetricDelta:
    b = _q(baseline)
    c = _q(compared)
    diff = _q(c - b)
    pct = _q((diff / abs(b)) * HUNDRED) if b != ZERO else None
    return MetricDelta(
        baseline_value=b,
        compared_value=c,
        absolute_diff=diff,
        percent_change=pct,
    )


def _compute_dimension_averages(evaluations: Sequence[LearningEvaluation]) -> dict[str, Decimal | None]:
    dims: dict[str, list[Decimal]] = {
        "concept_connections": [],
        "decision_reasoning": [],
        "practical_application": [],
    }
    for ev in evaluations:
        rb = ev.rubric_breakdown or {}
        pd = rb.get("progress_dimensions") or {}
        for key in dims:
            if key in pd and pd[key] is not None:
                dims[key].append(Decimal(str(pd[key])))
    return {
        key: _q(sum(vals, ZERO) / Decimal(len(vals))) if vals else None
        for key, vals in dims.items()
    }


def get_session_full_result(
    db: Session,
    user: User,
    session_id: uuid.UUID,
) -> SessionFullResultResponse:
    """Retrieve complete persisted session results without recalculating historical outcomes."""
    gs = db.get(GameSession, session_id)
    if gs is None:
        raise NotFoundError("Game session not found.")
    if gs.user_id != user.id:
        raise AuthorizationError("You do not have permission to access this game session.")

    scenario = db.get(Scenario, gs.scenario_id)
    state = db.scalar(select(BusinessState).where(BusinessState.session_id == gs.id))
    if scenario is None or state is None:
        raise NotFoundError("Session scenario or business state not found.")

    persisted_res = db.scalar(select(SessionResult).where(SessionResult.session_id == gs.id))
    snapshots = db.scalars(
        select(BusinessMetricSnapshot)
        .where(BusinessMetricSnapshot.session_id == gs.id)
        .order_by(BusinessMetricSnapshot.turn_number.asc())
    ).all()
    decisions = db.scalars(
        select(StudentDecision)
        .where(StudentDecision.session_id == gs.id)
        .order_by(StudentDecision.turn_number.asc(), StudentDecision.created_at.asc())
    ).all()
    campaigns = db.scalars(
        select(CampaignExecutionResult)
        .where(CampaignExecutionResult.session_id == gs.id)
        .order_by(CampaignExecutionResult.executed_turn.asc())
    ).all()
    crises = db.scalars(
        select(CrisisEvent)
        .where(CrisisEvent.session_id == gs.id)
        .order_by(CrisisEvent.triggered_turn.asc())
    ).all()
    reflections = db.scalars(
        select(LearnerReflection)
        .where(LearnerReflection.session_id == gs.id)
        .order_by(LearnerReflection.created_at.asc())
    ).all()
    evaluations = db.scalars(
        select(LearningEvaluation)
        .where(LearningEvaluation.session_id == gs.id)
        .order_by(LearningEvaluation.created_at.asc())
    ).all()
    missions = mission_service.list_session_missions(db, user, gs.id)

    latest_evals = [e for e in evaluations if e.is_latest]
    strengths = [e.strengths for e in latest_evals if e.strengths]
    improvements = [e.improvements for e in latest_evals if e.improvements]
    avg_eval = (
        _q(sum((e.score for e in latest_evals), ZERO) / Decimal(len(latest_evals)))
        if latest_evals
        else None
    )

    session_summary = GameSessionSummaryResponse(
        id=gs.id,
        user_id=gs.user_id,
        scenario_id=gs.scenario_id,
        scenario_slug=scenario.slug,
        session_number=gs.session_number,
        status=gs.status,
        current_turn=gs.current_turn,
        started_at=gs.started_at,
        completed_at=gs.completed_at,
        created_at=gs.created_at,
        updated_at=gs.updated_at,
    )

    extra = state.extra_metrics or {}
    simulated_outcomes = {
        "source": "deterministic_simulation_engine",
        "initial_capital": str(scenario.initial_capital),
        "ending_cash_balance": str(persisted_res.final_cash_balance if persisted_res else state.cash_balance),
        "cumulative_revenue": str(persisted_res.total_revenue if persisted_res else state.cumulative_revenue),
        "cumulative_expenses": str(state.cumulative_expenses),
        "net_profit": str(
            persisted_res.total_profit
            if persisted_res
            else _q(state.cumulative_revenue - state.cumulative_expenses)
        ),
        "total_orders": state.total_orders,
        "delivery_capacity": int(extra.get("delivery_capacity", state.operational_capacity)),
        "customer_satisfaction": str(extra.get("customer_satisfaction", "72.00")),
        "brand_reputation": str(state.brand_reputation),
    }
    ai_observations = {
        "source": "persisted_ai_evaluations_only",
        "latest_evaluation_count": len(latest_evals),
        "average_evaluation_score": str(avg_eval) if avg_eval is not None else None,
        "dimension_averages": {
            k: str(v) if v is not None else None
            for k, v in _compute_dimension_averages(latest_evals).items()
        },
        "strengths": strengths,
        "improvement_areas": improvements,
        "note": "AI observations are educational feedback separate from deterministic simulation outcomes.",
    }

    return SessionFullResultResponse(
        session=session_summary,
        is_completed=gs.status == "completed",
        persisted_result=SessionResultResponse.model_validate(persisted_res) if persisted_res else None,
        simulated_outcomes=simulated_outcomes,
        business_state=BusinessStateResponse.model_validate(state),
        snapshots=[MetricSnapshotResponse.model_validate(s) for s in snapshots],
        decisions=[StudentDecisionResponse.model_validate(d) for d in decisions],
        campaigns=[CampaignExecutionResultResponse.model_validate(c) for c in campaigns],
        crises=[CrisisEventSummaryResponse.model_validate(cr) for cr in crises],
        missions=missions,
        reflections=[ReflectionResponse.model_validate(r) for r in reflections],
        evaluations=[LearningEvaluationRecordResponse.model_validate(e) for e in evaluations],
        ai_observations=ai_observations,
    )


def get_learner_progress_dashboard(
    db: Session,
    user: User,
    *,
    limit: int = 25,
) -> LearnerProgressDashboardResponse:
    """Compute database-backed progress analytics strictly for the authenticated learner."""
    sessions = db.scalars(
        select(GameSession).where(GameSession.user_id == user.id).order_by(GameSession.created_at.desc())
    ).all()
    total_started = len(sessions)
    total_completed = sum(1 for s in sessions if s.status == "completed")

    mission_rows = db.scalars(
        select(SessionMissionProgress).where(SessionMissionProgress.user_id == user.id)
    ).all()
    total_missions_tracked = len(mission_rows)
    missions_completed = sum(1 for m in mission_rows if m.status == "completed")
    mission_rate = (
        _q((Decimal(missions_completed) / Decimal(total_missions_tracked)) * HUNDRED)
        if total_missions_tracked > 0
        else None
    )

    all_evals = db.scalars(
        select(LearningEvaluation)
        .where(LearningEvaluation.user_id == user.id)
        .order_by(LearningEvaluation.created_at.asc())
    ).all()
    latest_evals = [e for e in all_evals if e.is_latest]

    avg_score = (
        _q(sum((e.score for e in latest_evals), ZERO) / Decimal(len(latest_evals)))
        if latest_evals
        else None
    )
    dim_averages = _compute_dimension_averages(latest_evals)

    # Concept-level mastery from latest evaluations linked to a concept_id
    concept_ids = {e.concept_id for e in all_evals if e.concept_id is not None}
    concepts_by_id: dict[uuid.UUID, BusinessConcept] = {}
    if concept_ids:
        for c in db.scalars(select(BusinessConcept).where(BusinessConcept.id.in_(concept_ids))).all():
            concepts_by_id[c.id] = c

    concept_mastery: list[ConceptMasteryItem] = []
    for cid in sorted(concept_ids, key=lambda x: str(x)):
        concept = concepts_by_id.get(cid)
        if concept is None:
            continue
        c_evals = [e for e in all_evals if e.concept_id == cid]
        c_latest = [e for e in c_evals if e.is_latest]
        chosen = c_latest[-1] if c_latest else c_evals[-1]
        concept_mastery.append(
            ConceptMasteryItem(
                concept_id=concept.id,
                concept_slug=concept.slug,
                concept_name=concept.name,
                latest_score=chosen.score,
                mastery_level=chosen.mastery_level,
                evaluation_count=len(c_evals),
                last_evaluated_at=chosen.created_at,
            )
        )

    trends = [
        LearningTrendPoint(
            evaluation_id=e.id,
            session_id=e.session_id,
            evaluation_scope=e.evaluation_scope,
            score=e.score,
            mastery_level=e.mastery_level,
            created_at=e.created_at,
        )
        for e in all_evals[-limit:]
    ]

    # Recent activity feed combining decisions, reflections, and evaluations
    recent_decisions = db.scalars(
        select(StudentDecision)
        .where(StudentDecision.user_id == user.id)
        .order_by(StudentDecision.created_at.desc())
        .limit(limit)
    ).all()
    recent_reflections = db.scalars(
        select(LearnerReflection)
        .where(LearnerReflection.user_id == user.id)
        .order_by(LearnerReflection.created_at.desc())
        .limit(limit)
    ).all()

    activity: list[dict[str, Any]] = []
    for d in recent_decisions:
        activity.append(
            {
                "type": "decision",
                "id": str(d.id),
                "session_id": str(d.session_id),
                "summary": d.summary,
                "timestamp": d.created_at.isoformat(),
            }
        )
    for r in recent_reflections:
        activity.append(
            {
                "type": "reflection",
                "id": str(r.id),
                "session_id": str(r.session_id),
                "summary": r.key_learning[:160],
                "timestamp": r.created_at.isoformat(),
            }
        )
    for e in all_evals[-limit:]:
        activity.append(
            {
                "type": "evaluation",
                "id": str(e.id),
                "session_id": str(e.session_id),
                "summary": f"{e.evaluation_scope} evaluation: {e.score}/100 ({e.mastery_level})",
                "timestamp": e.created_at.isoformat(),
            }
        )
    activity.sort(key=lambda item: item["timestamp"], reverse=True)

    return LearnerProgressDashboardResponse(
        total_sessions_started=total_started,
        sessions_completed=total_completed,
        missions_completed=missions_completed,
        total_missions_tracked=total_missions_tracked,
        mission_completion_rate=mission_rate,
        total_evaluations=len(all_evals),
        average_evaluation_score=avg_score,
        dimension_averages=dim_averages,
        concept_mastery=concept_mastery,
        learning_trends=trends,
        evaluation_history=[LearningEvaluationRecordResponse.model_validate(e) for e in reversed(all_evals[-limit:])],
        recent_activity=activity[:limit],
        methodology_notes={
            "evaluation_averages": "Computed strictly over latest (is_latest=true) evaluations; unassessed work is never counted as 0.",
            "mission_completion_rate": "missions_completed / total_missions_tracked * 100 (null when 0 missions tracked).",
            "mastery_gate": "Requires overall >= 85, all 5 criteria >= 15/20, cited learner evidence, and >= 1 completed learning activity.",
        },
    )


def compare_sessions(
    db: Session,
    user: User,
    session_ids: list[uuid.UUID],
) -> SessionComparisonResponse:
    """Compare 2–4 compatible sessions owned by the authenticated learner using exact Decimal math."""
    unique_ids = list(dict.fromkeys(session_ids))
    if len(unique_ids) < 2 or len(unique_ids) > 4:
        raise BadRequestError(
            "Provide between 2 and 4 distinct session_ids to compare.",
            code="invalid_comparison_count",
        )

    loaded: list[tuple[GameSession, Scenario, BusinessState]] = []
    for sid in unique_ids:
        gs = db.get(GameSession, sid)
        if gs is None:
            raise NotFoundError(f"Game session '{sid}' not found.")
        if gs.user_id != user.id:
            raise AuthorizationError("You can only compare game sessions that belong to your account.")
        scenario = db.get(Scenario, gs.scenario_id)
        state = db.scalar(select(BusinessState).where(BusinessState.session_id == gs.id))
        if scenario is None or state is None:
            raise BadRequestError(
                f"Session '{sid}' is missing required business state or scenario data.",
                code="missing_session_state",
            )
        loaded.append((gs, scenario, state))

    # Enforce compatible scenario and comparable starting capital
    base_gs, base_scenario, _base_state = loaded[0]
    base_start_cap = Decimal(str((base_gs.settings_snapshot or {}).get("starting_capital_inr", base_scenario.initial_capital)))
    for gs, scenario, _state in loaded[1:]:
        if scenario.id != base_scenario.id:
            raise BadRequestError(
                "Cannot compare sessions from different scenarios.",
                code="incompatible_scenarios",
            )
        start_cap = Decimal(str((gs.settings_snapshot or {}).get("starting_capital_inr", scenario.initial_capital)))
        if start_cap != base_start_cap:
            raise BadRequestError(
                "Cannot compare sessions with different starting capital configurations.",
                code="incompatible_starting_conditions",
            )

    summaries: list[ComparedSessionSummary] = []
    for gs, _scenario, state in loaded:
        extra = state.extra_metrics or {}
        dec_count = len(db.scalars(select(StudentDecision.id).where(StudentDecision.session_id == gs.id)).all())
        camp_count = len(db.scalars(select(CampaignExecutionResult.id).where(CampaignExecutionResult.session_id == gs.id)).all())
        crisis_count = len(db.scalars(select(CrisisResponse.id).where(CrisisResponse.session_id == gs.id)).all())
        latest_evals = db.scalars(
            select(LearningEvaluation).where(
                LearningEvaluation.session_id == gs.id,
                LearningEvaluation.is_latest.is_(True),
            )
        ).all()
        avg_eval = (
            _q(sum((e.score for e in latest_evals), ZERO) / Decimal(len(latest_evals)))
            if latest_evals
            else None
        )
        summaries.append(
            ComparedSessionSummary(
                session_id=gs.id,
                session_number=gs.session_number,
                status=gs.status,
                current_turn=gs.current_turn,
                final_cash_balance=state.cash_balance,
                cumulative_revenue=state.cumulative_revenue,
                cumulative_expenses=state.cumulative_expenses,
                net_profit=_q(state.cumulative_revenue - state.cumulative_expenses),
                total_orders=state.total_orders,
                delivery_capacity=int(extra.get("delivery_capacity", state.operational_capacity)),
                customer_satisfaction=Decimal(str(extra.get("customer_satisfaction", "72.00"))),
                decisions_count=dec_count,
                campaigns_launched=camp_count,
                crises_responded=crisis_count,
                average_evaluation_score=avg_eval,
                dimension_averages=_compute_dimension_averages(latest_evals),
            )
        )

    baseline = summaries[0]
    deltas: list[SessionPairDelta] = []
    for other in summaries[1:]:
        fin_deltas = {
            "final_cash_balance": _metric_delta(baseline.final_cash_balance, other.final_cash_balance),
            "cumulative_revenue": _metric_delta(baseline.cumulative_revenue, other.cumulative_revenue),
            "cumulative_expenses": _metric_delta(baseline.cumulative_expenses, other.cumulative_expenses),
            "net_profit": _metric_delta(baseline.net_profit, other.net_profit),
        }
        ops_deltas = {
            "total_orders": _metric_delta(Decimal(baseline.total_orders), Decimal(other.total_orders)),
            "delivery_capacity": _metric_delta(Decimal(baseline.delivery_capacity), Decimal(other.delivery_capacity)),
            "customer_satisfaction": _metric_delta(baseline.customer_satisfaction, other.customer_satisfaction),
        }

        notes: list[str] = []
        if other.final_cash_balance > baseline.final_cash_balance:
            notes.append(
                f"Session #{other.session_number} preserved ₹{_q(other.final_cash_balance - baseline.final_cash_balance)} more ending cash than Session #{baseline.session_number}."
            )
        elif other.final_cash_balance < baseline.final_cash_balance:
            notes.append(
                f"Session #{other.session_number} ended with ₹{_q(baseline.final_cash_balance - other.final_cash_balance)} less cash than Session #{baseline.session_number}."
            )
        if other.total_orders != baseline.total_orders:
            notes.append(
                f"Fulfilled orders shifted by {other.total_orders - baseline.total_orders:+d} ({baseline.total_orders} -> {other.total_orders})."
            )
        if other.campaigns_launched != baseline.campaigns_launched:
            notes.append(
                f"Marketing campaigns launched changed from {baseline.campaigns_launched} to {other.campaigns_launched}."
            )

        deltas.append(
            SessionPairDelta(
                baseline_session_id=baseline.session_id,
                compared_session_id=other.session_id,
                financial_deltas=fin_deltas,
                operational_deltas=ops_deltas,
                strategy_notes=notes,
            )
        )

    return SessionComparisonResponse(
        scenario_slug=base_scenario.slug,
        initial_capital=base_start_cap,
        currency_code=base_scenario.currency_code,
        sessions=summaries,
        deltas_vs_baseline=deltas,
        disclaimer=SIMULATION_DISCLAIMER,
    )
