"""Phase 11 tests: HttpOnly refresh cookies + CSRF, Redis distributed/fail-closed rate limiting,
Gemini budgets + circuit breaker + httpx retries, security headers, and real PostgreSQL 18 concurrency."""

from __future__ import annotations

import uuid
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from typing import Any

import httpx
import pytest
from alembic import command
from fastapi import status
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import delete, select

from app.agents import BusinessMentorOutput, GeminiCircuitBreaker, GeminiProvider
from app.core.config import Settings
from app.core.exceptions import AIProviderUnavailableError, ConflictError, RateLimiterUnavailableError
from app.core.rate_limiter import RedisRateLimiter
from app.database.session import DatabaseManager, create_db_engine
from app.main import create_app
from app.models.learning import AgentInteraction
from app.models.session import BusinessMetricSnapshot, BusinessState, GameSession
from app.models.user import User
from app.schemas.marketing import CampaignCreateRequest, CampaignLaunchRequest, ChannelAllocationInput
from app.schemas.session import DecisionSubmissionRequest
from app.services import marketing_service, session_service
from app.services.seed_service import QUICKBITE_SLUG, seed_quickbite_scenario
from tests.test_ai_intelligence import StubAIProvider
from tests.test_migrations import _make_alembic_config

STRONG_PASSWORD = "QuickBite!2026"


# ---------------------------------------------------------------------------
# 1. HttpOnly Refresh Cookies, Double-Submit CSRF & Logout Cookie Clearing
# ---------------------------------------------------------------------------


def test_httponly_refresh_cookie_csrf_enforcement_rotation_and_logout(
    test_settings: Settings,
    sqlite_db_manager: DatabaseManager,
) -> None:
    """Register/login set HttpOnly refresh + CSRF cookies; cookie refresh requires matching X-CSRF-Token."""
    app = create_app(settings=test_settings, db_manager=sqlite_db_manager)
    with TestClient(app) as client:
        reg = client.post(
            "/api/v1/auth/register",
            json={"full_name": "Cookie Learner", "email": "cookie@quickbite.edu", "password": STRONG_PASSWORD},
        )
        assert reg.status_code == status.HTTP_201_CREATED
        set_cookie_headers = reg.headers.get_list("set-cookie")
        refresh_cookie_hdr = next(h for h in set_cookie_headers if "vv_refresh_token=" in h)
        assert "HttpOnly" in refresh_cookie_hdr
        assert "SameSite=lax" in refresh_cookie_hdr or "samesite=lax" in refresh_cookie_hdr.lower()

        csrf_val = client.cookies.get("vv_csrf_token")
        assert csrf_val is not None and len(csrf_val) >= 20

        # Cookie-based refresh WITHOUT X-CSRF-Token must be rejected (403)
        missing_csrf = client.post("/api/v1/auth/refresh")
        assert missing_csrf.status_code == status.HTTP_403_FORBIDDEN

        # Cookie-based refresh WITH mismatched X-CSRF-Token must be rejected (403)
        wrong_csrf = client.post("/api/v1/auth/refresh", headers={"X-CSRF-Token": "wrong-token"})
        assert wrong_csrf.status_code == status.HTTP_403_FORBIDDEN

        # Cookie-based refresh WITH matching X-CSRF-Token succeeds and rotates tokens
        rotated = client.post("/api/v1/auth/refresh", headers={"X-CSRF-Token": csrf_val})
        assert rotated.status_code == status.HTTP_200_OK
        new_access = rotated.json()["access_token"]
        assert new_access

        # Logout revokes session and clears cookies
        out = client.post(
            "/api/v1/auth/logout",
            headers={"Authorization": f"Bearer {new_access}"},
        )
        assert out.status_code == status.HTTP_200_OK
        clear_headers = " ".join(out.headers.get_list("set-cookie"))
        assert "vv_refresh_token=" in clear_headers
        assert "Max-Age=0" in clear_headers or "expires=" in clear_headers.lower()


# ---------------------------------------------------------------------------
# 2. Redis Distributed Rate Limiter (Multi-Worker + Fail-Closed Verification)
# ---------------------------------------------------------------------------


class _FakeSharedRedisBackend:
    """In-memory multi-worker Redis stand-in implementing the exact eval() contract of RedisRateLimiter."""

    def __init__(self) -> None:
        self.zsets: dict[str, list[tuple[float, str]]] = {}

    def eval(self, script: str, _numkeys: int, key: str, *args: Any) -> Any:
        now_ms = float(args[0])
        window_ms = float(args[1])
        cutoff = now_ms - window_ms
        bucket = [item for item in self.zsets.get(key, []) if item[0] > cutoff]
        if "ZADD" in script:
            bucket.append((now_ms, str(args[2])))
            self.zsets[key] = bucket
            return 1
        max_attempts = int(args[2])
        self.zsets[key] = bucket
        if len(bucket) >= max_attempts:
            oldest_ms = min(item[0] for item in bucket)
            retry_ms = max(1000.0, window_ms - (now_ms - oldest_ms))
            return [0, int(retry_ms)]
        return [1, 0]

    def delete(self, key: str) -> None:
        self.zsets.pop(key, None)


def test_redis_rate_limiter_multi_worker_consistency_and_fail_closed_unreachable_port() -> None:
    """Two separate RedisRateLimiter instances share state; unreachable Redis fails closed with 503."""
    shared = _FakeSharedRedisBackend()
    worker_a = RedisRateLimiter(client=shared, key_prefix="vv:test:", max_attempts=2, window_seconds=60, fail_closed=True)
    worker_b = RedisRateLimiter(client=shared, key_prefix="vv:test:", max_attempts=2, window_seconds=60, fail_closed=True)

    assert worker_a.check_allowed("ip:1.2.3.4") == (True, 0)
    worker_a.record_failure("ip:1.2.3.4")
    worker_b.record_failure("ip:1.2.3.4")

    # Worker A sees Worker B's attempt and blocks immediately
    allowed, retry_after = worker_a.check_allowed("ip:1.2.3.4")
    assert allowed is False
    assert retry_after >= 1

    # Fail-closed test against an unreachable local port (no Redis listening on 6399)
    unreachable = RedisRateLimiter(
        redis_url="redis://127.0.0.1:6399/0",
        max_attempts=5,
        window_seconds=60,
        socket_timeout=0.2,
        fail_closed=True,
    )
    with pytest.raises(RateLimiterUnavailableError):
        unreachable.check_allowed("ip:1.2.3.4")


# ---------------------------------------------------------------------------
# 3. Gemini Daily Budgets, Circuit Breaker & httpx Transient Retry Handling
# ---------------------------------------------------------------------------


def test_gemini_circuit_breaker_and_httpx_retry_handling() -> None:
    """Circuit breaker opens after threshold failures; httpx timeouts are retried cleanly."""
    cb = GeminiCircuitBreaker(failure_threshold=2, cooldown_seconds=30.0)
    assert cb.allow_request() is True
    cb.record_failure()
    assert cb.allow_request() is True
    cb.record_failure()
    assert cb.allow_request() is False

    settings = Settings(
        gemini_api_key=SecretStr("A" * 35),
        gemini_max_retries=1,
    )
    provider = GeminiProvider(settings, circuit_breaker=cb)
    with pytest.raises(AIProviderUnavailableError, match="circuit breaker"):
        provider.generate_structured(
            system_instruction="Test",
            user_prompt="Test",
            response_schema=BusinessMentorOutput,
        )

    # Verify httpx.TimeoutException is retried up to max_retries + 1 attempts
    cb.reset()
    call_count = 0

    class _FakeModels:
        def generate_content(self, **_kwargs: Any) -> Any:
            nonlocal call_count
            call_count += 1
            raise httpx.ReadTimeout("Simulated transient timeout")

    class _FakeClient:
        models = _FakeModels()

    provider._get_client = lambda: _FakeClient()  # type: ignore[method-assign]
    with pytest.raises(AIProviderUnavailableError, match="timed out"):
        provider.generate_structured(
            system_instruction="Test",
            user_prompt="Test",
            response_schema=BusinessMentorOutput,
        )
    assert call_count == 2  # initial attempt + 1 retry


def test_gemini_daily_user_token_budget_enforced(
    test_settings: Settings,
    sqlite_db_manager: DatabaseManager,
) -> None:
    """Per-user daily token budget rejects further AI calls with 429 ai_budget_exceeded."""
    with sqlite_db_manager.session_factory() as db:
        seed_quickbite_scenario(db)

    tight = test_settings.model_copy(update={"gemini_daily_user_token_budget": 1000})
    app = create_app(settings=tight, db_manager=sqlite_db_manager)
    app.state.ai_provider = StubAIProvider(mode="valid")

    with TestClient(app) as client:
        reg = client.post(
            "/api/v1/auth/register",
            json={"full_name": "Budget User", "email": "budget@quickbite.edu", "password": STRONG_PASSWORD},
        )
        token = reg.json()["tokens"]["access_token"]
        user_id = uuid.UUID(reg.json()["user"]["id"])
        headers = {"Authorization": f"Bearer {token}"}
        sess = client.post("/api/v1/sessions", headers=headers, json={"scenario_slug": QUICKBITE_SLUG})
        sid = uuid.UUID(sess.json()["id"])

        # Seed persisted interaction consuming 1000 tokens today
        with sqlite_db_manager.session_factory() as db:
            db.add(
                AgentInteraction(
                    session_id=sid,
                    user_id=user_id,
                    turn_number=1,
                    agent_type="mentor",
                    interaction_type="chat",
                    user_prompt="Prior question",
                    agent_response="{}",
                    tokens_used=1000,
                    latency_ms=100,
                    provider_model="gemini-flash-lite-latest",
                    status="succeeded",
                )
            )
            db.commit()

        blocked = client.post(
            f"/api/v1/ai/sessions/{sid}/mentor",
            headers=headers,
            json={"question": "Should I spend more on marketing?"},
        )
        assert blocked.status_code == status.HTTP_429_TOO_MANY_REQUESTS
        assert blocked.json()["error"]["code"] == "ai_budget_exceeded"


# ---------------------------------------------------------------------------
# 4. Security Headers, Explicit CORS & Production Docs Restriction
# ---------------------------------------------------------------------------


def test_security_headers_cors_and_production_docs_disabled(sqlite_db_manager: DatabaseManager) -> None:
    """Verify security headers, HSTS, and disabled /docs in production mode."""
    prod_settings = Settings(
        environment="production",
        database_url=SecretStr("postgresql+psycopg://postgres:postgres@localhost:5432/ventureverse"),
        jwt_secret_key=SecretStr("P" * 48),
        cors_origins=["https://app.ventureverse.edu"],
        rate_limit_backend="memory",
    )
    app = create_app(settings=prod_settings, db_manager=sqlite_db_manager)
    with TestClient(app) as client:
        root = client.get("/")
        assert root.status_code == status.HTTP_200_OK
        assert root.json()["docs_url"] is None
        assert root.headers["x-content-type-options"] == "nosniff"
        assert root.headers["x-frame-options"] == "DENY"
        assert root.headers["referrer-policy"] == "strict-origin-when-cross-origin"
        assert "default-src 'self'" in root.headers["content-security-policy"]
        assert "max-age=31536000" in root.headers["strict-transport-security"]

        assert client.get("/docs").status_code == status.HTTP_404_NOT_FOUND
        assert client.get("/openapi.json").status_code == status.HTTP_404_NOT_FOUND


# ---------------------------------------------------------------------------
# 5. Real PostgreSQL 18 Multi-Threaded Concurrency Tests (SELECT FOR UPDATE)
# ---------------------------------------------------------------------------


def test_postgres_concurrent_decisions_and_campaign_launch_prevent_lost_updates(
    postgres_test_url: str,
) -> None:
    """Verify SELECT FOR UPDATE serializes concurrent decisions and blocks duplicate campaign launches."""
    alembic_cfg = _make_alembic_config(postgres_test_url)
    command.upgrade(alembic_cfg, "head")

    pg_engine = create_db_engine(postgres_test_url)
    pg_manager = DatabaseManager(engine=pg_engine)
    test_email = f"pg.conc.{uuid.uuid4().hex[:8]}@quickbite.edu"

    try:
        with pg_manager.session_factory() as db:
            seed_quickbite_scenario(db)
            user = User(
                email=test_email,
                password_hash="not-used-directly",
                full_name="Concurrency Learner",
                role="learner",
                is_active=True,
            )
            db.add(user)
            db.commit()
            db.refresh(user)
            user_id = user.id

            gs_detail = session_service.create_game_session(db, user, scenario_slug=QUICKBITE_SLUG)
            session_id = gs_detail.id

            camp = marketing_service.create_campaign_draft(
                db,
                user,
                session_id,
                CampaignCreateRequest(
                    name="Concurrent Launch Test",
                    objective="acquisition",
                    audience_slug="working_professionals",
                    total_budget=Decimal("100000.00"),
                    allocations=[ChannelAllocationInput(channel="search_ads", allocated_amount=Decimal("50000.00"))],
                ),
            )
            campaign_id = camp.id

        # A. Execute two concurrent distinct decisions against the SAME session in separate DB sessions
        def _run_decision(idx: int) -> int:
            with pg_manager.session_factory() as thread_db:
                u = thread_db.get(User, user_id)
                assert u is not None
                res = session_service.submit_decision(
                    thread_db,
                    u,
                    session_id,
                    DecisionSubmissionRequest(
                        idempotency_key=f"conc-dec-{idx}-{uuid.uuid4().hex[:6]}",
                        decision_type="operations",
                        summary=f"Concurrent decision {idx}",
                        marketing_spend=Decimal("10000.00"),
                        delivery_capacity_investment=Decimal("10000.00"),
                        team_investment=Decimal("5000.00"),
                        tech_investment=Decimal("5000.00"),
                        price_per_order=Decimal("320.00"),
                        discount_percent=Decimal("0.00"),
                    ),
                )
                return res.executed_turn

        with ThreadPoolExecutor(max_workers=2) as pool:
            turns = sorted(list(pool.map(_run_decision, [1, 2])))
        assert turns == [1, 2]

        with pg_manager.session_factory() as db:
            gs_after = db.get(GameSession, session_id)
            assert gs_after is not None and gs_after.current_turn == 3
            snaps = db.scalars(
                select(BusinessMetricSnapshot).where(BusinessMetricSnapshot.session_id == session_id)
            ).all()
            # Baseline turn 0 + Turn 1 + Turn 2 = 3 snapshots, zero lost updates
            assert len(snaps) == 3

        # B. Execute two concurrent launches of the SAME draft campaign -> exactly 1 succeeds, 1 raises ConflictError
        def _launch_campaign(idx: int) -> str:
            with pg_manager.session_factory() as thread_db:
                u = thread_db.get(User, user_id)
                assert u is not None
                try:
                    marketing_service.launch_campaign(
                        thread_db,
                        u,
                        campaign_id,
                        CampaignLaunchRequest(idempotency_key=f"conc-launch-{idx}-{uuid.uuid4().hex[:6]}"),
                    )
                    return "launched"
                except ConflictError:
                    return "conflict"

        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = sorted(list(pool.map(_launch_campaign, [1, 2])))
        assert outcomes == ["conflict", "launched"]

        with pg_manager.session_factory() as db:
            state = db.scalar(select(BusinessState).where(BusinessState.session_id == session_id))
            assert state is not None and state.turn_number == 4
    finally:
        with pg_manager.session_factory() as db:
            db.execute(delete(User).where(User.email == test_email))
            db.commit()
        pg_manager.dispose()
