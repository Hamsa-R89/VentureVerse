"""Startup Idea Studio, Multi-Startup Portfolio, and Specialist AI Advisor service."""

from __future__ import annotations

import logging
import re
import uuid
from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.agents.provider import AIProvider
from app.agents.specialist_advisors import SpecialistAdvisorAgent
from app.agents.startup_studio_agent import StartupIdeaAnalysisOutput, StartupIdeaStudioAgent
from app.core.exceptions import (
    AIProviderUnavailableError,
    AuthorizationError,
    BadRequestError,
    NotFoundError,
)
from app.models.learning import AgentInteraction
from app.models.scenario import Department, Mission, Scenario
from app.models.session import BusinessState, GameSession
from app.models.startup import (
    AdvisorRecommendation,
    IndustryConfiguration,
    Startup,
    StartupBusinessModel,
    StartupMembership,
)
from app.models.user import User
from app.orchestrator.context_builder import build_session_business_context
from app.schemas.startup import (
    AdvisorRecommendationRecordResponse,
    IndustryConfigurationResponse,
    SpecialistAdvisorOutputResponse,
    SpecialistAdvisorRequest,
    SpecialistAdvisorResponse,
    StartupApproveResponse,
    StartupBusinessModelResponse,
    StartupConfigUpdateRequest,
    StartupDetailResponse,
    StartupIdeaAnalyzeRequest,
    StartupResponse,
)
from app.services import industry_service, session_service

logger = logging.getLogger(__name__)

_studio_agent = StartupIdeaStudioAgent()
_advisor_agent = SpecialistAdvisorAgent()


def _slugify(text: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", text.strip().lower()).strip("-")
    base = base[:60] or "startup"
    return f"{base}-{uuid.uuid4().hex[:8]}"


def _require_startup_access(db: Session, startup_id: uuid.UUID, user: User) -> Startup:
    startup = db.get(Startup, startup_id)
    if startup is None:
        raise NotFoundError("Startup not found.")
    if startup.owner_user_id == user.id or user.role == "admin":
        return startup
    membership = db.scalar(
        select(StartupMembership).where(
            StartupMembership.startup_id == startup.id,
            StartupMembership.user_id == user.id,
            StartupMembership.is_active.is_(True),
        )
    )
    if membership is None:
        raise AuthorizationError("You do not have permission to access this startup.")
    return startup


def _build_template_proposal(
    payload: StartupIdeaAnalyzeRequest,
    industry_cfg: IndustryConfiguration,
) -> StartupIdeaAnalysisOutput:
    """Structured, honest industry-template proposal used only if Gemini is unconfigured/unavailable."""
    products = payload.products_or_services or [f"{payload.name} Core Offering"]
    follow_ups: list[str] = [
        "Note: Live Gemini AI analysis was unavailable; this editable draft was initialized from your industry template.",
    ]
    if not payload.problem_statement:
        follow_ups.append("What specific pain point do your target customers face today?")
    if not payload.target_customers:
        follow_ups.append("Who is your primary paying customer segment and what is their willingness to pay?")
    if not payload.revenue_model_notes:
        follow_ups.append(f"Confirm your pricing strategy for the {industry_cfg.revenue_model} revenue model.")

    return StartupIdeaAnalysisOutput(
        tagline=f"{payload.name} — {industry_cfg.name} venture for {payload.geographic_market}",
        value_proposition=(
            payload.proposed_solution
            or f"Delivering {payload.idea_summary[:200]} tailored for {payload.geographic_market}."
        ),
        customer_segments=[payload.target_customers or f"Early adopters in {payload.geographic_market}"],
        channels=["Digital Acquisition", "Referral & Community", "Direct Sales / Partnerships"],
        customer_relationships=["Self-serve onboarding", "Customer success & retention loops"],
        revenue_streams=[payload.revenue_model_notes or f"Primary revenue via {industry_cfg.revenue_model}"],
        key_resources=["Seed capital", "Core technology platform", "Operations & delivery team"],
        key_activities=["Product development", "Customer acquisition", "Capacity & quality management"],
        key_partners=["Cloud & payment providers", "Local distribution partners"],
        cost_structure=[
            f"Fixed monthly overhead (~₹{industry_cfg.simulation_defaults_json.get('base_fixed_overhead', '60000')})",
            "Customer acquisition & marketing spend",
            "Variable fulfilment & service costs",
        ],
        products_services=products,
        competitor_assumptions=[
            f"Assumption: Existing {payload.industry} incumbents compete on price and distribution in {payload.geographic_market}."
        ],
        key_risks=[
            "Customer acquisition cost exceeding unit margin",
            "Operational capacity bottlenecks during rapid demand growth",
            "Cash runway exhaustion before achieving positive unit economics",
        ],
        ai_recommendations=[
            "Review and customize every business model assumption before approving launch.",
            "Validate pricing and capacity balance in Turn 1 before scaling marketing spend.",
        ],
        follow_up_questions=follow_ups,
    )


def list_industries(db: Session) -> list[IndustryConfigurationResponse]:
    rows = industry_service.ensure_industry_configurations_seeded(db)
    return [IndustryConfigurationResponse.model_validate(r) for r in rows]


def analyze_and_create_draft_startup(
    db: Session,
    user: User,
    payload: StartupIdeaAnalyzeRequest,
    *,
    provider: AIProvider,
) -> StartupDetailResponse:
    """Analyze a user's startup idea, generate an editable business model, and persist a DRAFT startup."""
    industry_code = payload.industry_code or industry_service.infer_industry_code(payload.industry)
    try:
        industry_cfg = industry_service.get_industry_config_by_code(db, industry_code)
    except NotFoundError:
        industry_cfg = industry_service.get_industry_config_by_code(db, "custom")

    analysis_source = "gemini_live"
    try:
        ai_res = _studio_agent.analyze_idea(
            provider=provider,
            idea_payload=payload.model_dump(mode="json"),
            industry_profile={
                "code": industry_cfg.code,
                "name": industry_cfg.name,
                "revenue_model": industry_cfg.revenue_model,
                "pricing_unit_label": industry_cfg.pricing_unit_label,
                "capacity_unit_label": industry_cfg.capacity_unit_label,
                "departments": industry_cfg.default_departments_json,
            },
        )
        proposal = ai_res.parsed
    except AIProviderUnavailableError:
        logger.warning("Gemini unavailable during Startup Idea Studio analysis; using explicit industry template draft.")
        proposal = _build_template_proposal(payload, industry_cfg)
        analysis_source = "industry_template_fallback"

    slug = _slugify(payload.name)
    sim_defaults = dict(industry_cfg.simulation_defaults_json or {})
    sim_defaults["industry_code"] = industry_cfg.code
    sim_defaults["revenue_model"] = industry_cfg.revenue_model
    sim_defaults["startup_name"] = payload.name

    # Create a dedicated private scenario for this startup (is_active=False until approved, so it won't pollute global public catalog)
    scenario = Scenario(
        slug=f"startup-{slug}",
        title=payload.name,
        subtitle=proposal.tagline[:300],
        description=payload.idea_summary,
        industry=payload.industry,
        city=payload.geographic_market,
        currency_code=industry_cfg.default_currency,
        initial_capital=payload.initial_capital,
        total_turns=12,
        difficulty_level="standard",
        is_active=False,
        initial_state_config=sim_defaults,
    )
    db.add(scenario)
    db.flush()

    # Seed industry-configured dynamic departments for this startup's scenario
    for idx, dept_spec in enumerate(industry_cfg.default_departments_json or [], start=1):
        db.add(
            Department(
                scenario_id=scenario.id,
                slug=str(dept_spec.get("slug", f"dept_{idx}")),
                name=str(dept_spec.get("name", f"Department {idx}")),
                description=str(dept_spec.get("description", "Startup functional department.")),
                responsibilities=list(dept_spec.get("responsibilities", [dept_spec.get("description", "Core operations")])),
                kpis_owned=list(dept_spec.get("kpis", [])),
                display_order=idx,
            )
        )

    # Seed industry-configured missions for this startup's scenario
    for idx, m_spec in enumerate(industry_cfg.mission_templates_json or [], start=1):
        db.add(
            Mission(
                scenario_id=scenario.id,
                code=str(m_spec.get("code", f"M{idx}_STARTUP_MILESTONE")),
                title=str(m_spec.get("title", f"Milestone {idx}")),
                description=f"Achieve {m_spec.get('title', 'milestone')} for {payload.name} ({industry_cfg.name}).",
                mission_type=str(m_spec.get("mission_type", "operations")),
                sequence_order=idx,
                target_turn=int(m_spec.get("target_turn", idx)),
                objectives_json={"industry_code": industry_cfg.code},
            )
        )

    startup = Startup(
        owner_user_id=user.id,
        industry_config_id=industry_cfg.id,
        scenario_id=scenario.id,
        name=payload.name,
        slug=slug,
        tagline=proposal.tagline[:300],
        idea_summary=payload.idea_summary,
        problem_statement=payload.problem_statement,
        target_customers=payload.target_customers,
        proposed_solution=payload.proposed_solution,
        industry_name=payload.industry,
        business_model_type=payload.business_model_type,
        geographic_market=payload.geographic_market,
        revenue_model=industry_cfg.revenue_model,
        initial_capital=payload.initial_capital,
        currency_code=industry_cfg.default_currency,
        is_tutorial=False,
        status="draft",
        configuration_json=sim_defaults,
        assumptions_json={
            "user_provided_facts": {
                "industry": payload.industry,
                "geographic_market": payload.geographic_market,
                "initial_capital": str(payload.initial_capital),
                "business_goals": payload.business_goals,
            },
            "ai_generated_assumptions": proposal.competitor_assumptions,
            "modeling_boundaries": (
                "Deterministic simulation models cash flow, unit/subscription economics, capacity, acquisition, and retention. "
                "External macro shocks or regulatory approvals outside configured rules are not automatically simulated."
            ),
        },
    )
    db.add(startup)
    db.flush()

    db.add(
        StartupMembership(
            startup_id=startup.id,
            user_id=user.id,
            member_role="founder",
            is_active=True,
        )
    )

    business_model = StartupBusinessModel(
        startup_id=startup.id,
        value_proposition=proposal.value_proposition,
        customer_segments_json=proposal.customer_segments,
        channels_json=proposal.channels,
        customer_relationships_json=proposal.customer_relationships,
        revenue_streams_json=proposal.revenue_streams,
        key_resources_json=proposal.key_resources,
        key_activities_json=proposal.key_activities,
        key_partners_json=proposal.key_partners,
        cost_structure_json=proposal.cost_structure,
        products_services_json=proposal.products_services,
        competitor_assumptions_json=proposal.competitor_assumptions,
        key_risks_json=proposal.key_risks,
        ai_recommendations_json=proposal.ai_recommendations,
        follow_up_questions_json=proposal.follow_up_questions,
        user_approved=False,
        revision_number=1,
    )
    db.add(business_model)
    db.commit()
    db.refresh(startup)
    db.refresh(business_model)

    return StartupDetailResponse(
        startup=StartupResponse.model_validate(startup),
        industry_config=IndustryConfigurationResponse.model_validate(industry_cfg),
        business_model=StartupBusinessModelResponse.model_validate(business_model),
        active_session_id=None,
        sessions_count=0,
        analysis_source=analysis_source,
    )


def list_user_startups(db: Session, user: User) -> list[StartupDetailResponse]:
    """List all startups owned by or shared with the authenticated user."""
    member_startup_ids = list(
        db.scalars(
            select(StartupMembership.startup_id).where(
                StartupMembership.user_id == user.id,
                StartupMembership.is_active.is_(True),
            )
        ).all()
    )
    startups = list(
        db.scalars(
            select(Startup)
            .where((Startup.owner_user_id == user.id) | (Startup.id.in_(member_startup_ids)))
            .order_by(Startup.created_at.desc())
        ).all()
    )
    results: list[StartupDetailResponse] = []
    for st in startups:
        results.append(get_startup_detail(db, user, st.id))
    return results


def get_startup_detail(db: Session, user: User, startup_id: uuid.UUID) -> StartupDetailResponse:
    startup = _require_startup_access(db, startup_id, user)
    industry_cfg = db.get(IndustryConfiguration, startup.industry_config_id)
    assert industry_cfg is not None
    bm = db.scalar(select(StartupBusinessModel).where(StartupBusinessModel.startup_id == startup.id))
    latest_session = db.scalar(
        select(GameSession)
        .where(GameSession.startup_id == startup.id, GameSession.user_id == user.id)
        .order_by(GameSession.created_at.desc())
        .limit(1)
    )
    sessions_count = int(
        db.scalar(
            select(func.count(GameSession.id)).where(
                GameSession.startup_id == startup.id, GameSession.user_id == user.id
            )
        )
        or 0
    )
    return StartupDetailResponse(
        startup=StartupResponse.model_validate(startup),
        industry_config=IndustryConfigurationResponse.model_validate(industry_cfg),
        business_model=StartupBusinessModelResponse.model_validate(bm) if bm else None,
        active_session_id=latest_session.id if latest_session else None,
        sessions_count=sessions_count,
    )


def update_startup_config(
    db: Session,
    user: User,
    startup_id: uuid.UUID,
    payload: StartupConfigUpdateRequest,
) -> StartupDetailResponse:
    """Allow the founder to edit AI-generated business model, capital, and operating assumptions."""
    startup = _require_startup_access(db, startup_id, user)
    bm = db.scalar(select(StartupBusinessModel).where(StartupBusinessModel.startup_id == startup.id))
    scenario = db.get(Scenario, startup.scenario_id)

    if payload.name is not None:
        startup.name = payload.name
        if scenario:
            scenario.title = payload.name
    if payload.tagline is not None:
        startup.tagline = payload.tagline
    if payload.initial_capital is not None:
        startup.initial_capital = payload.initial_capital
        if scenario:
            scenario.initial_capital = payload.initial_capital
    if payload.geographic_market is not None:
        startup.geographic_market = payload.geographic_market
        if scenario:
            scenario.city = payload.geographic_market
    if payload.configuration_overrides:
        merged = dict(startup.configuration_json or {})
        merged.update(payload.configuration_overrides)
        startup.configuration_json = merged
        if scenario:
            scenario.initial_state_config = merged

    if bm is not None:
        changed_bm = False
        for field_name in (
            "value_proposition",
            "customer_segments_json",
            "channels_json",
            "revenue_streams_json",
            "cost_structure_json",
            "key_resources_json",
            "key_activities_json",
            "key_partners_json",
            "key_risks_json",
        ):
            val = getattr(payload, field_name)
            if val is not None:
                setattr(bm, field_name, val)
                changed_bm = True
        if changed_bm:
            bm.revision_number += 1

    db.commit()
    return get_startup_detail(db, user, startup.id)


def approve_and_launch_startup(db: Session, user: User, startup_id: uuid.UUID) -> StartupApproveResponse:
    """Require explicit user approval before activating a startup and initializing its playable simulation session."""
    startup = _require_startup_access(db, startup_id, user)
    bm = db.scalar(select(StartupBusinessModel).where(StartupBusinessModel.startup_id == startup.id))
    scenario = db.get(Scenario, startup.scenario_id)
    if bm is None or scenario is None:
        raise NotFoundError("Startup business model or scenario configuration is missing.")

    now = datetime.now(timezone.utc)
    bm.user_approved = True
    bm.approved_at = now
    startup.status = "active"
    scenario.initial_capital = startup.initial_capital
    scenario.initial_state_config = dict(startup.configuration_json or {})
    db.commit()

    # Initialize independent playable GameSession linked to startup_id
    session_detail = session_service._create_session_for_scenario(db, user, scenario)
    gs = db.get(GameSession, session_detail.id)
    if gs is not None:
        gs.startup_id = startup.id
        db.commit()

    db.refresh(startup)
    db.refresh(bm)
    return StartupApproveResponse(
        startup=StartupResponse.model_validate(startup),
        business_model=StartupBusinessModelResponse.model_validate(bm),
        session_id=session_detail.id,
    )


def update_startup_status(db: Session, user: User, startup_id: uuid.UUID, status: str) -> StartupDetailResponse:
    """Archive or reopen an owned startup safely without deleting historical sessions."""
    startup = _require_startup_access(db, startup_id, user)
    if startup.status == "draft" and status == "active":
        raise BadRequestError("Draft startups must be explicitly approved before activation.", code="approval_required")
    startup.status = status
    db.commit()
    return get_startup_detail(db, user, startup.id)


def consult_specialist_advisor(
    db: Session,
    user: User,
    session_id: uuid.UUID,
    payload: SpecialistAdvisorRequest,
    *,
    provider: AIProvider,
) -> SpecialistAdvisorResponse:
    """Consult one of the 6 specialist AI advisors grounded strictly in the owned session's persisted data."""
    gs = db.get(GameSession, session_id)
    if gs is None:
        raise NotFoundError("Game session not found.")
    if gs.user_id != user.id:
        raise AuthorizationError("You do not have permission to access this game session.")
    scenario = db.get(Scenario, gs.scenario_id)
    state = db.scalar(select(BusinessState).where(BusinessState.session_id == gs.id))
    if scenario is None or state is None:
        raise NotFoundError("Session scenario or business state not found.")

    startup_context = build_session_business_context(db, gs, scenario, state)
    startup_context["startup_id"] = str(gs.startup_id) if gs.startup_id else None
    startup_context["industry"] = scenario.industry
    startup_context["revenue_model"] = (state.extra_metrics or {}).get("revenue_model", "commission_delivery")
    startup_context["industry_kpis"] = (state.extra_metrics or {}).get("industry_kpis", {})

    # Enrich advisor context with recent live company scenarios and prior advisor recommendations for continuity
    from app.models.company import CompanyScenarioEvent

    recent_events = list(
        db.scalars(
            select(CompanyScenarioEvent)
            .where(CompanyScenarioEvent.session_id == gs.id)
            .order_by(CompanyScenarioEvent.created_at.desc())
            .limit(5)
        ).all()
    )
    startup_context["recent_company_scenarios"] = [
        {
            "title": ev.title,
            "department": ev.department,
            "category": ev.category,
            "status": ev.status,
            "selected_option": ev.selected_option_key,
            "learning_feedback": ev.learning_feedback,
        }
        for ev in recent_events
    ]
    prior_recs = list(
        db.scalars(
            select(AdvisorRecommendation)
            .where(AdvisorRecommendation.session_id == gs.id)
            .order_by(AdvisorRecommendation.created_at.desc())
            .limit(3)
        ).all()
    )
    startup_context["prior_advisor_advice"] = [
        {"role": r.advisor_role, "turn": r.turn_number, "summary": r.summary}
        for r in prior_recs
    ]

    from app.agents.provider import AIProviderResult
    from app.agents.specialist_advisors import SpecialistAdvisorOutput
    from app.core.exceptions import (
        AIProviderRateLimitError,
        AIProviderResponseError,
        AIProviderUnavailableError,
    )

    try:
        result = _advisor_agent.consult(
            provider=provider,
            advisor_role=payload.advisor_role,
            startup_context=startup_context,
            learner_question=payload.question,
        )
    except (AIProviderUnavailableError, AIProviderRateLimitError, AIProviderResponseError, Exception):
        # Honest, role-distinct deterministic fallback grounded strictly in persisted PostgreSQL state
        recent_titles = [ev["title"] for ev in startup_context.get("recent_company_scenarios", [])[:2]]
        prior_count = len(startup_context.get("prior_advisor_advice", []))
        continuity_note = (
            f" Taking into account recent company events ({', '.join(recent_titles)}) and {prior_count} prior advisory note(s)."
            if recent_titles or prior_count
            else ""
        )
        role_playbooks: dict[str, tuple[str, list[str], str]] = {
            "strategy": (
                f"Strategy Advisory (Deterministic Fallback): Focus on a defensible market wedge while protecting ₹{state.cash_balance:,.2f} cash across {state.active_customers} active customers.{continuity_note}",
                [
                    "Prioritize high-retention customer segments before expanding into new districts.",
                    "Pair every growth initiative with a clear unit-margin guardrail.",
                ],
                "decision-arena",
            ),
            "finance": (
                f"Finance Advisory (Deterministic Fallback): Live cash is ₹{state.cash_balance:,.2f}, revenue ₹{state.cumulative_revenue:,.2f}, expenses ₹{state.cumulative_expenses:,.2f}.{continuity_note}",
                [
                    "Maintain at least 2-3 turns of cash runway before committing fixed payroll increases.",
                    "Audit variable expenses and accelerate receivable collection if burn rises.",
                ],
                "finance",
            ),
            "marketing": (
                f"Marketing Advisory (Deterministic Fallback): With {state.active_customers} active customers and {state.brand_reputation}% brand reputation, focus on CAC efficiency.{continuity_note}",
                [
                    "Split campaign budgets across referral loops and highest-converting channels.",
                    "Diagnose landing-page conversion bottlenecks before doubling ad spend.",
                ],
                "marketing-arena",
            ),
            "operations": (
                f"Operations Advisory (Deterministic Fallback): Operational capacity is {state.operational_capacity} with {state.active_customers} active customers.{continuity_note}",
                [
                    "Keep utilization below 85% via batching or targeted capacity investments to protect SLAs.",
                    "Maintain secondary backup suppliers for critical fulfillment inputs.",
                ],
                "decision-arena",
            ),
            "hr": (
                f"HR Advisory (Deterministic Fallback): Current team morale is {state.team_morale}%.{continuity_note}",
                [
                    "Delegate overloaded tasks clearly and balance workloads before burnout triggers resignations.",
                    "Hire only when runway covers at least 2 months of salary and capacity demand justifies payroll.",
                ],
                "hq",
            ),
            "technology": (
                f"Technology Advisory (Deterministic Fallback): Protect checkout reliability, security posture, and cloud margins for {scenario.title}.{continuity_note}",
                [
                    "Prioritize reliability fixes and automated regression tests before speculative features.",
                    "Enforce MFA and query caching to prevent security incidents and infrastructure spikes.",
                ],
                "frameworks",
            ),
        }
        summary, recs, next_ws = role_playbooks.get(
            payload.advisor_role,
            role_playbooks["strategy"],
        )
        fallback_parsed = SpecialistAdvisorOutput(
            executive_summary=summary,
            recommendations=recs,
            cited_actual_metrics={
                "cash_balance_inr": f"₹{state.cash_balance:,.2f}",
                "cumulative_revenue_inr": f"₹{state.cumulative_revenue:,.2f}",
                "cumulative_expenses_inr": f"₹{state.cumulative_expenses:,.2f}",
                "active_customers": str(state.active_customers),
                "team_morale": f"{state.team_morale}%",
                "operational_capacity": str(state.operational_capacity),
            },
            assumptions_clearly_labeled=[
                "Deterministic fallback used because live Google Gemini was unavailable or rate-limited.",
                "Projected impacts assume disciplined execution within current cash runway.",
            ],
            missing_information=[
                "Confirm target customer segment and exact budget cap before executing changes.",
            ],
            suggested_next_workspace=next_ws,
        )
        result = AIProviderResult(
            parsed=fallback_parsed,
            raw_text=fallback_parsed.model_dump_json(),
            model_name="deterministic_fallback",
            tokens_used=0,
            latency_ms=1,
        )

    interaction = AgentInteraction(
        session_id=gs.id,
        user_id=user.id,
        mission_id=gs.current_mission_id,
        turn_number=gs.current_turn,
        agent_type=f"{payload.advisor_role}_advisor",
        interaction_type="advisor_recommendation",
        user_prompt=payload.question,
        agent_response=result.parsed.model_dump_json(),
        context_snapshot={
            "advisor_role": payload.advisor_role,
            "startup_id": str(gs.startup_id) if gs.startup_id else None,
            "cash_balance": str(state.cash_balance),
            "turn": gs.current_turn,
        },
        tokens_used=result.tokens_used,
        latency_ms=result.latency_ms,
        provider_model=result.model_name,
        status="succeeded",
    )
    db.add(interaction)
    db.flush()

    rec = AdvisorRecommendation(
        startup_id=gs.startup_id,
        session_id=gs.id,
        user_id=user.id,
        interaction_id=interaction.id,
        advisor_role=payload.advisor_role,
        turn_number=gs.current_turn,
        summary=result.parsed.executive_summary,
        recommendations_json=result.parsed.recommendations,
        cited_metrics_json=result.parsed.cited_actual_metrics,
        assumptions_json=result.parsed.assumptions_clearly_labeled,
        missing_info_json=result.parsed.missing_information,
        status="pending_review",
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)

    return SpecialistAdvisorResponse(
        recommendation=AdvisorRecommendationRecordResponse.model_validate(rec),
        output=SpecialistAdvisorOutputResponse(
            advisor_role=payload.advisor_role,
            executive_summary=result.parsed.executive_summary,
            recommendations=result.parsed.recommendations,
            cited_actual_metrics=result.parsed.cited_actual_metrics,
            assumptions_clearly_labeled=result.parsed.assumptions_clearly_labeled,
            missing_information=result.parsed.missing_information,
            suggested_next_workspace=result.parsed.suggested_next_workspace,
        ),
        provider_model=result.model_name,
        tokens_used=result.tokens_used,
        latency_ms=result.latency_ms,
    )


def list_advisor_recommendations(
    db: Session,
    user: User,
    session_id: uuid.UUID,
    *,
    advisor_role: str | None = None,
) -> list[AdvisorRecommendationRecordResponse]:
    gs = db.get(GameSession, session_id)
    if gs is None:
        raise NotFoundError("Game session not found.")
    if gs.user_id != user.id:
        raise AuthorizationError("You do not have permission to access this game session.")
    stmt = select(AdvisorRecommendation).where(AdvisorRecommendation.session_id == gs.id)
    if advisor_role:
        stmt = stmt.where(AdvisorRecommendation.advisor_role == advisor_role.strip().lower())
    rows = db.scalars(stmt.order_by(AdvisorRecommendation.created_at.desc()).limit(50)).all()
    return [AdvisorRecommendationRecordResponse.model_validate(r) for r in rows]
