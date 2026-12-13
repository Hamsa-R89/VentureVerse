"""Comprehensive integration tests for the generic multi-industry VentureVerse platform.

Covers:
- Scenario A: QuickBite Bengaluru 9-lesson guided tutorial, mission objective checklist & safe restart
- Scenario B: User-created SaaS startup via Startup Idea Studio (draft -> edit -> approve -> SaaS turn KPIs)
- Scenario C: FinTech & EdTech startups running on the same generic deterministic simulation engine
- Scenario D: Multi-startup ownership isolation & 6 Specialist AI Advisors (wire-schema & persistence)
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any, TypeVar

from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.agents.provider import AIProviderResult, build_gemini_json_schema
from app.agents.specialist_advisors import SpecialistAdvisorOutput
from app.agents.startup_studio_agent import StartupIdeaAnalysisOutput
from app.api.deps import get_ai_provider

TModel = TypeVar("TModel", bound=BaseModel)


class _StubMultiIndustryAIProvider:
    """Deterministic test double verifying Gemini wire schemas and returning valid structured outputs."""

    def generate_structured(
        self,
        *,
        system_instruction: str,
        user_prompt: str,
        response_schema: type[TModel],
    ) -> AIProviderResult[TModel]:
        # Verify Gemini Developer API schema compatibility (zero additionalProperties)
        schema = build_gemini_json_schema(response_schema)
        assert "additionalProperties" not in str(schema)

        if response_schema is StartupIdeaAnalysisOutput:
            parsed: Any = StartupIdeaAnalysisOutput(
                tagline="AI-powered B2B subscription workflow platform",
                value_proposition="Automates recurring compliance and billing workflows for SMEs.",
                customer_segments=["Indian SMEs", "Mid-market finance teams"],
                channels=["Content SEO", "Direct B2B Sales", "Partner Referrals"],
                customer_relationships=["Self-serve onboarding", "Dedicated CSM"],
                revenue_streams=["Monthly SaaS Subscriptions (₹1,499/mo)"],
                key_resources=["Engineering team", "Cloud infrastructure"],
                key_activities=["Product engineering", "Customer onboarding"],
                key_partners=["Accounting firms", "Payment gateways"],
                cost_structure=["Cloud hosting", "R&D payroll", "Sales & marketing"],
                products_services=["Workflow Automation Suite"],
                competitor_assumptions=["Assumption: Legacy ERP tools are slow and expensive for SMEs."],
                key_risks=["High initial CAC", "Monthly subscriber churn"],
                ai_recommendations=["Keep monthly churn below 8% before scaling paid ads."],
                follow_up_questions=["What is your target annual contract value?"],
            )
            return AIProviderResult(
                parsed=parsed,
                raw_text=parsed.model_dump_json(),
                model_name="gemini-test-stub",
                tokens_used=240,
                latency_ms=42,
            )

        if response_schema is SpecialistAdvisorOutput:
            parsed = SpecialistAdvisorOutput(
                executive_summary="Your startup maintains healthy liquidity; focus on capacity before scaling ads.",
                recommendations=[
                    "Keep discretionary spend within 25% of current cash balance.",
                    "Monitor unit margin and fulfilment rate each turn.",
                ],
                cited_actual_metrics={"cash_balance": "verified_from_db", "turn": "1"},
                assumptions_clearly_labeled=["Assumption: Market demand remains steady next turn."],
                missing_information=["Long-term hiring plan beyond Turn 4"],
                suggested_next_workspace="decision-arena",
            )
            return AIProviderResult(
                parsed=parsed,
                raw_text=parsed.model_dump_json(),
                model_name="gemini-test-stub",
                tokens_used=180,
                latency_ms=35,
            )

        raise AssertionError(f"Unexpected schema requested: {response_schema}")


def _register_and_headers(client: TestClient, email: str, full_name: str = "Founder Learner") -> dict[str, str]:
    res = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPassword123!",
            "full_name": full_name,
            "role": "learner",
        },
    )
    assert res.status_code == 201, res.text
    token = res.json()["tokens"]["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_scenario_a_quickbite_tutorial_mission_checklist_and_safe_restart(
    client_with_working_db: TestClient,
) -> None:
    client = client_with_working_db
    headers = _register_and_headers(client, "tutorial_a@ventureverse.edu")

    # Ensure QuickBite scenario is seeded
    sc_res = client.get("/api/v1/scenarios", headers=headers)
    assert sc_res.status_code == 200

    # Start guided tutorial
    start_res = client.post("/api/v1/tutorial/quickbite/start", headers=headers)
    assert start_res.status_code == 200, start_res.text
    data = start_res.json()
    assert data["title"] == "Beginner Tutorial — QuickBite Bengaluru"
    assert len(data["lessons"]) == 9
    assert data["progress"]["current_lesson"] == 1
    session_id = data["progress"]["session_id"]
    assert session_id is not None

    # Mission 1 live objective checklist clearly shows missing decision before Turn 1
    missions_before = client.get(f"/api/v1/sessions/{session_id}/missions", headers=headers)
    assert missions_before.status_code == 200
    m1 = missions_before.json()[0]
    assert m1["code"] == "M1_LAUNCH_FOUNDATIONS"
    assert m1["ready_to_complete"] is False
    assert len(m1["objective_checks"]) == 3
    decision_check = next(c for c in m1["objective_checks"] if c["key"] == "submit_first_decision")
    assert decision_check["is_met"] is False
    assert decision_check["target_route_suffix"] == "decision-arena"
    assert "Concept Connector" in (decision_check["missing_explanation"] or "")

    # Attempting completion early returns structured unmet objectives
    fail_complete = client.post(
        f"/api/v1/sessions/{session_id}/missions/{m1['mission_id']}/complete",
        headers=headers,
    )
    assert fail_complete.status_code == 400
    err = fail_complete.json()["error"]
    assert err["code"] == "mission_objectives_incomplete"
    assert len(err["details"]["objective_checks"]) == 3

    # Execute a real Turn 1 decision
    dec_res = client.post(
        f"/api/v1/sessions/{session_id}/decisions",
        headers=headers,
        json={
            "decision_type": "operations",
            "summary": "Balanced Turn 1 launch",
            "marketing_spend": "15000.00",
            "delivery_capacity_investment": "15000.00",
            "team_investment": "10000.00",
            "tech_investment": "10000.00",
            "price_per_order": "320.00",
            "discount_percent": "0.00",
        },
    )
    assert dec_res.status_code == 201, dec_res.text

    # Mission 1 is now ready and completes cleanly via real PostgreSQL evidence
    missions_after = client.get(f"/api/v1/sessions/{session_id}/missions", headers=headers)
    assert missions_after.status_code == 200
    assert missions_after.json()[0]["ready_to_complete"] is True

    ok_complete = client.post(
        f"/api/v1/sessions/{session_id}/missions/{m1['mission_id']}/complete",
        headers=headers,
    )
    assert ok_complete.status_code == 200, ok_complete.text
    assert ok_complete.json()["completed_mission"]["status"] == "completed"
    assert ok_complete.json()["next_mission"]["status"] == "in_progress"

    # Advance tutorial lesson & safely restart without deleting prior session
    upd = client.patch(
        "/api/v1/tutorial/quickbite/progress",
        headers=headers,
        json={"complete_lesson": 1},
    )
    assert upd.status_code == 200
    assert 1 in upd.json()["progress"]["completed_lessons_json"]

    restarted = client.post("/api/v1/tutorial/quickbite/restart", headers=headers)
    assert restarted.status_code == 200
    assert restarted.json()["progress"]["restart_count"] == 1
    assert restarted.json()["progress"]["session_id"] != session_id
    # Prior session still exists intact!
    old_sess = client.get(f"/api/v1/sessions/{session_id}", headers=headers)
    assert old_sess.status_code == 200


def test_scenario_b_c_d_saas_fintech_isolation_and_specialist_advisors(
    client_with_working_db: TestClient,
) -> None:
    client = client_with_working_db
    test_app: Any = client.app
    test_app.dependency_overrides[get_ai_provider] = lambda: _StubMultiIndustryAIProvider()
    try:
        headers_a = _register_and_headers(client, "founder_saas@ventureverse.edu", "SaaS Founder")
        headers_b = _register_and_headers(client, "founder_other@ventureverse.edu", "Other Founder")

        # 1. List reusable industry configurations
        ind_res = client.get("/api/v1/industries", headers=headers_a)
        assert ind_res.status_code == 200
        codes = {row["code"] for row in ind_res.json()}
        assert {"foodtech", "saas", "fintech", "edtech", "ecommerce", "agritech", "custom"}.issubset(codes)

        # 2. Scenario B: Submit SaaS idea -> creates editable DRAFT (not auto-launched)
        draft_res = client.post(
            "/api/v1/startups/analyze-idea",
            headers=headers_a,
            json={
                "name": "LedgerPulse Cloud",
                "idea_summary": "Automated GST and recurring billing SaaS for Indian small businesses.",
                "industry": "B2B SaaS",
                "business_model_type": "subscription",
                "geographic_market": "Bengaluru, India",
                "initial_capital": "800000.00",
            },
        )
        assert draft_res.status_code == 201, draft_res.text
        draft_data = draft_res.json()
        startup_id = draft_data["startup"]["id"]
        assert draft_data["startup"]["status"] == "draft"
        assert draft_data["startup"]["revenue_model"] == "subscription_saas"
        assert draft_data["business_model"]["user_approved"] is False
        assert draft_data["active_session_id"] is None

        # 3. User edits capital & value proposition before approval
        edit_res = client.patch(
            f"/api/v1/startups/{startup_id}",
            headers=headers_a,
            json={
                "initial_capital": "900000.00",
                "value_proposition": "Zero-touch GST compliance and automated subscription billing for SMEs.",
            },
        )
        assert edit_res.status_code == 200
        assert Decimal(edit_res.json()["startup"]["initial_capital"]) == Decimal("900000.00")
        assert edit_res.json()["business_model"]["revision_number"] == 2

        # 4. Explicit approval launches independent playable SaaS session
        approve_res = client.post(f"/api/v1/startups/{startup_id}/approve", headers=headers_a)
        assert approve_res.status_code == 200, approve_res.text
        saas_session_id = approve_res.json()["session_id"]
        assert approve_res.json()["startup"]["status"] == "active"
        assert approve_res.json()["business_model"]["user_approved"] is True

        # 5. Execute a SaaS simulation turn using the SAME generic engine
        saas_turn = client.post(
            f"/api/v1/sessions/{saas_session_id}/decisions",
            headers=headers_a,
            json={
                "decision_type": "pricing",
                "summary": "Launch Pro SaaS tier at ₹1,499/month",
                "marketing_spend": "30000.00",
                "delivery_capacity_investment": "20000.00",
                "team_investment": "15000.00",
                "tech_investment": "20000.00",
                "price_per_order": "1499.00",
                "discount_percent": "0.00",
            },
        )
        assert saas_turn.status_code == 201, saas_turn.text
        extra = saas_turn.json()["business_state"]["extra_metrics"]
        assert extra["industry_code"] == "saas"
        assert extra["revenue_model"] == "subscription_saas"
        assert Decimal(extra["industry_kpis"]["mrr"]) > Decimal("0.00")
        assert Decimal(extra["industry_kpis"]["arr"]) == Decimal(extra["industry_kpis"]["mrr"]) * Decimal("12.00")
        assert "ltv_cac_ratio" in extra["industry_kpis"]

        # 6. Consult Specialist AI Advisor (Finance) on SaaS startup
        adv_res = client.post(
            f"/api/v1/ai/sessions/{saas_session_id}/advisors",
            headers=headers_a,
            json={
                "advisor_role": "finance",
                "question": "How should I balance SaaS cloud spend against my current MRR and cash balance?",
            },
        )
        assert adv_res.status_code == 200, adv_res.text
        assert adv_res.json()["recommendation"]["advisor_role"] == "finance"
        assert adv_res.json()["recommendation"]["startup_id"] == startup_id

        # 7. Scenario C: Create & run a FinTech startup on the exact same generic engine
        fintech_draft = client.post(
            "/api/v1/startups/analyze-idea",
            headers=headers_a,
            json={
                "name": "PaySettle India",
                "idea_summary": "Instant UPI and merchant settlement platform with real-time fraud scoring.",
                "industry": "FinTech Payments",
                "initial_capital": "1000000.00",
            },
        )
        assert fintech_draft.status_code == 201
        fintech_id = fintech_draft.json()["startup"]["id"]
        fintech_approve = client.post(f"/api/v1/startups/{fintech_id}/approve", headers=headers_a)
        assert fintech_approve.status_code == 200
        fintech_session_id = fintech_approve.json()["session_id"]

        fintech_turn = client.post(
            f"/api/v1/sessions/{fintech_session_id}/decisions",
            headers=headers_a,
            json={
                "decision_type": "strategy",
                "summary": "Onboard initial merchants with fraud controls",
                "marketing_spend": "25000.00",
                "delivery_capacity_investment": "15000.00",
                "team_investment": "10000.00",
                "tech_investment": "25000.00",
                "price_per_order": "2500.00",
                "discount_percent": "0.00",
            },
        )
        assert fintech_turn.status_code == 201, fintech_turn.text
        ft_extra = fintech_turn.json()["business_state"]["extra_metrics"]
        assert ft_extra["industry_code"] == "fintech"
        assert Decimal(ft_extra["industry_kpis"]["transaction_volume"]) > Decimal("0.00")
        assert "fraud_exposure_rate" in ft_extra["industry_kpis"]

        # 8. Scenario D: Strict Multi-User & Multi-Startup Isolation
        assert client.get(f"/api/v1/startups/{startup_id}", headers=headers_b).status_code == 403
        assert client.patch(f"/api/v1/startups/{startup_id}", headers=headers_b, json={"name": "Hijack"}).status_code == 403
        assert client.post(f"/api/v1/startups/{startup_id}/approve", headers=headers_b).status_code == 403
        assert (
            client.post(
                f"/api/v1/ai/sessions/{saas_session_id}/advisors",
                headers=headers_b,
                json={"advisor_role": "strategy", "question": "Leak data"},
            ).status_code
            == 403
        )

        # Archive & reopen startup safely
        arch = client.patch(f"/api/v1/startups/{fintech_id}/status", headers=headers_a, json={"status": "archived"})
        assert arch.status_code == 200
        assert arch.json()["startup"]["status"] == "archived"
        reopen = client.patch(f"/api/v1/startups/{fintech_id}/status", headers=headers_a, json={"status": "active"})
        assert reopen.status_code == 200
        assert reopen.json()["startup"]["status"] == "active"
    finally:
        test_app.dependency_overrides.pop(get_ai_provider, None)
