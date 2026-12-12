"""Learning Evaluator Agent — 5-criterion rubric evaluation mapped to 3 progress dimensions."""

from __future__ import annotations

import json
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, ClassVar

from pydantic import BaseModel, ConfigDict, Field

from app.agents.provider import AIProvider, AIProviderResult

TWO_DP = Decimal("0.01")
HUNDRED = Decimal("100.00")

LEARNING_EVALUATOR_SYSTEM_INSTRUCTION = """You are the VentureVerse Learning Evaluator Agent.

Evaluate the learner's submitted explanation/work against the 5 official VentureVerse rubric criteria, each scored strictly from 0.0 to 20.0 (total 0–100):
1. concept_accuracy (0–20): Accuracy of business concept definitions and mechanics.
2. connections (0–20): Quality of causal links across concepts and departments.
3. tradeoff_awareness (0–20): Recognition of real business trade-offs (e.g., cash vs growth, demand vs capacity).
4. application (0–20): Concrete application to QuickBite's actual persisted business state and decisions.
5. explanation (0–20): Clarity, logical structure, and evidence-backed reasoning.

STRICT EVALUATION RULES:
1. Base your scores strictly on the learner's actual submitted text and the persisted business context.
2. Never award predetermined or inflated scores; low-effort or inaccurate submissions must receive low scores.
3. Cite direct evidence from the learner's submission in evidence_cited. If the learner provides no supporting evidence, leave evidence_cited empty.
4. Provide explicit score_reasoning, strengths, weaknesses, and actionable recommended_improvements.
5. Never invent simulation metrics that are not present in the provided JSON context.
6. Return valid JSON matching the required schema."""


class RubricCriteriaGeminiScores(BaseModel):
    """Gemini-compatible numeric rubric scores (0.0–20.0) avoiding Decimal anyOf string unions."""

    model_config = ConfigDict(extra="forbid")

    concept_accuracy: float = Field(ge=0.0, le=20.0)
    connections: float = Field(ge=0.0, le=20.0)
    tradeoff_awareness: float = Field(ge=0.0, le=20.0)
    application: float = Field(ge=0.0, le=20.0)
    explanation: float = Field(ge=0.0, le=20.0)


class LearningEvaluatorGeminiSchema(BaseModel):
    """Gemini-compatible wire schema converted back into Decimal-backed LearningEvaluatorOutput."""

    model_config = ConfigDict(extra="forbid")

    criteria: RubricCriteriaGeminiScores
    score_reasoning: str = Field(min_length=15, max_length=2500)
    evidence_cited: list[str] = Field(default_factory=list)
    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)
    recommended_improvements: list[str] = Field(min_length=1)

    def to_domain(self) -> LearningEvaluatorOutput:
        """Convert validated float scores to exact quantized Decimal rubric criteria."""
        c = self.criteria
        return LearningEvaluatorOutput(
            criteria=RubricCriteriaScores(
                concept_accuracy=_q(Decimal(str(c.concept_accuracy))),
                connections=_q(Decimal(str(c.connections))),
                tradeoff_awareness=_q(Decimal(str(c.tradeoff_awareness))),
                application=_q(Decimal(str(c.application))),
                explanation=_q(Decimal(str(c.explanation))),
            ),
            score_reasoning=self.score_reasoning,
            evidence_cited=self.evidence_cited,
            strengths=self.strengths,
            weaknesses=self.weaknesses,
            recommended_improvements=self.recommended_improvements,
        )


class RubricCriteriaScores(BaseModel):
    """Five original VentureVerse rubric criteria (each 0.00–20.00, total 0.00–100.00)."""

    model_config = ConfigDict(extra="forbid")

    concept_accuracy: Decimal = Field(ge=Decimal("0.00"), le=Decimal("20.00"))
    connections: Decimal = Field(ge=Decimal("0.00"), le=Decimal("20.00"))
    tradeoff_awareness: Decimal = Field(ge=Decimal("0.00"), le=Decimal("20.00"))
    application: Decimal = Field(ge=Decimal("0.00"), le=Decimal("20.00"))
    explanation: Decimal = Field(ge=Decimal("0.00"), le=Decimal("20.00"))


class LearningEvaluatorOutput(BaseModel):
    """Structured output returned by Gemini before deterministic score aggregation."""

    model_config = ConfigDict(extra="forbid")
    __gemini_wire_schema__: ClassVar[type[BaseModel]] = LearningEvaluatorGeminiSchema

    criteria: RubricCriteriaScores
    score_reasoning: str = Field(min_length=15, max_length=2500)
    evidence_cited: list[str] = Field(default_factory=list)
    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)
    recommended_improvements: list[str] = Field(min_length=1)


@dataclass(frozen=True)
class ComputedEvaluationSummary:
    """Deterministically derived total score, 3 progress dimensions, and mastery level."""

    total_score: Decimal
    mastery_level: str
    progress_dimensions: dict[str, str]
    criteria_scores: dict[str, str]


def _q(val: Decimal) -> Decimal:
    return val.quantize(TWO_DP, rounding=ROUND_HALF_UP)


def compute_rubric_summary(
    output: LearningEvaluatorOutput,
    *,
    completed_activity_count: int = 1,
) -> ComputedEvaluationSummary:
    """Deterministically compute total score, 3 progress dimensions, and strict mastery level.

    Mapping from 5 rubric criteria (0–20 each) to 3 original progress dimensions (0–100 each):
    - concept_connections = (concept_accuracy + connections) / 40 * 100
    - decision_reasoning = (tradeoff_awareness + explanation) / 40 * 100
    - practical_application = (application / 20) * 100

    Strict Mastery Rules (ALL 4 conditions required for 'mastery'):
    1. total_score >= 85.00
    2. Every individual criterion score >= 15.00 (75% floor across all 5 criteria)
    3. Non-empty evidence_cited from the learner's submission
    4. completed_activity_count >= 1 (actual persisted decisions, campaigns, crisis responses, or reflections)
    """
    c = output.criteria
    all_criteria = (
        c.concept_accuracy,
        c.connections,
        c.tradeoff_awareness,
        c.application,
        c.explanation,
    )
    total = _q(sum(all_criteria, Decimal("0.00")))

    concept_connections = _q(((c.concept_accuracy + c.connections) / Decimal("40.00")) * HUNDRED)
    decision_reasoning = _q(((c.tradeoff_awareness + c.explanation) / Decimal("40.00")) * HUNDRED)
    practical_application = _q((c.application / Decimal("20.00")) * HUNDRED)

    min_criterion = min(all_criteria)
    meets_mastery_gate = (
        total >= Decimal("85.00")
        and min_criterion >= Decimal("15.00")
        and len(output.evidence_cited) > 0
        and completed_activity_count >= 1
    )

    if total < Decimal("40.00"):
        mastery = "novice"
    elif total < Decimal("65.00"):
        mastery = "developing"
    elif meets_mastery_gate:
        mastery = "mastery"
    else:
        mastery = "proficient"

    return ComputedEvaluationSummary(
        total_score=total,
        mastery_level=mastery,
        progress_dimensions={
            "concept_connections": str(concept_connections),
            "decision_reasoning": str(decision_reasoning),
            "practical_application": str(practical_application),
        },
        criteria_scores={
            "concept_accuracy": str(_q(c.concept_accuracy)),
            "connections": str(_q(c.connections)),
            "tradeoff_awareness": str(_q(c.tradeoff_awareness)),
            "application": str(_q(c.application)),
            "explanation": str(_q(c.explanation)),
        },
    )


class LearningEvaluatorAgent:
    """Evaluates learner work using the 5-criterion rubric and deterministic dimension mapping."""

    agent_type = "evaluator"

    def evaluate(
        self,
        *,
        provider: AIProvider,
        session_context: dict[str, Any],
        evaluation_scope: str,
        learner_submission: str,
        concept_slug: str | None = None,
        completed_activity_count: int = 1,
    ) -> tuple[AIProviderResult[LearningEvaluatorOutput], ComputedEvaluationSummary]:
        """Run Gemini evaluation and deterministically compute aggregate score and mastery."""
        user_prompt = json.dumps(
            {
                "task": "Evaluate the learner's submission using the 5 VentureVerse rubric criteria (0–20 each).",
                "evaluation_scope": evaluation_scope,
                "target_concept_slug": concept_slug,
                "learner_submission": learner_submission,
                "persisted_session_context": session_context,
            },
            ensure_ascii=True,
        )
        result = provider.generate_structured(
            system_instruction=LEARNING_EVALUATOR_SYSTEM_INSTRUCTION,
            user_prompt=user_prompt,
            response_schema=LearningEvaluatorOutput,
        )
        summary = compute_rubric_summary(result.parsed, completed_activity_count=completed_activity_count)
        return result, summary
