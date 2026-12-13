"""Startup Idea Studio AI Agent — generates structured, editable Business Model Canvas & assumptions."""

from __future__ import annotations

import json
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.agents.provider import AIProvider, AIProviderResult

STARTUP_STUDIO_SYSTEM_INSTRUCTION = """You are the VentureVerse Startup Idea Studio Architect.

STRICT GROUNDING & HONESTY RULES:
1. Analyze the user's submitted startup idea across any industry (SaaS, FinTech, EdTech, E-commerce, AgriTech, FoodTech, HealthTech, TravelTech, CleanTech, or custom).
2. Clearly separate user-provided facts from AI-generated market assumptions. NEVER present assumptions as verified market facts.
3. If the user supplied partial information, populate follow_up_questions with concrete clarifying questions rather than fabricating unverified details.
4. Generate a structured, realistic Business Model Canvas (value proposition, customer segments, channels, relationships, revenue streams, key resources, key activities, key partners, cost structure) plus competitor assumptions, key risks, and initial strategic recommendations.
5. Return valid JSON strictly matching the schema."""


class StartupIdeaAnalysisOutput(BaseModel):
    """Structured Business Model Canvas and assumption analysis from Gemini."""

    model_config = ConfigDict(extra="forbid")

    tagline: str = Field(min_length=5, max_length=250)
    value_proposition: str = Field(min_length=15, max_length=1500)
    customer_segments: list[str] = Field(min_length=1)
    channels: list[str] = Field(min_length=1)
    customer_relationships: list[str] = Field(min_length=1)
    revenue_streams: list[str] = Field(min_length=1)
    key_resources: list[str] = Field(min_length=1)
    key_activities: list[str] = Field(min_length=1)
    key_partners: list[str] = Field(min_length=1)
    cost_structure: list[str] = Field(min_length=1)
    products_services: list[str] = Field(min_length=1)
    competitor_assumptions: list[str] = Field(default_factory=list)
    key_risks: list[str] = Field(min_length=1)
    ai_recommendations: list[str] = Field(min_length=1)
    follow_up_questions: list[str] = Field(default_factory=list)


class StartupIdeaStudioAgent:
    """Calls Gemini to analyze a startup idea into an editable business model proposal."""

    agent_type = "startup_studio"

    def analyze_idea(
        self,
        *,
        provider: AIProvider,
        idea_payload: dict[str, Any],
        industry_profile: dict[str, Any],
    ) -> AIProviderResult[StartupIdeaAnalysisOutput]:
        user_prompt = json.dumps(
            {
                "task": "Analyze the user's startup idea and generate an editable Business Model Canvas and assumptions.",
                "user_submitted_idea": idea_payload,
                "selected_industry_configuration": industry_profile,
            },
            ensure_ascii=True,
        )
        return provider.generate_structured(
            system_instruction=STARTUP_STUDIO_SYSTEM_INSTRUCTION,
            user_prompt=user_prompt,
            response_schema=StartupIdeaAnalysisOutput,
        )
