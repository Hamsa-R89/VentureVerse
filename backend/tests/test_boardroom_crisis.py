"""Comprehensive Phase 6 tests: Boardroom Crisis detection, reports, 5 stakeholder perspectives, response consequences, idempotency, ownership, and live PostgreSQL 18."""

from __future__ import annotations

import uuid
from decimal import Decimal

from alembic import command
from fastapi import status
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import delete, select

from app.core.config import Settings
from app.database.session import DatabaseManager, create_db_engine
from app.main import create_app
from app.models.session import BusinessState
from app.models.user import User
from app.services.seed_service import QUICKBITE_SLUG, seed_quickbite_scenario
from app.simulator.crisis_engine import CrisisEvaluationSnapshot, detect_eligible_crises
from tests.test_migrations import _make_alembic_config

STRONG_PASSWORD = "QuickBite!2026"


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _register_and_start_session(client: TestClient, email: str, full_name: str = "Boardroom Founder") -> tuple[str, str]:
    reg = client.post(
        "/api/v1/auth/register",
        json={"full_name": full_name, "email": email, "password": STRONG_PASSWORD},
    )
    assert reg.status_code == status.HTTP_201_CREATED
    token = str(reg.json()["tokens"]["access_token"])
    sess = client.post("/api/v1/sessions", headers=_auth(token), json={"scenario_slug": QUICKBITE_SLUG})
    assert sess.status_code == status.HTTP_201_CREATED
    return token, str(sess.json()["id"])


def _seed(db_manager: DatabaseManager) -> None:
    with db_manager.session_factory() as db:
        seed_quickbite_scenario(db)


def _healthy_snapshot(**overrides: object) -> CrisisEvaluationSnapshot:
    defaults: dict[str, object] = {
        "turn_number": 2,
        "initial_capital": Decimal("500000.00"),
        "cash_balance": Decimal("450000.00"),
        "cumulative_revenue": Decimal("120000.00"),
        "cumulative_expenses": Decimal("170000.00"),
        "monthly_burn_rate": Decimal("25000.00"),
        "active_customers": 200,
        "total_orders": 400,
        "customer_acquisition_cost": Decimal("180.00"),
        "customer_retention_rate": Decimal("75.00"),
        "brand_reputation": Decimal("62.00"),
        "market_share": Decimal("2.50"),
        "delivery_capacity": 450,
        "team_capacity": 500,
        "team_morale": Decimal("78.00"),
        "customer_satisfaction": Decimal("76.00"),
        "tech_efficiency_score": Decimal("60.00"),
        "demand_orders": 400,
        "orders_fulfilled": 400,
        "unfulfilled_orders": 0,
        "fulfilment_rate": Decimal("100.00"),
        "delivery_performance": Decimal("90.00"),
        "team_utilization": Decimal("80.00"),
        "latest_marketing_spend": Decimal("20000.00"),
        "latest_campaign_roi": Decimal("15.00"),
        "latest_campaign_cac": Decimal("180.00"),
    }
    defaults.update(overrides)
    return CrisisEvaluationSnapshot(**defaults)  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# Deterministic Crisis Detection Rules (All 6 Categories + Zero Random Crises)
# ---------------------------------------------------------------------------


def test_crisis_detection_engine_all_6_categories_and_healthy_baseline() -> None:
    """Healthy state triggers 0 crises; each of the 6 categories triggers strictly on documented thresholds."""
    assert detect_eligible_crises(_healthy_snapshot()) == []

    # 1. Financial
    fin = detect_eligible_crises(_healthy_snapshot(cash_balance=Decimal("150000.00")))
    assert {c.category for c in fin} == {"financial"}

    # 2. Operational
    ops = detect_eligible_crises(_healthy_snapshot(demand_orders=500, orders_fulfilled=350, unfulfilled_orders=150, fulfilment_rate=Decimal("70.00")))
    assert {c.category for c in ops} == {"operational"}

    # 3. Customer satisfaction
    cs = detect_eligible_crises(_healthy_snapshot(customer_satisfaction=Decimal("58.00")))
    assert {c.category for c in cs} == {"customer_satisfaction"}

    # 4. Marketing & demand
    mkt = detect_eligible_crises(_healthy_snapshot(latest_campaign_roi=Decimal("-45.00")))
    assert {c.category for c in mkt} == {"marketing_demand"}

    # 5. Human resource
    hr = detect_eligible_crises(_healthy_snapshot(team_utilization=Decimal("98.00")))
    assert {c.category for c in hr} == {"human_resource"}

    # 6. Technology
    tech = detect_eligible_crises(_healthy_snapshot(delivery_performance=Decimal("68.00"), tech_efficiency_score=Decimal("50.00")))
    assert {c.category for c in tech} == {"technology"}


# ---------------------------------------------------------------------------
# End-to-End Boardroom Crisis API, Reports, 5 Perspectives, Consequences & Security
# ---------------------------------------------------------------------------


def test_boardroom_crisis_from_real_gameplay_reports_responses_idempotency_and_ownership(
    client_with_working_db: TestClient,
    sqlite_db_manager: DatabaseManager,
) -> None:
    """Launching an unbacked ₹1,00,000 campaign triggers real operational & marketing crises with full boardroom workflow."""
    _seed(sqlite_db_manager)
    token_a, session_a = _register_and_start_session(client_with_working_db, "crisis.a@quickbite.edu", "Founder A")
    token_b, _session_b = _register_and_start_session(client_with_working_db, "crisis.b@quickbite.edu", "Founder B")

    # 1. Trigger genuine business performance issues via Marketing Arena launch (₹1,00,000 spend vs 350 capacity)
    draft = client_with_working_db.post(
        f"/api/v1/marketing/sessions/{session_a}/campaigns",
        headers=_auth(token_a),
        json={
            "name": "Unbounded Blitz",
            "objective": "acquisition",
            "audience_slug": "working_professionals",
            "total_budget": "100000.00",
            "allocations": [
                {"channel": "referral", "allocated_amount": "60000.00"},
                {"channel": "search_ads", "allocated_amount": "40000.00"},
            ],
        },
    ).json()
    launched = client_with_working_db.post(
        f"/api/v1/marketing/campaigns/{draft['id']}/launch",
        headers=_auth(token_a),
    )
    assert launched.status_code == status.HTTP_200_OK

    # 2. Detect crises deterministically
    detect1 = client_with_working_db.post(f"/api/v1/crises/sessions/{session_a}/detect", headers=_auth(token_a))
    assert detect1.status_code == status.HTTP_200_OK
    d1_body = detect1.json()
    assert d1_body["newly_triggered_count"] >= 2
    triggered_codes = {c["crisis_code"] for c in d1_body["active_crises"]}
    assert "CRISIS_DELIVERY_CAPACITY_OVERFLOW" in triggered_codes
    assert "CRISIS_INEFFICIENT_MARKETING_ROI" in triggered_codes

    # Duplicate detection does NOT create duplicate active crises
    detect2 = client_with_working_db.post(f"/api/v1/crises/sessions/{session_a}/detect", headers=_auth(token_a))
    assert detect2.status_code == status.HTTP_200_OK
    assert detect2.json()["newly_triggered_count"] == 0
    assert detect2.json()["active_crises_count"] == d1_body["active_crises_count"]

    ops_crisis = next(c for c in d1_body["active_crises"] if c["crisis_code"] == "CRISIS_DELIVERY_CAPACITY_OVERFLOW")
    ops_id = ops_crisis["id"]

    # 3. Ownership enforcement (Founder B gets 403 on Founder A's crisis)
    assert client_with_working_db.get(f"/api/v1/crises/{ops_id}", headers=_auth(token_b)).status_code == 403
    assert client_with_working_db.get(f"/api/v1/crises/{ops_id}/report", headers=_auth(token_b)).status_code == 403
    assert client_with_working_db.get(f"/api/v1/crises/{ops_id}/stakeholders", headers=_auth(token_b)).status_code == 403

    # 4. Inspect Boardroom Report, 5 Stakeholder Perspectives, and 3 Response Options
    report = client_with_working_db.get(f"/api/v1/crises/{ops_id}/report", headers=_auth(token_a))
    assert report.status_code == status.HTTP_200_OK
    r_body = report.json()
    assert r_body["operational_metrics"]["unfulfilled_orders"] > 0
    assert len(r_body["contributing_decisions"]) >= 1
    assert len(r_body["business_risks"]) >= 1
    assert len(r_body["response_options"]) == 3

    perspectives = client_with_working_db.get(f"/api/v1/crises/{ops_id}/stakeholders", headers=_auth(token_a))
    assert perspectives.status_code == status.HTTP_200_OK
    assert {p["stakeholder_role"] for p in perspectives.json()} == {"cfo", "coo", "cmo", "hr_lead", "tech_lead"}

    # 5. Invalid option rejected cleanly
    bad_opt = client_with_working_db.post(
        f"/api/v1/crises/{ops_id}/respond",
        headers=_auth(token_a),
        json={"option_code": "NON_EXISTENT", "reasoning": "Trying an invalid option code here."},
    )
    assert bad_opt.status_code == status.HTTP_400_BAD_REQUEST

    # 6. Respond with OPS_EXPAND_FLEET (₹30,000, +120 delivery capacity, resolves crisis)
    state_before = client_with_working_db.get(f"/api/v1/sessions/{session_a}/state", headers=_auth(token_a)).json()
    cash_before = Decimal(str(state_before["cash_balance"]))
    cap_before = int(state_before["operational_capacity"])

    resp = client_with_working_db.post(
        f"/api/v1/crises/{ops_id}/respond",
        headers={**_auth(token_a), "Idempotency-Key": "crisis-ops-resp-1"},
        json={
            "option_code": "OPS_EXPAND_FLEET",
            "reasoning": "We must expand our Bengaluru rider fleet immediately to fulfil demand and protect retention.",
        },
    )
    assert resp.status_code == status.HTTP_200_OK
    resp_body = resp.json()
    assert resp_body["crisis"]["status"] == "resolved"
    assert Decimal(str(resp_body["business_state"]["cash_balance"])) == cash_before - Decimal("30000.00")
    assert resp_body["business_state"]["operational_capacity"] == cap_before + 120

    # Duplicate response rejected (409 Conflict) and state NOT mutated twice
    dup = client_with_working_db.post(
        f"/api/v1/crises/{ops_id}/respond",
        headers={**_auth(token_a), "Idempotency-Key": "crisis-ops-resp-1"},
        json={
            "option_code": "OPS_EXPAND_FLEET",
            "reasoning": "Duplicate submission attempt.",
        },
    )
    assert dup.status_code == status.HTTP_409_CONFLICT
    state_after_dup = client_with_working_db.get(f"/api/v1/sessions/{session_a}/state", headers=_auth(token_a)).json()
    assert Decimal(str(state_after_dup["cash_balance"])) == cash_before - Decimal("30000.00")

    # 7. Consequences, status, and history endpoints
    assert client_with_working_db.get(f"/api/v1/crises/{ops_id}/consequences", headers=_auth(token_a)).status_code == 200
    st_resp = client_with_working_db.get(f"/api/v1/crises/{ops_id}/status", headers=_auth(token_a)).json()
    assert st_resp["status"] == "resolved"
    assert st_resp["has_response"] is True

    # 8. Risky option on marketing crisis escalates rather than automatically resolving
    mkt_crisis = next(c for c in d1_body["active_crises"] if c["crisis_code"] == "CRISIS_INEFFICIENT_MARKETING_ROI")
    esc = client_with_working_db.post(
        f"/api/v1/crises/{mkt_crisis['id']}/respond",
        headers=_auth(token_a),
        json={
            "option_code": "MKT_DOUBLE_DOWN_UNOPTIMIZED",
            "reasoning": "Choosing risky status quo to test escalation behavior.",
        },
    )
    assert esc.status_code == status.HTTP_200_OK
    assert esc.json()["crisis"]["status"] == "escalated"

    hist = client_with_working_db.get(f"/api/v1/crises/sessions/{session_a}/history", headers=_auth(token_a))
    assert hist.status_code == status.HTTP_200_OK
    assert len(hist.json()) >= 2


def test_crisis_response_insufficient_funds_preserves_db_state(
    client_with_working_db: TestClient,
    sqlite_db_manager: DatabaseManager,
) -> None:
    """Choosing a response option exceeding available cash returns 400 without mutating crisis or business state."""
    _seed(sqlite_db_manager)
    token, session_id = _register_and_start_session(client_with_working_db, "crisis.cash@quickbite.edu")

    # Force low cash (₹5,000) and low satisfaction (50.00) so CS crisis triggers and ₹20,000 option is unaffordable
    with sqlite_db_manager.session_factory() as db:
        st = db.scalar(select(BusinessState).where(BusinessState.session_id == uuid.UUID(session_id)))
        assert st is not None
        st.cash_balance = Decimal("5000.00")
        st.extra_metrics = {**(st.extra_metrics or {}), "customer_satisfaction": "50.00"}
        db.commit()

    det = client_with_working_db.post(f"/api/v1/crises/sessions/{session_id}/detect", headers=_auth(token)).json()
    cs_crisis = next(c for c in det["active_crises"] if c["crisis_code"] == "CRISIS_CUSTOMER_SATISFACTION_DROP")

    rejected = client_with_working_db.post(
        f"/api/v1/crises/{cs_crisis['id']}/respond",
        headers=_auth(token),
        json={
            "option_code": "CS_SERVICE_RECOVERY",  # costs ₹20,000 > ₹5,000 cash
            "reasoning": "Attempting an unaffordable recovery program.",
        },
    )
    assert rejected.status_code == status.HTTP_400_BAD_REQUEST
    assert rejected.json()["error"]["code"] == "insufficient_funds"

    # Crisis stays active and cash stays ₹5,000
    assert client_with_working_db.get(f"/api/v1/crises/{cs_crisis['id']}/status", headers=_auth(token)).json()["status"] == "active"
    assert Decimal(str(client_with_working_db.get(f"/api/v1/sessions/{session_id}/state", headers=_auth(token)).json()["cash_balance"])) == Decimal("5000.00")


def test_postgres_boardroom_crisis_full_lifecycle(postgres_test_url: str) -> None:
    """End-to-end Phase 6 Boardroom Crisis workflow verified against live PostgreSQL 18 test DB."""
    alembic_cfg = _make_alembic_config(postgres_test_url)
    command.upgrade(alembic_cfg, "head")

    pg_settings = Settings(
        app_name="VentureVerse PG Phase 6 Test",
        app_version="0.1.0-pg-test",
        environment="test",
        database_url=SecretStr(postgres_test_url),
        jwt_secret_key=SecretStr("p" * 40),
    )
    pg_engine = create_db_engine(postgres_test_url)
    pg_manager = DatabaseManager(engine=pg_engine)
    test_email = f"pg.crisis.{uuid.uuid4().hex[:8]}@quickbite.edu"

    try:
        with pg_manager.session_factory() as db:
            seed_quickbite_scenario(db)

        application = create_app(settings=pg_settings, db_manager=pg_manager)
        with TestClient(application) as client:
            token, session_id = _register_and_start_session(client, test_email, "PG Crisis Founder")

            # Launch ₹1,00,000 campaign -> triggers operational overflow crisis
            draft = client.post(
                f"/api/v1/marketing/sessions/{session_id}/campaigns",
                headers=_auth(token),
                json={
                    "name": "PG Crisis Trigger Campaign",
                    "objective": "acquisition",
                    "audience_slug": "students",
                    "total_budget": "100000.00",
                    "allocations": [{"channel": "referral", "allocated_amount": "100000.00"}],
                },
            ).json()
            assert client.post(f"/api/v1/marketing/campaigns/{draft['id']}/launch", headers=_auth(token)).status_code == 200

            det = client.post(f"/api/v1/crises/sessions/{session_id}/detect", headers=_auth(token))
            assert det.status_code == 200
            ops = next(c for c in det.json()["active_crises"] if c["crisis_code"] == "CRISIS_DELIVERY_CAPACITY_OVERFLOW")

            assert client.get(f"/api/v1/crises/{ops['id']}/report", headers=_auth(token)).status_code == 200
            assert len(client.get(f"/api/v1/crises/{ops['id']}/stakeholders", headers=_auth(token)).json()) == 5

            res = client.post(
                f"/api/v1/crises/{ops['id']}/respond",
                headers={**_auth(token), "Idempotency-Key": "pg-crisis-1"},
                json={
                    "option_code": "OPS_EXPAND_FLEET",
                    "reasoning": "Expand fleet capacity to meet surge demand in Bengaluru.",
                },
            )
            assert res.status_code == 200
            assert res.json()["crisis"]["status"] == "resolved"
    finally:
        with pg_manager.session_factory() as db:
            db.execute(delete(User).where(User.email == test_email))
            db.commit()
        pg_manager.dispose()
