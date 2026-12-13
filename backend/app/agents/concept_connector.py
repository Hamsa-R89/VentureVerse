"""Concept Connector Agent — evaluates learner concept connections grounded in persisted graph data."""

from __future__ import annotations

import json
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.agents.provider import AIProvider, AIProviderResult

CONCEPT_CONNECTOR_SYSTEM_INSTRUCTION = """You are the VentureVerse Concept Connector Agent for the learner's active startup simulation (QuickBite Bengaluru tutorial or any user-created industry venture).

STRICT GROUNDING RULES:
1. You MUST base your evaluation strictly on the persisted scenario, departments, business concepts, and concept_relationships provided in the JSON context.
2. NEVER invent new business concepts, departments, or database relationships and present them as existing database facts.
3. Evaluate whether the learner's explanation accurately reflects the real dependency between the two submitted concepts.
4. Identify missing or weak causal links, explain clearly why the concepts connect in QuickBite, and give concrete improvement suggestions.
5. In referenced_concept_slugs, include ONLY valid concept slugs from the provided persisted_concepts list.
6. Return valid JSON matching the required schema."""


class ConceptConnectorOutput(BaseModel):
    """Structured, validated output from the Concept Connector Agent."""

    model_config = ConfigDict(extra="forbid")

    is_connection_accurate: bool
    accuracy_assessment: str = Field(min_length=10, max_length=1500)
    relationship_explanation: str = Field(min_length=10, max_length=2000)
    missing_or_weak_links: list[str] = Field(default_factory=list)
    improvement_suggestions: list[str] = Field(default_factory=list)
    referenced_concept_slugs: list[str] = Field(default_factory=list)


class ConceptConnectorAgent:
    """Evaluates learner-submitted concept connections against the persisted scenario graph."""

    agent_type = "concept_connector"

    def evaluate_connection(
        self,
        *,
        provider: AIProvider,
        graph_context: dict[str, Any],
        source_concept_slug: str,
        target_concept_slug: str,
        learner_explanation: str,
    ) -> AIProviderResult[ConceptConnectorOutput]:
        """Call the AI provider with grounded concept graph context and validate referenced slugs."""
        valid_slugs = {c["slug"] for c in graph_context.get("persisted_concepts", [])}

        user_prompt = json.dumps(
            {
                "task": "Evaluate the learner's explanation of how source_concept connects to target_concept.",
                "source_concept_slug": source_concept_slug,
                "target_concept_slug": target_concept_slug,
                "learner_explanation": learner_explanation,
                "grounded_scenario_graph": graph_context,
            },
            ensure_ascii=True,
        )

        result = provider.generate_structured(
            system_instruction=CONCEPT_CONNECTOR_SYSTEM_INSTRUCTION,
            user_prompt=user_prompt,
            response_schema=ConceptConnectorOutput,
        )

        # Grounding guard: strip any hallucinated concept slugs not present in PostgreSQL
        sanitized_slugs = [slug for slug in result.parsed.referenced_concept_slugs if slug in valid_slugs]
        if sanitized_slugs != result.parsed.referenced_concept_slugs:
            updated = result.parsed.model_copy(update={"referenced_concept_slugs": sanitized_slugs})
            return AIProviderResult(
                parsed=updated,
                raw_text=result.raw_text,
                model_name=result.model_name,
                tokens_used=result.tokens_used,
                latency_ms=result.latency_ms,
            )
        return result
