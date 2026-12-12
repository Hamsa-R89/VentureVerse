"""Services for Theory-to-Reality business framework analyses and official learning journeys."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation, ROUND_CEILING, ROUND_HALF_UP
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import AuthorizationError, BadRequestError, NotFoundError
from app.models.learning import FrameworkAnalysis
from app.models.scenario import Mission
from app.models.session import GameSession
from app.models.user import User
from app.schemas.framework import (
    FrameworkAnalysisCreateRequest,
    FrameworkAnalysisResponse,
    FrameworkAnalysisUpdateRequest,
    LearningJourneyResponse,
)

TWO_DP = Decimal("0.01")


def _q(val: Decimal) -> Decimal:
    return val.quantize(TWO_DP, rounding=ROUND_HALF_UP)


def list_learning_journeys() -> list[LearningJourneyResponse]:
    """Return the three official VentureVerse learning journeys from the blueprint."""
    return [
        LearningJourneyResponse(
            slug="connect_the_dots",
            title="Connect the Dots",
            tagline="Map how QuickBite's departments and business concepts drive each other",
            description=(
                "Explore QuickBite's five departments and 10+ business concepts in an interactive "
                "dependency graph. Propose causal relationships and receive grounded feedback "
                "from the Concept Connector AI."
            ),
            recommended_for="Learners building foundational mental models of startup cause-and-effect",
            primary_workspace_route="connect-the-dots",
            mission_codes=["M1_CONCEPT_MAP"],
        ),
        LearningJourneyResponse(
            slug="decision_arena",
            title="Decision Arena",
            tagline="Lead QuickBite through capital allocation, marketing campaigns, and boardroom crises",
            description=(
                "Manage ₹5,00,000 in starting capital across turn-by-turn operational decisions, "
                "a ₹1,00,000 Marketing Arena campaign, and executive Boardroom Crises with deterministic "
                "financial outcomes and Socratic Business Mentor coaching."
            ),
            recommended_for="Learners practicing quantitative trade-offs and crisis leadership",
            primary_workspace_route="decision-arena",
            mission_codes=["M2_MARKETING_ARENA", "M3_BOARDROOM_CRISIS"],
        ),
        LearningJourneyResponse(
            slug="theory_to_reality",
            title="Theory to Reality",
            tagline="Apply SWOT, Customer Segmentation, and Break-Even frameworks directly to QuickBite",
            description=(
                "Translate classroom business frameworks into actionable QuickBite startup analysis, "
                "submit structured reflections, and earn rubric-based mastery from the Learning Evaluator."
            ),
            recommended_for="Learners connecting structured management theory to live business metrics",
            primary_workspace_route="frameworks",
            mission_codes=["M4_REFLECTION_EVAL"],
        ),
    ]


def _get_owned_session(db: Session, user: User, session_id: uuid.UUID) -> GameSession:
    gs = db.get(GameSession, session_id)
    if gs is None:
        raise NotFoundError("Game session not found.")
    if gs.user_id != user.id:
        raise AuthorizationError("You do not have permission to access this game session.")
    return gs


def _validate_and_compute_framework(
    framework_type: str,
    content_json: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Validate structured framework inputs and deterministically compute derived metrics."""
    if framework_type == "swot":
        normalized: dict[str, list[str]] = {}
        total_items = 0
        for quadrant in ("strengths", "weaknesses", "opportunities", "threats"):
            raw_list = content_json.get(quadrant)
            if not isinstance(raw_list, list):
                raise BadRequestError(
                    f"SWOT analysis requires a list for '{quadrant}'.",
                    code="invalid_swot_content",
                )
            cleaned = [str(item).strip() for item in raw_list if str(item).strip()]
            normalized[quadrant] = cleaned
            total_items += len(cleaned)
        if total_items < 2 or any(len(normalized[q]) == 0 for q in ("strengths", "weaknesses", "opportunities", "threats")):
            raise BadRequestError(
                "SWOT analysis requires at least one entry in each quadrant (strengths, weaknesses, opportunities, threats).",
                code="incomplete_swot_quadrants",
            )
        metrics = {
            "strengths_count": len(normalized["strengths"]),
            "weaknesses_count": len(normalized["weaknesses"]),
            "opportunities_count": len(normalized["opportunities"]),
            "threats_count": len(normalized["threats"]),
            "total_factors": total_items,
            "is_balanced": min(len(v) for v in normalized.values()) >= 1,
        }
        return normalized, metrics

    if framework_type == "customer_segmentation":
        raw_segments = content_json.get("segments")
        if not isinstance(raw_segments, list) or len(raw_segments) < 1:
            raise BadRequestError(
                "Customer segmentation requires at least one segment in 'segments'.",
                code="invalid_segmentation_content",
            )
        cleaned_segments: list[dict[str, str]] = []
        for idx, seg in enumerate(raw_segments):
            if not isinstance(seg, dict):
                raise BadRequestError(f"Segment at index {idx} must be an object.", code="invalid_segment_entry")
            name = str(seg.get("name", "")).strip()
            needs = str(seg.get("needs", "")).strip()
            value_prop = str(seg.get("value_proposition", "")).strip()
            channel = str(seg.get("primary_channel", "")).strip()
            if not name or not needs or not value_prop:
                raise BadRequestError(
                    f"Segment '{name or idx}' requires non-empty name, needs, and value_proposition.",
                    code="incomplete_segment_entry",
                )
            cleaned_segments.append(
                {
                    "name": name,
                    "needs": needs,
                    "value_proposition": value_prop,
                    "primary_channel": channel or "Unspecified",
                }
            )
        metrics = {
            "segment_count": len(cleaned_segments),
            "segment_names": [s["name"] for s in cleaned_segments],
        }
        return {"segments": cleaned_segments}, metrics

    if framework_type == "break_even":
        try:
            fixed_costs = Decimal(str(content_json.get("fixed_costs_inr", "")))
            variable_cost = Decimal(str(content_json.get("variable_cost_per_order_inr", "")))
            price = Decimal(str(content_json.get("price_per_order_inr", "")))
        except (InvalidOperation, TypeError, ValueError) as exc:
            raise BadRequestError(
                "Break-even analysis requires valid numeric fixed_costs_inr, variable_cost_per_order_inr, and price_per_order_inr.",
                code="invalid_break_even_numbers",
            ) from exc

        if fixed_costs < Decimal("0") or variable_cost < Decimal("0") or price <= Decimal("0"):
            raise BadRequestError(
                "Fixed and variable costs must be non-negative, and price_per_order_inr must be positive.",
                code="invalid_break_even_bounds",
            )
        contribution_margin = _q(price - variable_cost)
        if contribution_margin <= Decimal("0"):
            raise BadRequestError(
                "Unit contribution margin (price_per_order_inr - variable_cost_per_order_inr) must be positive to reach break-even.",
                code="non_positive_contribution_margin",
            )

        break_even_orders = int((fixed_costs / contribution_margin).to_integral_value(rounding=ROUND_CEILING))
        break_even_revenue = _q(Decimal(break_even_orders) * price)
        contribution_margin_ratio = _q((contribution_margin / price) * Decimal("100"))
        assumptions = str(content_json.get("assumptions", "")).strip()

        normalized_be = {
            "fixed_costs_inr": str(_q(fixed_costs)),
            "variable_cost_per_order_inr": str(_q(variable_cost)),
            "price_per_order_inr": str(_q(price)),
            "assumptions": assumptions,
        }
        metrics_be = {
            "currency_code": "INR",
            "contribution_margin_per_order_inr": str(contribution_margin),
            "contribution_margin_ratio_percent": str(contribution_margin_ratio),
            "break_even_orders": break_even_orders,
            "break_even_revenue_inr": str(break_even_revenue),
            "formula": "break_even_orders = ceil(fixed_costs_inr / (price_per_order_inr - variable_cost_per_order_inr))",
        }
        return normalized_be, metrics_be

    raise BadRequestError(f"Unsupported framework type '{framework_type}'.", code="unsupported_framework")


def create_framework_analysis(
    db: Session,
    user: User,
    session_id: uuid.UUID,
    payload: FrameworkAnalysisCreateRequest,
) -> FrameworkAnalysisResponse:
    """Validate, calculate deterministic metrics, and persist a learner's framework analysis."""
    gs = _get_owned_session(db, user, session_id)

    if payload.mission_id is not None:
        mission = db.get(Mission, payload.mission_id)
        if mission is None or mission.scenario_id != gs.scenario_id:
            raise BadRequestError("Referenced mission does not belong to this session's scenario.")

    normalized_content, calculated_metrics = _validate_and_compute_framework(
        payload.framework_type, payload.content_json
    )

    record = FrameworkAnalysis(
        session_id=gs.id,
        user_id=user.id,
        mission_id=payload.mission_id,
        framework_type=payload.framework_type,
        title=payload.title.strip(),
        content_json=normalized_content,
        calculated_metrics_json=calculated_metrics,
        summary_notes=payload.summary_notes.strip(),
        revision_number=1,
        revision_history=[],
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return FrameworkAnalysisResponse.model_validate(record)


def list_session_framework_analyses(
    db: Session,
    user: User,
    session_id: uuid.UUID,
    *,
    framework_type: str | None = None,
) -> list[FrameworkAnalysisResponse]:
    """List persisted framework analyses for an owned game session."""
    gs = _get_owned_session(db, user, session_id)
    stmt = select(FrameworkAnalysis).where(FrameworkAnalysis.session_id == gs.id)
    if framework_type:
        stmt = stmt.where(FrameworkAnalysis.framework_type == framework_type.strip().lower())
    rows = db.scalars(stmt.order_by(FrameworkAnalysis.updated_at.desc())).all()
    return [FrameworkAnalysisResponse.model_validate(r) for r in rows]


def update_framework_analysis(
    db: Session,
    user: User,
    analysis_id: uuid.UUID,
    payload: FrameworkAnalysisUpdateRequest,
) -> FrameworkAnalysisResponse:
    """Update an owned framework analysis while preserving prior revision history."""
    record = db.get(FrameworkAnalysis, analysis_id)
    if record is None:
        raise NotFoundError("Framework analysis not found.")
    if record.user_id != user.id:
        raise AuthorizationError("You do not have permission to update this framework analysis.")

    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise BadRequestError("At least one field must be provided to update a framework analysis.")

    archived = {
        "revision_number": record.revision_number,
        "archived_at": datetime.now(timezone.utc).isoformat(),
        "title": record.title,
        "content_json": record.content_json,
        "calculated_metrics_json": record.calculated_metrics_json,
        "summary_notes": record.summary_notes,
    }
    record.revision_history = [*list(record.revision_history or []), archived]

    if "title" in updates and updates["title"] is not None:
        record.title = str(updates["title"]).strip()
    if "content_json" in updates and updates["content_json"] is not None:
        normalized, metrics = _validate_and_compute_framework(record.framework_type, updates["content_json"])
        record.content_json = normalized
        record.calculated_metrics_json = metrics
    if "summary_notes" in updates and updates["summary_notes"] is not None:
        record.summary_notes = str(updates["summary_notes"]).strip()

    record.revision_number += 1
    db.commit()
    db.refresh(record)
    return FrameworkAnalysisResponse.model_validate(record)
