"""Database-backed learner reflection submission, retrieval, and audited update service."""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import AuthorizationError, BadRequestError, NotFoundError
from app.models.crisis import StudentDecision
from app.models.learning import LearnerReflection
from app.models.scenario import Mission
from app.models.session import GameSession
from app.models.user import User
from app.schemas.analytics import (
    ReflectionCreateRequest,
    ReflectionResponse,
    ReflectionUpdateRequest,
)

logger = logging.getLogger(__name__)


def _get_owned_session(db: Session, session_id: uuid.UUID, user_id: uuid.UUID) -> GameSession:
    gs = db.get(GameSession, session_id)
    if gs is None:
        raise NotFoundError("Game session not found.")
    if gs.user_id != user_id:
        raise AuthorizationError("You do not have permission to access this game session.")
    return gs


def create_reflection(
    db: Session,
    user: User,
    session_id: uuid.UUID,
    payload: ReflectionCreateRequest,
) -> ReflectionResponse:
    """Create and persist a genuine learner reflection linked to an owned session."""
    gs = _get_owned_session(db, session_id, user.id)

    mission_id = payload.mission_id or gs.current_mission_id
    if mission_id is not None:
        mission = db.get(Mission, mission_id)
        if mission is None or mission.scenario_id != gs.scenario_id:
            raise BadRequestError("Referenced mission does not belong to this session's scenario.", code="invalid_mission")

    if payload.decision_id is not None:
        dec = db.get(StudentDecision, payload.decision_id)
        if dec is None or dec.session_id != gs.id or dec.user_id != user.id:
            raise BadRequestError("Referenced decision does not belong to this learner session.", code="invalid_decision")

    reflection = LearnerReflection(
        session_id=gs.id,
        user_id=user.id,
        mission_id=mission_id,
        decision_id=payload.decision_id,
        decision_made=payload.decision_made.strip(),
        decision_reasoning=payload.decision_reasoning.strip(),
        expected_outcome=payload.expected_outcome.strip(),
        actual_outcome=payload.actual_outcome.strip(),
        key_learning=payload.key_learning.strip(),
        next_time_change=payload.next_time_change.strip(),
        revision_number=1,
        revision_history=[],
    )
    db.add(reflection)
    db.commit()
    db.refresh(reflection)
    logger.info("Created reflection_id=%s session_id=%s user_id=%s", reflection.id, gs.id, user.id)
    return ReflectionResponse.model_validate(reflection)


def list_session_reflections(
    db: Session,
    user: User,
    session_id: uuid.UUID,
    *,
    limit: int = 50,
    offset: int = 0,
) -> list[ReflectionResponse]:
    """Retrieve paginated reflections for an owned game session."""
    gs = _get_owned_session(db, session_id, user.id)
    rows = db.scalars(
        select(LearnerReflection)
        .where(LearnerReflection.session_id == gs.id)
        .order_by(LearnerReflection.created_at.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    return [ReflectionResponse.model_validate(r) for r in rows]


def update_reflection(
    db: Session,
    user: User,
    reflection_id: uuid.UUID,
    payload: ReflectionUpdateRequest,
) -> ReflectionResponse:
    """Update an owned reflection while archiving the prior revision in revision_history."""
    reflection = db.get(LearnerReflection, reflection_id)
    if reflection is None:
        raise NotFoundError("Reflection not found.")
    if reflection.user_id != user.id:
        raise AuthorizationError("You do not have permission to update this reflection.")

    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise BadRequestError("Provide at least one reflection field to update.", code="empty_update")

    prior_snapshot = {
        "revision_number": reflection.revision_number,
        "archived_at": datetime.now(timezone.utc).isoformat(),
        "decision_made": reflection.decision_made,
        "decision_reasoning": reflection.decision_reasoning,
        "expected_outcome": reflection.expected_outcome,
        "actual_outcome": reflection.actual_outcome,
        "key_learning": reflection.key_learning,
        "next_time_change": reflection.next_time_change,
    }
    history = list(reflection.revision_history or [])
    history.append(prior_snapshot)

    for field_name, val in updates.items():
        if val is not None:
            setattr(reflection, field_name, val.strip())

    reflection.revision_number += 1
    reflection.revision_history = history
    db.commit()
    db.refresh(reflection)
    logger.info("Updated reflection_id=%s rev=%s user_id=%s", reflection.id, reflection.revision_number, user.id)
    return ReflectionResponse.model_validate(reflection)
