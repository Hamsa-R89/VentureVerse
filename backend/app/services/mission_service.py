"""Ordered mission progression engine backed by real PostgreSQL learner activity evidence."""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import AuthorizationError, BadRequestError, ConflictError, NotFoundError
from app.models.crisis import CrisisResponse, StudentDecision
from app.models.learning import AgentInteraction, LearnerReflection, LearningEvaluation, SessionMissionProgress
from app.models.marketing import CampaignExecutionResult
from app.models.scenario import Mission
from app.models.session import BusinessMetricSnapshot, BusinessState, GameSession
from app.models.user import User
from app.schemas.analytics import (
    MissionCompletionResponse,
    MissionObjectiveCheckItem,
    MissionProgressItemResponse,
)

logger = logging.getLogger(__name__)


def _get_owned_session(db: Session, session_id: uuid.UUID, user_id: uuid.UUID) -> GameSession:
    gs = db.get(GameSession, session_id)
    if gs is None:
        raise NotFoundError("Game session not found.")
    if gs.user_id != user_id:
        raise AuthorizationError("You do not have permission to access this game session.")
    return gs


def ensure_session_missions_initialized(db: Session, gs: GameSession) -> list[tuple[SessionMissionProgress, Mission]]:
    """Ensure ordered SessionMissionProgress rows exist for every mission in the scenario."""
    missions = db.scalars(
        select(Mission)
        .where(Mission.scenario_id == gs.scenario_id)
        .order_by(Mission.sequence_order.asc())
    ).all()
    if not missions:
        return []

    existing = db.scalars(
        select(SessionMissionProgress).where(SessionMissionProgress.session_id == gs.id)
    ).all()
    by_mission_id = {row.mission_id: row for row in existing}

    created_any = False
    now = datetime.now(timezone.utc)
    for idx, mission in enumerate(missions):
        if mission.id not in by_mission_id:
            is_first = idx == 0 and not existing
            row = SessionMissionProgress(
                session_id=gs.id,
                mission_id=mission.id,
                user_id=gs.user_id,
                status="in_progress" if is_first else "locked",
                started_at=now if is_first else None,
                completion_evidence={},
            )
            db.add(row)
            by_mission_id[mission.id] = row
            created_any = True

    if created_any:
        db.commit()
        for row in by_mission_id.values():
            db.refresh(row)

    return [(by_mission_id[m.id], m) for m in missions]


def _evaluate_mission_objectives(
    db: Session,
    gs: GameSession,
    mission: Mission,
    state: BusinessState,
) -> tuple[bool, dict[str, Any], list[str], list[MissionObjectiveCheckItem]]:
    """Verify real persisted PostgreSQL learner activity against the mission's objectives."""
    extra = state.extra_metrics or {}
    objectives = mission.objectives_json or {}

    decisions_count = int(
        db.scalar(select(func.count(StudentDecision.id)).where(StudentDecision.session_id == gs.id)) or 0
    )
    campaigns_count = int(
        db.scalar(select(func.count(CampaignExecutionResult.id)).where(CampaignExecutionResult.session_id == gs.id)) or 0
    )
    crises_responded = int(
        db.scalar(select(func.count(CrisisResponse.id)).where(CrisisResponse.session_id == gs.id)) or 0
    )
    reflections_count = int(
        db.scalar(select(func.count(LearnerReflection.id)).where(LearnerReflection.session_id == gs.id)) or 0
    )
    evaluations_count = int(
        db.scalar(select(func.count(LearningEvaluation.id)).where(LearningEvaluation.session_id == gs.id)) or 0
    )
    concept_connections_count = int(
        db.scalar(
            select(func.count(AgentInteraction.id)).where(
                AgentInteraction.session_id == gs.id,
                AgentInteraction.agent_type == "concept_connector",
                AgentInteraction.status == "succeeded",
            )
        )
        or 0
    )
    latest_snap = db.scalar(
        select(BusinessMetricSnapshot)
        .where(BusinessMetricSnapshot.session_id == gs.id, BusinessMetricSnapshot.turn_number >= 1)
        .order_by(BusinessMetricSnapshot.turn_number.desc())
        .limit(1)
    )

    fulfilment_rate = Decimal(str(extra.get("fulfilment_rate", "0.00")))
    satisfaction = Decimal(str(extra.get("customer_satisfaction", "0.00")))

    checks: list[MissionObjectiveCheckItem] = []
    evidence: dict[str, Any] = {
        "decisions_count": decisions_count,
        "campaigns_launched": campaigns_count,
        "crises_responded": crises_responded,
        "reflections_count": reflections_count,
        "evaluations_count": evaluations_count,
        "concept_connections_count": concept_connections_count,
        "cash_balance": str(state.cash_balance),
        "active_customers": state.active_customers,
        "total_orders": state.total_orders,
        "fulfilment_rate": str(fulfilment_rate),
        "customer_satisfaction": str(satisfaction),
    }

    if mission.code in ("M1_LAUNCH_FOUNDATIONS", "M1_VALIDATE_UNIT_ECONOMICS"):
        target_fulfilment = Decimal(str(objectives.get("target_fulfilment_rate", 90)))
        met_decision = decisions_count >= 1
        checks.append(
            MissionObjectiveCheckItem(
                key="submit_first_decision",
                label="Execute at least 1 business decision",
                is_met=met_decision,
                required_action="Go to Decision Arena and submit a Turn 1 allocation decision.",
                target_route_suffix="decision-arena",
                current_value=f"{decisions_count} decision(s)",
                required_value=">= 1 decision",
                missing_explanation=None
                if met_decision
                else "No business decision has been executed yet in this session (Concept Connector submissions alone do not satisfy this operational decision objective).",
            )
        )
        met_cash = state.cash_balance > Decimal("0.00")
        checks.append(
            MissionObjectiveCheckItem(
                key="positive_cash_balance",
                label="Maintain positive cash balance",
                is_met=met_cash,
                required_action="Keep cash balance strictly above ₹0.00 in Finance & Decision Arena.",
                target_route_suffix="finance",
                current_value=f"₹{state.cash_balance}",
                required_value="> ₹0.00",
                missing_explanation=None if met_cash else f"Current cash balance is ₹{state.cash_balance} (must exceed ₹0.00).",
            )
        )
        met_fulfil = fulfilment_rate >= target_fulfilment
        checks.append(
            MissionObjectiveCheckItem(
                key="fulfilment_rate_target",
                label=f"Achieve fulfilment rate >= {target_fulfilment}%",
                is_met=met_fulfil,
                required_action="Balance marketing demand with operational capacity in Decision Arena.",
                target_route_suffix="decision-arena",
                current_value=f"{fulfilment_rate}%",
                required_value=f">= {target_fulfilment}%",
                missing_explanation=None
                if met_fulfil
                else f"Fulfilment rate is {fulfilment_rate}%, below the required {target_fulfilment}%. Invest in capacity or moderate promotional spend.",
            )
        )

    elif mission.code in ("M2_MARKETING_ARENA", "M2_ACQUISITION_ENGINE"):
        target_customers = int(objectives.get("target_active_customers", 300 if mission.code == "M2_MARKETING_ARENA" else 80))
        met_campaign = campaigns_count >= 1
        checks.append(
            MissionObjectiveCheckItem(
                key="launch_campaign",
                label="Launch at least 1 Marketing Arena campaign",
                is_met=met_campaign,
                required_action="Open Marketing Arena, allocate a valid budget, and launch a campaign.",
                target_route_suffix="marketing-arena",
                current_value=f"{campaigns_count} launched campaign(s)",
                required_value=">= 1 launched campaign",
                missing_explanation=None
                if met_campaign
                else "No Marketing Arena campaign has been launched yet (draft campaigns must be launched to count).",
            )
        )
        met_customers = state.active_customers >= target_customers
        checks.append(
            MissionObjectiveCheckItem(
                key="active_customers_target",
                label=f"Reach at least {target_customers} active customers",
                is_met=met_customers,
                required_action="Grow customer acquisition through Marketing Arena or Decision Arena.",
                target_route_suffix="marketing-arena",
                current_value=f"{state.active_customers} active customers",
                required_value=f">= {target_customers} active customers",
                missing_explanation=None
                if met_customers
                else f"You currently have {state.active_customers} active customers; {target_customers - state.active_customers} more needed.",
            )
        )

    elif mission.code in ("M3_SCALE_OPERATIONS", "M3_RETENTION_SCALE"):
        target_orders = int(objectives.get("target_orders_fulfilled", 500 if mission.code == "M3_SCALE_OPERATIONS" else 120))
        target_sat = Decimal(str(objectives.get("target_satisfaction", 80 if mission.code == "M3_SCALE_OPERATIONS" else 75)))
        met_ops = (decisions_count + crises_responded) >= 2
        checks.append(
            MissionObjectiveCheckItem(
                key="operational_decisions_or_crises",
                label="Complete at least 2 operational decisions or crisis responses",
                is_met=met_ops,
                required_action="Submit additional turns in Decision Arena or resolve a Boardroom Crisis.",
                target_route_suffix="boardroom-crisis",
                current_value=f"{decisions_count + crises_responded} action(s)",
                required_value=">= 2 actions",
                missing_explanation=None
                if met_ops
                else f"Only {decisions_count + crises_responded} decision/crisis action(s) recorded; complete at least 2.",
            )
        )
        met_orders = state.total_orders >= target_orders
        checks.append(
            MissionObjectiveCheckItem(
                key="cumulative_orders_target",
                label=f"Reach at least {target_orders} cumulative fulfilled units/orders",
                is_met=met_orders,
                required_action="Expand capacity and execute simulation turns in Decision Arena.",
                target_route_suffix="decision-arena",
                current_value=f"{state.total_orders} fulfilled",
                required_value=f">= {target_orders} fulfilled",
                missing_explanation=None
                if met_orders
                else f"Cumulative fulfilled volume is {state.total_orders}; {target_orders - state.total_orders} more needed.",
            )
        )
        met_sat = satisfaction >= target_sat
        checks.append(
            MissionObjectiveCheckItem(
                key="satisfaction_target",
                label=f"Achieve customer satisfaction >= {target_sat}",
                is_met=met_sat,
                required_action="Maintain >=95% fulfilment and invest in technology efficiency.",
                target_route_suffix="decision-arena",
                current_value=f"{satisfaction}",
                required_value=f">= {target_sat}",
                missing_explanation=None
                if met_sat
                else f"Customer satisfaction is {satisfaction}, below required {target_sat}.",
            )
        )

    elif mission.code in ("M4_PROFITABLE_GROWTH", "M4_SUSTAINABLE_ARR"):
        met_refl = (reflections_count + evaluations_count) >= 1
        checks.append(
            MissionObjectiveCheckItem(
                key="reflection_or_evaluation",
                label="Submit at least 1 learner reflection or AI evaluation",
                is_met=met_refl,
                required_action="Open Reflections & Evaluation and submit your strategic reflection.",
                target_route_suffix="reflections",
                current_value=f"{reflections_count} reflection(s), {evaluations_count} evaluation(s)",
                required_value=">= 1 reflection or evaluation",
                missing_explanation=None
                if met_refl
                else "No learner reflection or learning evaluation has been submitted for this session yet.",
            )
        )
        latest_profit = latest_snap.net_profit if latest_snap is not None else Decimal("-1.00")
        evidence["latest_turn_net_profit"] = str(latest_profit)
        met_profit = latest_profit > Decimal("0.00")
        checks.append(
            MissionObjectiveCheckItem(
                key="positive_turn_profit",
                label="Achieve positive turn net profit (> ₹0.00)",
                is_met=met_profit,
                required_action="Optimize pricing, tech efficiency, and spend in Decision Arena to turn profitable.",
                target_route_suffix="decision-arena",
                current_value=f"₹{latest_profit}" if latest_snap is not None else "No completed turn yet",
                required_value="> ₹0.00",
                missing_explanation=None
                if met_profit
                else f"Latest turn net profit is ₹{latest_profit}; optimize unit economics to achieve > ₹0.00.",
            )
        )

    else:
        met_decision = decisions_count >= 1
        checks.append(
            MissionObjectiveCheckItem(
                key="submit_decision",
                label="Submit at least 1 business decision",
                is_met=met_decision,
                required_action="Execute a business decision in Decision Arena.",
                target_route_suffix="decision-arena",
                current_value=f"{decisions_count} decision(s)",
                required_value=">= 1 decision",
                missing_explanation=None if met_decision else "Submit at least 1 business decision in Decision Arena.",
            )
        )
        met_cash = state.cash_balance > Decimal("0.00")
        checks.append(
            MissionObjectiveCheckItem(
                key="positive_cash",
                label="Maintain positive cash balance",
                is_met=met_cash,
                required_action="Keep cash balance positive.",
                target_route_suffix="finance",
                current_value=f"₹{state.cash_balance}",
                required_value="> ₹0.00",
                missing_explanation=None if met_cash else "Cash balance must be strictly positive.",
            )
        )

    unmet = [c.missing_explanation or c.label for c in checks if not c.is_met]
    return len(unmet) == 0, evidence, unmet, checks


def _to_item(
    progress: SessionMissionProgress,
    mission: Mission,
    *,
    objective_checks: list[MissionObjectiveCheckItem] | None = None,
    ready_to_complete: bool = False,
    observed_evidence: dict[str, Any] | None = None,
) -> MissionProgressItemResponse:
    return MissionProgressItemResponse(
        progress_id=progress.id,
        mission_id=mission.id,
        code=mission.code,
        title=mission.title,
        description=mission.description,
        mission_type=mission.mission_type,
        sequence_order=mission.sequence_order,
        target_turn=mission.target_turn,
        objectives_json=mission.objectives_json,
        status=progress.status,
        started_at=progress.started_at,
        completed_at=progress.completed_at,
        completion_evidence=progress.completion_evidence,
        objective_checks=objective_checks or [],
        ready_to_complete=ready_to_complete,
        observed_evidence=observed_evidence or {},
    )


def list_session_missions(
    db: Session,
    user: User,
    session_id: uuid.UUID,
) -> list[MissionProgressItemResponse]:
    """Return ordered mission progression with live PostgreSQL-verified objective checklists."""
    gs = _get_owned_session(db, session_id, user.id)
    state = db.scalar(select(BusinessState).where(BusinessState.session_id == gs.id))
    pairs = ensure_session_missions_initialized(db, gs)
    items: list[MissionProgressItemResponse] = []
    for prog, mission in pairs:
        if state is not None:
            ok, evidence, _unmet, checks = _evaluate_mission_objectives(db, gs, mission, state)
            items.append(
                _to_item(
                    prog,
                    mission,
                    objective_checks=checks,
                    ready_to_complete=ok and prog.status == "in_progress",
                    observed_evidence=evidence,
                )
            )
        else:
            items.append(_to_item(prog, mission))
    return items


def resume_mission(
    db: Session,
    user: User,
    session_id: uuid.UUID,
    mission_id: uuid.UUID,
) -> MissionProgressItemResponse:
    """Resume an in-progress mission (rejects locked or already completed missions)."""
    gs = _get_owned_session(db, session_id, user.id)
    state = db.scalar(select(BusinessState).where(BusinessState.session_id == gs.id))
    pairs = ensure_session_missions_initialized(db, gs)
    match = next(((p, m) for p, m in pairs if m.id == mission_id), None)
    if match is None:
        raise NotFoundError("Mission not found for this session.")
    progress, mission = match
    if progress.status == "locked":
        raise BadRequestError("Cannot resume a locked mission. Complete earlier missions first.", code="mission_locked")
    if progress.status == "completed":
        raise BadRequestError("This mission is already completed.", code="mission_already_completed")

    if gs.current_mission_id != mission.id:
        gs.current_mission_id = mission.id
        db.commit()
    if state is not None:
        ok, evidence, _unmet, checks = _evaluate_mission_objectives(db, gs, mission, state)
        return _to_item(progress, mission, objective_checks=checks, ready_to_complete=ok, observed_evidence=evidence)
    return _to_item(progress, mission)


def complete_mission(
    db: Session,
    user: User,
    session_id: uuid.UUID,
    mission_id: uuid.UUID,
) -> MissionCompletionResponse:
    """Verify objective completion evidence in PostgreSQL, mark mission completed, and unlock the next mission."""
    gs = _get_owned_session(db, session_id, user.id)
    state = db.scalar(select(BusinessState).where(BusinessState.session_id == gs.id))
    if state is None:
        raise NotFoundError("Business state not found for this session.")

    pairs = ensure_session_missions_initialized(db, gs)
    idx_match = next((i for i, (_p, m) in enumerate(pairs) if m.id == mission_id), None)
    if idx_match is None:
        raise NotFoundError("Mission not found for this session.")

    progress, mission = pairs[idx_match]
    if progress.status == "locked":
        raise BadRequestError(
            "Mission is locked. Complete prerequisite missions in order first.",
            code="mission_locked",
        )
    if progress.status == "completed":
        raise ConflictError("Mission has already been completed.")

    ok, evidence, unmet, checks = _evaluate_mission_objectives(db, gs, mission, state)
    if not ok:
        raise BadRequestError(
            "Mission completion objectives are not yet satisfied. " + " ".join(unmet),
            code="mission_objectives_incomplete",
            details={
                "unmet_objectives": unmet,
                "objective_checks": [c.model_dump() for c in checks],
                "observed_evidence": evidence,
            },
        )

    now = datetime.now(timezone.utc)
    progress.status = "completed"
    progress.completed_at = now
    progress.completion_evidence = evidence

    next_item: MissionProgressItemResponse | None = None
    if idx_match + 1 < len(pairs):
        next_progress, next_mission = pairs[idx_match + 1]
        if next_progress.status == "locked":
            next_progress.status = "in_progress"
            next_progress.started_at = now
        gs.current_mission_id = next_mission.id
        next_ok, next_ev, _next_unmet, next_checks = _evaluate_mission_objectives(db, gs, next_mission, state)
        next_item = _to_item(
            next_progress,
            next_mission,
            objective_checks=next_checks,
            ready_to_complete=next_ok,
            observed_evidence=next_ev,
        )

    db.commit()
    db.refresh(progress)
    logger.info("Completed mission=%s session_id=%s user_id=%s", mission.code, gs.id, user.id)
    return MissionCompletionResponse(
        completed_mission=_to_item(
            progress,
            mission,
            objective_checks=checks,
            ready_to_complete=False,
            observed_evidence=evidence,
        ),
        next_mission=next_item,
    )
