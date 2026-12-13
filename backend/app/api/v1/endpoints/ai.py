"""Authenticated AI Intelligence endpoints under /api/v1/ai."""

from __future__ import annotations

import uuid

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.agents import AIProvider
from app.api.deps import (
    get_ai_provider,
    get_ai_rate_limiter,
    get_app_settings,
    get_current_user,
    get_db_session,
)
from app.core.config import Settings
from app.core.exceptions import AIBudgetExceededError, RateLimitExceededError
from app.core.metrics import record_ai_budget_rejection
from app.core.rate_limiter import RateLimiter
from app.models.learning import AgentInteraction
from app.models.user import User
from app.orchestrator import orchestrator
from app.schemas.ai import (
    AgentInteractionHistoryResponse,
    BusinessMentorResponse,
    ConceptConnectionRequest,
    ConceptConnectionResponse,
    LearningEvaluationRecordResponse,
    LearningEvaluationRequest,
    LearningEvaluationSubmissionResponse,
    MentorQuestionRequest,
)

router = APIRouter(prefix="/ai", tags=["AI Learning Agents"])


def _enforce_ai_rate_limit(
    user: User,
    limiter: RateLimiter,
    db: Session,
    settings: Settings,
) -> None:
    """Enforce sliding-window AI rate limit AND daily per-user/global Gemini token budgets."""
    key = f"ai:user:{user.id}"
    allowed, retry_after = limiter.check_allowed(key)
    if not allowed:
        raise RateLimitExceededError(
            "AI request rate limit exceeded. Please wait before submitting another request.",
            retry_after=retry_after,
        )

    day_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    user_requests = int(
        db.scalar(
            select(func.count(AgentInteraction.id)).where(
                AgentInteraction.user_id == user.id,
                AgentInteraction.created_at >= day_start,
            )
        )
        or 0
    )
    if user_requests >= settings.gemini_daily_user_request_limit:
        record_ai_budget_rejection("user_daily_requests")
        raise AIBudgetExceededError(
            "Your daily AI request limit has been reached. Please try again tomorrow.",
            details={"scope": "user_daily_requests", "limit": settings.gemini_daily_user_request_limit},
        )

    user_tokens = int(
        db.scalar(
            select(func.coalesce(func.sum(AgentInteraction.tokens_used), 0)).where(
                AgentInteraction.user_id == user.id,
                AgentInteraction.created_at >= day_start,
            )
        )
        or 0
    )
    if user_tokens >= settings.gemini_daily_user_token_budget:
        record_ai_budget_rejection("user_daily_tokens")
        raise AIBudgetExceededError(
            "Your daily AI token budget has been reached. Please try again tomorrow.",
            details={"scope": "user_daily_tokens", "limit": settings.gemini_daily_user_token_budget},
        )

    global_tokens = int(
        db.scalar(
            select(func.coalesce(func.sum(AgentInteraction.tokens_used), 0)).where(
                AgentInteraction.created_at >= day_start,
            )
        )
        or 0
    )
    if global_tokens >= settings.gemini_daily_global_token_budget:
        record_ai_budget_rejection("global_daily_tokens")
        raise AIBudgetExceededError(
            "Platform daily AI token budget has been reached. Deterministic simulation remains available.",
            details={"scope": "global_daily_tokens", "limit": settings.gemini_daily_global_token_budget},
        )

    limiter.record_failure(key)


@router.post(
    "/sessions/{session_id}/concept-connect",
    response_model=ConceptConnectionResponse,
    status_code=status.HTTP_200_OK,
    summary="Submit a concept connection to the Concept Connector Agent",
)
def concept_connect(
    session_id: uuid.UUID,
    payload: ConceptConnectionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
    settings: Settings = Depends(get_app_settings),
    provider: AIProvider = Depends(get_ai_provider),
    ai_limiter: RateLimiter = Depends(get_ai_rate_limiter),
) -> ConceptConnectionResponse:
    """Evaluate a learner-submitted concept connection grounded in the persisted concept graph."""
    _enforce_ai_rate_limit(current_user, ai_limiter, db, settings)
    return orchestrator.run_concept_connection(db, current_user, session_id, payload, provider=provider)


@router.post(
    "/sessions/{session_id}/mentor",
    response_model=BusinessMentorResponse,
    status_code=status.HTTP_200_OK,
    summary="Ask the Socratic Business Mentor Agent",
)
def ask_business_mentor(
    session_id: uuid.UUID,
    payload: MentorQuestionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
    settings: Settings = Depends(get_app_settings),
    provider: AIProvider = Depends(get_ai_provider),
    ai_limiter: RateLimiter = Depends(get_ai_rate_limiter),
) -> BusinessMentorResponse:
    """Receive Socratic coaching grounded strictly in live persisted session metrics."""
    _enforce_ai_rate_limit(current_user, ai_limiter, db, settings)
    return orchestrator.run_business_mentor(db, current_user, session_id, payload, provider=provider)


@router.post(
    "/sessions/{session_id}/evaluate",
    response_model=LearningEvaluationSubmissionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit learner work to the rubric-based Learning Evaluator Agent",
)
def evaluate_learning(
    session_id: uuid.UUID,
    payload: LearningEvaluationRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
    settings: Settings = Depends(get_app_settings),
    provider: AIProvider = Depends(get_ai_provider),
    ai_limiter: RateLimiter = Depends(get_ai_rate_limiter),
) -> LearningEvaluationSubmissionResponse:
    """Evaluate learner reasoning on all 5 rubric criteria and persist the LearningEvaluation."""
    _enforce_ai_rate_limit(current_user, ai_limiter, db, settings)
    return orchestrator.run_learning_evaluation(db, current_user, session_id, payload, provider=provider)


@router.get(
    "/sessions/{session_id}/interactions",
    response_model=list[AgentInteractionHistoryResponse],
    status_code=status.HTTP_200_OK,
    summary="List persisted AI agent interactions for an owned session",
)
def list_ai_interactions(
    session_id: uuid.UUID,
    agent_type: str | None = Query(default=None, max_length=50),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> list[AgentInteractionHistoryResponse]:
    """Retrieve paginated persisted AI interaction history for an owned session."""
    return orchestrator.list_interactions(
        db, current_user, session_id, agent_type=agent_type, limit=limit, offset=offset
    )


@router.get(
    "/sessions/{session_id}/evaluations",
    response_model=list[LearningEvaluationRecordResponse],
    status_code=status.HTTP_200_OK,
    summary="List persisted learning evaluations for an owned session",
)
def list_learning_evaluations(
    session_id: uuid.UUID,
    include_superseded: bool = Query(default=True),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> list[LearningEvaluationRecordResponse]:
    """Retrieve paginated persisted rubric-based learning evaluations for an owned session."""
    return orchestrator.list_evaluations(
        db,
        current_user,
        session_id,
        include_superseded=include_superseded,
        limit=limit,
        offset=offset,
    )
