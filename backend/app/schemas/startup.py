"""Pydantic v2 schemas for Industry Configurations, Startup Idea Studio, Tutorial, and Specialist AI Advisors."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


# ---------------------------------------------------------------------------
# Industry Configurations
# ---------------------------------------------------------------------------


class IndustryConfigurationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID
    code: str
    name: str
    description: str
    revenue_model: str
    default_currency: str
    pricing_unit_label: str
    capacity_unit_label: str
    default_departments_json: list[dict[str, Any]]
    simulation_defaults_json: dict[str, Any]
    kpi_definitions_json: list[dict[str, Any]]
    crisis_rules_json: list[dict[str, Any]]
    mission_templates_json: list[dict[str, Any]]


# ---------------------------------------------------------------------------
# Startup Idea Studio & Multi-Startup Management
# ---------------------------------------------------------------------------


class StartupIdeaAnalyzeRequest(BaseModel):
    """User-submitted startup idea (partial information is allowed)."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=2, max_length=160)
    idea_summary: str = Field(min_length=15, max_length=3000)
    problem_statement: str | None = Field(default=None, max_length=2000)
    target_customers: str | None = Field(default=None, max_length=1000)
    proposed_solution: str | None = Field(default=None, max_length=2000)
    industry: str = Field(min_length=2, max_length=100)
    industry_code: str | None = Field(default=None, max_length=60)
    business_model_type: str = Field(default="hybrid", max_length=60)
    geographic_market: str = Field(default="India", max_length=120)
    products_or_services: list[str] = Field(default_factory=list)
    revenue_model_notes: str | None = Field(default=None, max_length=1000)
    initial_capital: Decimal = Field(default=Decimal("500000.00"), gt=Decimal("0.00"), le=Decimal("100000000.00"))
    business_goals: str | None = Field(default=None, max_length=1500)


class StartupBusinessModelResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID
    startup_id: uuid.UUID
    value_proposition: str
    customer_segments_json: list[str]
    channels_json: list[str]
    customer_relationships_json: list[str]
    revenue_streams_json: list[str]
    key_resources_json: list[str]
    key_activities_json: list[str]
    key_partners_json: list[str]
    cost_structure_json: list[str]
    products_services_json: list[str]
    competitor_assumptions_json: list[str]
    key_risks_json: list[str]
    ai_recommendations_json: list[str]
    follow_up_questions_json: list[str]
    user_approved: bool
    approved_at: datetime | None
    revision_number: int


class StartupResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID
    owner_user_id: uuid.UUID
    industry_config_id: uuid.UUID
    scenario_id: uuid.UUID
    name: str
    slug: str
    tagline: str | None
    idea_summary: str
    problem_statement: str | None
    target_customers: str | None
    proposed_solution: str | None
    industry_name: str
    business_model_type: str
    geographic_market: str
    revenue_model: str
    initial_capital: Decimal
    currency_code: str
    is_tutorial: bool
    status: str
    configuration_json: dict[str, Any]
    assumptions_json: dict[str, Any]
    created_at: datetime
    updated_at: datetime


class StartupDetailResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    startup: StartupResponse
    industry_config: IndustryConfigurationResponse
    business_model: StartupBusinessModelResponse | None
    active_session_id: uuid.UUID | None = None
    sessions_count: int = 0
    analysis_source: str = "gemini_or_config"


class StartupConfigUpdateRequest(BaseModel):
    """User edits to AI-generated business model, assumptions, or capital prior to approval."""

    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=2, max_length=160)
    tagline: str | None = Field(default=None, max_length=300)
    initial_capital: Decimal | None = Field(default=None, gt=Decimal("0.00"), le=Decimal("100000000.00"))
    geographic_market: str | None = Field(default=None, max_length=120)
    value_proposition: str | None = Field(default=None, min_length=5, max_length=2000)
    customer_segments_json: list[str] | None = None
    channels_json: list[str] | None = None
    revenue_streams_json: list[str] | None = None
    cost_structure_json: list[str] | None = None
    key_resources_json: list[str] | None = None
    key_activities_json: list[str] | None = None
    key_partners_json: list[str] | None = None
    key_risks_json: list[str] | None = None
    configuration_overrides: dict[str, Any] | None = None


class StartupApproveResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    startup: StartupResponse
    business_model: StartupBusinessModelResponse
    session_id: uuid.UUID


class StartupStatusUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["active", "archived"]


# ---------------------------------------------------------------------------
# QuickBite Guided Beginner Tutorial (9 Lessons)
# ---------------------------------------------------------------------------


class TutorialDecisionGuideItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision_name: str
    meaning: str
    why_needed: str
    cost_impact: str
    wrong_decision_risk: str
    affected_metrics: list[str]
    where_to_execute: str
    how_to_verify: str


class TutorialLessonResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    lesson_number: int
    title: str
    summary: str
    concepts_covered: list[str]
    guidance_points: list[str]
    target_route_suffix: str
    target_action_label: str
    decision_guides: list[TutorialDecisionGuideItem] = Field(default_factory=list)


class TutorialProgressResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID
    user_id: uuid.UUID
    startup_id: uuid.UUID | None
    session_id: uuid.UUID | None
    tutorial_slug: str
    current_lesson: int
    completed_lessons_json: list[int]
    skipped_lessons_json: list[int]
    status: str
    started_at: datetime | None
    completed_at: datetime | None
    restart_count: int


class TutorialStateResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str
    subtitle: str
    progress: TutorialProgressResponse | None
    lessons: list[TutorialLessonResponse]
    live_metrics: dict[str, Any]
    completion_summary: dict[str, Any]


class TutorialProgressUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    current_lesson: int | None = Field(default=None, ge=1, le=9)
    complete_lesson: int | None = Field(default=None, ge=1, le=9)
    skip_lesson: int | None = Field(default=None, ge=1, le=9)
    status: Literal["in_progress", "paused", "completed"] | None = None


# ---------------------------------------------------------------------------
# 6 Specialist AI Advisors
# ---------------------------------------------------------------------------

AdvisorRoleLiteral = Literal["strategy", "finance", "marketing", "operations", "hr", "technology"]


class SpecialistAdvisorRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    advisor_role: AdvisorRoleLiteral
    question: str = Field(min_length=5, max_length=2000)


class SpecialistAdvisorOutputResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    advisor_role: str
    executive_summary: str
    recommendations: list[str]
    cited_actual_metrics: dict[str, str]
    assumptions_clearly_labeled: list[str]
    missing_information: list[str]
    suggested_next_workspace: str


class AdvisorRecommendationRecordResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID
    startup_id: uuid.UUID | None
    session_id: uuid.UUID
    user_id: uuid.UUID
    advisor_role: str
    turn_number: int
    summary: str
    recommendations_json: list[str]
    cited_metrics_json: dict[str, str]
    assumptions_json: list[str]
    missing_info_json: list[str]
    status: str
    created_at: datetime


class SpecialistAdvisorResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    recommendation: AdvisorRecommendationRecordResponse
    output: SpecialistAdvisorOutputResponse
    provider_model: str | None = None
    tokens_used: int | None = None
    latency_ms: int | None = None
