"""Pydantic v2 request and response schemas for Phase 7 AI Intelligence endpoints."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.agents.business_mentor import BusinessMentorOutput
from app.agents.concept_connector import ConceptConnectorOutput


class ConceptConnectionRequest(BaseModel):
    """Learner submission connecting two business concepts in the scenario graph."""

    model_config = ConfigDict(extra="forbid")

    source_concept_slug: str = Field(min_length=2, max_length=100)
    target_concept_slug: str = Field(min_length=2, max_length=100)
    learner_explanation: str = Field(min_length=15, max_length=3000)


class MentorQuestionRequest(BaseModel):
    """Learner question submitted to the Socratic Business Mentor."""

    model_config = ConfigDict(extra="forbid")

    question: str = Field(min_length=5, max_length=2000)
    focus_area: Literal["general", "finance", "marketing", "operations", "hr", "technology", "crisis"] | None = None


class LearningEvaluationRequest(BaseModel):
    """Learner explanation or reflection submitted for rubric-based evaluation."""

    model_config = ConfigDict(extra="forbid")

    evaluation_scope: Literal["decision", "mission", "concept", "crisis", "session_final"] = "concept"
    learner_submission: str = Field(min_length=15, max_length=4000)
    concept_slug: str | None = Field(default=None, min_length=2, max_length=100)
    decision_id: uuid.UUID | None = None
    reflection_id: uuid.UUID | None = None


class AgentMetadataResponse(BaseModel):
    """Non-sensitive execution telemetry for an AI interaction."""

    model_config = ConfigDict(extra="forbid")

    interaction_id: uuid.UUID
    agent_type: str
    interaction_type: str
    provider_model: str | None
    tokens_used: int | None
    latency_ms: int | None
    status: str
    created_at: datetime


class ConceptConnectionResponse(BaseModel):
    """Response returned by the Concept Connector Agent via the Central Orchestrator."""

    model_config = ConfigDict(extra="forbid")

    session_id: uuid.UUID
    source_concept_slug: str
    target_concept_slug: str
    feedback: ConceptConnectorOutput
    metadata: AgentMetadataResponse


class BusinessMentorResponse(BaseModel):
    """Response returned by the Socratic Business Mentor Agent via the Central Orchestrator."""

    model_config = ConfigDict(extra="forbid")

    session_id: uuid.UUID
    turn_number: int
    guidance: BusinessMentorOutput
    metadata: AgentMetadataResponse


class LearningEvaluationRecordResponse(BaseModel):
    """Persisted rubric-based learning evaluation record with version tracking."""

    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID
    session_id: uuid.UUID
    user_id: uuid.UUID
    decision_id: uuid.UUID | None
    concept_id: uuid.UUID | None
    reflection_id: uuid.UUID | None = None
    supersedes_evaluation_id: uuid.UUID | None = None
    evaluation_version: int = 1
    is_latest: bool = True
    evaluation_scope: str
    score: Decimal
    mastery_level: str
    strengths: str | None
    improvements: str | None
    rubric_breakdown: dict[str, Any]
    created_at: datetime


class LearningEvaluationSubmissionResponse(BaseModel):
    """Response returned after evaluating learner work and persisting the evaluation."""

    model_config = ConfigDict(extra="forbid")

    evaluation: LearningEvaluationRecordResponse
    metadata: AgentMetadataResponse


class AgentInteractionHistoryResponse(BaseModel):
    """Persisted AI interaction history item."""

    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID
    session_id: uuid.UUID
    user_id: uuid.UUID
    turn_number: int
    agent_type: str
    interaction_type: str
    user_prompt: str
    agent_response: str
    provider_model: str | None
    status: str
    tokens_used: int | None
    latency_ms: int | None
    created_at: datetime
