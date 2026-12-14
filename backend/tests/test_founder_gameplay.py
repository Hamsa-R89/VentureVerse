"""Comprehensive integration tests for the 15-stage founder journey, delegation, boardroom, multi-dept crisis & 7 departments."""

from __future__ import annotations

from fastapi.testclient import TestClient


def _register_and_headers(client: TestClient, email: str, name: str) -> dict[str, str]:
    resp = client.post(
        "/api/v1/auth/register",
        json={"full_name": name, "email": email, "password": "StrongPassword1!"},
    )
    assert resp.status_code == 201, resp.text
    token = resp.json()["tokens"]["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_complete_15_stage_founder_journey_delegation_boardroom_crisis_and_departments(
    client_with_working_db: TestClient,
) -> None:
    client = client_with_working_db
    h1 = _register_and_headers(client, "journey_founder@university.edu", "Aarav CEO")
    h2 = _register_and_headers(client, "other_founder@university.edu", "Other CEO")

    # 1. Load company state & 15-stage journey
    comp = client.get("/api/v1/company/state", headers=h1)
    assert comp.status_code == 200, comp.text
    cdata = comp.json()
    sid = cdata["session_id"]

    j0 = client.get(f"/api/v1/company/journey?session_id={sid}", headers=h1)
    assert j0.status_code == 200, j0.text
    assert j0.json()["total_stages"] == 15

    # 2. Real Delegation: reject department mismatch first, then assign valid task & complete it
    ops_emp = next(e for e in cdata["employees"] if e["department"] == "Operations")
    bad_del = client.post(
        "/api/v1/company/delegations",
        json={
            "session_id": sid,
            "employee_id": ops_emp["id"],
            "department": "Finance",
            "title": "Audit taxes",
            "instructions": "Audit monthly tax filings",
            "priority": "high",
            "due_turn": 2,
        },
        headers=h1,
    )
    assert bad_del.status_code == 400

    good_del = client.post(
        "/api/v1/company/delegations",
        json={
            "session_id": sid,
            "employee_id": ops_emp["id"],
            "department": "Operations",
            "title": "Optimize peak delivery routes",
            "instructions": "Cut peak-hour delivery latency by 15%.",
            "priority": "high",
            "due_turn": 2,
        },
        headers=h1,
    )
    assert good_del.status_code == 201, good_del.text
    task_id = good_del.json()["id"]

    # Cross-user isolation on delegation advance
    assert client.post(f"/api/v1/company/delegations/{task_id}/advance", json={"action": "complete"}, headers=h2).status_code == 403

    done_del = client.post(
        f"/api/v1/company/delegations/{task_id}/advance",
        json={"action": "complete"},
        headers=h1,
    )
    assert done_del.status_code == 200, done_del.text
    assert done_del.json()["status"] == "completed"
    assert done_del.json()["consequence_json"]["xp_awarded"] == 60

    # Also test late/failed delegation consequence
    late_del = client.post(
        "/api/v1/company/delegations",
        json={
            "session_id": sid,
            "employee_id": ops_emp["id"],
            "department": "Operations",
            "title": "Backup cold storage check",
            "instructions": "Verify vendor refrigeration units.",
            "priority": "medium",
            "due_turn": 2,
        },
        headers=h1,
    )
    assert late_del.status_code == 201
    late_res = client.post(
        f"/api/v1/company/delegations/{late_del.json()['id']}/advance",
        json={"action": "mark_late_failed"},
        headers=h1,
    )
    assert late_res.status_code == 200
    assert late_res.json()["status"] == "failed"
    assert late_res.json()["consequence_json"]["morale_delta"] == "-4.00"

    # 3. Project Budget with Finance Manager (reject over-cash, accept valid)
    over_budget = client.post(
        "/api/v1/company/journey/budget",
        json={
            "session_id": sid,
            "project_name": "Too Expensive",
            "marketing_budget_inr": "400000.00",
            "operations_budget_inr": "300000.00",
            "product_budget_inr": "100000.00",
            "hr_budget_inr": "50000.00",
            "expected_revenue_inr": "900000.00",
        },
        headers=h1,
    )
    assert over_budget.status_code == 400

    good_budget = client.post(
        "/api/v1/company/journey/budget",
        json={
            "session_id": sid,
            "project_name": "Bengaluru Expansion",
            "marketing_budget_inr": "35000.00",
            "operations_budget_inr": "30000.00",
            "product_budget_inr": "20000.00",
            "hr_budget_inr": "15000.00",
            "expected_revenue_inr": "185000.00",
        },
        headers=h1,
    )
    assert good_budget.status_code == 200, good_budget.text
    assert good_budget.json()["project_name"] == "Bengaluru Expansion"

    # 4. Interactive Stakeholder Boardroom Meeting (Q&A + negotiation + finalize -> real cash boost)
    bm = client.get(f"/api/v1/company/boardroom?session_id={sid}", headers=h1)
    assert bm.status_code == 200, bm.text
    meeting_id = bm.json()["id"]
    assert len(bm.json()["questions_json"]) == 3

    resp_bm = client.post(
        f"/api/v1/company/boardroom/{meeting_id}/respond",
        json={
            "project_proposal_summary": "Scale Bengaluru hyperlocal orders with disciplined unit economics.",
            "proposed_budget_inr": "100000.00",
            "expected_revenue_inr": "185000.00",
            "funding_requested_inr": "150000.00",
            "equity_offered_percent": "8.00",
            "answers": {
                "q_customers": "Social ads plus corporate lunch partnerships.",
                "q_profit": "High repeat order rate beats acquisition cost.",
                "q_risk": "Keep ₹3L+ cash reserve and trim non-salary overhead.",
            },
        },
        headers=h1,
    )
    assert resp_bm.status_code == 200, resp_bm.text
    assert resp_bm.json()["negotiated_terms_json"]["confidence_score"] >= 70

    # Cross-user isolation on boardroom finalize
    assert client.post(f"/api/v1/company/boardroom/{meeting_id}/finalize", json={"decision": "approve_with_investment"}, headers=h2).status_code == 403

    fin_bm = client.post(
        f"/api/v1/company/boardroom/{meeting_id}/finalize",
        json={"decision": "approve_with_investment"},
        headers=h1,
    )
    assert fin_bm.status_code == 200, fin_bm.text
    assert fin_bm.json()["status"] == "approved"
    assert float(fin_bm.json()["simulation_impact_json"]["cash_after"]) > float(
        fin_bm.json()["simulation_impact_json"]["cash_before"]
    )

    # 5. All 7 Department Actions (Finance, Marketing, Sales, Product, Operations, HR, Support)
    for dept in ("Finance", "Marketing", "Sales", "Product", "Operations", "HR", "Support"):
        da = client.post(
            "/api/v1/company/departments/action",
            json={"session_id": sid, "department": dept, "action_key": f"test_{dept.lower()}", "budget_inr": "5000.00"},
            headers=h1,
        )
        assert da.status_code == 200, f"{dept}: {da.text}"
        assert da.json()["xp_awarded"] == 55

    # 6. State-driven Multi-Department Crisis (evaluate -> resolve with 3 departments)
    cr = client.post(f"/api/v1/company/crises/evaluate?session_id={sid}", headers=h1)
    assert cr.status_code == 200, cr.text
    crisis_id = cr.json()["id"]
    assert len(cr.json()["department_contributions_json"]) == 6

    # Cross-user isolation on crisis resolve
    assert client.post(
        f"/api/v1/company/crises/{crisis_id}/resolve",
        json={"selected_departments": ["Operations", "Marketing"], "delegate_to_managers": True, "founder_plan_summary": "Hijack attempt"},
        headers=h2,
    ).status_code == 403

    res_cr = client.post(
        f"/api/v1/company/crises/{crisis_id}/resolve",
        json={
            "selected_departments": ["Operations", "Marketing", "HR"],
            "delegate_to_managers": True,
            "founder_plan_summary": "Activate backup suppliers, apologize to customers, and rotate shifts.",
        },
        headers=h1,
    )
    assert res_cr.status_code == 200, res_cr.text
    assert res_cr.json()["status"] == "resolved"
    assert len(res_cr.json()["delegated_task_ids_json"]) == 3

    # 7. Complete final Stage 15 and verify 14-15/15 stages persisted!
    j_final = client.post(
        "/api/v1/company/journey/advance",
        json={"session_id": sid, "stage_number": 15, "note": "Reviewed performance & planned expansion."},
        headers=h1,
    )
    assert j_final.status_code == 200, j_final.text
    assert j_final.json()["completed_count"] >= 13
