"""Pydantic v2 schemas for scenarios, departments, business concepts, and concept graphs."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict


class DepartmentResponse(BaseModel):
    """Business department summary within a scenario."""

    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID
    scenario_id: uuid.UUID
    slug: str
    name: str
    description: str
    responsibilities: list[str]
    kpis_owned: list[str]
    display_order: int


class DepartmentRelationshipResponse(BaseModel):
    """Directed relationship between two departments."""

    model_config = ConfigDict(extra="forbid")

    id: uuid.UUID
    source_department_id: uuid.UUID
    source_department_slug: str
    target_department_id: uuid.UUID
    target_department_slug: str
    relationship_type: str
    description: str


class ScenarioDepartmentsResponse(BaseModel):
    """All departments and inter-department relationships for a scenario."""

    model_config = ConfigDict(extra="forbid")

    scenario_slug: str
    departments: list[DepartmentResponse]
    relationships: list[DepartmentRelationshipResponse]


class MissionSummaryResponse(BaseModel):
    """Scenario mission overview."""

    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID
    code: str
    title: str
    description: str
    mission_type: str
    sequence_order: int
    target_turn: int
    objectives_json: dict[str, Any]


class ScenarioSummaryResponse(BaseModel):
    """Scenario listing item."""

    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID
    slug: str
    title: str
    subtitle: str | None
    industry: str
    city: str
    currency_code: str
    initial_capital: Decimal
    total_turns: int
    difficulty_level: str
    is_active: bool


class ScenarioDetailResponse(ScenarioSummaryResponse):
    """Full scenario details including operational assumptions, departments, and missions."""

    description: str
    initial_state_config: dict[str, Any]
    departments: list[DepartmentResponse]
    missions: list[MissionSummaryResponse]
    created_at: datetime
    updated_at: datetime


class BusinessConceptResponse(BaseModel):
    """Business concept node representation."""

    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID
    scenario_id: uuid.UUID | None
    department_id: uuid.UUID | None
    department_slug: str | None = None
    slug: str
    name: str
    category: str
    summary: str
    detailed_explanation: str | None
    formula_expression: str | None
    difficulty_level: str


class ConceptRelationshipResponse(BaseModel):
    """Directed relationship edge between two business concepts."""

    model_config = ConfigDict(extra="forbid")

    id: uuid.UUID
    source_concept_id: uuid.UUID
    source_concept_slug: str
    target_concept_id: uuid.UUID
    target_concept_slug: str
    relationship_type: str
    strength: Decimal
    explanation: str | None


class ConceptGraphResponse(BaseModel):
    """Complete concept and department dependency graph for a scenario."""

    model_config = ConfigDict(extra="forbid")

    scenario_slug: str
    departments: list[DepartmentResponse]
    department_relationships: list[DepartmentRelationshipResponse]
    concepts: list[BusinessConceptResponse]
    concept_relationships: list[ConceptRelationshipResponse]
