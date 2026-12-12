"""Read-only database context assembly for the Central AI Orchestrator."""

from __future__ import annotations

from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.crisis import CrisisEvent, CrisisResponse, StudentDecision
from app.models.marketing import CampaignExecutionResult
from app.models.scenario import (
    BusinessConcept,
    ConceptRelationship,
    Department,
    DepartmentRelationship,
    Scenario,
)
from app.models.session import BusinessState, GameSession


def build_concept_graph_context(db: Session, scenario: Scenario) -> dict[str, Any]:
    """Assemble persisted scenario, department, and concept graph context (strictly read-only)."""
    departments = db.scalars(
        select(Department)
        .where(Department.scenario_id == scenario.id)
        .order_by(Department.display_order)
    ).all()
    dept_ids = [d.id for d in departments]
    dept_slug_by_id = {d.id: d.slug for d in departments}

    dept_rels = (
        db.scalars(
            select(DepartmentRelationship).where(
                DepartmentRelationship.source_department_id.in_(dept_ids),
                DepartmentRelationship.target_department_id.in_(dept_ids),
            )
        ).all()
        if dept_ids
        else []
    )

    concepts = db.scalars(
        select(BusinessConcept)
        .where(or_(BusinessConcept.scenario_id == scenario.id, BusinessConcept.scenario_id.is_(None)))
        .order_by(BusinessConcept.name)
    ).all()
    concept_ids = [c.id for c in concepts]
    concept_slug_by_id = {c.id: c.slug for c in concepts}

    concept_rels = (
        db.scalars(
            select(ConceptRelationship).where(
                ConceptRelationship.source_concept_id.in_(concept_ids),
                ConceptRelationship.target_concept_id.in_(concept_ids),
            )
        ).all()
        if concept_ids
        else []
    )

    return {
        "scenario": {
            "slug": scenario.slug,
            "title": scenario.title,
            "industry": scenario.industry,
            "city": scenario.city,
            "currency_code": scenario.currency_code,
            "initial_capital": str(scenario.initial_capital),
        },
        "persisted_departments": [
            {
                "slug": d.slug,
                "name": d.name,
                "description": d.description,
                "kpis_owned": d.kpis_owned,
            }
            for d in departments
        ],
        "persisted_department_relationships": [
            {
                "source": dept_slug_by_id[r.source_department_id],
                "target": dept_slug_by_id[r.target_department_id],
                "type": r.relationship_type,
                "description": r.description,
            }
            for r in dept_rels
        ],
        "persisted_concepts": [
            {
                "slug": c.slug,
                "name": c.name,
                "category": c.category,
                "department_slug": dept_slug_by_id.get(c.department_id) if c.department_id else None,
                "summary": c.summary,
                "formula_expression": c.formula_expression,
            }
            for c in concepts
        ],
        "persisted_concept_relationships": [
            {
                "source": concept_slug_by_id[r.source_concept_id],
                "target": concept_slug_by_id[r.target_concept_id],
                "type": r.relationship_type,
                "strength": str(r.strength),
                "explanation": r.explanation,
            }
            for r in concept_rels
        ],
    }


def build_session_business_context(
    db: Session,
    gs: GameSession,
    scenario: Scenario,
    state: BusinessState,
) -> dict[str, Any]:
    """Assemble persisted BusinessState, decisions, campaigns, and crises (strictly read-only)."""
    recent_decisions = db.scalars(
        select(StudentDecision)
        .where(StudentDecision.session_id == gs.id)
        .order_by(StudentDecision.turn_number.desc(), StudentDecision.created_at.desc())
        .limit(8)
    ).all()

    recent_campaigns = db.scalars(
        select(CampaignExecutionResult)
        .where(CampaignExecutionResult.session_id == gs.id)
        .order_by(CampaignExecutionResult.executed_turn.desc())
        .limit(5)
    ).all()

    crises = db.scalars(
        select(CrisisEvent)
        .where(CrisisEvent.session_id == gs.id)
        .order_by(CrisisEvent.triggered_turn.desc())
        .limit(6)
    ).all()
    crisis_ids = [c.id for c in crises]
    crisis_responses = (
        db.scalars(select(CrisisResponse).where(CrisisResponse.crisis_event_id.in_(crisis_ids))).all()
        if crisis_ids
        else []
    )
    resp_by_crisis_id = {r.crisis_event_id: r for r in crisis_responses}

    extra = state.extra_metrics or {}
    return {
        "scenario": {
            "slug": scenario.slug,
            "title": scenario.title,
            "currency_code": scenario.currency_code,
            "initial_capital": str(scenario.initial_capital),
            "total_turns": scenario.total_turns,
        },
        "session": {
            "session_id": str(gs.id),
            "status": gs.status,
            "current_turn": gs.current_turn,
        },
        "actual_business_state": {
            "cash_balance": str(state.cash_balance),
            "cumulative_revenue": str(state.cumulative_revenue),
            "cumulative_expenses": str(state.cumulative_expenses),
            "monthly_burn_rate": str(state.monthly_burn_rate),
            "active_customers": state.active_customers,
            "total_orders": state.total_orders,
            "average_order_value": str(state.average_order_value),
            "customer_acquisition_cost": str(state.customer_acquisition_cost),
            "customer_retention_rate": str(state.customer_retention_rate),
            "brand_reputation": str(state.brand_reputation),
            "market_share": str(state.market_share),
            "delivery_capacity": int(extra.get("delivery_capacity", state.operational_capacity)),
            "team_capacity": int(extra.get("team_capacity", state.operational_capacity)),
            "team_morale": str(state.team_morale),
            "customer_satisfaction": str(extra.get("customer_satisfaction", "72.00")),
            "fulfilment_rate": str(extra.get("fulfilment_rate", "100.00")),
            "unfulfilled_orders": int(extra.get("unfulfilled_orders", 0)),
            "tech_efficiency_score": str(extra.get("tech_efficiency_score", "50.00")),
        },
        "recent_decisions": [
            {
                "decision_id": str(d.id),
                "turn_number": d.turn_number,
                "decision_type": d.decision_type,
                "summary": d.summary,
                "rationale": d.rationale,
                "financial_impact": str(d.financial_impact),
            }
            for d in recent_decisions
        ],
        "recent_campaigns": [
            {
                "campaign_id": str(c.campaign_id),
                "executed_turn": c.executed_turn,
                "total_spent": str(c.total_spent),
                "customers_acquired": c.customers_acquired,
                "blended_cac": str(c.blended_cac),
                "demand_generated": c.demand_generated,
                "orders_fulfilled": c.orders_fulfilled,
                "unfulfilled_orders": c.unfulfilled_orders,
                "attributable_revenue": str(c.attributable_revenue),
                "marketing_roi": str(c.marketing_roi),
                "capacity_constrained": c.capacity_constrained,
            }
            for c in recent_campaigns
        ],
        "crises": [
            {
                "crisis_id": str(cr.id),
                "crisis_code": cr.crisis_code,
                "category": cr.category,
                "severity": cr.severity,
                "status": cr.status,
                "triggered_turn": cr.triggered_turn,
                "trigger_metrics": cr.trigger_metrics,
                "response_outcome": (
                    resp_by_crisis_id[cr.id].outcome_status if cr.id in resp_by_crisis_id else None
                ),
            }
            for cr in crises
        ],
    }
