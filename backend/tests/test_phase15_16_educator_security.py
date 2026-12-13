"""Phase 15 & 16 tests: Educator RBAC, classroom tenant isolation, real analytics, admin audit logs & security."""

from __future__ import annotations

import uuid
from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.config import Settings
from app.database.session import DatabaseManager
from app.main import create_app
from app.models.user import User
from app.services.seed_service import seed_quickbite_scenario


def _make_test_client() -> tuple[TestClient, DatabaseManager]:
    settings = Settings()
    db_url = settings.test_database_url.get_secret_value() if settings.test_database_url else settings.sqlalchemy_database_url
    test_settings = Settings(
        environment="test",
        database_url=db_url,  # type: ignore[arg-type]
        rate_limit_backend="memory",
    )
    mgr = DatabaseManager.from_settings(test_settings)
    with mgr.session_factory() as db:
        seed_quickbite_scenario(db)
    app = create_app(settings=test_settings, db_manager=mgr)
    return TestClient(app), mgr


def _register(client: TestClient, *, name: str, role: str = "learner") -> tuple[str, str, str]:
    email = f"p15_{role}_{uuid.uuid4().hex[:10]}@example.com"
    resp = client.post(
        "/api/v1/auth/register",
        json={"full_name": name, "email": email, "password": "StrongPassword123!", "role": role},
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    return data["user"]["id"], email, data["tokens"]["access_token"]


def test_self_registration_blocks_admin_privilege_escalation() -> None:
    client, mgr = _make_test_client()
    try:
        for disallowed_role in ("admin", "superadmin", "owner"):
            resp = client.post(
                "/api/v1/auth/register",
                json={
                    "full_name": "Attacker",
                    "email": f"attacker_{uuid.uuid4().hex[:8]}@example.com",
                    "password": "StrongPassword123!",
                    "role": disallowed_role,
                },
            )
            assert resp.status_code == 422
    finally:
        mgr.dispose()


def test_decision_turn_progression_matches_business_state_turn_number() -> None:
    """Verify session starts at turn 1, Turn 1 executes as turn 1 -> advances to 2, Turn 2 executes as turn 2 -> 3."""
    client, mgr = _make_test_client()
    try:
        _uid, _email, token = _register(client, name="Turn Tester", role="learner")
        headers = {"Authorization": f"Bearer {token}"}

        r_sess = client.post("/api/v1/sessions", json={"scenario_slug": "quickbite-bengaluru"}, headers=headers)
        assert r_sess.status_code == 201
        sid = r_sess.json()["id"]
        assert r_sess.json()["current_turn"] == 1
        assert r_sess.json()["business_state"]["turn_number"] == 1

        r_t1 = client.post(
            f"/api/v1/sessions/{sid}/decisions",
            json={"decision_type": "strategy", "summary": "Turn 1 launch", "marketing_spend": "10000.00"},
            headers={**headers, "Idempotency-Key": f"turn1-{sid}"},
        )
        assert r_t1.status_code == 201
        assert r_t1.json()["executed_turn"] == 1
        assert r_t1.json()["business_state"]["turn_number"] == 2

        r_t2 = client.post(
            f"/api/v1/sessions/{sid}/decisions",
            json={"decision_type": "operations", "summary": "Turn 2 scale", "delivery_capacity_investment": "10000.00"},
            headers={**headers, "Idempotency-Key": f"turn2-{sid}"},
        )
        assert r_t2.status_code == 201
        assert r_t2.json()["executed_turn"] == 2
        assert r_t2.json()["business_state"]["turn_number"] == 3
    finally:
        mgr.dispose()


def test_educator_classroom_lifecycle_isolation_and_real_analytics() -> None:
    client, mgr = _make_test_client()
    try:
        _ed1_id, _ed1_email, ed1_token = _register(client, name="Prof Alpha", role="educator")
        _ed2_id, _ed2_email, ed2_token = _register(client, name="Prof Beta", role="educator")
        _st1_id, st1_email, st1_token = _register(client, name="Student One", role="learner")
        _st2_id, _st2_email, st2_token = _register(client, name="Student Two", role="learner")

        # Learner cannot create a classroom (RBAC 403)
        r_forbid = client.post(
            "/api/v1/classrooms",
            json={"name": "Unauthorized Class"},
            headers={"Authorization": f"Bearer {st1_token}"},
        )
        assert r_forbid.status_code == 403

        # Educator 1 creates a classroom
        r_create = client.post(
            "/api/v1/classrooms",
            json={"name": "MBA Entrepreneurship 101", "institution": "IIM Bengaluru"},
            headers={"Authorization": f"Bearer {ed1_token}"},
        )
        assert r_create.status_code == 201, r_create.text
        classroom = r_create.json()
        cid = classroom["id"]
        join_code = classroom["join_code"]
        assert join_code.startswith("VV-")

        # SQL injection probe on join code returns safe 404
        r_sqli = client.post(
            "/api/v1/classrooms/join",
            json={"join_code": "' OR '1'='1"},
            headers={"Authorization": f"Bearer {st1_token}"},
        )
        assert r_sqli.status_code == 404

        # Cross-educator IDOR isolation: Educator 2 cannot access Educator 1's classroom
        assert client.get(f"/api/v1/classrooms/{cid}/memberships", headers={"Authorization": f"Bearer {ed2_token}"}).status_code == 403
        assert client.get(f"/api/v1/classrooms/{cid}/analytics", headers={"Authorization": f"Bearer {ed2_token}"}).status_code == 403
        assert client.post(
            f"/api/v1/classrooms/{cid}/assignments",
            json={"title": "Hijack Assignment"},
            headers={"Authorization": f"Bearer {ed2_token}"},
        ).status_code == 403

        # Educator 1 invites Student 1, Student 1 joins via code -> immediately approved
        r_inv = client.post(
            f"/api/v1/classrooms/{cid}/invitations",
            json={"student_email": st1_email},
            headers={"Authorization": f"Bearer {ed1_token}"},
        )
        assert r_inv.status_code == 201
        assert r_inv.json()["status"] == "invited"

        r_join = client.post(
            "/api/v1/classrooms/join",
            json={"join_code": join_code},
            headers={"Authorization": f"Bearer {st1_token}"},
        )
        assert r_join.status_code == 201
        membership_id = r_join.json()["id"]
        assert r_join.json()["status"] == "approved"

        # Educator 1 publishes an assignment
        r_assign = client.post(
            f"/api/v1/classrooms/{cid}/assignments",
            json={"title": "QuickBite Turn 1 Strategy", "instructions": "Complete your first simulation decision."},
            headers={"Authorization": f"Bearer {ed1_token}"},
        )
        assert r_assign.status_code == 201

        # Approved Student 1 can view assignments; non-member Student 2 gets 403
        assert len(client.get(f"/api/v1/classrooms/{cid}/assignments", headers={"Authorization": f"Bearer {st1_token}"}).json()) == 1
        assert client.get(f"/api/v1/classrooms/{cid}/assignments", headers={"Authorization": f"Bearer {st2_token}"}).status_code == 403

        # Student 1 creates a real QuickBite session and submits a real simulation decision
        r_sess = client.post(
            "/api/v1/sessions",
            json={"scenario_slug": "quickbite-bengaluru"},
            headers={"Authorization": f"Bearer {st1_token}"},
        )
        assert r_sess.status_code == 201
        sid = r_sess.json()["id"]
        r_dec = client.post(
            f"/api/v1/sessions/{sid}/decisions",
            json={
                "decision_type": "marketing",
                "summary": "Launch Bengaluru student campaign",
                "marketing_spend": "20000.00",
            },
            headers={"Authorization": f"Bearer {st1_token}", "Idempotency-Key": f"p15-dec-{sid}"},
        )
        assert r_dec.status_code == 201

        # Educator 1 fetches real database-backed analytics
        r_ana = client.get(f"/api/v1/classrooms/{cid}/analytics?days=30", headers={"Authorization": f"Bearer {ed1_token}"})
        assert r_ana.status_code == 200, r_ana.text
        ana = r_ana.json()
        assert ana["approved_students"] == 1
        assert ana["total_sessions"] == 1
        assert ana["total_decisions"] == 1
        assert ana["assignments_count"] == 1
        assert len(ana["students"]) == 1
        assert Decimal(ana["students"][0]["latest_cash_balance"]) > Decimal("0")

        # Educator 1 revokes Student 1 -> Student 1 loses access immediately
        r_rev = client.patch(
            f"/api/v1/classrooms/{cid}/memberships/{membership_id}",
            json={"status": "revoked"},
            headers={"Authorization": f"Bearer {ed1_token}"},
        )
        assert r_rev.status_code == 200
        assert r_rev.json()["status"] == "revoked"
        assert client.get(f"/api/v1/classrooms/{cid}/assignments", headers={"Authorization": f"Bearer {st1_token}"}).status_code == 403
    finally:
        mgr.dispose()


def test_admin_rbac_and_immutable_audit_logs() -> None:
    client, mgr = _make_test_client()
    try:
        learner_id, _le, learner_token = _register(client, name="Regular Learner", role="learner")
        _ed_id, _ee, ed_token = _register(client, name="Educator User", role="educator")
        admin_id, admin_email, _tmp_token = _register(client, name="Platform Admin", role="educator")

        # Promote admin account directly in DB (admins cannot self-register via public API)
        with mgr.session_factory() as db:
            user = db.scalar(select(User).where(User.email == admin_email))
            assert user is not None
            user.role = "admin"
            db.commit()

        # Re-login as admin to obtain admin-role JWT
        r_login = client.post(
            "/api/v1/auth/login",
            json={"email": admin_email, "password": "StrongPassword123!"},
        )
        assert r_login.status_code == 200
        admin_token = r_login.json()["tokens"]["access_token"]

        # Learner and Educator are blocked from /api/v1/admin/*
        assert client.get("/api/v1/admin/overview", headers={"Authorization": f"Bearer {learner_token}"}).status_code == 403
        assert client.get("/api/v1/admin/overview", headers={"Authorization": f"Bearer {ed_token}"}).status_code == 403

        # Admin can read platform overview & promote learner -> educator with audit log
        r_ov = client.get("/api/v1/admin/overview", headers={"Authorization": f"Bearer {admin_token}"})
        assert r_ov.status_code == 200
        assert r_ov.json()["total_users"] >= 3

        r_role = client.patch(
            f"/api/v1/admin/users/{learner_id}/role",
            json={"role": "educator"},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert r_role.status_code == 200
        assert r_role.json()["role"] == "educator"

        r_logs = client.get("/api/v1/admin/audit-logs", headers={"Authorization": f"Bearer {admin_token}"})
        assert r_logs.status_code == 200
        actions = [entry["action"] for entry in r_logs.json()]
        assert "admin.update_user_role" in actions
        assert admin_id is not None
    finally:
        mgr.dispose()


def test_pending_membership_approval_and_assignment_submission_workflow() -> None:
    """Verify pending guard, authorized approval, duplicate guards, student submission, and educator review."""
    client, mgr = _make_test_client()
    try:
        _ed1_id, _e1, ed1_token = _register(client, name="Prof One", role="educator")
        _ed2_id, _e2, ed2_token = _register(client, name="Prof Two", role="educator")
        _st_id, _s1, st_token = _register(client, name="Pending Student", role="learner")

        ed1_h = {"Authorization": f"Bearer {ed1_token}"}
        ed2_h = {"Authorization": f"Bearer {ed2_token}"}
        st_h = {"Authorization": f"Bearer {st_token}"}

        c = client.post("/api/v1/classrooms", json={"name": "Submission Cohort"}, headers=ed1_h).json()
        cid = c["id"]
        a = client.post(
            f"/api/v1/classrooms/{cid}/assignments",
            json={"title": "Turn 1 Strategy Brief", "instructions": "Submit your strategy notes."},
            headers=ed1_h,
        ).json()
        aid = a["id"]

        # Student joins by code -> pending
        join_res = client.post("/api/v1/classrooms/join", json={"join_code": c["join_code"]}, headers=st_h)
        assert join_res.status_code == 201
        mid = join_res.json()["id"]
        assert join_res.json()["status"] == "pending"

        # Student's /classrooms list reports my_membership_status == "pending"
        st_classes = client.get("/api/v1/classrooms", headers=st_h).json()
        assert st_classes[0]["my_membership_status"] == "pending"

        # Pending student blocked from assignments and submissions (403)
        assert client.get(f"/api/v1/classrooms/{cid}/assignments", headers=st_h).status_code == 403
        assert (
            client.post(
                f"/api/v1/classrooms/{cid}/assignments/{aid}/submissions",
                json={"submission_notes": "Premature submission attempt while still pending."},
                headers=st_h,
            ).status_code
            == 403
        )

        # Unauthorized educator cannot approve another educator's membership
        assert (
            client.patch(
                f"/api/v1/classrooms/{cid}/memberships/{mid}",
                json={"status": "approved"},
                headers=ed2_h,
            ).status_code
            == 403
        )

        # Authorized educator approves pending student; duplicate approve rejected (409)
        r_app = client.patch(
            f"/api/v1/classrooms/{cid}/memberships/{mid}",
            json={"status": "approved"},
            headers=ed1_h,
        )
        assert r_app.status_code == 200
        assert r_app.json()["status"] == "approved"
        assert (
            client.patch(
                f"/api/v1/classrooms/{cid}/memberships/{mid}",
                json={"status": "approved"},
                headers=ed1_h,
            ).status_code
            == 409
        )

        # Approved student retrieves assignment, submits once, duplicate rejected (409)
        st_assignments = client.get(f"/api/v1/classrooms/{cid}/assignments", headers=st_h).json()
        assert len(st_assignments) == 1
        assert st_assignments[0]["my_submission_status"] is None

        r_sub = client.post(
            f"/api/v1/classrooms/{cid}/assignments/{aid}/submissions",
            json={"submission_notes": "Balanced ₹50,000 campaign with rider capacity expansion in Bengaluru."},
            headers=st_h,
        )
        assert r_sub.status_code == 201
        assert r_sub.json()["status"] == "submitted"
        assert (
            client.post(
                f"/api/v1/classrooms/{cid}/assignments/{aid}/submissions",
                json={"submission_notes": "Duplicate submission should be rejected."},
                headers=st_h,
            ).status_code
            == 409
        )

        # Educator inspects submissions & analytics reflect 1 submission
        subs = client.get(f"/api/v1/classrooms/{cid}/assignments/{aid}/submissions", headers=ed1_h).json()
        assert len(subs) == 1
        assert "Balanced ₹50,000 campaign" in subs[0]["submission_notes"]

        ana = client.get(f"/api/v1/classrooms/{cid}/analytics?days=30", headers=ed1_h).json()
        assert ana["approved_students"] == 1
        assert ana["total_submissions"] == 1
        assert ana["students"][0]["assignments_submitted"] == 1
    finally:
        mgr.dispose()
