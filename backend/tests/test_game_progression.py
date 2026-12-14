"""Automated tests for persistent 3D game world state, challenge runs, HQ customization & leaderboards."""

from __future__ import annotations

from fastapi.testclient import TestClient


def _register_and_headers(client: TestClient, email: str, name: str = "Game Player") -> dict[str, str]:
    res = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": name,
            "email": email,
            "password": "GameTest!2026",
            "role": "learner",
        },
    )
    assert res.status_code == 201, res.text
    token = res.json()["tokens"]["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_world_state_and_challenge_run_progression(client_with_working_db: TestClient) -> None:
    client = client_with_working_db
    headers = _register_and_headers(client, "rush_prog@university.edu", "Aarav Founder")

    # Initial shared world state
    ws = client.get("/api/v1/game/world-state", headers=headers)
    assert ws.status_code == 200, ws.text
    data = ws.json()
    assert data["level"] == 1
    assert data["xp"] == 0
    assert data["hq_tier"] == 1
    assert "startup_city" in data["unlocked_districts"]
    assert len(data["buildings"]) == 10

    # Submit first challenge run
    run_payload = {
        "idempotency_key": "run-key-0001",
        "challenge_mode": "startup_rush",
        "environment_code": "startup_city",
        "score": 1850,
        "distance_meters": 740,
        "customers_collected": 12,
        "investors_collected": 2,
        "funding_raised_inr": "110000.00",
        "obstacles_hit": 1,
        "survived": True,
        "objectives_completed": 3,
        "achievements_unlocked": ["Customer Magnet", "Sprint Survivor"],
        "events_triggered": ["demand_surge"],
        "learning_feedback": ["Balanced acquisition and cash control."],
    }
    sub = client.post("/api/v1/game/runs", json=run_payload, headers=headers)
    assert sub.status_code == 201, sub.text
    sdata = sub.json()
    assert sdata["xp_awarded"] >= 150
    assert "financial_district" in sdata["newly_unlocked_districts"]
    assert sdata["world_state"]["total_runs"] == 1
    assert sdata["world_state"]["best_score"] == 1850
    assert "Customer Magnet" in sdata["world_state"]["achievements"]
    assert sdata["recommended_simulation_action"]["route_suffix"] == "decision-arena"

    # Duplicate idempotency_key must be rejected (prevents XP replay abuse!)
    dup = client.post("/api/v1/game/runs", json=run_payload, headers=headers)
    assert dup.status_code == 409

    # Run history returns persisted record
    hist = client.get("/api/v1/game/runs", headers=headers)
    assert hist.status_code == 200
    assert len(hist.json()) == 1
    assert hist.json()[0]["score"] == 1850


def test_hq_customization_and_user_isolation(client_with_working_db: TestClient) -> None:
    client = client_with_working_db
    h1 = _register_and_headers(client, "hq_owner@university.edu", "Meera CEO")
    h2 = _register_and_headers(client, "other_player@university.edu", "Rohan Peer")

    # Customize theme succeeds at Level 1
    upd = client.patch("/api/v1/game/hq-customize", json={"hq_theme": "gold"}, headers=h1)
    assert upd.status_code == 200, upd.text
    assert upd.json()["hq_theme"] == "gold"

    # Upgrading HQ tier at Level 1 must be blocked until Level 2
    locked = client.patch("/api/v1/game/hq-customize", json={"upgrade_hq_tier": True}, headers=h1)
    assert locked.status_code == 400

    # User 2 has completely isolated world state (emerald theme, 0 runs)
    ws2 = client.get("/api/v1/game/world-state", headers=h2)
    assert ws2.status_code == 200
    assert ws2.json()["hq_theme"] == "emerald"
    assert ws2.json()["total_runs"] == 0

    # Leaderboard returns only real users (never fake bots)
    lb = client.get("/api/v1/game/leaderboard?scope=cohort", headers=h1)
    assert lb.status_code == 200
    assert len(lb.json()["entries"]) == 1
    assert lb.json()["entries"][0]["display_name"] == "Meera CEO"
