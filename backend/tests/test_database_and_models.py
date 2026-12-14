"""Tests for database session lifecycle, SQLAlchemy metadata, models, and constraints."""

from __future__ import annotations

from decimal import Decimal

import pytest
from sqlalchemy import Float, Numeric, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database.base import Base
from app.database.session import DatabaseManager
from app.models import (
    AgentInteraction,
    BusinessConcept,
    BusinessMetricSnapshot,
    BusinessState,
    Campaign,
    CampaignAllocation,
    ConceptRelationship,
    CrisisEvent,
    GameSession,
    LearnerProfile,
    LearningEvaluation,
    Mission,
    Scenario,
    SessionResult,
    StakeholderReport,
    StudentDecision,
    User,
)

PHASE_1_TABLES = {
    "users",
    "learner_profiles",
    "scenarios",
    "business_concepts",
    "concept_relationships",
    "missions",
    "game_sessions",
    "business_states",
    "business_metric_snapshots",
    "campaigns",
    "campaign_allocations",
    "crisis_events",
    "student_decisions",
    "stakeholder_reports",
    "agent_interactions",
    "learning_evaluations",
    "session_results",
}

EXPECTED_TABLES = PHASE_1_TABLES | {
    "auth_sessions",
    "departments",
    "department_relationships",
    "marketing_audiences",
    "marketing_channels",
    "campaign_execution_results",
    "boardroom_reports",
    "crisis_response_options",
    "crisis_responses",
    "learner_reflections",
    "session_mission_progress",
    "framework_analyses",
    "classrooms",
    "classroom_memberships",
    "classroom_assignments",
    "assignment_submissions",
    "admin_audit_logs",
    "industry_configurations",
    "startups",
    "startup_memberships",
    "startup_business_models",
    "tutorial_progress",
    "advisor_recommendations",
    "game_player_progress",
    "game_challenge_runs",
    "company_employees",
    "company_assignments",
    "company_messages",
    "natural_language_decisions",
    "founder_journey_progress",
    "delegated_tasks",
    "stakeholder_meetings",
    "multi_dept_crises",
    "company_scenario_events",
}


def test_all_17_tables_registered_on_metadata() -> None:
    """Base.metadata contains all 17 Phase 1 tables plus Phase 2-8 tables (28 total)."""
    registered = set(Base.metadata.tables.keys())
    assert PHASE_1_TABLES.issubset(registered)
    assert registered == EXPECTED_TABLES


def test_all_tables_have_primary_key_and_timestamps() -> None:
    """Every table defines a primary key plus created_at and updated_at columns."""
    for table_name, table in Base.metadata.tables.items():
        assert len(table.primary_key.columns) >= 1, f"{table_name} missing primary key"
        assert "created_at" in table.columns, f"{table_name} missing created_at"
        assert "updated_at" in table.columns, f"{table_name} missing updated_at"


def test_no_floating_point_columns_used_for_financial_fields() -> None:
    """Financial and numeric fields must use exact Numeric/Decimal types, never Float."""
    for table_name, table in Base.metadata.tables.items():
        for col in table.columns:
            assert not isinstance(col.type, Float), (
                f"Floating-point column found: {table_name}.{col.name}"
            )
    assert isinstance(Scenario.__table__.c.initial_capital.type, Numeric)
    assert isinstance(BusinessState.__table__.c.cash_balance.type, Numeric)
    assert isinstance(Campaign.__table__.c.total_budget.type, Numeric)


def test_database_manager_check_connection_and_session_rollback(
    sqlite_db_manager: DatabaseManager,
) -> None:
    """DatabaseManager verifies connection and rolls back uncommitted work on error."""
    ok, err = sqlite_db_manager.check_connection()
    assert ok is True
    assert err is None

    # Verify rollback on unhandled exception inside session generator
    gen = sqlite_db_manager.get_session()
    session = next(gen)
    session.add(
        User(
            email="rollback@ventureverse.in",
            password_hash="hashed_pw",
            full_name="Rollback Learner",
        )
    )
    session.flush()
    with pytest.raises(RuntimeError):
        gen.throw(RuntimeError("Simulated failure"))

    with sqlite_db_manager.session_factory() as verify_session:
        found = verify_session.scalar(
            select(User).where(User.email == "rollback@ventureverse.in")
        )
        assert found is None


def test_full_quickbite_domain_graph_and_constraints(db_session: Session) -> None:
    """Persist and validate the full 17-entity QuickBite Bengaluru relational graph."""
    # 1. Learners & Profiles
    learner_a = User(
        email="aarav@quickbite.edu",
        password_hash="bcrypt_placeholder_hash_a",
        full_name="Aarav Sharma",
    )
    learner_b = User(
        email="diya@quickbite.edu",
        password_hash="bcrypt_placeholder_hash_b",
        full_name="Diya Nair",
    )
    profile_a = LearnerProfile(
        user=learner_a,
        institution="IIM Bengaluru",
        academic_level="undergraduate",
        experience_level="beginner",
    )
    db_session.add_all([learner_a, learner_b, profile_a])

    # 2. Reusable Scenario (QuickBite Bengaluru, ₹5,00,000 initial capital)
    quickbite = Scenario(
        slug="quickbite-bengaluru",
        title="QuickBite: Food Delivery in Bengaluru",
        description="Launch and scale a hyperlocal food-delivery startup in Bengaluru.",
        industry="Food Delivery",
        city="Bengaluru",
        currency_code="INR",
        initial_capital=Decimal("500000.00"),
        total_turns=12,
    )
    db_session.add(quickbite)

    # 3. Business Concepts & Directed Relationships
    cac = BusinessConcept(
        scenario=quickbite,
        slug="customer-acquisition-cost",
        name="Customer Acquisition Cost (CAC)",
        category="marketing",
        summary="Average marketing spend required to acquire one paying customer.",
        formula_expression="Marketing Spend / New Customers",
    )
    unit_econ = BusinessConcept(
        scenario=None,  # Global reusable concept
        slug="unit-economics",
        name="Unit Economics",
        category="finance",
        summary="Direct revenues and costs associated with a single order or customer.",
    )
    rel = ConceptRelationship(
        source_concept=cac,
        target_concept=unit_econ,
        relationship_type="impacts",
        strength=Decimal("0.90"),
        explanation="Higher CAC reduces net contribution margin per customer.",
    )
    db_session.add_all([cac, unit_econ, rel])

    # 4. Missions
    mission_1 = Mission(
        scenario=quickbite,
        primary_concept=cac,
        code="M1_MARKETING_ARENA",
        title="Launch Marketing Arena",
        description="Allocate your first marketing sprint across Bengaluru neighborhoods.",
        mission_type="marketing_arena",
        sequence_order=1,
        target_turn=1,
    )
    db_session.add(mission_1)
    db_session.flush()

    # 5. Multiple sessions for learner A + isolated session for learner B on same scenario
    session_a1 = GameSession(
        user=learner_a,
        scenario=quickbite,
        current_mission=mission_1,
        session_number=1,
    )
    session_a2 = GameSession(
        user=learner_a,
        scenario=quickbite,
        session_number=2,
    )
    session_b1 = GameSession(
        user=learner_b,
        scenario=quickbite,
        session_number=1,
    )
    db_session.add_all([session_a1, session_a2, session_b1])
    db_session.flush()

    # 6. Business State & Metric Snapshot
    state_a1 = BusinessState(
        session=session_a1,
        turn_number=1,
        cash_balance=Decimal("500000.00"),
        brand_reputation=Decimal("55.00"),
    )
    snapshot_0 = BusinessMetricSnapshot(
        session=session_a1,
        turn_number=0,
        cash_balance=Decimal("500000.00"),
    )
    db_session.add_all([state_a1, snapshot_0])

    # 7. Marketing Campaign & Channel Allocations
    campaign = Campaign(
        session=session_a1,
        mission=mission_1,
        name="Indiranagar Launch Blitz",
        objective="acquisition",
        target_segment="tech_park_professionals",
        total_budget=Decimal("100000.00"),
        spent_budget=Decimal("25000.00"),
        start_turn=1,
        end_turn=3,
        status="active",
    )
    alloc_social = CampaignAllocation(
        campaign=campaign,
        channel="social_media",
        allocated_amount=Decimal("60000.00"),
        allocation_percentage=Decimal("60.00"),
    )
    alloc_referral = CampaignAllocation(
        campaign=campaign,
        channel="referral",
        allocated_amount=Decimal("40000.00"),
        allocation_percentage=Decimal("40.00"),
    )
    db_session.add_all([campaign, alloc_social, alloc_referral])

    # 8. Crisis Event, Student Decision, Stakeholder Report
    crisis = CrisisEvent(
        session=session_a1,
        mission=mission_1,
        crisis_code="CRISIS_MONSOON_DELAYS",
        title="Bengaluru Monsoon Delivery Delays",
        description="Heavy rain in Koramangala increases delivery times by 40%.",
        severity="high",
        triggered_turn=2,
    )
    db_session.add(crisis)
    db_session.flush()

    decision = StudentDecision(
        session=session_a1,
        user=learner_a,
        mission=mission_1,
        crisis_event=crisis,
        turn_number=2,
        decision_type="crisis_response",
        summary="Offer rain surge bonus to riders and proactive delay credits.",
        financial_impact=Decimal("-15000.00"),
    )
    report = StakeholderReport(
        session=session_a1,
        crisis_event=crisis,
        turn_number=2,
        stakeholder_role="operations_lead",
        stakeholder_name="Karthik Rao",
        title="Rider Fleet Utilization Alert",
        content="30% of riders logged off during peak dinner hours.",
        sentiment="concerned",
    )
    db_session.add_all([decision, report])
    db_session.flush()

    # 9. AI Interaction, Learning Evaluation, Session Result
    interaction = AgentInteraction(
        session=session_a1,
        user=learner_a,
        mission=mission_1,
        turn_number=2,
        agent_type="mentor",
        interaction_type="feedback",
        user_prompt="Should I cut marketing spend to fund rider bonuses?",
        agent_response="Compare short-term retention impact against your CAC payback period.",
        tokens_used=240,
        latency_ms=410,
    )
    evaluation = LearningEvaluation(
        session=session_a1,
        user=learner_a,
        decision=decision,
        concept=unit_econ,
        evaluation_scope="decision",
        score=Decimal("86.50"),
        mastery_level="proficient",
        strengths="Balanced customer retention with unit cost visibility.",
    )
    result = SessionResult(
        session=session_a1,
        user=learner_a,
        scenario=quickbite,
        final_cash_balance=Decimal("485000.00"),
        total_revenue=Decimal("180000.00"),
        total_profit=Decimal("-15000.00"),
        final_market_share=Decimal("4.25"),
        overall_score=Decimal("84.00"),
        financial_score=Decimal("80.00"),
        marketing_score=Decimal("88.00"),
        crisis_score=Decimal("85.00"),
        learning_mastery_score=Decimal("83.00"),
        outcome_status="sustainable",
    )
    db_session.add_all([interaction, evaluation, result])
    db_session.commit()

    # Verify relationships & isolation
    db_session.refresh(learner_a)
    db_session.refresh(quickbite)
    assert len(learner_a.game_sessions) == 2
    assert len(quickbite.game_sessions) == 3
    assert session_a1.business_state is not None
    assert session_a1.business_state.cash_balance == Decimal("500000.00")
    assert len(campaign.allocations) == 2
    assert session_a1.session_result is not None
    assert session_b1.session_result is None


def test_check_constraints_and_referential_integrity(db_session: Session) -> None:
    """Verify CHECK constraints (self-loop, budget bounds) and RESTRICT delete."""
    c1 = BusinessConcept(
        slug="burn-rate",
        name="Burn Rate",
        category="finance",
        summary="Monthly net cash outflow.",
    )
    db_session.add(c1)
    db_session.flush()

    # Self-loop must be rejected by ck_concept_relationships_no_self_loop
    db_session.add(
        ConceptRelationship(
            source_concept_id=c1.id,
            target_concept_id=c1.id,
            relationship_type="impacts",
        )
    )
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()

    # Deleting a scenario that has game sessions must be blocked by ON DELETE RESTRICT
    user = User(email="restrict@ventureverse.in", password_hash="pw", full_name="Restrict Test")
    scenario = Scenario(
        slug="restrict-scenario",
        title="Restrict Test Scenario",
        description="Scenario with active session.",
        industry="Tech",
        city="Bengaluru",
        initial_capital=Decimal("500000.00"),
    )
    db_session.add_all([user, scenario])
    db_session.flush()
    db_session.add(GameSession(user_id=user.id, scenario_id=scenario.id))
    db_session.commit()

    db_session.delete(scenario)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_optional_live_postgres_connection(postgres_test_url: str) -> None:
    """Integration test: runs only when TEST_DATABASE_URL points to a local PostgreSQL DB."""
    from app.database.session import create_db_engine

    engine = create_db_engine(postgres_test_url)
    try:
        with engine.connect() as conn:
            assert conn.execute(text("SELECT 1")).scalar_one() == 1
    finally:
        engine.dispose()
