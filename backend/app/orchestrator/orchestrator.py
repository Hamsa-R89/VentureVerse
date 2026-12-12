"""Central AI Orchestrator — ownership enforcement, context assembly, agent routing, and persistence."""

from __future__ import annotations

import hashlib
import logging
import uuid

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.agents import (
    AIProvider,
    BusinessMentorAgent,
    ConceptConnectorAgent,
    LearningEvaluatorAgent,
)
from app.core.exceptions import AuthorizationError, BadRequestError, ConflictError, NotFoundError
from app.models.crisis import CrisisResponse, StudentDecision
from app.models.learning import AgentInteraction, FrameworkAnalysis, LearnerReflection, LearningEvaluation
from app.models.marketing import CampaignExecutionResult
from app.models.scenario import BusinessConcept, Scenario
from app.models.session import BusinessState, GameSession
from app.models.user import User
from app.orchestrator.context_builder import (
    build_concept_graph_context,
    build_session_business_context,
)
from app.schemas.ai import (
    AgentInteractionHistoryResponse,
    AgentMetadataResponse,
    BusinessMentorResponse,
    ConceptConnectionRequest,
    ConceptConnectionResponse,
    LearningEvaluationRecordResponse,
    LearningEvaluationRequest,
    LearningEvaluationSubmissionResponse,
    MentorQuestionRequest,
)

logger = logging.getLogger(__name__)


class CentralAIOrchestrator:
    """Coordinates VentureVerse's 3 specialized AI agents without mutating simulation state."""

    def __init__(self) -> None:
        self._concept_connector = ConceptConnectorAgent()
        self._business_mentor = BusinessMentorAgent()
        self._learning_evaluator = LearningEvaluatorAgent()

    @staticmethod
    def _get_owned_session_bundle(
        db: Session,
        session_id: uuid.UUID,
        user_id: uuid.UUID,
    ) -> tuple[GameSession, Scenario, BusinessState]:
        gs = db.get(GameSession, session_id)
        if gs is None:
            raise NotFoundError("Game session not found.")
        if gs.user_id != user_id:
            raise AuthorizationError("You do not have permission to access this game session.")
        scenario = db.get(Scenario, gs.scenario_id)
        state = db.scalar(select(BusinessState).where(BusinessState.session_id == gs.id))
        if scenario is None or state is None:
            raise NotFoundError("Session scenario or business state not found.")
        return gs, scenario, state

    def run_concept_connection(
        self,
        db: Session,
        user: User,
        session_id: uuid.UUID,
        payload: ConceptConnectionRequest,
        *,
        provider: AIProvider,
    ) -> ConceptConnectionResponse:
        """Route a learner concept-connection request to the Concept Connector Agent."""
        gs, scenario, _state = self._get_owned_session_bundle(db, session_id, user.id)
        graph_context = build_concept_graph_context(db, scenario)

        valid_slugs = {c["slug"] for c in graph_context["persisted_concepts"]}
        src = payload.source_concept_slug.strip().lower()
        tgt = payload.target_concept_slug.strip().lower()
        if src == tgt:
            raise BadRequestError("Source and target concepts must be different.", code="invalid_concept_pair")
        if src not in valid_slugs or tgt not in valid_slugs:
            raise BadRequestError(
                f"Both concepts must exist in scenario '{scenario.slug}'.",
                code="unknown_concept_slug",
            )

        result = self._concept_connector.evaluate_connection(
            provider=provider,
            graph_context=graph_context,
            source_concept_slug=src,
            target_concept_slug=tgt,
            learner_explanation=payload.learner_explanation,
        )

        interaction = AgentInteraction(
            session_id=gs.id,
            user_id=user.id,
            mission_id=gs.current_mission_id,
            turn_number=gs.current_turn,
            agent_type=self._concept_connector.agent_type,
            interaction_type="concept_connection",
            user_prompt=f"[{src} -> {tgt}] {payload.learner_explanation}",
            agent_response=result.parsed.model_dump_json(),
            context_snapshot={
                "scenario_slug": scenario.slug,
                "source_concept_slug": src,
                "target_concept_slug": tgt,
                "concept_count": len(valid_slugs),
            },
            tokens_used=result.tokens_used,
            latency_ms=result.latency_ms,
            provider_model=result.model_name,
            status="succeeded",
        )
        db.add(interaction)
        db.commit()
        db.refresh(interaction)

        return ConceptConnectionResponse(
            session_id=gs.id,
            source_concept_slug=src,
            target_concept_slug=tgt,
            feedback=result.parsed,
            metadata=AgentMetadataResponse(
                interaction_id=interaction.id,
                agent_type=interaction.agent_type,
                interaction_type=interaction.interaction_type,
                provider_model=interaction.provider_model,
                tokens_used=interaction.tokens_used,
                latency_ms=interaction.latency_ms,
                status=interaction.status,
                created_at=interaction.created_at,
            ),
        )

    def run_business_mentor(
        self,
        db: Session,
        user: User,
        session_id: uuid.UUID,
        payload: MentorQuestionRequest,
        *,
        provider: AIProvider,
    ) -> BusinessMentorResponse:
        """Route a learner question to the Socratic Business Mentor Agent."""
        gs, scenario, state = self._get_owned_session_bundle(db, session_id, user.id)
        session_context = build_session_business_context(db, gs, scenario, state)

        result = self._business_mentor.advise(
            provider=provider,
            session_context=session_context,
            learner_question=payload.question,
            focus_area=payload.focus_area,
        )

        interaction = AgentInteraction(
            session_id=gs.id,
            user_id=user.id,
            mission_id=gs.current_mission_id,
            turn_number=gs.current_turn,
            agent_type=self._business_mentor.agent_type,
            interaction_type="chat",
            user_prompt=payload.question,
            agent_response=result.parsed.model_dump_json(),
            context_snapshot={
                "turn": gs.current_turn,
                "focus_area": payload.focus_area,
                "cash_balance": str(state.cash_balance),
            },
            tokens_used=result.tokens_used,
            latency_ms=result.latency_ms,
            provider_model=result.model_name,
            status="succeeded",
        )
        db.add(interaction)
        db.commit()
        db.refresh(interaction)

        return BusinessMentorResponse(
            session_id=gs.id,
            turn_number=gs.current_turn,
            guidance=result.parsed,
            metadata=AgentMetadataResponse(
                interaction_id=interaction.id,
                agent_type=interaction.agent_type,
                interaction_type=interaction.interaction_type,
                provider_model=interaction.provider_model,
                tokens_used=interaction.tokens_used,
                latency_ms=interaction.latency_ms,
                status=interaction.status,
                created_at=interaction.created_at,
            ),
        )

    def run_learning_evaluation(
        self,
        db: Session,
        user: User,
        session_id: uuid.UUID,
        payload: LearningEvaluationRequest,
        *,
        provider: AIProvider,
    ) -> LearningEvaluationSubmissionResponse:
        """Route learner work to the Learning Evaluator Agent and persist LearningEvaluation + AgentInteraction."""
        gs, scenario, state = self._get_owned_session_bundle(db, session_id, user.id)

        concept_id: uuid.UUID | None = None
        concept_slug: str | None = None
        if payload.concept_slug is not None:
            concept = db.scalar(
                select(BusinessConcept).where(BusinessConcept.slug == payload.concept_slug.strip().lower())
            )
            if concept is None:
                raise BadRequestError(
                    f"Unknown business concept '{payload.concept_slug}'.",
                    code="unknown_concept_slug",
                )
            concept_id = concept.id
            concept_slug = concept.slug

        decision_id: uuid.UUID | None = None
        if payload.decision_id is not None:
            decision = db.get(StudentDecision, payload.decision_id)
            if decision is None or decision.session_id != gs.id or decision.user_id != user.id:
                raise BadRequestError(
                    "Referenced decision does not belong to this learner session.",
                    code="invalid_decision_reference",
                )
            decision_id = decision.id

        reflection_id: uuid.UUID | None = None
        if payload.reflection_id is not None:
            reflection = db.get(LearnerReflection, payload.reflection_id)
            if reflection is None or reflection.session_id != gs.id or reflection.user_id != user.id:
                raise BadRequestError(
                    "Referenced reflection does not belong to this learner session.",
                    code="invalid_reflection_reference",
                )
            reflection_id = reflection.id

        # Prevent duplicate evaluation of identical unchanged submission in this session
        normalized_text = " ".join(payload.learner_submission.strip().lower().split())
        hash_source = f"{payload.evaluation_scope}|{concept_id}|{decision_id}|{reflection_id}|{normalized_text}"
        submission_hash = hashlib.sha256(hash_source.encode("utf-8")).hexdigest()
        existing_dup = db.scalar(
            select(LearningEvaluation).where(
                LearningEvaluation.session_id == gs.id,
                LearningEvaluation.source_submission_hash == submission_hash,
            )
        )
        if existing_dup is not None:
            raise ConflictError(
                "An evaluation for this exact submission already exists. Submit materially updated work for re-evaluation."
            )

        # Count real persisted learning activity for strict mastery gating
        activity_count = (
            int(db.scalar(select(func.count(StudentDecision.id)).where(StudentDecision.session_id == gs.id)) or 0)
            + int(db.scalar(select(func.count(CampaignExecutionResult.id)).where(CampaignExecutionResult.session_id == gs.id)) or 0)
            + int(db.scalar(select(func.count(CrisisResponse.id)).where(CrisisResponse.session_id == gs.id)) or 0)
            + int(db.scalar(select(func.count(LearnerReflection.id)).where(LearnerReflection.session_id == gs.id)) or 0)
            + int(db.scalar(select(func.count(FrameworkAnalysis.id)).where(FrameworkAnalysis.session_id == gs.id)) or 0)
        )

        # Determine versioning for re-evaluations (preserves all prior historical records!)
        prev_stmt = select(LearningEvaluation).where(
            LearningEvaluation.session_id == gs.id,
            LearningEvaluation.evaluation_scope == payload.evaluation_scope,
            LearningEvaluation.is_latest.is_(True),
            LearningEvaluation.concept_id == concept_id if concept_id is not None else LearningEvaluation.concept_id.is_(None),
            LearningEvaluation.decision_id == decision_id if decision_id is not None else LearningEvaluation.decision_id.is_(None),
            LearningEvaluation.reflection_id == reflection_id if reflection_id is not None else LearningEvaluation.reflection_id.is_(None),
        )
        previous_latest = db.scalar(prev_stmt)
        next_version = (previous_latest.evaluation_version + 1) if previous_latest is not None else 1

        session_context = build_session_business_context(db, gs, scenario, state)
        result, summary = self._learning_evaluator.evaluate(
            provider=provider,
            session_context=session_context,
            evaluation_scope=payload.evaluation_scope,
            learner_submission=payload.learner_submission,
            concept_slug=concept_slug,
            completed_activity_count=activity_count,
        )

        if previous_latest is not None:
            previous_latest.is_latest = False

        interaction = AgentInteraction(
            session_id=gs.id,
            user_id=user.id,
            mission_id=gs.current_mission_id,
            turn_number=gs.current_turn,
            agent_type=self._learning_evaluator.agent_type,
            interaction_type="evaluation",
            user_prompt=payload.learner_submission,
            agent_response=result.parsed.model_dump_json(),
            context_snapshot={
                "evaluation_scope": payload.evaluation_scope,
                "concept_slug": concept_slug,
                "decision_id": str(decision_id) if decision_id else None,
                "reflection_id": str(reflection_id) if reflection_id else None,
                "evaluation_version": next_version,
            },
            tokens_used=result.tokens_used,
            latency_ms=result.latency_ms,
            provider_model=result.model_name,
            status="succeeded",
        )
        evaluation = LearningEvaluation(
            session_id=gs.id,
            user_id=user.id,
            decision_id=decision_id,
            concept_id=concept_id,
            reflection_id=reflection_id,
            supersedes_evaluation_id=previous_latest.id if previous_latest is not None else None,
            source_submission_hash=submission_hash,
            evaluation_version=next_version,
            is_latest=True,
            evaluation_scope=payload.evaluation_scope,
            score=summary.total_score,
            mastery_level=summary.mastery_level,
            strengths="; ".join(result.parsed.strengths) if result.parsed.strengths else None,
            improvements="; ".join(result.parsed.recommended_improvements),
            rubric_breakdown={
                "criteria_scores": summary.criteria_scores,
                "progress_dimensions": summary.progress_dimensions,
                "score_reasoning": result.parsed.score_reasoning,
                "evidence_cited": result.parsed.evidence_cited,
                "weaknesses": result.parsed.weaknesses,
                "recommended_improvements": result.parsed.recommended_improvements,
                "completed_activity_count": activity_count,
                "provider_model": result.model_name,
            },
        )
        db.add_all([interaction, evaluation])
        try:
            db.commit()
        except IntegrityError as exc:
            db.rollback()
            raise ConflictError("Duplicate evaluation submission rejected.") from exc
        db.refresh(interaction)
        db.refresh(evaluation)

        return LearningEvaluationSubmissionResponse(
            evaluation=LearningEvaluationRecordResponse.model_validate(evaluation),
            metadata=AgentMetadataResponse(
                interaction_id=interaction.id,
                agent_type=interaction.agent_type,
                interaction_type=interaction.interaction_type,
                provider_model=interaction.provider_model,
                tokens_used=interaction.tokens_used,
                latency_ms=interaction.latency_ms,
                status=interaction.status,
                created_at=interaction.created_at,
            ),
        )

    def list_interactions(
        self,
        db: Session,
        user: User,
        session_id: uuid.UUID,
        *,
        agent_type: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[AgentInteractionHistoryResponse]:
        """Return paginated persisted AI interaction history for an owned session."""
        gs, _scenario, _state = self._get_owned_session_bundle(db, session_id, user.id)
        stmt = select(AgentInteraction).where(AgentInteraction.session_id == gs.id)
        if agent_type:
            stmt = stmt.where(AgentInteraction.agent_type == agent_type.strip().lower())
        rows = db.scalars(stmt.order_by(AgentInteraction.created_at.desc()).limit(limit).offset(offset)).all()
        return [AgentInteractionHistoryResponse.model_validate(r) for r in rows]

    def list_evaluations(
        self,
        db: Session,
        user: User,
        session_id: uuid.UUID,
        *,
        include_superseded: bool = True,
        limit: int = 50,
        offset: int = 0,
    ) -> list[LearningEvaluationRecordResponse]:
        """Return paginated persisted LearningEvaluation records for an owned session."""
        gs, _scenario, _state = self._get_owned_session_bundle(db, session_id, user.id)
        stmt = select(LearningEvaluation).where(LearningEvaluation.session_id == gs.id)
        if not include_superseded:
            stmt = stmt.where(LearningEvaluation.is_latest.is_(True))
        rows = db.scalars(stmt.order_by(LearningEvaluation.created_at.desc()).limit(limit).offset(offset)).all()
        return [LearningEvaluationRecordResponse.model_validate(r) for r in rows]


orchestrator = CentralAIOrchestrator()
