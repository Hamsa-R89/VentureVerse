"""Tests for Theory-to-Reality business frameworks (SWOT, Customer Segmentation, Break-Even) and Learning Journeys."""

from __future__ import annotations

from fastapi import status
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.database.session import DatabaseManager
from app.main import create_app
from app.services.seed_service import QUICKBITE_SLUG, seed_quickbite_scenario

STRONG_PASSWORD = "QuickBite!2026"


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _register_and_start_session(client: TestClient, email: str) -> tuple[str, str]:
    reg = client.post(
        "/api/v1/auth/register",
        json={"full_name": "Framework Learner", "email": email, "password": STRONG_PASSWORD},
    )
    assert reg.status_code == status.HTTP_201_CREATED
    token = str(reg.json()["tokens"]["access_token"])
    sess = client.post("/api/v1/sessions", headers=_auth(token), json={"scenario_slug": QUICKBITE_SLUG})
    assert sess.status_code == status.HTTP_201_CREATED
    return token, str(sess.json()["id"])


def test_learning_journeys_and_framework_workspace_crud_break_even_and_ownership(
    test_settings: Settings,
    sqlite_db_manager: DatabaseManager,
) -> None:
    """Verify official learning journeys, SWOT, Customer Segmentation, deterministic Break-Even, revisions, and ownership."""
    with sqlite_db_manager.session_factory() as db:
        seed_quickbite_scenario(db)

    app = create_app(settings=test_settings, db_manager=sqlite_db_manager)
    with TestClient(app) as client:
        token_a, session_a = _register_and_start_session(client, "fw.a@quickbite.edu")
        token_b, _session_b = _register_and_start_session(client, "fw.b@quickbite.edu")

        # 1. Official learning journeys endpoint
        journeys_resp = client.get("/api/v1/scenarios/journeys", headers=_auth(token_a))
        assert journeys_resp.status_code == status.HTTP_200_OK
        slugs = [j["slug"] for j in journeys_resp.json()]
        assert slugs == ["connect_the_dots", "decision_arena", "theory_to_reality"]

        # 2. SWOT analysis persistence + revision audit
        swot = client.post(
            f"/api/v1/sessions/{session_a}/frameworks",
            headers=_auth(token_a),
            json={
                "framework_type": "swot",
                "title": "QuickBite Bengaluru Launch SWOT",
                "content_json": {
                    "strengths": ["Fast hyperlocal delivery in Koramangala"],
                    "weaknesses": ["Limited initial fleet of 350 orders/turn"],
                    "opportunities": ["High density of tech professionals"],
                    "threats": ["Aggressive discounting by incumbents"],
                },
                "summary_notes": "Focus on defending unit economics while scaling delivery fleet ahead of marketing.",
            },
        )
        assert swot.status_code == status.HTTP_201_CREATED
        swot_id = swot.json()["id"]
        assert swot.json()["calculated_metrics_json"]["total_factors"] == 4
        assert swot.json()["revision_number"] == 1

        swot_upd = client.patch(
            f"/api/v1/frameworks/{swot_id}",
            headers=_auth(token_a),
            json={"summary_notes": "Updated summary: prioritize fleet expansion before aggressive referral campaigns."},
        )
        assert swot_upd.status_code == status.HTTP_200_OK
        assert swot_upd.json()["revision_number"] == 2
        assert len(swot_upd.json()["revision_history"]) == 1

        # 3. Customer Segmentation
        seg = client.post(
            f"/api/v1/sessions/{session_a}/frameworks",
            headers=_auth(token_a),
            json={
                "framework_type": "customer_segmentation",
                "title": "Bengaluru Core Segments",
                "content_json": {
                    "segments": [
                        {
                            "name": "Working Professionals",
                            "needs": "Reliable 30-min weekday lunch delivery",
                            "value_proposition": "Guaranteed on-time office lunch bundles",
                            "primary_channel": "search_ads",
                        },
                        {
                            "name": "College Students",
                            "needs": "Affordable late-night combos",
                            "value_proposition": "Budget-friendly group meals",
                            "primary_channel": "social_media",
                        },
                    ]
                },
                "summary_notes": "Target professionals for higher AOV and students for off-peak volume.",
            },
        )
        assert seg.status_code == status.HTTP_201_CREATED
        assert seg.json()["calculated_metrics_json"]["segment_count"] == 2

        # 4. Deterministic Break-Even calculation (Decimal)
        be = client.post(
            f"/api/v1/sessions/{session_a}/frameworks",
            headers=_auth(token_a),
            json={
                "framework_type": "break_even",
                "title": "QuickBite Monthly Break-Even",
                "content_json": {
                    "fixed_costs_inr": "120000",
                    "variable_cost_per_order_inr": "195",
                    "price_per_order_inr": "320",
                    "assumptions": "Includes cloud kitchen coordination and base support payroll.",
                },
                "summary_notes": "At ₹125 contribution margin per order, QuickBite breaks even at 960 orders.",
            },
        )
        assert be.status_code == status.HTTP_201_CREATED
        be_metrics = be.json()["calculated_metrics_json"]
        assert be_metrics["contribution_margin_per_order_inr"] == "125.00"
        assert be_metrics["break_even_orders"] == 960
        assert be_metrics["break_even_revenue_inr"] == "307200.00"

        # Invalid break-even (price <= variable_cost) rejected with 400
        bad_be = client.post(
            f"/api/v1/sessions/{session_a}/frameworks",
            headers=_auth(token_a),
            json={
                "framework_type": "break_even",
                "title": "Invalid Margin",
                "content_json": {
                    "fixed_costs_inr": "100000",
                    "variable_cost_per_order_inr": "350",
                    "price_per_order_inr": "320",
                },
                "summary_notes": "Negative contribution margin cannot break even.",
            },
        )
        assert bad_be.status_code == status.HTTP_400_BAD_REQUEST

        # 5. List & cross-user ownership isolation (403)
        listed = client.get(f"/api/v1/sessions/{session_a}/frameworks", headers=_auth(token_a))
        assert listed.status_code == status.HTTP_200_OK
        assert len(listed.json()) == 3

        assert client.get(f"/api/v1/sessions/{session_a}/frameworks", headers=_auth(token_b)).status_code == 403
        assert (
            client.patch(
                f"/api/v1/frameworks/{swot_id}",
                headers=_auth(token_b),
                json={"title": "Unauthorized edit"},
            ).status_code
            == 403
        )
