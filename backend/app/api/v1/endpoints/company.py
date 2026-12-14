"""Company-Life Simulator API endpoints: employees, threaded messages, assignments, NL decisions."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db_session
from app.models.user import User
from app.schemas.company import (
    CompanyEmployeeResponse,
    CompanyMessageResponse,
    CompanyStateResponse,
    ConfirmDecisionResponse,
    HireEmployeeRequest,
    NaturalLanguageDecisionResponse,
    ProposeNaturalDecisionRequest,
    SendCompanyMessageRequest,
    SendCompanyMessageResponse,
)
from app.schemas.dynamic_scenarios import (
    CompanyScenarioEventResponse,
    DiscussScenarioRequest,
    DiscussScenarioResponse,
    EscalationCheckResponse,
    GenerateScenarioRequest,
    ResolveScenarioRequest,
    ResolveScenarioResponse,
)
from app.schemas.founder_gameplay import (
    AdvanceDelegationRequest,
    AdvanceJourneyStageRequest,
    BoardroomFinalizeRequest,
    BoardroomRespondRequest,
    CreateDelegationRequest,
    DelegatedTaskResponse,
    DepartmentActionRequest,
    DepartmentActionResponse,
    FounderJourneyResponse,
    MultiDeptCrisisResponse,
    ProjectBudgetRequest,
    ResolveMultiDeptCrisisRequest,
    StakeholderMeetingResponse,
)
from app.services.company_life_service import (
    cancel_natural_decision,
    confirm_natural_decision,
    get_company_state,
    hire_company_employee,
    mark_message_read,
    propose_natural_decision,
    send_company_message,
)
from app.services.dynamic_scenario_service import (
    check_and_escalate_unresolved_scenarios,
    discuss_scenario_event,
    generate_dynamic_scenario_event,
    list_scenario_events,
    resolve_scenario_event,
)
from app.services.founder_gameplay_service import (
    advance_delegated_task,
    advance_journey_stage,
    create_delegated_task,
    evaluate_or_get_multi_dept_crisis,
    execute_department_action,
    finalize_boardroom_meeting,
    get_founder_journey,
    get_or_create_boardroom_meeting,
    list_delegated_tasks,
    resolve_multi_dept_crisis,
    respond_to_boardroom_meeting,
    save_project_budget,
)

router = APIRouter(prefix="/company", tags=["company-life"])


@router.get("/state", response_model=CompanyStateResponse)
def read_company_state(
    session_id: uuid.UUID | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> CompanyStateResponse:
    """Return full synchronized Company-Life state (roster, inbox, assignments, pending NL decisions, room activity)."""
    return get_company_state(db, current_user, session_id=session_id)


@router.post("/messages", response_model=SendCompanyMessageResponse, status_code=status.HTTP_201_CREATED)
def post_company_message(
    payload: SendCompanyMessageRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> SendCompanyMessageResponse:
    """Send a natural-language message to a company manager/employee and receive a grounded reply + optional decision proposal."""
    return send_company_message(db, current_user, payload)


@router.post("/messages/{message_id}/read", response_model=CompanyMessageResponse)
def read_company_message(
    message_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> CompanyMessageResponse:
    """Mark a company message as read."""
    return mark_message_read(db, current_user, message_id)


@router.post(
    "/decisions/propose",
    response_model=NaturalLanguageDecisionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_natural_decision_proposal(
    payload: ProposeNaturalDecisionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> NaturalLanguageDecisionResponse:
    """Parse and validate a natural-language business instruction into a pending confirmation proposal."""
    return propose_natural_decision(db, current_user, payload)


@router.post("/decisions/{decision_id}/confirm", response_model=ConfirmDecisionResponse)
def confirm_natural_decision_endpoint(
    decision_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> ConfirmDecisionResponse:
    """Explicitly confirm and execute a validated natural-language decision in the deterministic simulation engine."""
    return confirm_natural_decision(db, current_user, decision_id)


@router.post("/decisions/{decision_id}/cancel", response_model=NaturalLanguageDecisionResponse)
def cancel_natural_decision_endpoint(
    decision_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> NaturalLanguageDecisionResponse:
    """Cancel a pending natural-language decision proposal safely."""
    return cancel_natural_decision(db, current_user, decision_id)


@router.post("/employees/hire", response_model=CompanyEmployeeResponse, status_code=status.HTTP_201_CREATED)
def hire_employee_endpoint(
    payload: HireEmployeeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> CompanyEmployeeResponse:
    """Hire a new employee into a company department after validating cash runway."""
    return hire_company_employee(db, current_user, payload)


# --- 15-Stage Guided Founder Journey & Project Budget ---

@router.get("/journey", response_model=FounderJourneyResponse)
def read_founder_journey(
    session_id: uuid.UUID | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> FounderJourneyResponse:
    return get_founder_journey(db, current_user, session_id=session_id)


@router.post("/journey/budget", response_model=FounderJourneyResponse)
def save_founder_project_budget(
    payload: ProjectBudgetRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> FounderJourneyResponse:
    return save_project_budget(db, current_user, payload)


@router.post("/journey/advance", response_model=FounderJourneyResponse)
def advance_founder_journey_stage(
    payload: AdvanceJourneyStageRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> FounderJourneyResponse:
    return advance_journey_stage(db, current_user, payload)


# --- Real Employee Delegation ---

@router.get("/delegations", response_model=list[DelegatedTaskResponse])
def read_delegations(
    session_id: uuid.UUID | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> list[DelegatedTaskResponse]:
    return list_delegated_tasks(db, current_user, session_id=session_id)


@router.post("/delegations", response_model=DelegatedTaskResponse, status_code=status.HTTP_201_CREATED)
def post_delegation(
    payload: CreateDelegationRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> DelegatedTaskResponse:
    return create_delegated_task(db, current_user, payload)


@router.post("/delegations/{task_id}/advance", response_model=DelegatedTaskResponse)
def advance_delegation_endpoint(
    task_id: uuid.UUID,
    payload: AdvanceDelegationRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> DelegatedTaskResponse:
    return advance_delegated_task(db, current_user, task_id, payload)


# --- Interactive Stakeholder Boardroom Gameplay ---

@router.get("/boardroom", response_model=StakeholderMeetingResponse)
def read_boardroom_meeting(
    session_id: uuid.UUID | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> StakeholderMeetingResponse:
    return get_or_create_boardroom_meeting(db, current_user, session_id=session_id)


@router.post("/boardroom/{meeting_id}/respond", response_model=StakeholderMeetingResponse)
def respond_boardroom_endpoint(
    meeting_id: uuid.UUID,
    payload: BoardroomRespondRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> StakeholderMeetingResponse:
    return respond_to_boardroom_meeting(db, current_user, meeting_id, payload)


@router.post("/boardroom/{meeting_id}/finalize", response_model=StakeholderMeetingResponse)
def finalize_boardroom_endpoint(
    meeting_id: uuid.UUID,
    payload: BoardroomFinalizeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> StakeholderMeetingResponse:
    return finalize_boardroom_meeting(db, current_user, meeting_id, payload)


# --- State-Driven Multi-Department Crisis Gameplay ---

@router.post("/crises/evaluate", response_model=MultiDeptCrisisResponse)
def evaluate_crisis_endpoint(
    session_id: uuid.UUID | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> MultiDeptCrisisResponse:
    return evaluate_or_get_multi_dept_crisis(db, current_user, session_id=session_id)


@router.post("/crises/{crisis_id}/resolve", response_model=MultiDeptCrisisResponse)
def resolve_crisis_endpoint(
    crisis_id: uuid.UUID,
    payload: ResolveMultiDeptCrisisRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> MultiDeptCrisisResponse:
    return resolve_multi_dept_crisis(db, current_user, crisis_id, payload)


# --- Real 7-Department Workflow Actions ---

@router.post("/departments/action", response_model=DepartmentActionResponse)
def department_action_endpoint(
    payload: DepartmentActionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> DepartmentActionResponse:
    return execute_department_action(db, current_user, payload)


# --- Dynamic Startup-Specific Questions, Conversations & Real-World Problems ---

@router.get("/scenarios", response_model=list[CompanyScenarioEventResponse])
def list_dynamic_scenarios_endpoint(
    session_id: uuid.UUID | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    category: str | None = Query(default=None),
    department: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> list[CompanyScenarioEventResponse]:
    """List persisted dynamic business scenarios, problems, and stakeholder conversations."""
    return list_scenario_events(
        db,
        current_user,
        session_id=session_id,
        status_filter=status_filter,
        category=category,
        department=department,
    )


@router.post(
    "/scenarios/generate",
    response_model=CompanyScenarioEventResponse,
    status_code=status.HTTP_201_CREATED,
)
def generate_dynamic_scenario_endpoint(
    payload: GenerateScenarioRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> CompanyScenarioEventResponse:
    """Dynamically generate a context-aware, non-repeating startup-specific question or business problem."""
    return generate_dynamic_scenario_event(db, current_user, payload)


@router.post("/scenarios/{event_id}/discuss", response_model=DiscussScenarioResponse)
def discuss_dynamic_scenario_endpoint(
    event_id: uuid.UUID,
    payload: DiscussScenarioRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> DiscussScenarioResponse:
    """Hold a multi-turn discussion with the stakeholder and receive a contextual follow-up question."""
    return discuss_scenario_event(db, current_user, event_id, payload)


@router.post("/scenarios/{event_id}/resolve", response_model=ResolveScenarioResponse)
def resolve_dynamic_scenario_endpoint(
    event_id: uuid.UUID,
    payload: ResolveScenarioRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> ResolveScenarioResponse:
    """Execute a chosen option or custom founder decision, applying real simulation consequences."""
    return resolve_scenario_event(db, current_user, event_id, payload)


@router.post("/scenarios/escalate-check", response_model=EscalationCheckResponse)
def escalate_unresolved_scenarios_endpoint(
    session_id: uuid.UUID | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> EscalationCheckResponse:
    """Escalate unresolved high/critical business problems with realistic consequences."""
    return check_and_escalate_unresolved_scenarios(db, current_user, session_id=session_id)
