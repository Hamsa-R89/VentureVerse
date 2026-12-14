"""Integration tests for VentureVerse Company-Life Simulator (employees, NL messages, confirmed decisions, isolation)."""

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


def test_company_life_messaging_nl_decision_and_deterministic_execution(
    client_with_working_db: TestClient,
) -> None:
    client = client_with_working_db
    headers = _register_and_headers(client, "founder_hq@university.edu", "Meera Founder")

    # 1. Load company state -> auto-seeds starter session, 11 employees, 3 assignments, 4 messages
    st = client.get("/api/v1/company/state", headers=headers)
    assert st.status_code == 200, st.text
    data = st.json()
    assert len(data["employees"]) == 11
    assert len(data["assignments"]) >= 3
    assert len(data["messages"]) >= 4
    assert data["unread_count"] >= 4
    initial_cash = data["cash_balance"]

    fin_mgr = next(e for e in data["employees"] if e["role_key"] == "finance_manager")

    # 2. Send natural-language reply with concrete financial instruction
    msg_resp = client.post(
        "/api/v1/company/messages",
        json={
            "session_id": data["session_id"],
            "employee_id": fin_mgr["id"],
            "body": "Reduce unnecessary operating costs by 10%, but don't reduce employee salaries.",
            "idempotency_key": "nl-fin-cut-001",
        },
        headers=headers,
    )
    assert msg_resp.status_code == 201, msg_resp.text
    mdata = msg_resp.json()
    assert mdata["founder_message"]["sender_type"] == "founder"
    assert mdata["reply_message"]["sender_type"] == "employee"
    proposal = mdata["proposed_decision"]
    assert proposal is not None
    assert proposal["parsed_intent"] == "reduce_operating_costs"
    assert proposal["validation_status"] == "valid"
    assert proposal["status"] == "pending_confirmation"
    assert proposal["proposed_operation_json"]["protect_salaries"] is True

    # Verify cash was NOT mutated prior to explicit founder confirmation
    before_confirm = client.get("/api/v1/company/state", headers=headers).json()
    assert before_confirm["cash_balance"] == initial_cash

    # 3. Explicitly confirm decision -> executes real deterministic simulation turn!
    conf = client.post(f"/api/v1/company/decisions/{proposal['id']}/confirm", headers=headers)
    assert conf.status_code == 200, conf.text
    cdata = conf.json()
    assert cdata["decision"]["status"] == "executed"
    assert cdata["decision"]["executed_decision_id"] is not None
    assert cdata["turn_after"] >= 2
    assert cdata["xp_awarded"] >= 60
    assert cdata["assignment_completed"] is True

    # 4. Duplicate confirmation must be rejected (409 Conflict)
    dup_conf = client.post(f"/api/v1/company/decisions/{proposal['id']}/confirm", headers=headers)
    assert dup_conf.status_code == 409

    # 5. Over-budget marketing spend must be rejected cleanly
    over_resp = client.post(
        "/api/v1/company/messages",
        json={
            "session_id": data["session_id"],
            "employee_id": fin_mgr["id"],
            "body": "Spend ₹95,00,000 on marketing ads right now.",
            "idempotency_key": "nl-over-budget-001",
        },
        headers=headers,
    )
    assert over_resp.status_code == 201, over_resp.text
    assert over_resp.json()["proposed_decision"]["validation_status"] == "rejected"


def test_company_hire_employee_and_cross_user_isolation(
    client_with_working_db: TestClient,
) -> None:
    client = client_with_working_db
    h1 = _register_and_headers(client, "hq_user1@university.edu", "Founder One")
    h2 = _register_and_headers(client, "hq_user2@university.edu", "Founder Two")

    st1 = client.get("/api/v1/company/state", headers=h1).json()
    # Hire a new Marketing Growth Analyst
    hire = client.post(
        "/api/v1/company/employees/hire",
        json={
            "session_id": st1["session_id"],
            "name": "Kabir Sen",
            "role_title": "Growth Analyst",
            "department": "Marketing",
            "salary_inr": "45000.00",
        },
        headers=h1,
    )
    assert hire.status_code == 201, hire.text
    assert hire.json()["room_id"] == "marketing"

    st1_after = client.get("/api/v1/company/state", headers=h1).json()
    assert len(st1_after["employees"]) == 12

    # User 2 cannot access User 1's company session
    forbidden = client.get(f"/api/v1/company/state?session_id={st1['session_id']}", headers=h2)
    assert forbidden.status_code == 403
