"""Scenario discovery, department taxonomy, and concept graph service."""

from __future__ import annotations

import uuid

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.models.scenario import (
    BusinessConcept,
    ConceptRelationship,
    Department,
    DepartmentRelationship,
    Mission,
    Scenario,
)
from app.models.startup import Startup, StartupMembership
from app.models.user import User
from app.schemas.scenario import (
    BusinessConceptResponse,
    ConceptGraphResponse,
    ConceptRelationshipResponse,
    DepartmentRelationshipResponse,
    DepartmentResponse,
    MissionSummaryResponse,
    ScenarioDepartmentsResponse,
    ScenarioDetailResponse,
    ScenarioSummaryResponse,
)


def _user_can_access_private_scenario(db: Session, scenario: Scenario, user: User | None) -> bool:
    """Return True if the user owns or belongs to the private startup linked to this scenario."""
    if user is None:
        return False
    if user.role == "admin":
        return True
    startup = db.scalar(select(Startup).where(Startup.scenario_id == scenario.id))
    if startup is None:
        return False
    if startup.owner_user_id == user.id:
        return True
    membership = db.scalar(
        select(StartupMembership.id).where(
            StartupMembership.startup_id == startup.id,
            StartupMembership.user_id == user.id,
            StartupMembership.is_active.is_(True),
        )
    )
    return membership is not None


def get_accessible_scenario_by_slug(db: Session, slug: str, *, user: User | None = None) -> Scenario:
    """Resolve an active public scenario or a private startup scenario owned by the user."""
    scenario = db.scalar(select(Scenario).where(Scenario.slug == slug))
    if scenario is None:
        raise NotFoundError(f"Scenario '{slug}' was not found.")
    if not scenario.is_active and not _user_can_access_private_scenario(db, scenario, user):
        raise NotFoundError(f"Scenario '{slug}' was not found.")
    return scenario


def _get_scenario_by_slug(db: Session, slug: str, *, user: User | None = None) -> Scenario:
    return get_accessible_scenario_by_slug(db, slug, user=user)


def list_scenarios(db: Session) -> list[ScenarioSummaryResponse]:
    """List all active business simulation scenarios."""
    rows = db.scalars(select(Scenario).where(Scenario.is_active.is_(True)).order_by(Scenario.title)).all()
    return [ScenarioSummaryResponse.model_validate(row) for row in rows]


def get_scenario_detail(db: Session, slug: str, *, user: User | None = None) -> ScenarioDetailResponse:
    """Return full scenario details, departments, and missions."""
    scenario = _get_scenario_by_slug(db, slug, user=user)
    departments = db.scalars(
        select(Department)
        .where(Department.scenario_id == scenario.id)
        .order_by(Department.display_order)
    ).all()
    missions = db.scalars(
        select(Mission)
        .where(Mission.scenario_id == scenario.id)
        .order_by(Mission.sequence_order)
    ).all()
    return ScenarioDetailResponse(
        id=scenario.id,
        slug=scenario.slug,
        title=scenario.title,
        subtitle=scenario.subtitle,
        description=scenario.description,
        industry=scenario.industry,
        city=scenario.city,
        currency_code=scenario.currency_code,
        initial_capital=scenario.initial_capital,
        total_turns=scenario.total_turns,
        difficulty_level=scenario.difficulty_level,
        is_active=scenario.is_active,
        initial_state_config=scenario.initial_state_config,
        departments=[DepartmentResponse.model_validate(d) for d in departments],
        missions=[MissionSummaryResponse.model_validate(m) for m in missions],
        created_at=scenario.created_at,
        updated_at=scenario.updated_at,
    )


def get_scenario_departments(db: Session, slug: str, *, user: User | None = None) -> ScenarioDepartmentsResponse:
    """Return all departments and directed inter-department relationships for a scenario."""
    scenario = _get_scenario_by_slug(db, slug, user=user)
    departments = db.scalars(
        select(Department)
        .where(Department.scenario_id == scenario.id)
        .order_by(Department.display_order)
    ).all()
    dept_ids = [d.id for d in departments]
    slug_by_id: dict[uuid.UUID, str] = {d.id: d.slug for d in departments}

    relationships: list[DepartmentRelationshipResponse] = []
    if dept_ids:
        rels = db.scalars(
            select(DepartmentRelationship).where(
                DepartmentRelationship.source_department_id.in_(dept_ids),
                DepartmentRelationship.target_department_id.in_(dept_ids),
            )
        ).all()
        relationships = [
            DepartmentRelationshipResponse(
                id=rel.id,
                source_department_id=rel.source_department_id,
                source_department_slug=slug_by_id[rel.source_department_id],
                target_department_id=rel.target_department_id,
                target_department_slug=slug_by_id[rel.target_department_id],
                relationship_type=rel.relationship_type,
                description=rel.description,
            )
            for rel in rels
        ]

    return ScenarioDepartmentsResponse(
        scenario_slug=scenario.slug,
        departments=[DepartmentResponse.model_validate(d) for d in departments],
        relationships=relationships,
    )


def get_scenario_concepts(
    db: Session,
    slug: str,
    *,
    category: str | None = None,
    department_slug: str | None = None,
    user: User | None = None,
) -> list[BusinessConceptResponse]:
    """Return scenario-scoped and global business concepts with optional filtering."""
    scenario = _get_scenario_by_slug(db, slug, user=user)
    departments = db.scalars(select(Department).where(Department.scenario_id == scenario.id)).all()
    dept_slug_by_id = {d.id: d.slug for d in departments}
    dept_id_by_slug = {d.slug: d.id for d in departments}

    stmt = select(BusinessConcept).where(
        or_(BusinessConcept.scenario_id == scenario.id, BusinessConcept.scenario_id.is_(None))
    )
    if category:
        stmt = stmt.where(BusinessConcept.category == category.strip().lower())
    if department_slug:
        target_dept_id = dept_id_by_slug.get(department_slug.strip().lower())
        if target_dept_id is None:
            return []
        stmt = stmt.where(BusinessConcept.department_id == target_dept_id)

    concepts = db.scalars(stmt.order_by(BusinessConcept.name)).all()
    # Custom startup scenarios inherit core business concepts from the active reference catalog when none are custom-seeded.
    if not concepts and not scenario.is_active and not department_slug:
        ref_stmt = select(BusinessConcept).join(Scenario, BusinessConcept.scenario_id == Scenario.id).where(
            Scenario.is_active.is_(True)
        )
        if category:
            ref_stmt = ref_stmt.where(BusinessConcept.category == category.strip().lower())
        concepts = db.scalars(ref_stmt.order_by(BusinessConcept.name)).all()
    return [
        BusinessConceptResponse(
            id=c.id,
            scenario_id=c.scenario_id,
            department_id=c.department_id,
            department_slug=dept_slug_by_id.get(c.department_id) if c.department_id else None,
            slug=c.slug,
            name=c.name,
            category=c.category,
            summary=c.summary,
            detailed_explanation=c.detailed_explanation,
            formula_expression=c.formula_expression,
            difficulty_level=c.difficulty_level,
        )
        for c in concepts
    ]


def get_scenario_concept_graph(db: Session, slug: str, *, user: User | None = None) -> ConceptGraphResponse:
    """Return the complete department + business concept dependency graph for a scenario."""
    dept_payload = get_scenario_departments(db, slug, user=user)
    concepts = get_scenario_concepts(db, slug, user=user)
    concept_ids = [c.id for c in concepts]
    concept_slug_by_id = {c.id: c.slug for c in concepts}

    concept_edges: list[ConceptRelationshipResponse] = []
    if concept_ids:
        rels = db.scalars(
            select(ConceptRelationship).where(
                ConceptRelationship.source_concept_id.in_(concept_ids),
                ConceptRelationship.target_concept_id.in_(concept_ids),
            )
        ).all()
        concept_edges = [
            ConceptRelationshipResponse(
                id=rel.id,
                source_concept_id=rel.source_concept_id,
                source_concept_slug=concept_slug_by_id[rel.source_concept_id],
                target_concept_id=rel.target_concept_id,
                target_concept_slug=concept_slug_by_id[rel.target_concept_id],
                relationship_type=rel.relationship_type,
                strength=rel.strength,
                explanation=rel.explanation,
            )
            for rel in rels
        ]

    return ConceptGraphResponse(
        scenario_slug=slug,
        departments=dept_payload.departments,
        department_relationships=dept_payload.relationships,
        concepts=concepts,
        concept_relationships=concept_edges,
    )
