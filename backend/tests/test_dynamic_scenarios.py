"""Comprehensive tests for Dynamic Startup-Specific Questions, Conversations & Real-World Problems."""

from __future__ import annotations

from decimal import Decimal
import uuid

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.session import BusinessState
from app.services.dynamic_scenario_service import SCENARIO_CATALOG


def _register_and_auth(client: TestClient, email: str, full_name: str = "Founder Tester") -> dict[str, str]:
    res = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": full_name,
            "email": email,
            "password": "StrongPassword!123",
            "role": "learner",
        },
    )
    assert res.status_code == 201, res.text
    token = res.json()["tokens"]["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_catalog_covers_all_required_categories_personalities_and_industries() -> None:
    """Verify catalog includes all 16 problem categories, customer personalities, investor Qs & industries."""
    categories = {t["category"] for t in SCENARIO_CATALOG}
    expected_categories = {
        "cash_shortage",
        "declining_sales",
        "employee_resignation",
        "customer_complaint",
        "product_quality",
        "supplier_delay",
        "competitor_price_cut",
        "marketing_failure",
        "investor_rejection",
        "missed_deadline",
        "expense_spike",
        "negative_reviews",
        "inventory_shortage",
        "cybersecurity_incident",
        "compliance_issue",
        "unexpected_opportunity",
    }
    assert expected_categories.issubset(categories)

    personalities = {t.get("customer_personality") for t in SCENARIO_CATALOG if t.get("customer_personality")}
    assert {
        "happy_advocate",
        "angry_escalated",
        "price_sensitive",
        "refund_requester",
        "defect_reporter",
        "competitor_comparer",
        "returning_loyal",
        "feature_suggester",
    }.issubset(personalities)

    investor_keys = [t["template_key"] for t in SCENARIO_CATALOG if t["template_key"].startswith("inv_q")]
    assert len(investor_keys) >= 6
    assert len(SCENARIO_CATALOG) >= 30


def test_industry_specific_scenarios_and_non_repetition(
    client_with_working_db: TestClient, db_session: Session
) -> None:
    """Different startup industries receive tailored questions and repeated calls do not duplicate."""
    client = client_with_working_db
    headers = _register_and_auth(client, f"ind.{uuid.uuid4().hex[:6]}@ventureverse.edu")

    # Bootstrap default FoodTech session
    state_res = client.get("/api/v1/company/state", headers=headers)
    assert state_res.status_code == 200
    session_id = state_res.json()["session_id"]

    # Generate 3 sequential events for FoodTech -> must be industry-specific & non-repeating
    e1 = client.post("/api/v1/company/scenarios/generate", json={"session_id": session_id}, headers=headers)
    e2 = client.post("/api/v1/company/scenarios/generate", json={"session_id": session_id}, headers=headers)
    e3 = client.post("/api/v1/company/scenarios/generate", json={"session_id": session_id}, headers=headers)
    assert e1.status_code == 201 and e2.status_code == 201 and e3.status_code == 201
    keys = {e1.json()["template_key"], e2.json()["template_key"], e3.json()["template_key"]}
    assert len(keys) == 3
    assert any(k.startswith("foodtech_") for k in keys)

    # Switch industry_code to fintech and verify FinTech-specific question is generated
    bs = db_session.scalar(select(BusinessState).where(BusinessState.session_id == uuid.UUID(session_id)))
    assert bs is not None
    extra = dict(bs.extra_metrics or {})
    extra["industry_code"] = "fintech"
    bs.extra_metrics = extra
    db_session.commit()

    fin_ev = client.post("/api/v1/company/scenarios/generate", json={"session_id": session_id}, headers=headers)
    assert fin_ev.status_code == 201
    assert fin_ev.json()["industry_code"] == "fintech"
    assert fin_ev.json()["template_key"].startswith("fintech_")

    # Switch industry_code to fashion and verify Fashion-specific question is generated
    bs.extra_metrics = {**extra, "industry_code": "fashion"}
    db_session.commit()

    fash_ev = client.post("/api/v1/company/scenarios/generate", json={"session_id": session_id}, headers=headers)
    assert fash_ev.status_code == 201
    assert fash_ev.json()["industry_code"] == "fashion"
    assert fash_ev.json()["template_key"].startswith("fashion_")

    # Regression test: healthtech and edtech must NOT be misclassified as saas due to "tech" substring
    bs.extra_metrics = {**extra, "industry_code": "healthtech"}
    db_session.commit()
    health_ev = client.post("/api/v1/company/scenarios/generate", json={"session_id": session_id}, headers=headers)
    assert health_ev.status_code == 201
    assert health_ev.json()["industry_code"] == "healthtech"
    assert health_ev.json()["template_key"].startswith("healthtech_")

    bs.extra_metrics = {**extra, "industry_code": "edtech"}
    db_session.commit()
    ed_ev = client.post("/api/v1/company/scenarios/generate", json={"session_id": session_id}, headers=headers)
    assert ed_ev.status_code == 201
    assert ed_ev.json()["industry_code"] == "edtech"
    assert ed_ev.json()["template_key"].startswith("edtech_")


def test_discuss_resolve_consequences_opportunity_and_isolation(
    client_with_working_db: TestClient, db_session: Session, monkeypatch
) -> None:
    """Test multi-turn discussion with honest fallback, real Decimal consequences, escalation & user isolation."""
    client = client_with_working_db
    # Force deterministic fallback to verify honest ai_source reporting when Gemini is unavailable
    monkeypatch.setattr("app.services.dynamic_scenario_service.is_gemini_configured", lambda _s: False)

    headers_a = _register_and_auth(client, f"founderA.{uuid.uuid4().hex[:6]}@ventureverse.edu", "Founder A")
    headers_b = _register_and_auth(client, f"founderB.{uuid.uuid4().hex[:6]}@ventureverse.edu", "Founder B")

    state_res = client.get("/api/v1/company/state", headers=headers_a)
    session_id = state_res.json()["session_id"]
    initial_cash = Decimal(str(state_res.json()["cash_balance"]))

    # Generate a marketing_failure scenario
    gen = client.post(
        "/api/v1/company/scenarios/generate",
        json={"session_id": session_id, "category": "marketing_failure"},
        headers=headers_a,
    )
    assert gen.status_code == 201
    ev = gen.json()
    event_id = ev["id"]
    assert ev["status"] == "open"
    assert len(ev["options_json"]) >= 2

    # User B must be blocked from discussing or resolving User A's scenario (tenant isolation)
    unauth = client.post(
        f"/api/v1/company/scenarios/{event_id}/discuss",
        json={"message": "Trying to access another user's scenario"},
        headers=headers_b,
    )
    assert unauth.status_code == 403

    # Multi-turn discussion by User A (first vague, then analytical)
    d1 = client.post(
        f"/api/v1/company/scenarios/{event_id}/discuss",
        json={"message": "Fix it soon"},
        headers=headers_a,
    )
    assert d1.status_code == 200
    assert d1.json()["ai_source"] == "deterministic_fallback"
    assert "Challenge:" in d1.json()["reasoning_feedback"]

    d2 = client.post(
        f"/api/v1/company/scenarios/{event_id}/discuss",
        json={"message": "Let us audit the checkout funnel and run an A/B landing page test first."},
        headers=headers_a,
    )
    assert d2.status_code == 200
    assert d2.json()["ai_source"] == "deterministic_fallback"
    assert len(d2.json()["event"]["conversation_json"]) == 5  # 1 opening + 2 founder + 2 stakeholder turns

    # Resolve with the top option -> real Decimal consequences persisted + opportunity unlocked
    best_opt_key = ev["options_json"][0]["option_key"]
    res = client.post(
        f"/api/v1/company/scenarios/{event_id}/resolve",
        json={"option_key": best_opt_key},
        headers=headers_a,
    )
    assert res.status_code == 200
    body = res.json()
    assert body["event"]["status"] == "resolved"
    assert body["xp_awarded"] >= 85
    assert Decimal(str(body["updated_cash_balance"])) != initial_cash
    assert body["unlocked_opportunity"] is not None
    assert body["unlocked_opportunity"]["category"] == "unexpected_opportunity"

    # Persistence after refresh (GET /scenarios)
    listed = client.get(f"/api/v1/company/scenarios?session_id={session_id}", headers=headers_a)
    assert listed.status_code == 200
    assert any(item["id"] == event_id and item["status"] == "resolved" for item in listed.json())

    # Test custom founder response resolution on a customer scenario
    cust_gen = client.post(
        "/api/v1/company/scenarios/generate",
        json={"session_id": session_id, "customer_personality": "refund_requester"},
        headers=headers_a,
    )
    assert cust_gen.status_code == 201
    cust_id = cust_gen.json()["id"]
    cust_res = client.post(
        f"/api/v1/company/scenarios/{cust_id}/resolve",
        json={"custom_response": "Issue a transparent refund for the customer and audit our product margin copy."},
        headers=headers_a,
    )
    assert cust_res.status_code == 200
    assert cust_res.json()["event"]["status"] == "resolved"
    assert cust_res.json()["xp_awarded"] >= 85

    # Test escalation of an unresolved high/critical problem
    crit_gen = client.post(
        "/api/v1/company/scenarios/generate",
        json={"session_id": session_id, "category": "cash_shortage"},
        headers=headers_a,
    )
    assert crit_gen.status_code == 201
    cash_before_esc = Decimal(str(client.get(f"/api/v1/company/state?session_id={session_id}", headers=headers_a).json()["cash_balance"]))
    esc = client.post(f"/api/v1/company/scenarios/escalate-check?session_id={session_id}", headers=headers_a)
    assert esc.status_code == 200
    assert esc.json()["escalated_count"] >= 1
    assert Decimal(str(esc.json()["updated_cash_balance"])) < cash_before_esc
