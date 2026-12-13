"""Database-backed Boardroom Crisis detection, reporting, and response service."""

from __future__ import annotations

import logging
import uuid
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import (
    AuthorizationError,
    BadRequestError,
    ConflictError,
    NotFoundError,
)
from app.models.crisis import (
    BoardroomReport,
    CrisisEvent,
    CrisisResponse,
    CrisisResponseOption,
    StakeholderReport,
    StudentDecision,
)
from app.models.marketing import CampaignExecutionResult
from app.models.scenario import Scenario
from app.models.session import BusinessMetricSnapshot, BusinessState, GameSession
from app.models.user import User
from app.schemas.crisis import (
    BoardroomReportResponse,
    CrisisDetailResponse,
    CrisisDetectionResponse,
    CrisisEventSummaryResponse,
    CrisisResponseExecutionResponse,
    CrisisResponseOptionResponse,
    CrisisResponseRecord,
    CrisisStatusResponse,
    StakeholderPerspectiveResponse,
    SubmitCrisisResponseRequest,
)
from app.schemas.session import BusinessStateResponse
from app.simulator.crisis_engine import (
    CrisisEvaluationSnapshot,
    apply_crisis_response_effects,
    build_stakeholder_perspectives,
    detect_eligible_crises,
)

logger = logging.getLogger(__name__)


def _get_owned_session(db: Session, session_id: uuid.UUID, user_id: uuid.UUID) -> GameSession:
    gs = db.get(GameSession, session_id)
    if gs is None:
        raise NotFoundError("Game session not found.")
    if gs.user_id != user_id:
        raise AuthorizationError("You do not have permission to access this game session.")
    return gs


def _get_owned_crisis(db: Session, crisis_id: uuid.UUID, user_id: uuid.UUID) -> CrisisEvent:
    crisis = db.get(CrisisEvent, crisis_id)
    if crisis is None:
        raise NotFoundError("Crisis event not found.")
    gs = db.get(GameSession, crisis.session_id)
    owner_id = crisis.user_id or (gs.user_id if gs else None)
    if owner_id != user_id:
        raise AuthorizationError("You do not have permission to access this crisis event.")
    return crisis


def _build_evaluation_snapshot(
    db: Session,
    gs: GameSession,
    scenario: Scenario,
    state: BusinessState,
) -> CrisisEvaluationSnapshot:
    extra = state.extra_metrics or {}
    latest_campaign = db.scalar(
        select(CampaignExecutionResult)
        .where(CampaignExecutionResult.session_id == gs.id)
        .order_by(CampaignExecutionResult.created_at.desc())
        .limit(1)
    )
    return CrisisEvaluationSnapshot(
        turn_number=gs.current_turn,
        initial_capital=scenario.initial_capital,
        cash_balance=state.cash_balance,
        cumulative_revenue=state.cumulative_revenue,
        cumulative_expenses=state.cumulative_expenses,
        monthly_burn_rate=state.monthly_burn_rate,
        active_customers=state.active_customers,
        total_orders=state.total_orders,
        customer_acquisition_cost=state.customer_acquisition_cost,
        customer_retention_rate=state.customer_retention_rate,
        brand_reputation=state.brand_reputation,
        market_share=state.market_share,
        delivery_capacity=int(extra.get("delivery_capacity", state.operational_capacity)),
        team_capacity=int(extra.get("team_capacity", state.operational_capacity)),
        team_morale=state.team_morale,
        customer_satisfaction=Decimal(str(extra.get("customer_satisfaction", "72.00"))),
        tech_efficiency_score=Decimal(str(extra.get("tech_efficiency_score", "50.00"))),
        demand_orders=int(extra.get("demand_orders", 0)),
        orders_fulfilled=int(extra.get("orders_fulfilled", 0)),
        unfulfilled_orders=int(extra.get("unfulfilled_orders", 0)),
        fulfilment_rate=Decimal(str(extra.get("fulfilment_rate", "100.00"))),
        delivery_performance=Decimal(str(extra.get("delivery_performance", "100.00"))),
        team_utilization=Decimal(str(extra.get("team_utilization", "0.00"))),
        latest_marketing_spend=Decimal(str(extra.get("marketing_spend", "0.00"))),
        latest_campaign_roi=latest_campaign.marketing_roi if latest_campaign else None,
        latest_campaign_cac=latest_campaign.blended_cac if latest_campaign else None,
    )


def detect_crises_for_session(
    db: Session,
    user: User,
    session_id: uuid.UUID,
) -> CrisisDetectionResponse:
    """Deterministically detect eligible crises from persisted business performance and persist reports."""
    gs = _get_owned_session(db, session_id, user.id)
    scenario = db.get(Scenario, gs.scenario_id)
    state = db.scalar(
        select(BusinessState)
        .where(BusinessState.session_id == gs.id)
        .with_for_update()
    )
    if scenario is None or state is None:
        raise NotFoundError("Session scenario or business state not found.")

    snap = _build_evaluation_snapshot(db, gs, scenario, state)
    eligible = detect_eligible_crises(snap)

    # Prevent duplicate active/escalated crises for the same crisis_code in this session
    existing_open = db.scalars(
        select(CrisisEvent).where(
            CrisisEvent.session_id == gs.id,
            CrisisEvent.status.in_(["active", "escalated"]),
        )
    ).all()
    open_codes = {c.crisis_code for c in existing_open}

    recent_decisions = db.scalars(
        select(StudentDecision)
        .where(StudentDecision.session_id == gs.id)
        .order_by(StudentDecision.created_at.desc())
        .limit(5)
    ).all()
    contributing_ids = [str(d.id) for d in recent_decisions]
    contributing_summaries = [
        {
            "decision_id": str(d.id),
            "turn_number": d.turn_number,
            "decision_type": d.decision_type,
            "summary": d.summary,
            "financial_impact": str(d.financial_impact),
        }
        for d in recent_decisions
    ]

    newly_created: list[CrisisEvent] = []
    for spec in eligible:
        if spec.crisis_code in open_codes:
            continue

        crisis = CrisisEvent(
            session_id=gs.id,
            user_id=user.id,
            mission_id=gs.current_mission_id,
            crisis_code=spec.crisis_code,
            category=spec.category,
            title=spec.title,
            description=spec.description,
            severity=spec.severity,
            triggered_turn=gs.current_turn,
            status="active",
            trigger_metrics=spec.trigger_metrics,
            contributing_decision_ids=contributing_ids,
            impact_summary=spec.department_impact,
        )
        db.add(crisis)
        db.flush()

        # Persist Boardroom Report
        report = BoardroomReport(
            crisis_event_id=crisis.id,
            session_id=gs.id,
            user_id=user.id,
            turn_number=gs.current_turn,
            headline=f"Boardroom Alert: {spec.title}",
            crisis_summary=spec.description,
            triggering_conditions=spec.trigger_metrics,
            financial_metrics={
                "cash_balance": str(snap.cash_balance),
                "initial_capital": str(snap.initial_capital),
                "cumulative_revenue": str(snap.cumulative_revenue),
                "cumulative_expenses": str(snap.cumulative_expenses),
                "monthly_burn_rate": str(snap.monthly_burn_rate),
                "latest_marketing_spend": str(snap.latest_marketing_spend),
            },
            operational_metrics={
                "delivery_capacity": snap.delivery_capacity,
                "team_capacity": snap.team_capacity,
                "demand_orders": snap.demand_orders,
                "orders_fulfilled": snap.orders_fulfilled,
                "unfulfilled_orders": snap.unfulfilled_orders,
                "fulfilment_rate": str(snap.fulfilment_rate),
                "delivery_performance": str(snap.delivery_performance),
                "team_utilization": str(snap.team_utilization),
                "tech_efficiency_score": str(snap.tech_efficiency_score),
            },
            customer_impact={
                "active_customers": snap.active_customers,
                "customer_satisfaction": str(snap.customer_satisfaction),
                "customer_retention_rate": str(snap.customer_retention_rate),
                "brand_reputation": str(snap.brand_reputation),
            },
            department_impact=spec.department_impact,
            contributing_decisions=contributing_summaries,
            business_risks=spec.business_risks,
        )
        db.add(report)

        # Persist 5 structured stakeholder perspectives (CFO, COO, CMO, HR, Tech)
        for p in build_stakeholder_perspectives(spec, snap):
            db.add(
                StakeholderReport(
                    session_id=gs.id,
                    crisis_event_id=crisis.id,
                    turn_number=gs.current_turn,
                    stakeholder_role=p.role,
                    stakeholder_name=p.name,
                    title=p.title,
                    content=p.content,
                    sentiment=p.sentiment,
                )
            )

        # Persist crisis-specific response options
        for opt in spec.options:
            db.add(
                CrisisResponseOption(
                    crisis_event_id=crisis.id,
                    option_code=opt.option_code,
                    title=opt.title,
                    description=opt.description,
                    strategy_type=opt.strategy_type,
                    estimated_cost=opt.estimated_cost,
                    expected_effects=opt.effects,
                    risk_level=opt.risk_level,
                    resolution_outcome=opt.resolution_outcome,
                )
            )

        newly_created.append(crisis)
        open_codes.add(spec.crisis_code)

    if newly_created:
        db.commit()
        for c in newly_created:
            db.refresh(c)
        logger.info("Detected %d new crisis event(s) for session_id=%s", len(newly_created), gs.id)

    all_active = db.scalars(
        select(CrisisEvent)
        .where(
            CrisisEvent.session_id == gs.id,
            CrisisEvent.status.in_(["active", "escalated"]),
        )
        .order_by(CrisisEvent.created_at.desc())
    ).all()

    return CrisisDetectionResponse(
        session_id=gs.id,
        evaluated_turn=gs.current_turn,
        newly_triggered_count=len(newly_created),
        active_crises_count=len(all_active),
        newly_triggered=[CrisisEventSummaryResponse.model_validate(c) for c in newly_created],
        active_crises=[CrisisEventSummaryResponse.model_validate(c) for c in all_active],
    )


def list_active_crises(db: Session, user: User, session_id: uuid.UUID) -> list[CrisisEventSummaryResponse]:
    """List currently active or escalated crises for an owned session."""
    gs = _get_owned_session(db, session_id, user.id)
    rows = db.scalars(
        select(CrisisEvent)
        .where(
            CrisisEvent.session_id == gs.id,
            CrisisEvent.status.in_(["active", "escalated"]),
        )
        .order_by(CrisisEvent.created_at.desc())
    ).all()
    return [CrisisEventSummaryResponse.model_validate(r) for r in rows]


def list_crisis_history(db: Session, user: User, session_id: uuid.UUID) -> list[CrisisEventSummaryResponse]:
    """List all crises (active, mitigated, resolved, escalated) for an owned session."""
    gs = _get_owned_session(db, session_id, user.id)
    rows = db.scalars(
        select(CrisisEvent)
        .where(CrisisEvent.session_id == gs.id)
        .order_by(CrisisEvent.triggered_turn.asc(), CrisisEvent.created_at.asc())
    ).all()
    return [CrisisEventSummaryResponse.model_validate(r) for r in rows]


def get_boardroom_report(db: Session, user: User, crisis_id: uuid.UUID) -> BoardroomReportResponse:
    """Retrieve the persisted Boardroom Report and available response options for an owned crisis."""
    crisis = _get_owned_crisis(db, crisis_id, user.id)
    report = db.scalar(select(BoardroomReport).where(BoardroomReport.crisis_event_id == crisis.id))
    if report is None:
        raise NotFoundError("Boardroom report not found for this crisis.")
    options = db.scalars(
        select(CrisisResponseOption)
        .where(CrisisResponseOption.crisis_event_id == crisis.id)
        .order_by(CrisisResponseOption.estimated_cost.desc())
    ).all()
    return BoardroomReportResponse(
        id=report.id,
        crisis_event_id=report.crisis_event_id,
        session_id=report.session_id,
        turn_number=report.turn_number,
        headline=report.headline,
        crisis_summary=report.crisis_summary,
        triggering_conditions=report.triggering_conditions,
        financial_metrics=report.financial_metrics,
        operational_metrics=report.operational_metrics,
        customer_impact=report.customer_impact,
        department_impact=report.department_impact,
        contributing_decisions=report.contributing_decisions,
        business_risks=report.business_risks,
        response_options=[CrisisResponseOptionResponse.model_validate(o) for o in options],
        created_at=report.created_at,
    )


def get_stakeholder_perspectives(
    db: Session,
    user: User,
    crisis_id: uuid.UUID,
) -> list[StakeholderPerspectiveResponse]:
    """Retrieve all 5 structured stakeholder perspectives for an owned crisis."""
    crisis = _get_owned_crisis(db, crisis_id, user.id)
    rows = db.scalars(
        select(StakeholderReport)
        .where(StakeholderReport.crisis_event_id == crisis.id)
        .order_by(StakeholderReport.stakeholder_role.asc())
    ).all()
    return [StakeholderPerspectiveResponse.model_validate(r) for r in rows]


def get_response_options(
    db: Session,
    user: User,
    crisis_id: uuid.UUID,
) -> list[CrisisResponseOptionResponse]:
    """Retrieve available crisis-specific response options for an owned crisis."""
    crisis = _get_owned_crisis(db, crisis_id, user.id)
    rows = db.scalars(
        select(CrisisResponseOption)
        .where(CrisisResponseOption.crisis_event_id == crisis.id)
        .order_by(CrisisResponseOption.estimated_cost.desc())
    ).all()
    return [CrisisResponseOptionResponse.model_validate(r) for r in rows]


def get_crisis_detail(db: Session, user: User, crisis_id: uuid.UUID) -> CrisisDetailResponse:
    """Retrieve complete crisis details, report, stakeholder perspectives, options, and response."""
    crisis = _get_owned_crisis(db, crisis_id, user.id)
    report = db.scalar(select(BoardroomReport).where(BoardroomReport.crisis_event_id == crisis.id))
    perspectives = get_stakeholder_perspectives(db, user, crisis_id)
    options = get_response_options(db, user, crisis_id)
    response = db.scalar(select(CrisisResponse).where(CrisisResponse.crisis_event_id == crisis.id))

    report_dto = (
        BoardroomReportResponse(
            id=report.id,
            crisis_event_id=report.crisis_event_id,
            session_id=report.session_id,
            turn_number=report.turn_number,
            headline=report.headline,
            crisis_summary=report.crisis_summary,
            triggering_conditions=report.triggering_conditions,
            financial_metrics=report.financial_metrics,
            operational_metrics=report.operational_metrics,
            customer_impact=report.customer_impact,
            department_impact=report.department_impact,
            contributing_decisions=report.contributing_decisions,
            business_risks=report.business_risks,
            response_options=options,
            created_at=report.created_at,
        )
        if report
        else None
    )

    return CrisisDetailResponse(
        **CrisisEventSummaryResponse.model_validate(crisis).model_dump(),
        boardroom_report=report_dto,
        stakeholder_perspectives=perspectives,
        response_options=options,
        crisis_response=CrisisResponseRecord.model_validate(response) if response else None,
    )


def submit_crisis_response(
    db: Session,
    user: User,
    crisis_id: uuid.UUID,
    payload: SubmitCrisisResponseRequest,
    *,
    header_idempotency_key: str | None = None,
) -> CrisisResponseExecutionResponse:
    """Submit a learner's crisis response atomically with idempotency and deterministic consequences."""
    crisis = db.scalar(
        select(CrisisEvent).where(CrisisEvent.id == crisis_id).with_for_update()
    )
    if crisis is None:
        raise NotFoundError("Crisis event not found.")
    gs = db.scalar(
        select(GameSession).where(GameSession.id == crisis.session_id).with_for_update()
    )
    if gs is None:
        raise NotFoundError("Game session not found.")
    if gs.user_id != user.id:
        raise AuthorizationError("You do not have permission to access this crisis event.")

    effective_key = (payload.idempotency_key or header_idempotency_key or "").strip() or None
    if effective_key is not None:
        dup = db.scalar(
            select(CrisisResponse).where(
                CrisisResponse.session_id == gs.id,
                CrisisResponse.idempotency_key == effective_key,
            )
        )
        if dup is not None:
            raise ConflictError("This crisis response has already been processed (duplicate idempotency key).")

    existing_resp = db.scalar(select(CrisisResponse).where(CrisisResponse.crisis_event_id == crisis.id))
    if existing_resp is not None or crisis.status in ("resolved", "mitigated"):
        raise ConflictError(f"Crisis has already been responded to (status: '{crisis.status}').")

    if gs.status != "in_progress":
        raise BadRequestError(
            f"Cannot respond to a crisis in a session with status '{gs.status}'.",
            code="session_not_active",
        )

    option = db.scalar(
        select(CrisisResponseOption).where(
            CrisisResponseOption.crisis_event_id == crisis.id,
            CrisisResponseOption.option_code == payload.option_code.strip(),
        )
    )
    if option is None:
        raise BadRequestError(
            f"Invalid response option '{payload.option_code}' for this crisis.",
            code="invalid_crisis_option",
        )

    scenario = db.get(Scenario, gs.scenario_id)
    state = db.scalar(
        select(BusinessState)
        .where(BusinessState.session_id == gs.id)
        .with_for_update()
    )
    if scenario is None or state is None:
        raise NotFoundError("Session scenario or business state not found.")

    snap = _build_evaluation_snapshot(db, gs, scenario, state)
    state_before = {
        "cash_balance": str(snap.cash_balance),
        "delivery_capacity": snap.delivery_capacity,
        "team_capacity": snap.team_capacity,
        "customer_satisfaction": str(snap.customer_satisfaction),
        "customer_retention_rate": str(snap.customer_retention_rate),
        "brand_reputation": str(snap.brand_reputation),
        "team_morale": str(snap.team_morale),
        "tech_efficiency_score": str(snap.tech_efficiency_score),
    }

    new_vals, consequences = apply_crisis_response_effects(
        snap=snap,
        estimated_cost=option.estimated_cost,
        effects=option.expected_effects,
    )

    # Atomically apply consequences to BusinessState
    extra = dict(state.extra_metrics or {})
    extra["delivery_capacity"] = new_vals["delivery_capacity"]
    extra["team_capacity"] = new_vals["team_capacity"]
    extra["customer_satisfaction"] = str(new_vals["customer_satisfaction"])
    extra["tech_efficiency_score"] = str(new_vals["tech_efficiency_score"])

    state.cash_balance = new_vals["cash_balance"]
    state.cumulative_expenses = new_vals["cumulative_expenses"]
    state.operational_capacity = new_vals["delivery_capacity"]
    state.customer_retention_rate = new_vals["customer_retention_rate"]
    state.brand_reputation = new_vals["brand_reputation"]
    state.team_morale = new_vals["team_morale"]
    state.extra_metrics = extra

    state_after = {
        "cash_balance": str(new_vals["cash_balance"]),
        "delivery_capacity": new_vals["delivery_capacity"],
        "team_capacity": new_vals["team_capacity"],
        "customer_satisfaction": str(new_vals["customer_satisfaction"]),
        "customer_retention_rate": str(new_vals["customer_retention_rate"]),
        "brand_reputation": str(new_vals["brand_reputation"]),
        "team_morale": str(new_vals["team_morale"]),
        "tech_efficiency_score": str(new_vals["tech_efficiency_score"]),
    }

    # Record StudentDecision linked to this crisis
    net_cash_delta = Decimal(str(consequences["net_cash_delta"]))
    decision = StudentDecision(
        session_id=gs.id,
        user_id=user.id,
        mission_id=gs.current_mission_id,
        crisis_event_id=crisis.id,
        turn_number=gs.current_turn,
        idempotency_key=f"crisis:{effective_key}" if effective_key else f"crisis:{crisis.id}",
        decision_type="crisis_response",
        summary=f"Crisis response ({option.option_code}): {option.title}",
        rationale=payload.reasoning.strip(),
        financial_impact=net_cash_delta,
        decision_payload={
            "crisis_id": str(crisis.id),
            "crisis_code": crisis.crisis_code,
            "option_code": option.option_code,
            "strategy_type": option.strategy_type,
        },
        outcome_payload={
            "outcome_status": option.resolution_outcome,
            "state_before": state_before,
            "state_after": state_after,
            "consequences": consequences,
        },
    )
    db.add(decision)
    db.flush()

    # Update latest snapshot's cash/metrics or create snapshot if none exists for current turn
    latest_snap = db.scalar(
        select(BusinessMetricSnapshot)
        .where(BusinessMetricSnapshot.session_id == gs.id)
        .order_by(BusinessMetricSnapshot.turn_number.desc())
        .limit(1)
    )
    if latest_snap is not None:
        latest_snap.cash_balance = new_vals["cash_balance"]
        latest_snap.customer_retention_rate = new_vals["customer_retention_rate"]
        latest_snap.brand_reputation = new_vals["brand_reputation"]
        latest_snap.metrics_payload = {**(latest_snap.metrics_payload or {}), **extra, "last_crisis_response": option.option_code}

    # Update CrisisEvent status and persist CrisisResponse
    crisis.status = option.resolution_outcome
    if option.resolution_outcome in ("resolved", "mitigated"):
        crisis.resolved_turn = gs.current_turn

    crisis_resp = CrisisResponse(
        crisis_event_id=crisis.id,
        response_option_id=option.id,
        session_id=gs.id,
        user_id=user.id,
        decision_id=decision.id,
        idempotency_key=effective_key,
        executed_turn=gs.current_turn,
        reasoning=payload.reasoning.strip(),
        cost_incurred=option.estimated_cost,
        outcome_status=option.resolution_outcome,
        state_before=state_before,
        state_after=state_after,
        consequences_json=consequences,
    )
    db.add(crisis_resp)

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError("Duplicate crisis response rejected by database constraint.") from exc

    db.refresh(crisis)
    db.refresh(crisis_resp)
    db.refresh(state)
    logger.info(
        "Processed crisis response crisis_id=%s option=%s outcome=%s",
        crisis.id,
        option.option_code,
        option.resolution_outcome,
    )
    return CrisisResponseExecutionResponse(
        crisis=CrisisEventSummaryResponse.model_validate(crisis),
        response=CrisisResponseRecord.model_validate(crisis_resp),
        business_state=BusinessStateResponse.model_validate(state),
    )


def get_crisis_consequences(db: Session, user: User, crisis_id: uuid.UUID) -> CrisisResponseRecord:
    """Retrieve persisted response consequences for an owned crisis."""
    crisis = _get_owned_crisis(db, crisis_id, user.id)
    resp = db.scalar(select(CrisisResponse).where(CrisisResponse.crisis_event_id == crisis.id))
    if resp is None:
        raise BadRequestError(
            "No response has been submitted for this crisis yet.",
            code="crisis_not_responded",
        )
    return CrisisResponseRecord.model_validate(resp)


def get_crisis_status(db: Session, user: User, crisis_id: uuid.UUID) -> CrisisStatusResponse:
    """Retrieve crisis resolution status summary for an owned crisis."""
    crisis = _get_owned_crisis(db, crisis_id, user.id)
    resp = db.scalar(select(CrisisResponse).where(CrisisResponse.crisis_event_id == crisis.id))
    return CrisisStatusResponse(
        crisis_id=crisis.id,
        crisis_code=crisis.crisis_code,
        category=crisis.category,
        severity=crisis.severity,
        status=crisis.status,
        triggered_turn=crisis.triggered_turn,
        resolved_turn=crisis.resolved_turn,
        has_response=resp is not None,
        outcome_status=resp.outcome_status if resp else None,
    )
