"""Ordered mission progression engine backed by real learner activity evidence."""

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
from app.models.learning import LearnerReflection, LearningEvaluation, SessionMissionProgress
from app.models.marketing import CampaignExecutionResult
from app.models.scenario import Mission
from app.models.session import BusinessMetricSnapshot, BusinessState, GameSession
from app.models.user import User
from app.schemas.analytics import MissionCompletionResponse, MissionProgressItemResponse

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


def _to_item(progress: SessionMissionProgress, mission: Mission) -> MissionProgressItemResponse:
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
    )


def list_session_missions(
    db: Session,
    user: User,
    session_id: uuid.UUID,
) -> list[MissionProgressItemResponse]:
    """Return ordered mission progression for an owned game session."""
    gs = _get_owned_session(db, session_id, user.id)
    pairs = ensure_session_missions_initialized(db, gs)
    return [_to_item(prog, mission) for prog, mission in pairs]


def resume_mission(
    db: Session,
    user: User,
    session_id: uuid.UUID,
    mission_id: uuid.UUID,
) -> MissionProgressItemResponse:
    """Resume an in-progress mission (rejects locked or already completed missions)."""
    gs = _get_owned_session(db, session_id, user.id)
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
    return _to_item(progress, mission)


def _evaluate_mission_objectives(
    db: Session,
    gs: GameSession,
    mission: Mission,
    state: BusinessState,
) -> tuple[bool, dict[str, Any], list[str]]:
    """Verify real persisted learner activity against the mission's objectives."""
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
    latest_snap = db.scalar(
        select(BusinessMetricSnapshot)
        .where(BusinessMetricSnapshot.session_id == gs.id, BusinessMetricSnapshot.turn_number >= 1)
        .order_by(BusinessMetricSnapshot.turn_number.desc())
        .limit(1)
    )

    fulfilment_rate = Decimal(str(extra.get("fulfilment_rate", "0.00")))
    satisfaction = Decimal(str(extra.get("customer_satisfaction", "0.00")))

    unmet: list[str] = []
    evidence: dict[str, Any] = {
        "decisions_count": decisions_count,
        "campaigns_launched": campaigns_count,
        "crises_responded": crises_responded,
        "reflections_count": reflections_count,
        "evaluations_count": evaluations_count,
        "cash_balance": str(state.cash_balance),
        "active_customers": state.active_customers,
        "total_orders": state.total_orders,
        "fulfilment_rate": str(fulfilment_rate),
        "customer_satisfaction": str(satisfaction),
    }

    if mission.code == "M1_LAUNCH_FOUNDATIONS":
        target_fulfilment = Decimal(str(objectives.get("target_fulfilment_rate", 90)))
        if decisions_count < 1:
            unmet.append("Submit at least 1 business decision in the session.")
        if state.cash_balance <= Decimal("0.00"):
            unmet.append("Maintain a positive cash balance (> ₹0.00).")
        if fulfilment_rate < target_fulfilment:
            unmet.append(f"Achieve fulfilment rate >= {target_fulfilment}% (current: {fulfilment_rate}%).")

    elif mission.code == "M2_MARKETING_ARENA":
        target_customers = int(objectives.get("target_active_customers", 300))
        if campaigns_count < 1:
            unmet.append("Launch at least 1 Marketing Arena campaign.")
        if state.active_customers < target_customers:
            unmet.append(f"Reach at least {target_customers} active customers (current: {state.active_customers}).")

    elif mission.code == "M3_SCALE_OPERATIONS":
        target_orders = int(objectives.get("target_orders_fulfilled", 500))
        target_sat = Decimal(str(objectives.get("target_satisfaction", 80)))
        if decisions_count + crises_responded < 2:
            unmet.append("Complete at least 2 operational decisions or crisis responses.")
        if state.total_orders < target_orders:
            unmet.append(f"Reach at least {target_orders} cumulative fulfilled orders (current: {state.total_orders}).")
        if satisfaction < target_sat:
            unmet.append(f"Achieve customer satisfaction >= {target_sat} (current: {satisfaction}).")

    elif mission.code == "M4_PROFITABLE_GROWTH":
        if reflections_count + evaluations_count < 1:
            unmet.append("Submit at least 1 learner reflection or learning evaluation.")
        latest_profit = latest_snap.net_profit if latest_snap is not None else Decimal("-1.00")
        evidence["latest_turn_net_profit"] = str(latest_profit)
        if latest_profit <= Decimal("0.00"):
            unmet.append(f"Achieve positive turn net profit (> ₹0.00; latest: ₹{latest_profit}).")

    else:
        if decisions_count < 1:
            unmet.append("Submit at least 1 business decision.")
        if state.cash_balance <= Decimal("0.00"):
            unmet.append("Maintain a positive cash balance.")

    return len(unmet) == 0, evidence, unmet


def complete_mission(
    db: Session,
    user: User,
    session_id: uuid.UUID,
    mission_id: uuid.UUID,
) -> MissionCompletionResponse:
    """Verify objective completion evidence, mark mission completed, and unlock the next mission."""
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

    ok, evidence, unmet = _evaluate_mission_objectives(db, gs, mission, state)
    if not ok:
        raise BadRequestError(
            "Mission completion objectives are not yet satisfied.",
            code="mission_objectives_incomplete",
            details={"unmet_objectives": unmet, "observed_evidence": evidence},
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
        next_item = _to_item(next_progress, next_mission)

    db.commit()
    db.refresh(progress)
    logger.info("Completed mission=%s session_id=%s user_id=%s", mission.code, gs.id, user.id)
    return MissionCompletionResponse(
        completed_mission=_to_item(progress, mission),
        next_mission=next_item,
    )
