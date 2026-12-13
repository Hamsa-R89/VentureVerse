"""Game session lifecycle and deterministic decision processing service."""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import AuthorizationError, BadRequestError, ConflictError, NotFoundError
from app.models.crisis import StudentDecision
from app.models.learning import SessionResult
from app.models.scenario import Mission, Scenario
from app.models.session import BusinessMetricSnapshot, BusinessState, GameSession
from app.models.user import LearnerProfile, User
from app.schemas.session import (
    BusinessStateResponse,
    CompleteSessionResponse,
    DecisionExecutionResponse,
    DecisionSubmissionRequest,
    GameSessionDetailResponse,
    GameSessionSummaryResponse,
    MetricSnapshotResponse,
    SessionResultResponse,
    StudentDecisionResponse,
)
from app.simulator import SimulationConfig, SimulationState, TurnDecisionInput, simulate_turn

logger = logging.getLogger(__name__)
TWO_DP = Decimal("0.01")


def _q(val: Decimal) -> Decimal:
    return val.quantize(TWO_DP, rounding=ROUND_HALF_UP)


def _get_owned_session(db: Session, session_id: uuid.UUID, user_id: uuid.UUID) -> GameSession:
    game_session = db.get(GameSession, session_id)
    if game_session is None:
        raise NotFoundError("Game session not found.")
    if game_session.user_id != user_id:
        raise AuthorizationError("You do not have permission to access this game session.")
    return game_session


def _to_session_summary(db: Session, game_session: GameSession) -> GameSessionSummaryResponse:
    scenario = db.get(Scenario, game_session.scenario_id)
    cfg = (scenario.initial_state_config or {}) if scenario else {}
    return GameSessionSummaryResponse(
        id=game_session.id,
        user_id=game_session.user_id,
        scenario_id=game_session.scenario_id,
        scenario_slug=scenario.slug if scenario else None,
        startup_id=game_session.startup_id,
        startup_name=scenario.title if scenario else None,
        industry_code=str(cfg.get("industry_code", "foodtech")),
        session_number=game_session.session_number,
        status=game_session.status,
        current_turn=game_session.current_turn,
        started_at=game_session.started_at,
        completed_at=game_session.completed_at,
        created_at=game_session.created_at,
        updated_at=game_session.updated_at,
    )


def _create_session_for_scenario(db: Session, user: User, scenario: Scenario) -> GameSessionDetailResponse:
    """Create a fresh GameSession, initial BusinessState, and turn-0 snapshot atomically."""
    max_num = db.scalar(
        select(func.coalesce(func.max(GameSession.session_number), 0)).where(
            GameSession.user_id == user.id,
            GameSession.scenario_id == scenario.id,
        )
    )
    next_session_number = int(max_num or 0) + 1

    first_mission = db.scalar(
        select(Mission)
        .where(Mission.scenario_id == scenario.id)
        .order_by(Mission.sequence_order)
        .limit(1)
    )

    cfg = scenario.initial_state_config or {}
    initial_customers = int(cfg.get("initial_active_customers", 150))
    initial_delivery_cap = int(cfg.get("initial_delivery_capacity", 350))
    initial_team_cap = int(cfg.get("initial_team_capacity", 400))
    initial_aov = Decimal(str(cfg.get("default_average_order_value", "320.00")))
    initial_retention = Decimal(str(cfg.get("initial_customer_retention_rate", "68.00")))
    initial_reputation = Decimal(str(cfg.get("initial_brand_reputation", "55.00")))
    initial_morale = Decimal(str(cfg.get("initial_team_morale", "75.00")))
    initial_satisfaction = Decimal(str(cfg.get("initial_customer_satisfaction", "72.00")))
    initial_tech_score = Decimal(str(cfg.get("initial_tech_efficiency_score", "50.00")))

    initial_extra_metrics = {
        "industry_code": str(cfg.get("industry_code", "foodtech")),
        "revenue_model": str(cfg.get("revenue_model", "commission_delivery")),
        "marketing_spend": "0.00",
        "marketing_roi": "0.00",
        "acquired_customers": 0,
        "retained_customers": initial_customers,
        "demand_orders": 0,
        "orders_fulfilled": 0,
        "unfulfilled_orders": 0,
        "delivery_capacity": initial_delivery_cap,
        "team_capacity": initial_team_cap,
        "fulfilment_rate": "100.00",
        "delivery_utilization": "0.00",
        "team_utilization": "0.00",
        "delivery_performance": "100.00",
        "customer_satisfaction": str(initial_satisfaction),
        "tech_efficiency_score": str(initial_tech_score),
        "fixed_expenses": str(cfg.get("base_fixed_overhead", "65000.00")),
        "variable_expenses": "0.00",
        "operating_expenses": "0.00",
        "discretionary_spend": "0.00",
        "variable_cost_per_order": str(cfg.get("base_variable_delivery_cost", "38.00")),
    }

    game_session = GameSession(
        user_id=user.id,
        scenario_id=scenario.id,
        current_mission_id=first_mission.id if first_mission else None,
        session_number=next_session_number,
        status="in_progress",
        current_turn=1,
        settings_snapshot=dict(cfg),
    )
    db.add(game_session)
    db.flush()

    business_state = BusinessState(
        session_id=game_session.id,
        turn_number=1,
        cash_balance=scenario.initial_capital,
        cumulative_revenue=Decimal("0.00"),
        cumulative_expenses=Decimal("0.00"),
        monthly_burn_rate=Decimal("0.00"),
        active_customers=initial_customers,
        total_orders=0,
        average_order_value=initial_aov,
        customer_acquisition_cost=Decimal("0.00"),
        customer_retention_rate=initial_retention,
        brand_reputation=initial_reputation,
        market_share=Decimal("0.00"),
        operational_capacity=initial_delivery_cap,
        team_morale=initial_morale,
        extra_metrics=initial_extra_metrics,
    )
    baseline_snapshot = BusinessMetricSnapshot(
        session_id=game_session.id,
        turn_number=0,
        cash_balance=scenario.initial_capital,
        period_revenue=Decimal("0.00"),
        period_expenses=Decimal("0.00"),
        net_profit=Decimal("0.00"),
        active_customers=initial_customers,
        orders_fulfilled=0,
        customer_acquisition_cost=Decimal("0.00"),
        customer_retention_rate=initial_retention,
        brand_reputation=initial_reputation,
        market_share=Decimal("0.00"),
        metrics_payload=initial_extra_metrics,
    )
    db.add_all([business_state, baseline_snapshot])
    db.commit()
    db.refresh(game_session)
    db.refresh(business_state)

    from app.services import mission_service

    mission_service.ensure_session_missions_initialized(db, game_session)

    logger.info(
        "Created game_session_id=%s user_id=%s scenario=%s session_number=%s",
        game_session.id,
        user.id,
        scenario.slug,
        next_session_number,
    )
    return GameSessionDetailResponse(
        **_to_session_summary(db, game_session).model_dump(),
        business_state=BusinessStateResponse.model_validate(business_state),
    )


def create_game_session(db: Session, user: User, scenario_slug: str) -> GameSessionDetailResponse:
    """Start a new game session for an active scenario."""
    scenario = db.scalar(select(Scenario).where(Scenario.slug == scenario_slug, Scenario.is_active.is_(True)))
    if scenario is None:
        raise NotFoundError(f"Scenario '{scenario_slug}' was not found.")
    return _create_session_for_scenario(db, user, scenario)


def list_user_sessions(db: Session, user: User) -> list[GameSessionSummaryResponse]:
    """List all game sessions belonging to the authenticated learner."""
    sessions = db.scalars(
        select(GameSession)
        .where(GameSession.user_id == user.id)
        .order_by(GameSession.created_at.desc())
    ).all()
    return [_to_session_summary(db, gs) for gs in sessions]


def get_session_detail(db: Session, user: User, session_id: uuid.UUID) -> GameSessionDetailResponse:
    """Retrieve a single owned game session with its current business state."""
    game_session = _get_owned_session(db, session_id, user.id)
    state = db.scalar(select(BusinessState).where(BusinessState.session_id == game_session.id))
    return GameSessionDetailResponse(
        **_to_session_summary(db, game_session).model_dump(),
        business_state=BusinessStateResponse.model_validate(state) if state else None,
    )


def get_session_state(db: Session, user: User, session_id: uuid.UUID) -> BusinessStateResponse:
    """Retrieve the current persisted business state for an owned session."""
    game_session = _get_owned_session(db, session_id, user.id)
    state = db.scalar(select(BusinessState).where(BusinessState.session_id == game_session.id))
    if state is None:
        raise NotFoundError("Business state not found for this session.")
    return BusinessStateResponse.model_validate(state)


def resume_session(db: Session, user: User, session_id: uuid.UUID) -> GameSessionDetailResponse:
    """Resume an in-progress or paused session owned by the learner."""
    game_session = _get_owned_session(db, session_id, user.id)
    if game_session.status not in ("in_progress", "paused"):
        raise BadRequestError(
            f"Cannot resume a session with status '{game_session.status}'. Use replay to start a new run.",
            code="session_not_resumable",
        )
    if game_session.status == "paused":
        game_session.status = "in_progress"
        db.commit()
        db.refresh(game_session)
    return get_session_detail(db, user, session_id)


def replay_session(db: Session, user: User, session_id: uuid.UUID) -> GameSessionDetailResponse:
    """Create an independent new session for the same scenario as an existing owned session."""
    existing = _get_owned_session(db, session_id, user.id)
    scenario = db.get(Scenario, existing.scenario_id)
    if scenario is None:
        raise NotFoundError("Associated scenario not found.")
    return _create_session_for_scenario(db, user, scenario)


def complete_session(db: Session, user: User, session_id: uuid.UUID) -> CompleteSessionResponse:
    """Complete an owned session and persist its deterministic SessionResult."""
    game_session = _get_owned_session(db, session_id, user.id)
    existing_result = db.scalar(select(SessionResult).where(SessionResult.session_id == game_session.id))
    if game_session.status == "completed" and existing_result is not None:
        return CompleteSessionResponse(
            session=_to_session_summary(db, game_session),
            result=SessionResultResponse.model_validate(existing_result),
        )

    scenario = db.get(Scenario, game_session.scenario_id)
    state = db.scalar(select(BusinessState).where(BusinessState.session_id == game_session.id))
    if scenario is None or state is None:
        raise NotFoundError("Session state or scenario not found.")

    total_profit = _q(state.cumulative_revenue - state.cumulative_expenses)
    cash_ratio = state.cash_balance / scenario.initial_capital if scenario.initial_capital > 0 else Decimal("0")
    financial_score = _q(min(Decimal("100.00"), max(Decimal("0.00"), cash_ratio * Decimal("70.00"))))
    marketing_score = _q(min(Decimal("100.00"), max(Decimal("0.00"), state.brand_reputation)))
    satisfaction = Decimal(str((state.extra_metrics or {}).get("customer_satisfaction", "70.00")))
    ops_score = _q(min(Decimal("100.00"), max(Decimal("0.00"), satisfaction)))
    learning_score = _q((financial_score + marketing_score + ops_score) / Decimal("3.00"))
    overall_score = _q(
        financial_score * Decimal("0.40")
        + marketing_score * Decimal("0.30")
        + ops_score * Decimal("0.30")
    )

    if state.cash_balance >= scenario.initial_capital and total_profit >= Decimal("0.00"):
        outcome_status = "thriving"
    elif state.cash_balance >= scenario.initial_capital * Decimal("0.50"):
        outcome_status = "sustainable"
    elif state.cash_balance > Decimal("0.00"):
        outcome_status = "struggling"
    else:
        outcome_status = "bankrupt"

    now = datetime.now(timezone.utc)
    game_session.status = "completed"
    game_session.completed_at = now

    result = SessionResult(
        session_id=game_session.id,
        user_id=user.id,
        scenario_id=scenario.id,
        final_cash_balance=state.cash_balance,
        total_revenue=state.cumulative_revenue,
        total_profit=total_profit,
        final_market_share=state.market_share,
        overall_score=overall_score,
        financial_score=financial_score,
        marketing_score=marketing_score,
        crisis_score=ops_score,
        learning_mastery_score=learning_score,
        outcome_status=outcome_status,
        executive_summary=(
            f"Completed {scenario.title} with ending cash ₹{state.cash_balance}, "
            f"total revenue ₹{state.cumulative_revenue}, and {state.total_orders} fulfilled orders."
        ),
        highlights_json={
            "final_turn": game_session.current_turn,
            "total_orders": state.total_orders,
            "active_customers": state.active_customers,
            "customer_satisfaction": str(satisfaction),
        },
    )
    db.add(result)

    profile = db.scalar(select(LearnerProfile).where(LearnerProfile.user_id == user.id))
    if profile is not None:
        profile.total_sessions_completed += 1
        if profile.highest_score is None or overall_score > profile.highest_score:
            profile.highest_score = overall_score

    db.commit()
    db.refresh(game_session)
    db.refresh(result)
    return CompleteSessionResponse(
        session=_to_session_summary(db, game_session),
        result=SessionResultResponse.model_validate(result),
    )


def submit_decision(
    db: Session,
    user: User,
    session_id: uuid.UUID,
    payload: DecisionSubmissionRequest,
    *,
    header_idempotency_key: str | None = None,
) -> DecisionExecutionResponse:
    """Validate, simulate, and atomically persist a learner decision, business state, and snapshot."""
    game_session = db.scalar(
        select(GameSession).where(GameSession.id == session_id).with_for_update()
    )
    if game_session is None:
        raise NotFoundError("Game session not found.")
    if game_session.user_id != user.id:
        raise AuthorizationError("You do not have permission to access this game session.")
    if game_session.status != "in_progress":
        raise BadRequestError(
            f"Cannot submit decisions for a session with status '{game_session.status}'.",
            code="session_not_active",
        )

    scenario = db.get(Scenario, game_session.scenario_id)
    state = db.scalar(
        select(BusinessState)
        .where(BusinessState.session_id == game_session.id)
        .with_for_update()
    )
    if scenario is None or state is None:
        raise NotFoundError("Session state or scenario not found.")

    if game_session.current_turn > scenario.total_turns:
        raise BadRequestError(
            f"Session has already reached the maximum of {scenario.total_turns} turns. Complete or replay the session.",
            code="session_turn_limit_reached",
        )

    effective_idempotency_key = (payload.idempotency_key or header_idempotency_key or "").strip() or None
    if effective_idempotency_key is not None:
        duplicate = db.scalar(
            select(StudentDecision).where(
                StudentDecision.session_id == game_session.id,
                StudentDecision.idempotency_key == effective_idempotency_key,
            )
        )
        if duplicate is not None:
            raise ConflictError(
                "This decision has already been processed for this session (duplicate idempotency key)."
            )

    extra = state.extra_metrics or {}
    sim_config = SimulationConfig.from_dict(game_session.settings_snapshot or scenario.initial_state_config)
    sim_state = SimulationState(
        turn_number=game_session.current_turn,
        cash_balance=state.cash_balance,
        cumulative_revenue=state.cumulative_revenue,
        cumulative_expenses=state.cumulative_expenses,
        active_customers=state.active_customers,
        total_orders=state.total_orders,
        average_order_value=state.average_order_value,
        customer_acquisition_cost=state.customer_acquisition_cost,
        customer_retention_rate=state.customer_retention_rate,
        brand_reputation=state.brand_reputation,
        market_share=state.market_share,
        delivery_capacity=int(extra.get("delivery_capacity", state.operational_capacity)),
        team_capacity=int(extra.get("team_capacity", state.operational_capacity)),
        team_morale=state.team_morale,
        customer_satisfaction=Decimal(str(extra.get("customer_satisfaction", "72.00"))),
        tech_efficiency_score=Decimal(str(extra.get("tech_efficiency_score", "50.00"))),
    )
    decision_input = TurnDecisionInput(
        marketing_spend=payload.marketing_spend,
        delivery_capacity_investment=payload.delivery_capacity_investment,
        team_investment=payload.team_investment,
        tech_investment=payload.tech_investment,
        price_per_order=payload.price_per_order,
        discount_percent=payload.discount_percent,
    )

    executed_turn = game_session.current_turn
    sim_result = simulate_turn(sim_state, decision_input, sim_config)
    extra_metrics = sim_result.to_extra_metrics()

    # Atomically update BusinessState, GameSession, StudentDecision, and BusinessMetricSnapshot
    state.turn_number = sim_result.new_turn_number
    state.cash_balance = sim_result.ending_cash
    state.cumulative_revenue = sim_result.cumulative_revenue
    state.cumulative_expenses = sim_result.cumulative_expenses
    state.monthly_burn_rate = sim_result.monthly_burn_rate
    state.active_customers = sim_result.new_active_customers
    state.total_orders = sim_result.total_orders
    state.average_order_value = sim_result.net_average_order_value
    state.customer_acquisition_cost = sim_result.effective_cac
    state.customer_retention_rate = sim_result.customer_retention_rate
    state.brand_reputation = sim_result.brand_reputation
    state.market_share = sim_result.market_share
    state.operational_capacity = sim_result.delivery_capacity
    state.team_morale = sim_result.team_morale
    state.extra_metrics = extra_metrics

    game_session.current_turn = sim_result.new_turn_number

    decision_record = StudentDecision(
        session_id=game_session.id,
        user_id=user.id,
        mission_id=game_session.current_mission_id,
        turn_number=executed_turn,
        idempotency_key=effective_idempotency_key,
        decision_type=payload.decision_type,
        summary=payload.summary,
        rationale=payload.rationale,
        financial_impact=sim_result.net_profit,
        decision_payload={
            "marketing_spend": str(payload.marketing_spend),
            "delivery_capacity_investment": str(payload.delivery_capacity_investment),
            "team_investment": str(payload.team_investment),
            "tech_investment": str(payload.tech_investment),
            "price_per_order": str(payload.price_per_order),
            "discount_percent": str(payload.discount_percent),
        },
        outcome_payload={
            "starting_cash": str(sim_result.starting_cash),
            "ending_cash": str(sim_result.ending_cash),
            "turn_revenue": str(sim_result.turn_revenue),
            "total_expenses": str(sim_result.total_expenses),
            "net_profit": str(sim_result.net_profit),
            **extra_metrics,
        },
    )
    snapshot = BusinessMetricSnapshot(
        session_id=game_session.id,
        turn_number=executed_turn,
        cash_balance=sim_result.ending_cash,
        period_revenue=sim_result.turn_revenue,
        period_expenses=sim_result.total_expenses,
        net_profit=sim_result.net_profit,
        active_customers=sim_result.new_active_customers,
        orders_fulfilled=sim_result.orders_fulfilled,
        customer_acquisition_cost=sim_result.effective_cac,
        customer_retention_rate=sim_result.customer_retention_rate,
        brand_reputation=sim_result.brand_reputation,
        market_share=sim_result.market_share,
        metrics_payload=extra_metrics,
    )
    db.add_all([decision_record, snapshot])

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError("Duplicate decision submission rejected by database constraint.") from exc

    db.refresh(game_session)
    db.refresh(state)
    db.refresh(decision_record)
    db.refresh(snapshot)

    logger.info(
        "Executed turn=%s for session_id=%s user_id=%s ending_cash=%s",
        executed_turn,
        game_session.id,
        user.id,
        sim_result.ending_cash,
    )
    return DecisionExecutionResponse(
        session_id=game_session.id,
        status=game_session.status,
        executed_turn=executed_turn,
        next_turn=game_session.current_turn,
        decision=StudentDecisionResponse.model_validate(decision_record),
        business_state=BusinessStateResponse.model_validate(state),
        snapshot=MetricSnapshotResponse.model_validate(snapshot),
    )


def list_session_decisions(
    db: Session,
    user: User,
    session_id: uuid.UUID,
) -> list[StudentDecisionResponse]:
    """Return ordered decision history for an owned game session."""
    game_session = _get_owned_session(db, session_id, user.id)
    rows = db.scalars(
        select(StudentDecision)
        .where(StudentDecision.session_id == game_session.id)
        .order_by(StudentDecision.turn_number.asc(), StudentDecision.created_at.asc())
    ).all()
    return [StudentDecisionResponse.model_validate(r) for r in rows]


def list_session_snapshots(
    db: Session,
    user: User,
    session_id: uuid.UUID,
) -> list[MetricSnapshotResponse]:
    """Return ordered turn-by-turn performance snapshots for an owned game session."""
    game_session = _get_owned_session(db, session_id, user.id)
    rows = db.scalars(
        select(BusinessMetricSnapshot)
        .where(BusinessMetricSnapshot.session_id == game_session.id)
        .order_by(BusinessMetricSnapshot.turn_number.asc())
    ).all()
    return [MetricSnapshotResponse.model_validate(r) for r in rows]
