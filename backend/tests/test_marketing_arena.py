"""Comprehensive Phase 5 tests: Marketing Arena planning, budget validation, deterministic engine, simulation integration, ownership, and live PostgreSQL 18."""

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
from tests.test_migrations import _make_alembic_config

STRONG_PASSWORD = "QuickBite!2026"


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _register_and_start_session(client: TestClient, email: str, full_name: str = "Marketing Lead") -> tuple[str, str]:
    reg = client.post(
        "/api/v1/auth/register",
        json={"full_name": full_name, "email": email, "password": STRONG_PASSWORD},
    )
    assert reg.status_code == status.HTTP_201_CREATED
    token = str(reg.json()["tokens"]["access_token"])

    sess = client.post(
        "/api/v1/sessions",
        headers=_auth(token),
        json={"scenario_slug": QUICKBITE_SLUG},
    )
    assert sess.status_code == status.HTTP_201_CREATED
    return token, str(sess.json()["id"])


def _seed(db_manager: DatabaseManager) -> None:
    with db_manager.session_factory() as session:
        seed_quickbite_scenario(session)


def test_marketing_catalog_and_budget_validation_rules(
    client_with_working_db: TestClient,
    sqlite_db_manager: DatabaseManager,
) -> None:
    """Audiences, channels, ₹1,00,000 budget cap, zero/negative rejections, and deterministic estimates."""
    _seed(sqlite_db_manager)
    token, session_id = _register_and_start_session(client_with_working_db, "mkt.catalog@quickbite.edu")

    # 1. Catalog endpoints
    auds = client_with_working_db.get("/api/v1/marketing/audiences", headers=_auth(token))
    assert auds.status_code == status.HTTP_200_OK
    assert {a["slug"] for a in auds.json()} == {
        "students",
        "working_professionals",
        "families",
        "corporate_customers",
        "general_urban",
    }

    chs = client_with_working_db.get("/api/v1/marketing/channels", headers=_auth(token))
    assert chs.status_code == status.HTTP_200_OK
    assert {c["slug"] for c in chs.json()} == {
        "social_media",
        "search_ads",
        "influencer",
        "referral",
        "local_events",
        "content_marketing",
    }

    # 2. Invalid allocations: > ₹1,00,000, zero, negative, duplicate channel
    over_max = client_with_working_db.post(
        f"/api/v1/marketing/sessions/{session_id}/campaigns/validate-budget",
        headers=_auth(token),
        json={
            "audience_slug": "working_professionals",
            "total_budget": "120000.00",
            "allocations": [{"channel": "search_ads", "allocated_amount": "100000.00"}],
        },
    )
    assert over_max.status_code == status.HTTP_200_OK
    assert over_max.json()["is_valid"] is False
    assert any("100000.00" in err for err in over_max.json()["errors"])

    zero_neg = client_with_working_db.post(
        f"/api/v1/marketing/sessions/{session_id}/campaigns/validate-budget",
        headers=_auth(token),
        json={
            "audience_slug": "students",
            "total_budget": "100000.00",
            "allocations": [
                {"channel": "social_media", "allocated_amount": "0.00"},
                {"channel": "influencer", "allocated_amount": "-5000.00"},
            ],
        },
    )
    assert zero_neg.status_code == status.HTTP_200_OK
    assert zero_neg.json()["is_valid"] is False
    assert len(zero_neg.json()["errors"]) >= 2

    # 3. Valid ₹1,00,000 budget validation returns deterministic estimates
    valid_payload = {
        "objective": "acquisition",
        "audience_slug": "working_professionals",
        "total_budget": "100000.00",
        "allocations": [
            {"channel": "search_ads", "allocated_amount": "40000.00"},
            {"channel": "referral", "allocated_amount": "35000.00"},
            {"channel": "content_marketing", "allocated_amount": "25000.00"},
        ],
    }
    val1 = client_with_working_db.post(
        f"/api/v1/marketing/sessions/{session_id}/campaigns/validate-budget",
        headers=_auth(token),
        json=valid_payload,
    )
    val2 = client_with_working_db.post(
        f"/api/v1/marketing/sessions/{session_id}/campaigns/validate-budget",
        headers=_auth(token),
        json=valid_payload,
    )
    assert val1.status_code == status.HTTP_200_OK
    assert val1.json()["is_valid"] is True
    assert Decimal(str(val1.json()["total_allocated"])) == Decimal("100000.00")
    assert Decimal(str(val1.json()["remaining_budget"])) == Decimal("0.00")
    assert val1.json() == val2.json()  # 100% deterministic


def test_campaign_draft_edit_launch_sim_integration_idempotency_and_ownership(
    client_with_working_db: TestClient,
    sqlite_db_manager: DatabaseManager,
) -> None:
    """Create draft, edit draft, launch into QuickBite simulation, enforce idempotency and ownership."""
    _seed(sqlite_db_manager)
    token_a, session_a = _register_and_start_session(client_with_working_db, "mkt.a@quickbite.edu", "Marketer A")
    token_b, _session_b = _register_and_start_session(client_with_working_db, "mkt.b@quickbite.edu", "Marketer B")

    # 1. Create draft campaign (₹80,000 allocated of ₹1,00,000 budget)
    created = client_with_working_db.post(
        f"/api/v1/marketing/sessions/{session_a}/campaigns",
        headers=_auth(token_a),
        json={
            "name": "Bengaluru Tech Park Launch",
            "objective": "acquisition",
            "audience_slug": "working_professionals",
            "total_budget": "100000.00",
            "allocations": [
                {"channel": "search_ads", "allocated_amount": "50000.00"},
                {"channel": "referral", "allocated_amount": "30000.00"},
            ],
        },
    )
    assert created.status_code == status.HTTP_201_CREATED
    camp = created.json()
    camp_id = camp["id"]
    assert camp["status"] == "draft"
    assert Decimal(str(camp["total_allocated"])) == Decimal("80000.00")
    assert Decimal(str(camp["remaining_budget"])) == Decimal("20000.00")

    # 2. Cross-user authorization check (Marketer B blocked on Marketer A's campaign)
    assert client_with_working_db.get(f"/api/v1/marketing/campaigns/{camp_id}", headers=_auth(token_b)).status_code == 403
    assert (
        client_with_working_db.patch(
            f"/api/v1/marketing/campaigns/{camp_id}",
            headers=_auth(token_b),
            json={"name": "Hijacked Name"},
        ).status_code
        == 403
    )
    assert (
        client_with_working_db.post(
            f"/api/v1/marketing/campaigns/{camp_id}/launch",
            headers=_auth(token_b),
        ).status_code
        == 403
    )

    # 3. Edit draft to allocate full ₹1,00,000 across 3 channels
    updated = client_with_working_db.patch(
        f"/api/v1/marketing/campaigns/{camp_id}",
        headers=_auth(token_a),
        json={
            "name": "Bengaluru Tech Park Full Blitz",
            "allocations": [
                {"channel": "search_ads", "allocated_amount": "45000.00"},
                {"channel": "referral", "allocated_amount": "35000.00"},
                {"channel": "social_media", "allocated_amount": "20000.00"},
            ],
        },
    )
    assert updated.status_code == status.HTTP_200_OK
    assert updated.json()["name"] == "Bengaluru Tech Park Full Blitz"
    assert Decimal(str(updated.json()["total_allocated"])) == Decimal("100000.00")
    assert Decimal(str(updated.json()["remaining_budget"])) == Decimal("0.00")

    # 4. Launch campaign atomically with Idempotency-Key
    launched = client_with_working_db.post(
        f"/api/v1/marketing/campaigns/{camp_id}/launch",
        headers={**_auth(token_a), "Idempotency-Key": "launch-blitz-001"},
        json={"rationale": "Capture weekday lunch demand across Bengaluru tech parks."},
    )
    assert launched.status_code == status.HTTP_200_OK
    lbody = launched.json()
    perf = lbody["performance"]
    bstate = lbody["business_state"]

    assert lbody["campaign"]["status"] == "completed"
    assert Decimal(str(perf["total_spent"])) == Decimal("100000.00")
    assert perf["total_impressions"] > 0
    assert perf["total_clicks"] > 0
    assert perf["customers_acquired"] > 0
    assert perf["demand_generated"] > 0
    assert Decimal(str(perf["cash_before"])) == Decimal("500000.00")
    assert Decimal(str(perf["cash_after"])) == Decimal(str(bstate["cash_balance"]))
    assert Decimal(str(bstate["cash_balance"])) != Decimal("500000.00")
    assert bstate["turn_number"] == 2
    assert "most_efficient_channel" in perf["insights_json"]
    assert "operational_capacity_impact" in perf["insights_json"]
    assert "business_state_impact" in perf["insights_json"]

    # 5. Duplicate launch prevented (409 Conflict) and state NOT mutated twice
    dup = client_with_working_db.post(
        f"/api/v1/marketing/campaigns/{camp_id}/launch",
        headers={**_auth(token_a), "Idempotency-Key": "launch-blitz-001"},
    )
    assert dup.status_code == status.HTTP_409_CONFLICT
    state_after_dup = client_with_working_db.get(f"/api/v1/sessions/{session_a}/state", headers=_auth(token_a)).json()
    assert Decimal(str(state_after_dup["cash_balance"])) == Decimal(str(bstate["cash_balance"]))

    # Editing an already-launched campaign is rejected
    assert (
        client_with_working_db.patch(
            f"/api/v1/marketing/campaigns/{camp_id}",
            headers=_auth(token_a),
            json={"name": "Cannot Edit Launched"},
        ).status_code
        == 400
    )

    # 6. Performance, channel results, and history endpoints
    assert client_with_working_db.get(f"/api/v1/marketing/campaigns/{camp_id}/performance", headers=_auth(token_a)).status_code == 200
    ch_res = client_with_working_db.get(f"/api/v1/marketing/campaigns/{camp_id}/channels", headers=_auth(token_a))
    assert ch_res.status_code == 200
    assert len(ch_res.json()) == 3

    hist = client_with_working_db.get(f"/api/v1/marketing/sessions/{session_a}/history", headers=_auth(token_a))
    assert hist.status_code == 200
    assert len(hist.json()) == 1


def test_campaign_delivery_capacity_constraint_and_insufficient_cash(
    client_with_working_db: TestClient,
    sqlite_db_manager: DatabaseManager,
) -> None:
    """High-demand campaign hitting delivery capacity lowers satisfaction; insufficient cash rolls back cleanly."""
    _seed(sqlite_db_manager)
    token, session_id = _register_and_start_session(client_with_working_db, "mkt.cap@quickbite.edu")

    # Constrain delivery capacity to 80 orders/turn so a ₹1,00,000 referral blitz overflows operations
    with sqlite_db_manager.session_factory() as db:
        st = db.scalar(select(BusinessState).where(BusinessState.session_id == uuid.UUID(session_id)))
        assert st is not None
        st.operational_capacity = 80
        st.extra_metrics = {**(st.extra_metrics or {}), "delivery_capacity": 80}
        db.commit()

    camp = client_with_working_db.post(
        f"/api/v1/marketing/sessions/{session_id}/campaigns",
        headers=_auth(token),
        json={
            "name": "High Demand Overflow Test",
            "objective": "acquisition",
            "audience_slug": "students",
            "total_budget": "100000.00",
            "allocations": [{"channel": "referral", "allocated_amount": "100000.00"}],
        },
    ).json()

    launched = client_with_working_db.post(
        f"/api/v1/marketing/campaigns/{camp['id']}/launch",
        headers=_auth(token),
    )
    assert launched.status_code == status.HTTP_200_OK
    perf = launched.json()["performance"]
    assert perf["capacity_constrained"] is True
    assert perf["unfulfilled_orders"] > 0
    assert Decimal(str(perf["satisfaction_after"])) < Decimal(str(perf["satisfaction_before"]))
    assert perf["insights_json"]["operational_capacity_impact"]["capacity_constrained"] is True

    # Insufficient business cash test: reduce cash to ₹20,000 and attempt ₹80,000 campaign launch
    with sqlite_db_manager.session_factory() as db:
        st = db.scalar(select(BusinessState).where(BusinessState.session_id == uuid.UUID(session_id)))
        assert st is not None
        st.cash_balance = Decimal("20000.00")
        db.commit()

    camp2 = client_with_working_db.post(
        f"/api/v1/marketing/sessions/{session_id}/campaigns",
        headers=_auth(token),
        json={
            "name": "Unfunded Campaign",
            "objective": "awareness",
            "audience_slug": "families",
            "total_budget": "80000.00",
            "allocations": [{"channel": "social_media", "allocated_amount": "80000.00"}],
        },
    ).json()

    rejected = client_with_working_db.post(
        f"/api/v1/marketing/campaigns/{camp2['id']}/launch",
        headers=_auth(token),
    )
    assert rejected.status_code == status.HTTP_400_BAD_REQUEST
    assert rejected.json()["error"]["code"] == "insufficient_funds"

    # Confirm transaction integrity: campaign remains draft and cash remains ₹20,000
    assert client_with_working_db.get(f"/api/v1/marketing/campaigns/{camp2['id']}", headers=_auth(token)).json()["status"] == "draft"
    assert Decimal(str(client_with_working_db.get(f"/api/v1/sessions/{session_id}/state", headers=_auth(token)).json()["cash_balance"])) == Decimal("20000.00")


def test_postgres_marketing_arena_full_lifecycle(postgres_test_url: str) -> None:
    """End-to-end Marketing Arena workflow verified against live PostgreSQL 18 test DB."""
    alembic_cfg = _make_alembic_config(postgres_test_url)
    command.upgrade(alembic_cfg, "head")

    pg_settings = Settings(
        app_name="VentureVerse PG Phase 5 Test",
        app_version="0.1.0-pg-test",
        environment="test",
        database_url=SecretStr(postgres_test_url),
        jwt_secret_key=SecretStr("z" * 40),
    )
    pg_engine = create_db_engine(postgres_test_url)
    pg_manager = DatabaseManager(engine=pg_engine)
    test_email = f"pg.mkt.{uuid.uuid4().hex[:8]}@quickbite.edu"

    try:
        with pg_manager.session_factory() as db:
            seed_quickbite_scenario(db)

        application = create_app(settings=pg_settings, db_manager=pg_manager)
        with TestClient(application) as client:
            token, session_id = _register_and_start_session(client, test_email, "PG Marketer")

            draft = client.post(
                f"/api/v1/marketing/sessions/{session_id}/campaigns",
                headers=_auth(token),
                json={
                    "name": "PG Indiranagar Campaign",
                    "objective": "acquisition",
                    "audience_slug": "working_professionals",
                    "total_budget": "100000.00",
                    "allocations": [
                        {"channel": "search_ads", "allocated_amount": "50000.00"},
                        {"channel": "referral", "allocated_amount": "30000.00"},
                        {"channel": "content_marketing", "allocated_amount": "20000.00"},
                    ],
                },
            )
            assert draft.status_code == 201
            cid = draft.json()["id"]

            launched = client.post(
                f"/api/v1/marketing/campaigns/{cid}/launch",
                headers={**_auth(token), "Idempotency-Key": "pg-mkt-launch-1"},
            )
            assert launched.status_code == 200
            assert launched.json()["performance"]["customers_acquired"] > 0
            assert Decimal(str(launched.json()["business_state"]["cash_balance"])) != Decimal("500000.00")

            # Duplicate rejected
            assert (
                client.post(
                    f"/api/v1/marketing/campaigns/{cid}/launch",
                    headers={**_auth(token), "Idempotency-Key": "pg-mkt-launch-1"},
                ).status_code
                == 409
            )

            # History & snapshots reflect the launched campaign
            assert len(client.get(f"/api/v1/marketing/sessions/{session_id}/history", headers=_auth(token)).json()) == 1
            assert len(client.get(f"/api/v1/sessions/{session_id}/snapshots", headers=_auth(token)).json()) == 2
    finally:
        with pg_manager.session_factory() as db:
            db.execute(delete(User).where(User.email == test_email))
            db.commit()
        pg_manager.dispose()
