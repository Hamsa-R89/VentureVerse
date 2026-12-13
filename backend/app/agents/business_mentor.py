"""Business Mentor Agent — Socratic coaching grounded strictly in persisted QuickBite state."""

from __future__ import annotations

import json
from typing import Any, ClassVar

from pydantic import BaseModel, ConfigDict, Field

from app.agents.provider import AIProvider, AIProviderResult

BUSINESS_MENTOR_SYSTEM_INSTRUCTION = """You are the VentureVerse Socratic Business Mentor for the learner's active startup simulation (whether the QuickBite Bengaluru beginner tutorial or a user-created startup in any industry).

STRICT GROUNDING & PEDAGOGICAL RULES:
1. Use a Socratic coaching style: guide the learner with hints, trade-off analysis, and thought-provoking follow-up questions rather than immediately handing over the final answer.
2. Read ONLY the actual persisted business_state, recent_decisions, recent_campaigns, and crises provided in the JSON context.
3. NEVER fabricate, guess, or alter revenue, cash balance, customer counts, delivery capacity, team capacity, or crisis metrics.
4. Clearly separate actual persisted simulation values (placed in cited_actual_metrics as metric_name/metric_value pairs) from educational assumptions or forward-looking hypotheses (placed in educational_assumptions).
5. You cannot mutate simulation state or apply decisions; help the learner reason through consequences before they act.
6. Return valid JSON matching the required schema."""


class CitedMetricItem(BaseModel):
    """Structured metric key/value pair compatible with Gemini Developer API response schemas."""

    model_config = ConfigDict(extra="forbid")

    metric_name: str = Field(min_length=1, max_length=100)
    metric_value: str = Field(min_length=1, max_length=200)


class BusinessMentorGeminiSchema(BaseModel):
    """Gemini-compatible wire schema avoiding dynamic dict additionalProperties."""

    model_config = ConfigDict(extra="forbid")

    socratic_guidance: str = Field(min_length=10, max_length=2500)
    tradeoffs_highlighted: list[str] = Field(min_length=1)
    follow_up_questions: list[str] = Field(min_length=1)
    hints: list[str] = Field(default_factory=list)
    cited_actual_metrics: list[CitedMetricItem] = Field(default_factory=list)
    educational_assumptions: list[str] = Field(default_factory=list)

    def to_domain(self) -> BusinessMentorOutput:
        """Convert structured metric items back into the downstream dict[str, str] contract."""
        metrics_map: dict[str, str] = {}
        for item in self.cited_actual_metrics:
            key = item.metric_name.strip()
            val = item.metric_value.strip()
            if key and val:
                metrics_map[key] = val
        return BusinessMentorOutput(
            socratic_guidance=self.socratic_guidance,
            tradeoffs_highlighted=self.tradeoffs_highlighted,
            follow_up_questions=self.follow_up_questions,
            hints=self.hints,
            cited_actual_metrics=metrics_map,
            educational_assumptions=self.educational_assumptions,
        )


class BusinessMentorOutput(BaseModel):
    """Structured, validated output from the Socratic Business Mentor Agent."""

    model_config = ConfigDict(extra="forbid")
    __gemini_wire_schema__: ClassVar[type[BaseModel]] = BusinessMentorGeminiSchema

    socratic_guidance: str = Field(min_length=10, max_length=2500)
    tradeoffs_highlighted: list[str] = Field(min_length=1)
    follow_up_questions: list[str] = Field(min_length=1)
    hints: list[str] = Field(default_factory=list)
    cited_actual_metrics: dict[str, str] = Field(default_factory=dict)
    educational_assumptions: list[str] = Field(default_factory=list)


class BusinessMentorAgent:
    """Provides Socratic guidance grounded in the learner's persisted session state."""

    agent_type = "mentor"

    def advise(
        self,
        *,
        provider: AIProvider,
        session_context: dict[str, Any],
        learner_question: str,
        focus_area: str | None = None,
    ) -> AIProviderResult[BusinessMentorOutput]:
        """Generate Socratic coaching grounded in live persisted business metrics."""
        user_prompt = json.dumps(
            {
                "task": "Provide Socratic business mentoring based strictly on the persisted session context.",
                "focus_area": focus_area,
                "learner_question": learner_question,
                "persisted_session_context": session_context,
            },
            ensure_ascii=True,
        )
        return provider.generate_structured(
            system_instruction=BUSINESS_MENTOR_SYSTEM_INSTRUCTION,
            user_prompt=user_prompt,
            response_schema=BusinessMentorOutput,
        )
