"""Comprehensive Phase 7 tests: Gemini provider, 3 specialized agents, Central Orchestrator, persistence, security, and optional live Gemini test."""

from __future__ import annotations

import json
import uuid
from decimal import Decimal
from typing import TypeVar

import pytest
from alembic import command
from fastapi import status
from fastapi.testclient import TestClient
from pydantic import BaseModel, SecretStr
from sqlalchemy import delete, select

from app.agents import (
    AIProviderResult,
    BusinessMentorGeminiSchema,
    BusinessMentorOutput,
    CitedMetricItem,
    ConceptConnectorOutput,
    GeminiProvider,
    LearningEvaluatorGeminiSchema,
    LearningEvaluatorOutput,
    RubricCriteriaGeminiScores,
    RubricCriteriaScores,
    build_gemini_json_schema,
    compute_rubric_summary,
    is_gemini_configured,
)
from app.core.config import Settings
from app.core.exceptions import (
    AIProviderRateLimitError,
    AIProviderResponseError,
    AIProviderUnavailableError,
)
from app.database.session import DatabaseManager, create_db_engine
from app.main import create_app
from app.models.learning import AgentInteraction, LearningEvaluation
from app.models.user import User
from app.services.seed_service import QUICKBITE_SLUG, seed_quickbite_scenario
from tests.test_migrations import _make_alembic_config

STRONG_PASSWORD = "QuickBite!2026"
TModel = TypeVar("TModel", bound=BaseModel)


class StubAIProvider:
    """Deterministic test double clearly separated from live GeminiProvider verification."""

    def __init__(self, *, mode: str = "valid", evidence_cited: bool = True) -> None:
        self.mode = mode
        self.evidence_cited = evidence_cited
        self.captured_prompts: list[dict[str, object]] = []

    def generate_structured(
        self,
        *,
        system_instruction: str,
        user_prompt: str,
        response_schema: type[TModel],
    ) -> AIProviderResult[TModel]:
        self.captured_prompts.append(
            {"system": system_instruction, "prompt": json.loads(user_prompt), "schema": response_schema.__name__}
        )
        if self.mode == "timeout":
            raise AIProviderUnavailableError("Simulated provider timeout.")
        if self.mode == "rate_limit":
            raise AIProviderRateLimitError("Simulated provider 429 rate limit.")
        if self.mode == "invalid_json":
            raise AIProviderResponseError("Simulated malformed JSON from provider.")

        if response_schema is ConceptConnectorOutput:
            out = ConceptConnectorOutput(
                is_connection_accurate=True,
                accuracy_assessment="Your explanation accurately links delivery capacity limits to customer satisfaction.",
                relationship_explanation="When demand exceeds delivery capacity, unfulfilled orders lower fulfilment rate and satisfaction.",
                missing_or_weak_links=["Consider how lower satisfaction also reduces customer retention next turn."],
                improvement_suggestions=["Quantify the fulfilment rate threshold (< 95%) that triggers satisfaction drops."],
                referenced_concept_slugs=["delivery-capacity", "customer-satisfaction", "hallucinated-nonexistent-slug"],
            )
            return AIProviderResult(
                parsed=out,  # type: ignore[arg-type]
                raw_text=out.model_dump_json(),
                model_name="stub-test-double",
                tokens_used=180,
                latency_ms=42,
            )

        if response_schema is BusinessMentorOutput:
            out = BusinessMentorOutput(
                socratic_guidance="Look closely at your current cash balance and delivery capacity before increasing marketing spend.",
                tradeoffs_highlighted=["Marketing spend grows demand immediately but burns cash if orders go unfulfilled."],
                follow_up_questions=["How many orders can your current delivery capacity handle compared to projected demand?"],
                hints=["Compare delivery_capacity against expected orders_per_active_customer."],
                cited_actual_metrics={"cash_balance": "500000.00", "delivery_capacity": "350"},
                educational_assumptions=["Assuming demand scales proportionally with active customers."],
            )
            return AIProviderResult(
                parsed=out,  # type: ignore[arg-type]
                raw_text=out.model_dump_json(),
                model_name="stub-test-double",
                tokens_used=210,
                latency_ms=55,
            )

        if response_schema is LearningEvaluatorOutput:
            out = LearningEvaluatorOutput(
                criteria=RubricCriteriaScores(
                    concept_accuracy=Decimal("18.00"),
                    connections=Decimal("17.00"),
                    tradeoff_awareness=Decimal("18.00"),
                    application=Decimal("17.00"),
                    explanation=Decimal("18.00"),
                ),
                score_reasoning="Learner accurately explained the cash-vs-growth trade-off using QuickBite capacity figures.",
                evidence_cited=(
                    ["Cited delivery capacity bottleneck at 350 orders/turn and ₹5,00,000 seed capital."]
                    if self.evidence_cited
                    else []
                ),
                strengths=["Strong causal reasoning connecting delivery capacity to retention."],
                weaknesses=["Could also analyze variable delivery cost per order."],
                recommended_improvements=["Include unit-economics margin per order in your next reflection."],
            )
            return AIProviderResult(
                parsed=out,  # type: ignore[arg-type]
                raw_text=out.model_dump_json(),
                model_name="stub-test-double",
                tokens_used=260,
                latency_ms=64,
            )

        raise AssertionError(f"Unexpected schema: {response_schema}")


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _register_and_start_session(client: TestClient, email: str, full_name: str = "AI Learner") -> tuple[str, str]:
    reg = client.post(
        "/api/v1/auth/register",
        json={"full_name": full_name, "email": email, "password": STRONG_PASSWORD},
    )
    assert reg.status_code == status.HTTP_201_CREATED
    token = str(reg.json()["tokens"]["access_token"])
    sess = client.post("/api/v1/sessions", headers=_auth(token), json={"scenario_slug": QUICKBITE_SLUG})
    assert sess.status_code == status.HTTP_201_CREATED
    return token, str(sess.json()["id"])


def _seed(db_manager: DatabaseManager) -> None:
    with db_manager.session_factory() as db:
        seed_quickbite_scenario(db)


# ---------------------------------------------------------------------------
# Unit & Contract Tests (Provider Errors, Rubric Gating, Agents, Orchestrator)
# ---------------------------------------------------------------------------


def test_real_gemini_provider_rejects_missing_or_placeholder_key() -> None:
    """GeminiProvider never fabricates output when GEMINI_API_KEY is missing or placeholder."""
    for bad_key in (None, SecretStr("your-gemini-api-key-placeholder"), SecretStr("short")):
        settings = Settings(gemini_api_key=bad_key)
        assert is_gemini_configured(settings) is False
        provider = GeminiProvider(settings)
        with pytest.raises(AIProviderUnavailableError):
            provider.generate_structured(
                system_instruction="Test",
                user_prompt="Test",
                response_schema=BusinessMentorOutput,
            )


def test_learning_evaluator_rubric_mapping_and_evidence_gating() -> None:
    """5 rubric criteria deterministically map to 3 progress dimensions and gate mastery on evidence."""
    high_scores = RubricCriteriaScores(
        concept_accuracy=Decimal("18.00"),
        connections=Decimal("18.00"),
        tradeoff_awareness=Decimal("18.00"),
        application=Decimal("18.00"),
        explanation=Decimal("18.00"),
    )
    with_evidence = LearningEvaluatorOutput(
        criteria=high_scores,
        score_reasoning="Strong evidence-backed analysis of QuickBite unit economics.",
        evidence_cited=["Referenced ₹5,00,000 capital and 350 capacity."],
        recommended_improvements=["Analyze multi-turn retention compounding."],
    )
    without_evidence = with_evidence.model_copy(update={"evidence_cited": []})

    sum_with = compute_rubric_summary(with_evidence)
    sum_without = compute_rubric_summary(without_evidence)

    assert sum_with.total_score == Decimal("90.00")
    assert sum_with.mastery_level == "mastery"
    assert sum_with.progress_dimensions == {
        "concept_connections": "90.00",
        "decision_reasoning": "90.00",
        "practical_application": "90.00",
    }
    # Without supporting learner evidence, mastery is capped at 'proficient'
    assert sum_without.total_score == Decimal("90.00")
    assert sum_without.mastery_level == "proficient"


def test_ai_orchestrator_all_3_agents_ownership_read_only_guarantee_and_errors(
    test_settings: Settings,
    sqlite_db_manager: DatabaseManager,
) -> None:
    """Verify Concept Connector, Business Mentor, Learning Evaluator, ownership, error mapping, and read-only state."""
    _seed(sqlite_db_manager)
    stub = StubAIProvider(mode="valid")
    app = create_app(settings=test_settings, db_manager=sqlite_db_manager)
    app.state.ai_provider = stub

    with TestClient(app) as client:
        token_a, session_a = _register_and_start_session(client, "ai.a@quickbite.edu", "Learner A")
        token_b, _session_b = _register_and_start_session(client, "ai.b@quickbite.edu", "Learner B")

        state_before = client.get(f"/api/v1/sessions/{session_a}/state", headers=_auth(token_a)).json()

        # 1. Concept Connector (verifies hallucinated slug is stripped & interaction persisted)
        cc = client.post(
            f"/api/v1/ai/sessions/{session_a}/concept-connect",
            headers=_auth(token_a),
            json={
                "source_concept_slug": "delivery-capacity",
                "target_concept_slug": "customer-satisfaction",
                "learner_explanation": "When delivery capacity is too low for incoming demand, unfulfilled orders hurt customer satisfaction.",
            },
        )
        assert cc.status_code == status.HTTP_200_OK
        cc_body = cc.json()
        assert cc_body["feedback"]["is_connection_accurate"] is True
        assert "hallucinated-nonexistent-slug" not in cc_body["feedback"]["referenced_concept_slugs"]
        assert cc_body["metadata"]["agent_type"] == "concept_connector"

        # Unknown concept slug rejected (400) before calling provider
        bad_slug = client.post(
            f"/api/v1/ai/sessions/{session_a}/concept-connect",
            headers=_auth(token_a),
            json={
                "source_concept_slug": "fake-concept",
                "target_concept_slug": "revenue",
                "learner_explanation": "This references a concept that does not exist in PostgreSQL.",
            },
        )
        assert bad_slug.status_code == status.HTTP_400_BAD_REQUEST

        # 2. Business Mentor
        mentor = client.post(
            f"/api/v1/ai/sessions/{session_a}/mentor",
            headers=_auth(token_a),
            json={
                "question": "Should I spend ₹1,00,000 on marketing right now before expanding delivery capacity?",
                "focus_area": "marketing",
            },
        )
        assert mentor.status_code == status.HTTP_200_OK
        assert len(mentor.json()["guidance"]["follow_up_questions"]) >= 1
        assert mentor.json()["metadata"]["agent_type"] == "mentor"

        # 3. Learning Evaluator (persists LearningEvaluation + AgentInteraction)
        ev = client.post(
            f"/api/v1/ai/sessions/{session_a}/evaluate",
            headers=_auth(token_a),
            json={
                "evaluation_scope": "concept",
                "concept_slug": "delivery-capacity",
                "learner_submission": "With ₹5,00,000 capital and 350 delivery capacity, overspending on marketing causes unfulfilled orders and churn.",
            },
        )
        assert ev.status_code == status.HTTP_201_CREATED
        ev_body = ev.json()["evaluation"]
        assert Decimal(str(ev_body["score"])) == Decimal("88.00")
        # Learner has 0 completed decisions/reflections/campaigns in this session -> mastery capped at 'proficient'
        assert ev_body["mastery_level"] == "proficient"
        assert set(ev_body["rubric_breakdown"]["criteria_scores"].keys()) == {
            "concept_accuracy",
            "connections",
            "tradeoff_awareness",
            "application",
            "explanation",
        }
        assert set(ev_body["rubric_breakdown"]["progress_dimensions"].keys()) == {
            "concept_connections",
            "decision_reasoning",
            "practical_application",
        }

        # 4. Read-only guarantee: BusinessState is 100% unchanged after all 3 AI agent calls
        state_after = client.get(f"/api/v1/sessions/{session_a}/state", headers=_auth(token_a)).json()
        assert state_after == state_before

        # 5. History endpoints & strict ownership (Learner B gets 403)
        assert len(client.get(f"/api/v1/ai/sessions/{session_a}/interactions", headers=_auth(token_a)).json()) == 3
        assert len(client.get(f"/api/v1/ai/sessions/{session_a}/evaluations", headers=_auth(token_a)).json()) == 1
        assert client.get(f"/api/v1/ai/sessions/{session_a}/interactions", headers=_auth(token_b)).status_code == 403
        assert client.get(f"/api/v1/ai/sessions/{session_a}/evaluations", headers=_auth(token_b)).status_code == 403
        assert (
            client.post(
                f"/api/v1/ai/sessions/{session_a}/mentor",
                headers=_auth(token_b),
                json={"question": "Unauthorized mentor query"},
            ).status_code
            == 403
        )

        # 6. Provider error handling (timeout -> 503, rate limit -> 429, invalid JSON -> 502)
        app.state.ai_provider = StubAIProvider(mode="timeout")
        assert (
            client.post(
                f"/api/v1/ai/sessions/{session_a}/mentor",
                headers=_auth(token_a),
                json={"question": "Test timeout"},
            ).status_code
            == status.HTTP_503_SERVICE_UNAVAILABLE
        )

        app.state.ai_provider = StubAIProvider(mode="rate_limit")
        assert (
            client.post(
                f"/api/v1/ai/sessions/{session_a}/mentor",
                headers=_auth(token_a),
                json={"question": "Test 429"},
            ).status_code
            == status.HTTP_429_TOO_MANY_REQUESTS
        )

        app.state.ai_provider = StubAIProvider(mode="invalid_json")
        assert (
            client.post(
                f"/api/v1/ai/sessions/{session_a}/mentor",
                headers=_auth(token_a),
                json={"question": "Test invalid JSON"},
            ).status_code
            == status.HTTP_502_BAD_GATEWAY
        )


def test_ai_endpoint_rate_limiting(
    test_settings: Settings,
    sqlite_db_manager: DatabaseManager,
) -> None:
    """AI endpoints enforce per-user rate limits returning 429 with Retry-After."""
    _seed(sqlite_db_manager)
    strict = test_settings.model_copy(update={"ai_rate_limit_requests": 2, "ai_rate_limit_window_seconds": 60})
    app = create_app(settings=strict, db_manager=sqlite_db_manager)
    app.state.ai_provider = StubAIProvider(mode="valid")

    with TestClient(app) as client:
        token, session_id = _register_and_start_session(client, "ai.rl@quickbite.edu")
        for _ in range(2):
            r = client.post(
                f"/api/v1/ai/sessions/{session_id}/mentor",
                headers=_auth(token),
                json={"question": "How does retention affect CAC?"},
            )
            assert r.status_code == status.HTTP_200_OK

        blocked = client.post(
            f"/api/v1/ai/sessions/{session_id}/mentor",
            headers=_auth(token),
            json={"question": "Third call should be rate limited"},
        )
        assert blocked.status_code == status.HTTP_429_TOO_MANY_REQUESTS
        assert blocked.headers.get("retry-after") is not None


# ---------------------------------------------------------------------------
# PostgreSQL 18 Persistence Test (with Stub Provider)
# ---------------------------------------------------------------------------


def test_postgres_ai_orchestrator_persistence_and_read_only_guarantee(postgres_test_url: str) -> None:
    """Verify PostgreSQL 18 persistence of agent_interactions & learning_evaluations without mutating BusinessState."""
    alembic_cfg = _make_alembic_config(postgres_test_url)
    command.upgrade(alembic_cfg, "head")

    pg_settings = Settings(
        app_name="VentureVerse PG Phase 7 Test",
        app_version="0.1.0-pg-test",
        environment="test",
        database_url=SecretStr(postgres_test_url),
        jwt_secret_key=SecretStr("q" * 40),
    )
    pg_engine = create_db_engine(postgres_test_url)
    pg_manager = DatabaseManager(engine=pg_engine)
    test_email = f"pg.ai.{uuid.uuid4().hex[:8]}@quickbite.edu"

    try:
        with pg_manager.session_factory() as db:
            seed_quickbite_scenario(db)

        app = create_app(settings=pg_settings, db_manager=pg_manager)
        app.state.ai_provider = StubAIProvider(mode="valid")

        with TestClient(app) as client:
            token, session_id = _register_and_start_session(client, test_email, "PG AI Learner")
            before = client.get(f"/api/v1/sessions/{session_id}/state", headers=_auth(token)).json()

            assert (
                client.post(
                    f"/api/v1/ai/sessions/{session_id}/concept-connect",
                    headers=_auth(token),
                    json={
                        "source_concept_slug": "delivery-capacity",
                        "target_concept_slug": "customer-satisfaction",
                        "learner_explanation": "Delivery capacity limits directly affect fulfilment rate and satisfaction.",
                    },
                ).status_code
                == 200
            )
            assert (
                client.post(
                    f"/api/v1/ai/sessions/{session_id}/evaluate",
                    headers=_auth(token),
                    json={
                        "evaluation_scope": "concept",
                        "concept_slug": "cash-flow",
                        "learner_submission": "Cash flow tracks net profit against ₹5,00,000 initial capital to avoid insolvency.",
                    },
                ).status_code
                == 201
            )

            after = client.get(f"/api/v1/sessions/{session_id}/state", headers=_auth(token)).json()
            assert after == before

        with pg_manager.session_factory() as db:
            interactions = db.scalars(
                select(AgentInteraction).where(AgentInteraction.session_id == uuid.UUID(session_id))
            ).all()
            evals = db.scalars(
                select(LearningEvaluation).where(LearningEvaluation.session_id == uuid.UUID(session_id))
            ).all()
            assert len(interactions) == 2
            assert len(evals) == 1
    finally:
        with pg_manager.session_factory() as db:
            db.execute(delete(User).where(User.email == test_email))
            db.commit()
        pg_manager.dispose()


# ---------------------------------------------------------------------------
# Optional Live Gemini API Integration Test (Runs ONLY with real GEMINI_API_KEY)
# ---------------------------------------------------------------------------


def _assert_no_additional_properties(node: object, path: str = "$") -> None:
    if isinstance(node, dict):
        for key, value in node.items():
            assert key not in ("additionalProperties", "additional_properties"), (
                f"Unsupported key '{key}' found in Gemini schema at {path}"
            )
            _assert_no_additional_properties(value, f"{path}.{key}")
    elif isinstance(node, list):
        for idx, item in enumerate(node):
            _assert_no_additional_properties(item, f"{path}[{idx}]")


def test_gemini_structured_schemas_have_no_additional_properties_and_pass_sdk_transformer() -> None:
    """All 3 agent schemas must be Gemini Developer API compatible with zero additionalProperties."""
    from google.genai import _transformers as genai_transformers

    class _MockGeminiDevClient:
        vertexai = False

    for model_cls in (BusinessMentorOutput, ConceptConnectorOutput, LearningEvaluatorOutput):
        cleaned_schema = build_gemini_json_schema(model_cls)
        _assert_no_additional_properties(cleaned_schema)

        sdk_schema = genai_transformers.t_schema(_MockGeminiDevClient(), cleaned_schema)  # type: ignore[arg-type]
        assert sdk_schema is not None
        _assert_no_additional_properties(sdk_schema.to_json_dict())

    # Guard: a raw model with a dynamic dict must be explicitly rejected
    class _UnsupportedDynamicDictSchema(BaseModel):
        dynamic_map: dict[str, str]

    with pytest.raises(ValueError, match="additionalProperties"):
        build_gemini_json_schema(_UnsupportedDynamicDictSchema)


def test_gemini_wire_schema_domain_conversions_preserve_contracts() -> None:
    """Wire schemas convert back to exact domain contracts (dict[str, str] and Decimal)."""
    mentor_wire = BusinessMentorGeminiSchema(
        socratic_guidance="Check cash runway before expanding paid campaigns.",
        tradeoffs_highlighted=["Higher marketing spend raises demand faster than delivery capacity."],
        follow_up_questions=["What happens to satisfaction if demand exceeds 350 orders?"],
        hints=["Review current delivery_capacity in BusinessState."],
        cited_actual_metrics=[
            CitedMetricItem(metric_name="cash_balance", metric_value="500000.00"),
            CitedMetricItem(metric_name="delivery_capacity", metric_value="350"),
        ],
        educational_assumptions=["Assuming constant average order value."],
    )
    mentor_domain = mentor_wire.to_domain()
    assert isinstance(mentor_domain, BusinessMentorOutput)
    assert mentor_domain.cited_actual_metrics == {
        "cash_balance": "500000.00",
        "delivery_capacity": "350",
    }

    eval_wire = LearningEvaluatorGeminiSchema(
        criteria=RubricCriteriaGeminiScores(
            concept_accuracy=17.5,
            connections=16.25,
            tradeoff_awareness=18.0,
            application=15.75,
            explanation=19.0,
        ),
        score_reasoning="Clear explanation grounded in QuickBite capacity and cash constraints.",
        evidence_cited=["Referenced 350 delivery capacity."],
        strengths=["Solid causal analysis."],
        weaknesses=["Could quantify CAC."],
        recommended_improvements=["Include unit margin per order."],
    )
    eval_domain = eval_wire.to_domain()
    assert isinstance(eval_domain, LearningEvaluatorOutput)
    assert eval_domain.criteria.concept_accuracy == Decimal("17.50")
    assert eval_domain.criteria.connections == Decimal("16.25")
    assert eval_domain.criteria.application == Decimal("15.75")


def test_live_gemini_provider_structured_call() -> None:
    """Real live Gemini API test; skips cleanly unless a valid GEMINI_API_KEY is configured."""
    settings = Settings()
    if not is_gemini_configured(settings):
        pytest.skip("No valid GEMINI_API_KEY configured in backend/.env; skipping live Gemini API test.")

    provider = GeminiProvider(settings)
    result = provider.generate_structured(
        system_instruction="You are a concise business mentor. Return valid JSON.",
        user_prompt=(
            "Give one Socratic hint about balancing marketing spend and delivery capacity "
            "when cash_balance is 500000.00 INR and delivery_capacity is 350 orders."
        ),
        response_schema=BusinessMentorOutput,
    )
    assert isinstance(result.parsed, BusinessMentorOutput)
    assert result.parsed.socratic_guidance
    assert len(result.parsed.tradeoffs_highlighted) >= 1
    assert len(result.parsed.follow_up_questions) >= 1
    assert isinstance(result.parsed.cited_actual_metrics, dict)
    assert result.model_name == settings.gemini_model
    assert result.latency_ms >= 0
