"""Comprehensive Phase 8 tests: Reflections, Strict Mastery & Evaluation Versioning, Mission Progression, Session Results, Progress Dashboard, Strategy Comparison, and Live PostgreSQL 18."""

from __future__ import annotations

import uuid
from decimal import Decimal

from alembic import command
from fastapi import status
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import delete

from app.agents import LearningEvaluatorOutput, RubricCriteriaScores, compute_rubric_summary
from app.core.config import Settings
from app.database.session import DatabaseManager, create_db_engine
from app.main import create_app
from app.models.scenario import Scenario
from app.models.user import User
from app.services.seed_service import QUICKBITE_SLUG, seed_quickbite_scenario
from tests.test_ai_intelligence import StubAIProvider
from tests.test_migrations import _make_alembic_config

STRONG_PASSWORD = "QuickBite!2026"


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _register(client: TestClient, email: str, full_name: str = "Phase 8 Learner") -> str:
    reg = client.post(
        "/api/v1/auth/register",
        json={"full_name": full_name, "email": email, "password": STRONG_PASSWORD},
    )
    assert reg.status_code == status.HTTP_201_CREATED
    return str(reg.json()["tokens"]["access_token"])


def _seed(db_manager: DatabaseManager) -> None:
    with db_manager.session_factory() as db:
        seed_quickbite_scenario(db)


def test_strict_mastery_gate_requires_all_4_conditions() -> None:
    """Mastery requires total >= 85, every criterion >= 15, non-empty evidence, AND >= 1 completed activity."""
    # Unbalanced scores: total = 86 but one criterion = 10 (< 15) -> capped at proficient
    unbalanced = LearningEvaluatorOutput(
        criteria=RubricCriteriaScores(
            concept_accuracy=Decimal("20.00"),
            connections=Decimal("20.00"),
            tradeoff_awareness=Decimal("20.00"),
            application=Decimal("16.00"),
            explanation=Decimal("10.00"),
        ),
        score_reasoning="High concept accuracy but weak explanation.",
        evidence_cited=["Cited ₹5,00,000 capital."],
        recommended_improvements=["Explain reasoning more clearly."],
    )
    assert compute_rubric_summary(unbalanced, completed_activity_count=2).mastery_level == "proficient"

    # Strong balanced scores (90/100) with evidence, but 0 completed activity -> capped at proficient
    balanced = LearningEvaluatorOutput(
        criteria=RubricCriteriaScores(
            concept_accuracy=Decimal("18.00"),
            connections=Decimal("18.00"),
            tradeoff_awareness=Decimal("18.00"),
            application=Decimal("18.00"),
            explanation=Decimal("18.00"),
        ),
        score_reasoning="Strong balanced analysis.",
        evidence_cited=["Cited delivery capacity 350 and ₹5,00,000 capital."],
        recommended_improvements=["Continue analyzing retention."],
    )
    assert compute_rubric_summary(balanced, completed_activity_count=0).mastery_level == "proficient"
    assert compute_rubric_summary(balanced, completed_activity_count=1).mastery_level == "mastery"


def test_reflections_evaluation_versioning_and_mission_progression(
    test_settings: Settings,
    sqlite_db_manager: DatabaseManager,
) -> None:
    """Verify reflections CRUD/audit, evaluation versioning/dedup, and ordered mission progression."""
    _seed(sqlite_db_manager)
    app = create_app(settings=test_settings, db_manager=sqlite_db_manager)
    app.state.ai_provider = StubAIProvider(mode="valid")

    with TestClient(app) as client:
        token_a = _register(client, "p8.a@quickbite.edu", "Learner A")
        token_b = _register(client, "p8.b@quickbite.edu", "Learner B")

        # Brand-new learner progress dashboard has zero fabricated defaults
        empty_prog = client.get("/api/v1/learners/me/progress", headers=_auth(token_a))
        assert empty_prog.status_code == status.HTTP_200_OK
        ep = empty_prog.json()
        assert ep["total_sessions_started"] == 0
        assert ep["average_evaluation_score"] is None
        assert ep["mission_completion_rate"] is None

        # Create session -> M1 in_progress, M2..M4 locked
        sess = client.post("/api/v1/sessions", headers=_auth(token_a), json={"scenario_slug": QUICKBITE_SLUG}).json()
        sid = sess["id"]

        missions = client.get(f"/api/v1/sessions/{sid}/missions", headers=_auth(token_a)).json()
        assert len(missions) == 4
        assert [m["status"] for m in missions] == ["in_progress", "locked", "locked", "locked"]

        m1_id = missions[0]["mission_id"]
        m2_id = missions[1]["mission_id"]

        # Cannot complete M1 before making any decision (objectives incomplete -> 400)
        assert client.post(f"/api/v1/sessions/{sid}/missions/{m1_id}/complete", headers=_auth(token_a)).status_code == 400
        # Cannot skip locked M2 (-> 400)
        assert client.post(f"/api/v1/sessions/{sid}/missions/{m2_id}/complete", headers=_auth(token_a)).status_code == 400
        # Cross-user mission access blocked (-> 403)
        assert client.get(f"/api/v1/sessions/{sid}/missions", headers=_auth(token_b)).status_code == 403

        # Submit balanced Turn 1 decision -> fulfils 100% -> M1 objectives satisfied!
        d1 = client.post(
            f"/api/v1/sessions/{sid}/decisions",
            headers=_auth(token_a),
            json={
                "summary": "Balanced Bengaluru Launch",
                "marketing_spend": "20000.00",
                "delivery_capacity_investment": "25000.00",
                "team_investment": "15000.00",
                "tech_investment": "10000.00",
            },
        )
        assert d1.status_code == status.HTTP_201_CREATED

        # Complete M1 -> unlocks M2
        comp_m1 = client.post(f"/api/v1/sessions/{sid}/missions/{m1_id}/complete", headers=_auth(token_a))
        assert comp_m1.status_code == status.HTTP_200_OK
        assert comp_m1.json()["completed_mission"]["status"] == "completed"
        assert comp_m1.json()["next_mission"]["code"] == "M2_MARKETING_ARENA"
        assert comp_m1.json()["next_mission"]["status"] == "in_progress"

        # Duplicate M1 completion rejected (409)
        assert client.post(f"/api/v1/sessions/{sid}/missions/{m1_id}/complete", headers=_auth(token_a)).status_code == 409

        # Resume M2 succeeds
        assert client.post(f"/api/v1/sessions/{sid}/missions/{m2_id}/resume", headers=_auth(token_a)).status_code == 200

        # Reflections: create, list, update (with revision history), ownership isolation, invalid input
        ref_create = client.post(
            f"/api/v1/sessions/{sid}/reflections",
            headers=_auth(token_a),
            json={
                "mission_id": m1_id,
                "decision_id": d1.json()["decision"]["id"],
                "decision_made": "Allocated ₹20,000 to marketing alongside ₹40,000 in delivery and team capacity.",
                "decision_reasoning": "Wanted to grow demand without causing delivery bottlenecks.",
                "expected_outcome": "Expected 100% fulfilment and rising customer satisfaction.",
                "actual_outcome": "Achieved 100% fulfilment and satisfaction rose to 77.00.",
                "key_learning": "Coordinating marketing with operations prevents churn.",
                "next_time_change": "Test slightly higher pricing to improve turn net profit.",
            },
        )
        assert ref_create.status_code == status.HTTP_201_CREATED
        ref_id = ref_create.json()["id"]
        assert ref_create.json()["revision_number"] == 1

        # Cross-user reflection access blocked (403)
        assert client.get(f"/api/v1/sessions/{sid}/reflections", headers=_auth(token_b)).status_code == 403
        assert (
            client.patch(
                f"/api/v1/reflections/{ref_id}",
                headers=_auth(token_b),
                json={"key_learning": "Unauthorized edit attempt here."},
            ).status_code
            == 403
        )

        # Update reflection -> revision_number increments to 2 and archives v1
        ref_upd = client.patch(
            f"/api/v1/reflections/{ref_id}",
            headers=_auth(token_a),
            json={"key_learning": "Coordinating marketing, delivery, and tech simultaneously protects unit economics."},
        )
        assert ref_upd.status_code == status.HTTP_200_OK
        assert ref_upd.json()["revision_number"] == 2
        assert len(ref_upd.json()["revision_history"]) == 1

        # Evaluation v1 + duplicate rejection (409) + re-evaluation v2 preserving v1 history
        ev1 = client.post(
            f"/api/v1/ai/sessions/{sid}/evaluate",
            headers=_auth(token_a),
            json={
                "evaluation_scope": "concept",
                "concept_slug": "delivery-capacity",
                "reflection_id": ref_id,
                "learner_submission": "First draft: Delivery capacity must scale with marketing spend to keep satisfaction high.",
            },
        )
        assert ev1.status_code == status.HTTP_201_CREATED
        assert ev1.json()["evaluation"]["evaluation_version"] == 1
        assert ev1.json()["evaluation"]["is_latest"] is True

        # Exact duplicate rejected (409)
        ev_dup = client.post(
            f"/api/v1/ai/sessions/{sid}/evaluate",
            headers=_auth(token_a),
            json={
                "evaluation_scope": "concept",
                "concept_slug": "delivery-capacity",
                "reflection_id": ref_id,
                "learner_submission": "First draft: Delivery capacity must scale with marketing spend to keep satisfaction high.",
            },
        )
        assert ev_dup.status_code == status.HTTP_409_CONFLICT

        # Materially improved re-evaluation -> creates v2, supersedes v1 without deleting v1!
        ev2 = client.post(
            f"/api/v1/ai/sessions/{sid}/evaluate",
            headers=_auth(token_a),
            json={
                "evaluation_scope": "concept",
                "concept_slug": "delivery-capacity",
                "reflection_id": ref_id,
                "learner_submission": "Improved draft: With ₹5,00,000 capital and 350 capacity, adding +100 delivery units prevented unfulfilled orders and raised retention.",
            },
        )
        assert ev2.status_code == status.HTTP_201_CREATED
        assert ev2.json()["evaluation"]["evaluation_version"] == 2
        assert ev2.json()["evaluation"]["supersedes_evaluation_id"] == ev1.json()["evaluation"]["id"]

        all_evals = client.get(f"/api/v1/ai/sessions/{sid}/evaluations?include_superseded=true", headers=_auth(token_a)).json()
        latest_only = client.get(f"/api/v1/ai/sessions/{sid}/evaluations?include_superseded=false", headers=_auth(token_a)).json()
        assert len(all_evals) == 2
        assert len(latest_only) == 1
        assert latest_only[0]["evaluation_version"] == 2

        # Results endpoint works on incomplete session AND completed session
        res_incomp = client.get(f"/api/v1/sessions/{sid}/result", headers=_auth(token_a))
        assert res_incomp.status_code == status.HTTP_200_OK
        assert res_incomp.json()["is_completed"] is False
        assert res_incomp.json()["persisted_result"] is None

        client.post(f"/api/v1/sessions/{sid}/complete", headers=_auth(token_a))
        res_comp = client.get(f"/api/v1/sessions/{sid}/result", headers=_auth(token_a))
        assert res_comp.status_code == status.HTTP_200_OK
        assert res_comp.json()["is_completed"] is True
        assert res_comp.json()["persisted_result"] is not None
        assert res_comp.json()["simulated_outcomes"]["source"] == "deterministic_simulation_engine"
        assert res_comp.json()["ai_observations"]["source"] == "persisted_ai_evaluations_only"

        # Learner progress dashboard reflects real persisted data without double-counting superseded evals
        prog = client.get("/api/v1/learners/me/progress", headers=_auth(token_a)).json()
        assert prog["total_sessions_started"] == 1
        assert prog["sessions_completed"] == 1
        assert prog["missions_completed"] == 1
        assert prog["total_missions_tracked"] == 4
        assert Decimal(str(prog["mission_completion_rate"])) == Decimal("25.00")
        assert Decimal(str(prog["average_evaluation_score"])) == Decimal("88.00")
        assert len(prog["concept_mastery"]) == 1


def test_replay_and_strategy_comparison_rules_and_security(
    client_with_working_db: TestClient,
    sqlite_db_manager: DatabaseManager,
) -> None:
    """Compare two compatible runs, handle zero denominators, block cross-learner and incompatible scenarios."""
    _seed(sqlite_db_manager)
    token_a = _register(client_with_working_db, "cmp.a@quickbite.edu", "Compare A")
    token_b = _register(client_with_working_db, "cmp.b@quickbite.edu", "Compare B")

    # Session 1: Conservative (0 marketing spend -> zero revenue denominator check!)
    s1 = client_with_working_db.post("/api/v1/sessions", headers=_auth(token_a), json={"scenario_slug": QUICKBITE_SLUG}).json()
    s1_id = s1["id"]

    # Session 2: Replay with growth investment
    s2 = client_with_working_db.post(f"/api/v1/sessions/{s1_id}/replay", headers=_auth(token_a)).json()
    s2_id = s2["id"]
    client_with_working_db.post(
        f"/api/v1/sessions/{s2_id}/decisions",
        headers=_auth(token_a),
        json={
            "summary": "Growth sprint",
            "marketing_spend": "20000.00",
            "delivery_capacity_investment": "25000.00",
            "team_investment": "15000.00",
            "tech_investment": "10000.00",
        },
    )

    # Compare S1 (0 revenue baseline) vs S2 (positive revenue) -> safe percent_change=None on zero denominator!
    cmp_resp = client_with_working_db.get(
        f"/api/v1/sessions/compare?session_ids={s1_id},{s2_id}",
        headers=_auth(token_a),
    )
    assert cmp_resp.status_code == status.HTTP_200_OK
    cbody = cmp_resp.json()
    assert cbody["scenario_slug"] == QUICKBITE_SLUG
    assert len(cbody["sessions"]) == 2
    assert len(cbody["deltas_vs_baseline"]) == 1
    rev_delta = cbody["deltas_vs_baseline"][0]["financial_deltas"]["cumulative_revenue"]
    assert Decimal(str(rev_delta["baseline_value"])) == Decimal("0.00")
    assert rev_delta["percent_change"] is None  # zero denominator handled safely!
    assert "not real-world business forecasts" in cbody["disclaimer"]

    # Cross-learner comparison blocked (403)
    s_b = client_with_working_db.post("/api/v1/sessions", headers=_auth(token_b), json={"scenario_slug": QUICKBITE_SLUG}).json()
    assert (
        client_with_working_db.get(
            f"/api/v1/sessions/compare?session_ids={s1_id},{s_b['id']}",
            headers=_auth(token_a),
        ).status_code
        == status.HTTP_403_FORBIDDEN
    )

    # Incompatible scenario comparison blocked (400)
    with sqlite_db_manager.session_factory() as db:
        other_sc = Scenario(
            slug="ev-fleet-pune",
            title="EV Fleet Pune",
            description="Second scenario for incompatibility test.",
            industry="Mobility",
            city="Pune",
            currency_code="INR",
            initial_capital=Decimal("500000.00"),
            total_turns=12,
        )
        db.add(other_sc)
        db.commit()

    s_other = client_with_working_db.post("/api/v1/sessions", headers=_auth(token_a), json={"scenario_slug": "ev-fleet-pune"}).json()
    assert (
        client_with_working_db.get(
            f"/api/v1/sessions/compare?session_ids={s1_id},{s_other['id']}",
            headers=_auth(token_a),
        ).status_code
        == status.HTTP_400_BAD_REQUEST
    )


def test_postgres_phase8_full_learning_lifecycle(postgres_test_url: str) -> None:
    """End-to-end Phase 8 reflections, missions, results, progress, and comparison on live PostgreSQL 18."""
    alembic_cfg = _make_alembic_config(postgres_test_url)
    command.upgrade(alembic_cfg, "head")

    pg_settings = Settings(
        app_name="VentureVerse PG Phase 8 Test",
        app_version="0.1.0-pg-test",
        environment="test",
        database_url=SecretStr(postgres_test_url),
        jwt_secret_key=SecretStr("m" * 40),
    )
    pg_engine = create_db_engine(postgres_test_url)
    pg_manager = DatabaseManager(engine=pg_engine)
    test_email = f"pg.p8.{uuid.uuid4().hex[:8]}@quickbite.edu"

    try:
        with pg_manager.session_factory() as db:
            seed_quickbite_scenario(db)

        app = create_app(settings=pg_settings, db_manager=pg_manager)
        app.state.ai_provider = StubAIProvider(mode="valid")
        with TestClient(app) as client:
            token = _register(client, test_email, "PG Phase 8 Founder")
            s1 = client.post("/api/v1/sessions", headers=_auth(token), json={"scenario_slug": QUICKBITE_SLUG}).json()
            s1_id = s1["id"]

            client.post(
                f"/api/v1/sessions/{s1_id}/decisions",
                headers=_auth(token),
                json={
                    "summary": "PG balanced launch",
                    "marketing_spend": "20000.00",
                    "delivery_capacity_investment": "25000.00",
                    "team_investment": "15000.00",
                    "tech_investment": "10000.00",
                },
            )
            missions = client.get(f"/api/v1/sessions/{s1_id}/missions", headers=_auth(token)).json()
            assert client.post(
                f"/api/v1/sessions/{s1_id}/missions/{missions[0]['mission_id']}/complete",
                headers=_auth(token),
            ).status_code == 200

            ref = client.post(
                f"/api/v1/sessions/{s1_id}/reflections",
                headers=_auth(token),
                json={
                    "decision_made": "Invested across marketing, fleet, HR, and tech.",
                    "decision_reasoning": "Balanced growth with capacity.",
                    "expected_outcome": "High fulfilment and positive satisfaction.",
                    "actual_outcome": "100% fulfilment achieved.",
                    "key_learning": "Capacity must match marketing demand.",
                    "next_time_change": "Optimize pricing margin.",
                },
            )
            assert ref.status_code == 201

            assert client.post(
                f"/api/v1/ai/sessions/{s1_id}/evaluate",
                headers=_auth(token),
                json={
                    "evaluation_scope": "concept",
                    "concept_slug": "delivery-capacity",
                    "reflection_id": ref.json()["id"],
                    "learner_submission": "Balanced capacity and marketing avoided unfulfilled orders on QuickBite.",
                },
            ).status_code == 201

            client.post(f"/api/v1/sessions/{s1_id}/complete", headers=_auth(token))
            assert client.get(f"/api/v1/sessions/{s1_id}/result", headers=_auth(token)).status_code == 200

            s2 = client.post(f"/api/v1/sessions/{s1_id}/replay", headers=_auth(token)).json()
            cmp_r = client.get(f"/api/v1/sessions/compare?session_ids={s1_id},{s2['id']}", headers=_auth(token))
            assert cmp_r.status_code == 200

            prog = client.get("/api/v1/learners/me/progress", headers=_auth(token)).json()
            assert prog["total_sessions_started"] == 2
            assert prog["sessions_completed"] == 1
            assert prog["missions_completed"] == 1
    finally:
        with pg_manager.session_factory() as db:
            db.execute(delete(User).where(User.email == test_email))
            db.commit()
        pg_manager.dispose()
