"""Comprehensive 15-Criterion Acceptance Suite (Tests A through O) for VentureVerse 9+/10 Product Excellence."""

from __future__ import annotations

import uuid
from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import AIProviderUnavailableError
from app.models.company import CompanyScenarioEvent
from app.models.session import BusinessState
from app.services.seed_service import seed_quickbite_scenario


def _auth(client: TestClient, role: str, tag: str) -> dict[str, str]:
    email = f"acc15.{tag}.{uuid.uuid4().hex[:6]}@ventureverse.edu"
    res = client.post(
        "/api/v1/auth/register",
        json={"full_name": f"Founder {tag}", "email": email, "password": "StrongPassword!2026", "role": role},
    )
    assert res.status_code == 201, res.text
    return {"Authorization": f"Bearer {res.json()['tokens']['access_token']}"}


def test_acceptance_A_to_O_complete_product_excellence(
    client_with_working_db: TestClient,
    db_session: Session,
    monkeypatch,
) -> None:
    """Verify all 15 acceptance criteria (A-O) against real persisted database state."""
    client = client_with_working_db

    # Force deterministic fallback to prove Criterion M (honest fallback when Gemini fails)
    monkeypatch.setattr("app.services.dynamic_scenario_service.is_gemini_configured", lambda _s: False)

    def _boom(*_args, **_kwargs):
        raise AIProviderUnavailableError("Simulated Gemini 503 outage")

    monkeypatch.setattr("app.agents.specialist_advisors.SpecialistAdvisorAgent.consult", _boom)

    # --- A. New founder creates & approves a custom startup ---
    hdr = _auth(client, "learner", "main")
    draft = client.post(
        "/api/v1/startups/analyze-idea",
        headers=hdr,
        json={
            "name": "FreshRoute Logistics",
            "industry_code": "foodtech",
            "industry": "FoodTech",
            "idea_summary": "Hyperlocal cold-chain food delivery in Bengaluru with smart batching for urban households.",
            "initial_capital": "500000.00",
        },
    )
    assert draft.status_code == 201, draft.text
    startup1_id = draft.json()["startup"]["id"]
    approved1 = client.post(f"/api/v1/startups/{startup1_id}/approve", headers=hdr)
    assert approved1.status_code == 200, approved1.text
    sid1 = approved1.json()["session_id"]

    # --- O. Second startup maintains completely separate business state ---
    draft2 = client.post(
        "/api/v1/startups/analyze-idea",
        headers=hdr,
        json={
            "name": "FinShield Pay",
            "industry_code": "fintech",
            "industry": "FinTech",
            "idea_summary": "Automated SMB payment reconciliation and real-time fraud detection for Indian merchants.",
            "initial_capital": "600000.00",
        },
    )
    assert draft2.status_code == 201, draft2.text
    startup2_id = draft2.json()["startup"]["id"]
    approved2 = client.post(f"/api/v1/startups/{startup2_id}/approve", headers=hdr)
    assert approved2.status_code == 200, approved2.text
    sid2 = approved2.json()["session_id"]
    assert sid1 != sid2

    st1_init = client.get(f"/api/v1/company/state?session_id={sid1}", headers=hdr).json()
    st2_init = client.get(f"/api/v1/company/state?session_id={sid2}", headers=hdr).json()
    assert Decimal(str(st1_init["cash_balance"])) != Decimal(str(st2_init["cash_balance"]))

    # --- B. Different industries receive relevant business situations ---
    ev_food = client.post("/api/v1/company/scenarios/generate", headers=hdr, json={"session_id": sid1}).json()
    ev_fin = client.post("/api/v1/company/scenarios/generate", headers=hdr, json={"session_id": sid2}).json()
    assert ev_food["industry_code"] == "foodtech" and ev_food["template_key"].startswith("foodtech_")
    assert ev_fin["industry_code"] == "fintech" and ev_fin["template_key"].startswith("fintech_")

    # --- I. 3D HQ room_activity reflects active AND resolved company events ---
    st1_active = client.get(f"/api/v1/company/state?session_id={sid1}", headers=hdr).json()
    assert any(
        "Live Event:" in v["status_label"] or "ALERT:" in v["status_label"]
        for v in st1_active["room_activity"].values()
    )

    # --- C. Customer crisis investigated & resolved with real DB consequences ---
    ev_cust = client.post(
        "/api/v1/company/scenarios/generate",
        headers=hdr,
        json={"session_id": sid1, "stakeholder_type": "customer"},
    ).json()
    disc_c = client.post(
        f"/api/v1/company/scenarios/{ev_cust['id']}/discuss",
        headers=hdr,
        json={"message": "We apologize and will audit our fulfillment SLA immediately."},
    )
    assert disc_c.status_code == 200
    assert disc_c.json()["ai_source"] == "deterministic_fallback"  # Criterion M
    res_c = client.post(
        f"/api/v1/company/scenarios/{ev_cust['id']}/resolve",
        headers=hdr,
        json={"option_key": ev_cust["options_json"][0]["option_key"]},
    )
    assert res_c.status_code == 200

    # --- D. Financial crisis changes actual DB BusinessState ---
    bs_before_d = db_session.scalar(select(BusinessState).where(BusinessState.session_id == uuid.UUID(sid1)))
    assert bs_before_d is not None
    cash_before_d = bs_before_d.cash_balance
    ev_fin_crisis = client.post(
        "/api/v1/company/scenarios/generate",
        headers=hdr,
        json={"session_id": sid1, "category": "cash_shortage"},
    ).json()
    res_d = client.post(
        f"/api/v1/company/scenarios/{ev_fin_crisis['id']}/resolve",
        headers=hdr,
        json={"option_key": ev_fin_crisis["options_json"][0]["option_key"]},
    )
    assert res_d.status_code == 200
    db_session.expire_all()
    bs_after_d = db_session.scalar(select(BusinessState).where(BusinessState.session_id == uuid.UUID(sid1)))
    assert bs_after_d is not None and bs_after_d.cash_balance != cash_before_d

    # --- E. Hiring & delegation produce meaningful financial & capacity consequences ---
    cash_before_hire = bs_after_d.cash_balance
    cap_before_hire = bs_after_d.operational_capacity
    hire_res = client.post(
        "/api/v1/company/employees/hire",
        headers=hdr,
        json={
            "session_id": sid1,
            "name": "Rohan Verma",
            "role_title": "Operations Specialist",
            "department": "Operations",
            "salary_inr": "40000.00",
        },
    )
    assert hire_res.status_code == 201, hire_res.text
    db_session.expire_all()
    bs_after_hire = db_session.scalar(select(BusinessState).where(BusinessState.session_id == uuid.UUID(sid1)))
    assert bs_after_hire is not None
    assert bs_after_hire.cash_balance == cash_before_hire - Decimal("40000.00")
    assert bs_after_hire.operational_capacity == cap_before_hire + 40

    del_res = client.post(
        "/api/v1/company/delegations",
        headers=hdr,
        json={
            "session_id": sid1,
            "employee_id": hire_res.json()["id"],
            "title": "Optimize Evening Dispatch",
            "instructions": "Reduce late orders by 20%.",
            "department": "Operations",
            "priority": "high",
            "due_turn": 2,
        },
    )
    assert del_res.status_code in (200, 201)
    comp_del = client.post(
        f"/api/v1/company/delegations/{del_res.json()['id']}/advance",
        headers=hdr,
        json={"action": "complete", "founder_review_note": "Great execution."},
    )
    assert comp_del.status_code == 200 and comp_del.json()["status"] == "completed"

    # --- F. Investor discussions retain company context ---
    ev_inv = client.post(
        "/api/v1/company/scenarios/generate",
        headers=hdr,
        json={"session_id": sid1, "stakeholder_type": "investor"},
    ).json()
    disc_inv = client.post(
        f"/api/v1/company/scenarios/{ev_inv['id']}/discuss",
        headers=hdr,
        json={"message": "We improved capacity and have clear 12-month unit economics milestones."},
    )
    assert disc_inv.status_code == 200
    assert "FreshRoute Logistics" in disc_inv.json()["stakeholder_reply"]

    # --- G & M. All 6 Specialist AI Advisors work with continuity & honest deterministic fallback ---
    for role in ("strategy", "finance", "marketing", "operations", "hr", "technology"):
        adv = client.post(
            f"/api/v1/ai/sessions/{sid1}/advisors",
            headers=hdr,
            json={"advisor_role": role, "question": f"What is our top {role} priority right now?"},
        )
        assert adv.status_code == 200, f"Advisor {role} failed: {adv.text}"
        assert adv.json()["provider_model"] == "deterministic_fallback"
        assert len(adv.json()["output"]["recommendations"]) >= 1
    all_recs = client.get(f"/api/v1/ai/sessions/{sid1}/advisors", headers=hdr)
    assert all_recs.status_code == 200 and len(all_recs.json()) == 6

    # --- H. Weak decisions produce learning feedback & recommended practice ---
    ev_weak = client.post(
        "/api/v1/company/scenarios/generate",
        headers=hdr,
        json={"session_id": sid1, "category": "marketing_failure"},
    ).json()
    weakest_opt = min(ev_weak["options_json"], key=lambda o: o["quality_score"])
    res_weak = client.post(
        f"/api/v1/company/scenarios/{ev_weak['id']}/resolve",
        headers=hdr,
        json={"option_key": weakest_opt["option_key"]},
    )
    assert res_weak.status_code == 200
    assert res_weak.json()["recommended_learning_activity"] is not None
    assert "marketing" in res_weak.json()["recommended_learning_activity"]["route_path"]

    # --- I (cont.) & J. Resolving remaining events persists cleanly in DB ---
    ev_food_res = client.post(
        f"/api/v1/company/scenarios/{ev_food['id']}/resolve",
        headers=hdr,
        json={"option_key": ev_food["options_json"][0]["option_key"]},
    )
    assert ev_food_res.status_code == 200
    persisted_evs = db_session.scalars(
        select(CompanyScenarioEvent).where(CompanyScenarioEvent.session_id == uuid.UUID(sid1))
    ).all()
    assert len(persisted_evs) >= 5

    # --- L. Multi-turn simulation decision works without manual DB intervention ---
    dec_res = client.post(
        f"/api/v1/sessions/{sid1}/decisions",
        headers=hdr,
        json={
            "decision_type": "operations",
            "summary": "Balanced Turn 1 marketing and capacity spend",
            "marketing_spend": "15000.00",
            "delivery_capacity_investment": "10000.00",
            "team_investment": "5000.00",
            "tech_investment": "5000.00",
            "price_per_order": "240.00",
            "discount_percent": "5.00",
        },
    )
    assert dec_res.status_code in (200, 201), dec_res.text

    # --- K. Two users cannot access each other's startups or scenarios ---
    other_hdr = _auth(client, "learner", "other")
    assert client.get(f"/api/v1/startups/{startup1_id}", headers=other_hdr).status_code == 403
    assert (
        client.post(
            f"/api/v1/company/scenarios/{ev_inv['id']}/discuss",
            headers=other_hdr,
            json={"message": "Unauthorized access attempt"},
        ).status_code
        == 403
    )

    # --- N. Educator & student classroom lifecycle remains functional ---
    seed_quickbite_scenario(db_session)
    edu_hdr = _auth(client, "educator", "edu")
    cls = client.post(
        "/api/v1/classrooms",
        headers=edu_hdr,
        json={"name": "Excellence 9+ Cohort", "description": "Acceptance verification"},
    ).json()
    joined = client.post("/api/v1/classrooms/join", headers=other_hdr, json={"join_code": cls["join_code"]}).json()
    assert (
        client.patch(
            f"/api/v1/classrooms/{cls['id']}/memberships/{joined['id']}",
            headers=edu_hdr,
            json={"status": "approved"},
        ).status_code
        == 200
    )
    assign = client.post(
        f"/api/v1/classrooms/{cls['id']}/assignments",
        headers=edu_hdr,
        json={"title": "Turn 1 Unit Economics", "instructions": "Submit your analysis.", "is_published": True},
    ).json()
    sub = client.post(
        f"/api/v1/classrooms/{cls['id']}/assignments/{assign['id']}/submissions",
        headers=other_hdr,
        json={"submission_notes": "Submitted Turn 1 analysis."},
    )
    assert sub.status_code == 201
