"""Comprehensive Phase 3 & Phase 4 tests: QuickBite scenario, departments, concept graph, sessions, simulation engine, and live PostgreSQL 18."""

from __future__ import annotations

import uuid
from decimal import Decimal

import pytest
from alembic import command
from fastapi import status
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import delete

from app.core.config import Settings
from app.core.exceptions import BadRequestError, InsufficientFundsError
from app.database.session import DatabaseManager, create_db_engine
from app.main import create_app
from app.models.user import User
from app.services.seed_service import QUICKBITE_SLUG, seed_quickbite_scenario
from app.simulator import SimulationConfig, SimulationState, TurnDecisionInput, simulate_turn
from tests.test_migrations import _make_alembic_config

STRONG_PASSWORD = "QuickBite!2026"


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _register_and_get_token(client: TestClient, email: str, full_name: str = "Founder Learner") -> str:
    resp = client.post(
        "/api/v1/auth/register",
        json={"full_name": full_name, "email": email, "password": STRONG_PASSWORD},
    )
    assert resp.status_code == status.HTTP_201_CREATED
    return str(resp.json()["tokens"]["access_token"])


def _seed_sqlite(sqlite_db_manager: DatabaseManager) -> None:
    with sqlite_db_manager.session_factory() as session:
        seed_quickbite_scenario(session)


def _baseline_sim_state(**overrides: object) -> SimulationState:
    defaults: dict[str, object] = {
        "turn_number": 1,
        "cash_balance": Decimal("500000.00"),
        "cumulative_revenue": Decimal("0.00"),
        "cumulative_expenses": Decimal("0.00"),
        "active_customers": 150,
        "total_orders": 0,
        "average_order_value": Decimal("320.00"),
        "customer_acquisition_cost": Decimal("0.00"),
        "customer_retention_rate": Decimal("68.00"),
        "brand_reputation": Decimal("55.00"),
        "market_share": Decimal("0.00"),
        "delivery_capacity": 350,
        "team_capacity": 400,
        "team_morale": Decimal("75.00"),
        "customer_satisfaction": Decimal("72.00"),
        "tech_efficiency_score": Decimal("50.00"),
    }
    defaults.update(overrides)
    return SimulationState(**defaults)  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# Phase 4 Deterministic Engine Unit Tests
# ---------------------------------------------------------------------------


def test_simulation_engine_revenue_expenses_and_cash_balance_deterministic() -> None:
    """Exact Decimal formulas for demand, fulfilment, revenue, expenses, and cash flow."""
    state = _baseline_sim_state()
    config = SimulationConfig()
    decision = TurnDecisionInput(
        marketing_spend=Decimal("20000.00"),
        delivery_capacity_investment=Decimal("25000.00"),
        team_investment=Decimal("15000.00"),
        tech_investment=Decimal("10000.00"),
        price_per_order=Decimal("320.00"),
        discount_percent=Decimal("0.00"),
    )

    result1 = simulate_turn(state, decision, config)
    result2 = simulate_turn(state, decision, config)
    assert result1 == result2  # 100% deterministic

    # Verify exact arithmetic invariants
    assert result1.starting_cash == Decimal("500000.00")
    assert result1.discretionary_spend == Decimal("70000.00")
    assert result1.delivery_capacity == 350 + 100  # 25000 // 250 = 100
    assert result1.team_capacity == 400 + 50       # 15000 // 300 = 50
    assert result1.fulfilment_rate == Decimal("100.00")
    assert result1.orders_fulfilled == min(result1.demand_orders, result1.delivery_capacity, result1.team_capacity)
    assert result1.operating_expenses == result1.fixed_expenses + result1.variable_expenses
    assert result1.total_expenses == result1.operating_expenses + result1.discretionary_spend
    assert result1.net_profit == result1.turn_revenue - result1.total_expenses
    assert result1.ending_cash == result1.starting_cash + result1.net_profit
    assert result1.ending_cash >= Decimal("0.00")
    assert result1.customer_satisfaction == Decimal("77.00")  # 72 + 3 (100% fulfilment) + 2 (tech >= 10k)


def test_simulation_engine_delivery_capacity_constraint_lowers_satisfaction() -> None:
    """When demand exceeds delivery_capacity, excess orders go unfulfilled and satisfaction drops."""
    state = _baseline_sim_state(active_customers=400, delivery_capacity=150, team_capacity=500)
    decision = TurnDecisionInput(marketing_spend=Decimal("10000.00"))
    result = simulate_turn(state, decision, SimulationConfig())

    assert result.demand_orders > 150
    assert result.orders_fulfilled == 150
    assert result.unfulfilled_orders == result.demand_orders - 150
    assert result.fulfilment_rate < Decimal("95.00")
    assert result.customer_satisfaction < state.customer_satisfaction


def test_simulation_engine_team_capacity_constraint_and_morale_burnout() -> None:
    """When demand exceeds team_capacity, team_capacity caps orders and >=95% utilization lowers morale."""
    state = _baseline_sim_state(active_customers=300, delivery_capacity=500, team_capacity=120, team_morale=Decimal("75.00"))
    decision = TurnDecisionInput(marketing_spend=Decimal("0.00"))
    result = simulate_turn(state, decision, SimulationConfig())

    assert result.demand_orders > 120
    assert result.orders_fulfilled == 120
    assert result.team_utilization == Decimal("100.00")
    assert result.team_morale == Decimal("70.00")  # -5.00 burnout penalty


def test_simulation_engine_rejects_invalid_and_insufficient_funds() -> None:
    """Engine rejects negative spend, out-of-range pricing, and negative ending cash."""
    state = _baseline_sim_state(cash_balance=Decimal("50000.00"))
    config = SimulationConfig()

    with pytest.raises(BadRequestError):
        simulate_turn(state, TurnDecisionInput(marketing_spend=Decimal("-100.00")), config)

    with pytest.raises(BadRequestError):
        simulate_turn(state, TurnDecisionInput(price_per_order=Decimal("50.00")), config)

    with pytest.raises(InsufficientFundsError):
        simulate_turn(state, TurnDecisionInput(marketing_spend=Decimal("60000.00")), config)

    # Even if upfront spend <= cash, total expenses exceeding cash + revenue is rejected
    with pytest.raises(InsufficientFundsError):
        simulate_turn(
            _baseline_sim_state(cash_balance=Decimal("40000.00"), active_customers=10),
            TurnDecisionInput(marketing_spend=Decimal("10000.00")),
            config,
        )


# ---------------------------------------------------------------------------
# Phase 3 Scenario, Departments, Concepts & Concept Graph API Tests
# ---------------------------------------------------------------------------


def test_quickbite_scenario_departments_concepts_and_graph_apis(
    client_with_working_db: TestClient,
    sqlite_db_manager: DatabaseManager,
) -> None:
    """Authenticated learner can discover QuickBite, all 5 departments, 10 concepts, and dependency graph."""
    _seed_sqlite(sqlite_db_manager)

    # Unauthenticated requests rejected
    assert client_with_working_db.get("/api/v1/scenarios").status_code == status.HTTP_401_UNAUTHORIZED

    token = _register_and_get_token(client_with_working_db, "scenario.viewer@quickbite.edu")

    # 1. Scenario discovery
    scenarios = client_with_working_db.get("/api/v1/scenarios", headers=_auth(token))
    assert scenarios.status_code == status.HTTP_200_OK
    assert any(s["slug"] == QUICKBITE_SLUG for s in scenarios.json())

    # 2. Scenario detail (₹5,00,000 Bengaluru food delivery)
    detail = client_with_working_db.get(f"/api/v1/scenarios/{QUICKBITE_SLUG}", headers=_auth(token))
    assert detail.status_code == status.HTTP_200_OK
    detail_body = detail.json()
    assert detail_body["city"] == "Bengaluru"
    assert detail_body["industry"] == "Food Delivery"
    assert detail_body["currency_code"] == "INR"
    assert Decimal(str(detail_body["initial_capital"])) == Decimal("500000.00")
    assert len(detail_body["departments"]) == 5
    assert len(detail_body["missions"]) == 4

    # 3. All 5 departments & relationships
    depts = client_with_working_db.get(f"/api/v1/scenarios/{QUICKBITE_SLUG}/departments", headers=_auth(token))
    assert depts.status_code == status.HTTP_200_OK
    dept_body = depts.json()
    dept_names = {d["name"] for d in dept_body["departments"]}
    assert dept_names == {"Marketing", "Finance", "Operations", "HR", "Technology"}
    assert len(dept_body["relationships"]) == 8

    # 4. Business concepts & filtering
    concepts = client_with_working_db.get(f"/api/v1/scenarios/{QUICKBITE_SLUG}/concepts", headers=_auth(token))
    assert concepts.status_code == status.HTTP_200_OK
    assert len(concepts.json()) == 10

    mkt_concepts = client_with_working_db.get(
        f"/api/v1/scenarios/{QUICKBITE_SLUG}/concepts?department_slug=marketing",
        headers=_auth(token),
    )
    assert mkt_concepts.status_code == status.HTTP_200_OK
    assert {c["slug"] for c in mkt_concepts.json()} == {"customer-acquisition", "customer-retention", "marketing-roi"}

    # 5. Complete concept graph
    graph = client_with_working_db.get(f"/api/v1/scenarios/{QUICKBITE_SLUG}/concept-graph", headers=_auth(token))
    assert graph.status_code == status.HTTP_200_OK
    graph_body = graph.json()
    assert len(graph_body["departments"]) == 5
    assert len(graph_body["department_relationships"]) == 8
    assert len(graph_body["concepts"]) == 10
    assert len(graph_body["concept_relationships"]) == 14


# ---------------------------------------------------------------------------
# Phase 3 & 4 Session Lifecycle, Ownership, Decision Processing & Idempotency
# ---------------------------------------------------------------------------


def test_session_lifecycle_ownership_decisions_idempotency_and_replay(
    client_with_working_db: TestClient,
    sqlite_db_manager: DatabaseManager,
) -> None:
    """Full learner workflow: create, submit decision, prevent duplicate, enforce ownership, resume, complete, replay."""
    _seed_sqlite(sqlite_db_manager)

    token_a = _register_and_get_token(client_with_working_db, "founder.a@quickbite.edu", "Founder A")
    token_b = _register_and_get_token(client_with_working_db, "founder.b@quickbite.edu", "Founder B")

    # 1. Start session with ₹5,00,000
    created = client_with_working_db.post(
        "/api/v1/sessions",
        headers=_auth(token_a),
        json={"scenario_slug": QUICKBITE_SLUG},
    )
    assert created.status_code == status.HTTP_201_CREATED
    sess_a = created.json()
    session_id = sess_a["id"]
    assert sess_a["session_number"] == 1
    assert Decimal(str(sess_a["business_state"]["cash_balance"])) == Decimal("500000.00")

    # 2. Cross-user ownership enforcement (Founder B cannot access Founder A's session)
    assert client_with_working_db.get(f"/api/v1/sessions/{session_id}", headers=_auth(token_b)).status_code == 403
    assert client_with_working_db.get(f"/api/v1/sessions/{session_id}/state", headers=_auth(token_b)).status_code == 403
    assert (
        client_with_working_db.post(
            f"/api/v1/sessions/{session_id}/decisions",
            headers=_auth(token_b),
            json={"summary": "Unauthorized attempt", "marketing_spend": "1000.00"},
        ).status_code
        == 403
    )

    # 3. Insufficient funds rejected without mutating database state
    too_much = client_with_working_db.post(
        f"/api/v1/sessions/{session_id}/decisions",
        headers=_auth(token_a),
        json={
            "idempotency_key": "turn-1-too-much",
            "summary": "Overspend marketing",
            "marketing_spend": "600000.00",
        },
    )
    assert too_much.status_code == status.HTTP_400_BAD_REQUEST
    assert too_much.json()["error"]["code"] == "insufficient_funds"
    state_unchanged = client_with_working_db.get(f"/api/v1/sessions/{session_id}/state", headers=_auth(token_a)).json()
    assert Decimal(str(state_unchanged["cash_balance"])) == Decimal("500000.00")
    assert state_unchanged["turn_number"] == 1

    # 4. Valid decision submission with idempotency key
    decision_payload = {
        "idempotency_key": "turn-1-launch-001",
        "decision_type": "marketing",
        "summary": "Launch Indiranagar marketing campaign and expand delivery fleet",
        "rationale": "Capture early orders while preventing delivery bottlenecks.",
        "marketing_spend": "25000.00",
        "delivery_capacity_investment": "10000.00",
        "team_investment": "6000.00",
        "tech_investment": "10000.00",
        "price_per_order": "320.00",
        "discount_percent": "5.00",
    }
    exec_resp = client_with_working_db.post(
        f"/api/v1/sessions/{session_id}/decisions",
        headers=_auth(token_a),
        json=decision_payload,
    )
    assert exec_resp.status_code == status.HTTP_201_CREATED
    exec_body = exec_resp.json()
    assert exec_body["executed_turn"] == 1
    assert exec_body["next_turn"] == 2
    cash_after_turn_1 = Decimal(str(exec_body["business_state"]["cash_balance"]))
    assert cash_after_turn_1 != Decimal("500000.00")
    assert cash_after_turn_1 > Decimal("0.00")

    # 5. Duplicate decision with same idempotency_key rejected (409) & state unchanged
    dup_resp = client_with_working_db.post(
        f"/api/v1/sessions/{session_id}/decisions",
        headers=_auth(token_a),
        json=decision_payload,
    )
    assert dup_resp.status_code == status.HTTP_409_CONFLICT
    state_after_dup = client_with_working_db.get(f"/api/v1/sessions/{session_id}/state", headers=_auth(token_a)).json()
    assert Decimal(str(state_after_dup["cash_balance"])) == cash_after_turn_1

    # 6. Decision history & snapshots (turn 0 baseline + turn 1)
    decisions_hist = client_with_working_db.get(f"/api/v1/sessions/{session_id}/decisions", headers=_auth(token_a))
    assert decisions_hist.status_code == status.HTTP_200_OK
    assert len(decisions_hist.json()) == 1

    snapshots = client_with_working_db.get(f"/api/v1/sessions/{session_id}/snapshots", headers=_auth(token_a))
    assert snapshots.status_code == status.HTTP_200_OK
    assert [s["turn_number"] for s in snapshots.json()] == [0, 1]

    # 7. Resume, complete, and replay as independent Session #2
    resumed = client_with_working_db.post(f"/api/v1/sessions/{session_id}/resume", headers=_auth(token_a))
    assert resumed.status_code == status.HTTP_200_OK
    assert resumed.json()["current_turn"] == 2

    completed = client_with_working_db.post(f"/api/v1/sessions/{session_id}/complete", headers=_auth(token_a))
    assert completed.status_code == status.HTTP_200_OK
    assert completed.json()["session"]["status"] == "completed"
    assert completed.json()["result"]["outcome_status"] in ("thriving", "sustainable", "struggling")

    # Completed session cannot accept further decisions
    post_complete = client_with_working_db.post(
        f"/api/v1/sessions/{session_id}/decisions",
        headers=_auth(token_a),
        json={"summary": "After complete", "marketing_spend": "1000.00"},
    )
    assert post_complete.status_code == status.HTTP_400_BAD_REQUEST

    # Replay creates an independent Session #2 with fresh ₹5,00,000
    replayed = client_with_working_db.post(f"/api/v1/sessions/{session_id}/replay", headers=_auth(token_a))
    assert replayed.status_code == status.HTTP_201_CREATED
    sess_a2 = replayed.json()
    assert sess_a2["id"] != session_id
    assert sess_a2["session_number"] == 2
    assert Decimal(str(sess_a2["business_state"]["cash_balance"])) == Decimal("500000.00")

    # Listing sessions returns both runs for Founder A and 0 for Founder B
    assert len(client_with_working_db.get("/api/v1/sessions", headers=_auth(token_a)).json()) == 2
    assert len(client_with_working_db.get("/api/v1/sessions", headers=_auth(token_b)).json()) == 0


# ---------------------------------------------------------------------------
# Live PostgreSQL 18 End-to-End Integration Test (isolated TEST_DATABASE_URL)
# ---------------------------------------------------------------------------


def test_postgres_phase3_and_phase4_full_gameplay_workflow(postgres_test_url: str) -> None:
    """End-to-end Phase 3 + Phase 4 gameplay verified against real PostgreSQL 18 test DB."""
    alembic_cfg = _make_alembic_config(postgres_test_url)
    command.upgrade(alembic_cfg, "head")

    pg_settings = Settings(
        app_name="VentureVerse PG Phase 3-4 Test",
        app_version="0.1.0-pg-test",
        environment="test",
        database_url=SecretStr(postgres_test_url),
        jwt_secret_key=SecretStr("y" * 40),
    )
    pg_engine = create_db_engine(postgres_test_url)
    pg_manager = DatabaseManager(engine=pg_engine)
    test_email = f"pg.player.{uuid.uuid4().hex[:8]}@quickbite.edu"

    try:
        with pg_manager.session_factory() as db:
            seed_quickbite_scenario(db)

        application = create_app(settings=pg_settings, db_manager=pg_manager)
        with TestClient(application) as client:
            token = _register_and_get_token(client, test_email, "PG Founder")

            # Discover QuickBite, departments, concept graph
            assert client.get(f"/api/v1/scenarios/{QUICKBITE_SLUG}", headers=_auth(token)).status_code == 200
            graph = client.get(f"/api/v1/scenarios/{QUICKBITE_SLUG}/concept-graph", headers=_auth(token))
            assert graph.status_code == 200
            assert len(graph.json()["departments"]) == 5
            assert len(graph.json()["concepts"]) == 10

            # Create session (₹5,00,000), execute 2 turns, verify duplicate prevention, complete & replay
            s1 = client.post("/api/v1/sessions", headers=_auth(token), json={"scenario_slug": QUICKBITE_SLUG}).json()
            assert Decimal(str(s1["business_state"]["cash_balance"])) == Decimal("500000.00")

            d1 = client.post(
                f"/api/v1/sessions/{s1['id']}/decisions",
                headers={**_auth(token), "Idempotency-Key": "pg-turn-1"},
                json={
                    "summary": "Turn 1 Bengaluru Launch",
                    "marketing_spend": "20000.00",
                    "delivery_capacity_investment": "10000.00",
                    "tech_investment": "10000.00",
                },
            )
            assert d1.status_code == 201
            assert d1.json()["executed_turn"] == 1

            # Duplicate header idempotency key rejected
            d1_dup = client.post(
                f"/api/v1/sessions/{s1['id']}/decisions",
                headers={**_auth(token), "Idempotency-Key": "pg-turn-1"},
                json={"summary": "Turn 1 duplicate", "marketing_spend": "20000.00"},
            )
            assert d1_dup.status_code == 409

            snaps = client.get(f"/api/v1/sessions/{s1['id']}/snapshots", headers=_auth(token)).json()
            assert [s["turn_number"] for s in snaps] == [0, 1]

            comp = client.post(f"/api/v1/sessions/{s1['id']}/complete", headers=_auth(token))
            assert comp.status_code == 200

            s2 = client.post(f"/api/v1/sessions/{s1['id']}/replay", headers=_auth(token))
            assert s2.status_code == 201
            assert s2.json()["session_number"] == 2
            assert Decimal(str(s2.json()["business_state"]["cash_balance"])) == Decimal("500000.00")
    finally:
        with pg_manager.session_factory() as db:
            db.execute(delete(User).where(User.email == test_email))
            db.commit()
        pg_manager.dispose()


def test_postgres_custom_startup_scenario_retrieval_and_tenant_isolation(postgres_test_url: str) -> None:
    """Custom startup scenarios (startup-*) are retrievable by their owner, hidden from public catalog, and isolated from other users."""
    from app.database.bootstrap import run_startup_bootstrap

    pg_settings = Settings(
        app_name="VentureVerse PG Scenario Isolation Test",
        app_version="0.1.0-pg-test",
        environment="test",
        database_url=SecretStr(postgres_test_url),
        jwt_secret_key=SecretStr("x" * 40),
        rate_limit_backend="memory",
    )
    run_startup_bootstrap(pg_settings, lock_timeout_seconds=10, seed_catalog=True)

    pg_engine = create_db_engine(postgres_test_url)
    pg_manager = DatabaseManager(engine=pg_engine)
    owner_email = f"pg.freshbite.owner.{uuid.uuid4().hex[:8]}@example.com"
    other_email = f"pg.freshbite.other.{uuid.uuid4().hex[:8]}@example.com"

    try:
        application = create_app(settings=pg_settings, db_manager=pg_manager)
        with TestClient(application) as client:
            owner_reg = client.post(
                "/api/v1/auth/register",
                json={
                    "full_name": "FreshBite Owner",
                    "email": owner_email,
                    "password": "ValidPassword!123",
                    "role": "learner",
                },
            )
            assert owner_reg.status_code == 201, owner_reg.text
            owner_token = owner_reg.json()["tokens"]["access_token"]

            other_reg = client.post(
                "/api/v1/auth/register",
                json={
                    "full_name": "Other Learner",
                    "email": other_email,
                    "password": "ValidPassword!123",
                    "role": "learner",
                },
            )
            assert other_reg.status_code == 201, other_reg.text
            other_token = other_reg.json()["tokens"]["access_token"]

            # Create custom startup (creates private scenario startup-freshbite-...)
            idea_resp = client.post(
                "/api/v1/startups/analyze-idea",
                headers=_auth(owner_token),
                json={
                    "name": "FreshBite",
                    "industry": "FoodTech",
                    "idea_summary": "Hyperlocal fresh meal kits delivered in 25 minutes.",
                    "target_customers": "Urban working professionals",
                    "initial_capital": 500000,
                },
            )
            assert idea_resp.status_code == 201, idea_resp.text
            startup_id = idea_resp.json()["startup"]["id"]

            approve_resp = client.post(
                f"/api/v1/startups/{startup_id}/approve",
                headers=_auth(owner_token),
                json={},
            )
            assert approve_resp.status_code == 200, approve_resp.text
            session_id = approve_resp.json()["session_id"]

            sess_detail = client.get(f"/api/v1/sessions/{session_id}", headers=_auth(owner_token))
            assert sess_detail.status_code == 200
            scenario_slug = sess_detail.json()["scenario_slug"]
            assert scenario_slug.startswith("startup-freshbite")

            # 1. Owner can retrieve scenario detail, departments, concepts, and concept-graph
            sc_detail = client.get(f"/api/v1/scenarios/{scenario_slug}", headers=_auth(owner_token))
            assert sc_detail.status_code == 200, sc_detail.text
            assert sc_detail.json()["slug"] == scenario_slug
            assert len(sc_detail.json()["departments"]) > 0

            sc_graph = client.get(f"/api/v1/scenarios/{scenario_slug}/concept-graph", headers=_auth(owner_token))
            assert sc_graph.status_code == 200, sc_graph.text
            assert len(sc_graph.json()["concepts"]) > 0

            # 2. Private startup scenario does NOT leak into public scenario catalog
            public_slugs = [s["slug"] for s in client.get("/api/v1/scenarios", headers=_auth(other_token)).json()]
            assert scenario_slug not in public_slugs

            # 3. Another user cannot access owner's private startup scenario (strict tenant isolation -> 404)
            other_get = client.get(f"/api/v1/scenarios/{scenario_slug}", headers=_auth(other_token))
            assert other_get.status_code == 404

            # 4. Nonexistent slug still returns clean 404
            missing = client.get("/api/v1/scenarios/nonexistent-scenario-xyz", headers=_auth(owner_token))
            assert missing.status_code == 404
    finally:
        with pg_manager.session_factory() as db:
            db.execute(delete(User).where(User.email.in_([owner_email, other_email])))
            db.commit()
        pg_manager.dispose()
