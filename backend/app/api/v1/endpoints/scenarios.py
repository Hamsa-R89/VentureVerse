"""Authenticated scenario discovery, departments, and concept graph endpoints under /api/v1/scenarios."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db_session
from app.models.user import User
from app.schemas.framework import LearningJourneyResponse
from app.schemas.scenario import (
    BusinessConceptResponse,
    ConceptGraphResponse,
    ScenarioDepartmentsResponse,
    ScenarioDetailResponse,
    ScenarioSummaryResponse,
)
from app.services import framework_service, scenario_service

router = APIRouter(prefix="/scenarios", tags=["Scenarios & Concepts"])


@router.get(
    "/journeys",
    response_model=list[LearningJourneyResponse],
    status_code=status.HTTP_200_OK,
    summary="List official VentureVerse learning journeys",
)
def list_learning_journeys(
    _current_user: User = Depends(get_current_user),
) -> list[LearningJourneyResponse]:
    """Return the three official VentureVerse learning journeys (Connect the Dots, Decision Arena, Theory to Reality)."""
    return framework_service.list_learning_journeys()


@router.get(
    "",
    response_model=list[ScenarioSummaryResponse],
    status_code=status.HTTP_200_OK,
    summary="List active simulation scenarios",
)
def list_scenarios(
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> list[ScenarioSummaryResponse]:
    """Return all active VentureVerse scenarios."""
    return scenario_service.list_scenarios(db)


@router.get(
    "/{slug}",
    response_model=ScenarioDetailResponse,
    status_code=status.HTTP_200_OK,
    summary="Get full scenario details",
)
def get_scenario(
    slug: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> ScenarioDetailResponse:
    """Return full details, initial conditions, departments, and missions for a scenario."""
    return scenario_service.get_scenario_detail(db, slug, user=current_user)


@router.get(
    "/{slug}/departments",
    response_model=ScenarioDepartmentsResponse,
    status_code=status.HTTP_200_OK,
    summary="List scenario departments and inter-department relationships",
)
def get_scenario_departments(
    slug: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> ScenarioDepartmentsResponse:
    """Return the five business departments and their operational/financial relationships."""
    return scenario_service.get_scenario_departments(db, slug, user=current_user)


@router.get(
    "/{slug}/concepts",
    response_model=list[BusinessConceptResponse],
    status_code=status.HTTP_200_OK,
    summary="List business concepts for a scenario",
)
def get_scenario_concepts(
    slug: str,
    category: str | None = Query(default=None, max_length=80),
    department_slug: str | None = Query(default=None, max_length=60),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> list[BusinessConceptResponse]:
    """Return business concepts for the scenario, optionally filtered by category or department."""
    return scenario_service.get_scenario_concepts(
        db,
        slug,
        category=category,
        department_slug=department_slug,
        user=current_user,
    )


@router.get(
    "/{slug}/concept-graph",
    response_model=ConceptGraphResponse,
    status_code=status.HTTP_200_OK,
    summary="Get full business concept and department dependency graph",
)
def get_scenario_concept_graph(
    slug: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> ConceptGraphResponse:
    """Return all department and concept nodes plus directed dependency edges."""
    return scenario_service.get_scenario_concept_graph(db, slug, user=current_user)
