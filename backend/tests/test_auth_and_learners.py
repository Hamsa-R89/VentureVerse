"""Comprehensive Phase 2 tests: Registration, Login, JWT, Refresh Rotation, Learners, Security, and Live PostgreSQL."""

from __future__ import annotations

import uuid
from datetime import timedelta

import jwt
import pytest
from alembic import command
from fastapi import status
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.security import create_access_token, hash_refresh_token
from app.database.session import DatabaseManager, create_db_engine
from app.main import create_app
from app.models.auth import AuthSession
from app.models.user import LearnerProfile, User
from tests.test_migrations import _make_alembic_config

STRONG_PASSWORD = "QuickBite!2026"
NEW_STRONG_PASSWORD = "VentureVerse#2027"


def _register_helper(
    client: TestClient,
    *,
    full_name: str = "Aarav Sharma",
    email: str = "Aarav.Sharma@QuickBite.edu",
    password: str = STRONG_PASSWORD,
):
    return client.post(
        "/api/v1/auth/register",
        json={"full_name": full_name, "email": email, "password": password},
    )


def _auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


# ---------------------------------------------------------------------------
# Registration Tests
# ---------------------------------------------------------------------------


def test_register_success_persists_user_profile_and_hashed_password(
    client_with_working_db: TestClient,
    sqlite_db_manager: DatabaseManager,
) -> None:
    """Registration normalizes email, hashes password, creates profile & auth_session atomically."""
    resp = _register_helper(client_with_working_db, email="  Aarav.Sharma@QuickBite.edu ")
    assert resp.status_code == status.HTTP_201_CREATED
    body = resp.json()

    assert body["user"]["email"] == "aarav.sharma@quickbite.edu"
    assert body["user"]["full_name"] == "Aarav Sharma"
    assert body["user"]["role"] == "learner"
    assert body["user"]["is_active"] is True
    assert "password_hash" not in body["user"]
    assert body["profile"]["user_id"] == body["user"]["id"]
    assert body["tokens"]["token_type"] == "bearer"
    assert body["tokens"]["access_token"]
    assert body["tokens"]["refresh_token"]
    assert STRONG_PASSWORD not in resp.text

    # Verify persistence in DB (password hashed with bcrypt, refresh token hashed with SHA-256)
    with sqlite_db_manager.session_factory() as session:
        user = session.scalar(select(User).where(User.email == "aarav.sharma@quickbite.edu"))
        assert user is not None
        assert user.password_hash != STRONG_PASSWORD
        assert user.password_hash.startswith("$2b$")

        profile = session.scalar(select(LearnerProfile).where(LearnerProfile.user_id == user.id))
        assert profile is not None

        auth_sess = session.scalar(select(AuthSession).where(AuthSession.user_id == user.id))
        assert auth_sess is not None
        assert auth_sess.refresh_token_hash == hash_refresh_token(body["tokens"]["refresh_token"])
        assert auth_sess.refresh_token_hash != body["tokens"]["refresh_token"]


def test_register_duplicate_email_rejected_case_insensitively(
    client_with_working_db: TestClient,
) -> None:
    """Duplicate registration with differing case returns 409 Conflict."""
    first = _register_helper(client_with_working_db, email="diya@quickbite.edu")
    assert first.status_code == status.HTTP_201_CREATED

    duplicate = _register_helper(client_with_working_db, email="DIYA@QuickBite.EDU")
    assert duplicate.status_code == status.HTTP_409_CONFLICT
    assert duplicate.json()["error"]["code"] == "conflict_error"


def test_register_invalid_email_rejected(client_with_working_db: TestClient) -> None:
    """Malformed email address fails Pydantic validation with 422."""
    resp = _register_helper(client_with_working_db, email="not-an-email")
    assert resp.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


@pytest.mark.parametrize(
    "weak_password",
    [
        "Short1!",          # < 8 chars
        "alllowercase1!",   # missing uppercase
        "ALLUPPERCASE1!",   # missing lowercase
        "NoDigitsHere!",    # missing digit
        "NoSpecialChar1",   # missing special char
    ],
)
def test_register_weak_password_rejected(
    client_with_working_db: TestClient,
    weak_password: str,
) -> None:
    """Weak passwords fail validation with 422."""
    resp = _register_helper(client_with_working_db, password=weak_password)
    assert resp.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


# ---------------------------------------------------------------------------
# Login & Rate Limiting Tests
# ---------------------------------------------------------------------------


def test_login_success_and_error_cases(
    client_with_working_db: TestClient,
    sqlite_db_manager: DatabaseManager,
) -> None:
    """Verify valid login, incorrect password, unknown email, and disabled account handling."""
    reg = _register_helper(client_with_working_db, email="rohan@quickbite.edu")
    assert reg.status_code == status.HTTP_201_CREATED

    # Valid login (case-insensitive email)
    ok = client_with_working_db.post(
        "/api/v1/auth/login",
        json={"email": "ROHAN@QUICKBITE.EDU", "password": STRONG_PASSWORD},
    )
    assert ok.status_code == status.HTTP_200_OK
    login_data = ok.json()
    assert login_data["user"]["email"] == "rohan@quickbite.edu"
    assert login_data["tokens"]["access_token"]
    assert "password_hash" not in login_data["user"]

    # Incorrect password -> 401 generic error
    bad_pw = client_with_working_db.post(
        "/api/v1/auth/login",
        json={"email": "rohan@quickbite.edu", "password": "WrongPassword!99"},
    )
    assert bad_pw.status_code == status.HTTP_401_UNAUTHORIZED

    # Unknown email -> 401 identical generic error (no user enumeration)
    unknown = client_with_working_db.post(
        "/api/v1/auth/login",
        json={"email": "ghost@quickbite.edu", "password": STRONG_PASSWORD},
    )
    assert unknown.status_code == status.HTTP_401_UNAUTHORIZED
    assert bad_pw.json()["error"]["message"] == unknown.json()["error"]["message"]

    # Disable account -> 403 Forbidden
    with sqlite_db_manager.session_factory() as session:
        user = session.scalar(select(User).where(User.email == "rohan@quickbite.edu"))
        assert user is not None
        user.is_active = False
        session.commit()

    disabled = client_with_working_db.post(
        "/api/v1/auth/login",
        json={"email": "rohan@quickbite.edu", "password": STRONG_PASSWORD},
    )
    assert disabled.status_code == status.HTTP_403_FORBIDDEN


def test_login_rate_limiting_blocks_after_max_failures(
    test_settings: Settings,
    sqlite_db_manager: DatabaseManager,
) -> None:
    """Exceeding LOGIN_RATE_LIMIT_ATTEMPTS triggers 429 Too Many Requests with Retry-After."""
    strict_settings = test_settings.model_copy(
        update={"login_rate_limit_attempts": 3, "login_rate_limit_window_seconds": 60}
    )
    application = create_app(settings=strict_settings, db_manager=sqlite_db_manager)
    with TestClient(application) as client:
        _register_helper(client, email="ratelimit@quickbite.edu")

        for _ in range(3):
            r = client.post(
                "/api/v1/auth/login",
                json={"email": "ratelimit@quickbite.edu", "password": "WrongPassword!1"},
            )
            assert r.status_code == status.HTTP_401_UNAUTHORIZED

        blocked = client.post(
            "/api/v1/auth/login",
            json={"email": "ratelimit@quickbite.edu", "password": STRONG_PASSWORD},
        )
        assert blocked.status_code == status.HTTP_429_TOO_MANY_REQUESTS
        assert blocked.headers.get("retry-after") is not None


# ---------------------------------------------------------------------------
# JWT Validation, Logout & Refresh Rotation Tests
# ---------------------------------------------------------------------------


def test_jwt_validation_missing_expired_bad_signature_and_logout_revocation(
    client_with_working_db: TestClient,
    test_settings: Settings,
    sqlite_db_manager: DatabaseManager,
) -> None:
    """Verify protected endpoints enforce valid, unexpired, properly signed, non-revoked JWTs."""
    # Missing token -> 401
    missing = client_with_working_db.get("/api/v1/auth/me")
    assert missing.status_code == status.HTTP_401_UNAUTHORIZED

    reg = _register_helper(client_with_working_db, email="meera@quickbite.edu")
    data = reg.json()
    access_token = data["tokens"]["access_token"]
    refresh_token = data["tokens"]["refresh_token"]
    user_id = uuid.UUID(data["user"]["id"])

    # Valid token -> 200
    me_ok = client_with_working_db.get("/api/v1/auth/me", headers=_auth_header(access_token))
    assert me_ok.status_code == status.HTTP_200_OK
    assert me_ok.json()["email"] == "meera@quickbite.edu"

    # Expired token -> 401
    with sqlite_db_manager.session_factory() as session:
        auth_sess = session.scalar(select(AuthSession).where(AuthSession.user_id == user_id))
        assert auth_sess is not None
        session_id = auth_sess.id

    expired_token, _ = create_access_token(
        user_id=user_id,
        session_id=session_id,
        role="learner",
        settings=test_settings,
        expires_delta=timedelta(seconds=-10),
    )
    expired_resp = client_with_working_db.get("/api/v1/auth/me", headers=_auth_header(expired_token))
    assert expired_resp.status_code == status.HTTP_401_UNAUTHORIZED

    # Invalid signature -> 401
    wrong_secret_token = jwt.encode(
        {
            "sub": str(user_id),
            "sid": str(session_id),
            "role": "learner",
            "type": "access",
            "iss": test_settings.jwt_issuer,
            "aud": test_settings.jwt_audience,
            "iat": 1700000000,
            "exp": 9999999999,
            "jti": str(uuid.uuid4()),
        },
        "completely-wrong-signing-key-not-matching-server",
        algorithm="HS256",
    )
    bad_sig_resp = client_with_working_db.get(
        "/api/v1/auth/me",
        headers=_auth_header(wrong_secret_token),
    )
    assert bad_sig_resp.status_code == status.HTTP_401_UNAUTHORIZED

    # Logout revokes session -> access token and refresh token both rejected immediately
    logout_resp = client_with_working_db.post(
        "/api/v1/auth/logout",
        headers=_auth_header(access_token),
        json={"refresh_token": refresh_token},
    )
    assert logout_resp.status_code == status.HTTP_200_OK

    after_logout_me = client_with_working_db.get("/api/v1/auth/me", headers=_auth_header(access_token))
    assert after_logout_me.status_code == status.HTTP_401_UNAUTHORIZED

    after_logout_refresh = client_with_working_db.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert after_logout_refresh.status_code == status.HTTP_401_UNAUTHORIZED


def test_refresh_token_rotation_and_reuse_detection(
    client_with_working_db: TestClient,
) -> None:
    """Refresh rotates tokens; replaying an already-used refresh token revokes the whole family."""
    reg = _register_helper(client_with_working_db, email="vikram@quickbite.edu").json()
    old_access = reg["tokens"]["access_token"]
    old_refresh = reg["tokens"]["refresh_token"]

    # Rotate once -> new tokens work, old access token is revoked
    rotated = client_with_working_db.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": old_refresh},
    )
    assert rotated.status_code == status.HTTP_200_OK
    new_access = rotated.json()["access_token"]
    new_refresh = rotated.json()["refresh_token"]
    assert new_refresh != old_refresh

    assert client_with_working_db.get("/api/v1/auth/me", headers=_auth_header(old_access)).status_code == 401
    assert client_with_working_db.get("/api/v1/auth/me", headers=_auth_header(new_access)).status_code == 200

    # Replay old_refresh -> reuse detected -> 401 AND new_access + new_refresh are revoked!
    replayed = client_with_working_db.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": old_refresh},
    )
    assert replayed.status_code == status.HTTP_401_UNAUTHORIZED

    assert client_with_working_db.get("/api/v1/auth/me", headers=_auth_header(new_access)).status_code == 401
    assert (
        client_with_working_db.post("/api/v1/auth/refresh", json={"refresh_token": new_refresh}).status_code
        == 401
    )


# ---------------------------------------------------------------------------
# Learner Management & Cross-User Isolation Tests
# ---------------------------------------------------------------------------


def test_learner_profile_retrieve_update_password_change_and_isolation(
    client_with_working_db: TestClient,
) -> None:
    """Learners can read/update only their own profile and change password securely."""
    student_a = _register_helper(
        client_with_working_db,
        full_name="Ananya Rao",
        email="ananya@quickbite.edu",
    ).json()
    student_b = _register_helper(
        client_with_working_db,
        full_name="Karthik Menon",
        email="karthik@quickbite.edu",
    ).json()

    token_a = student_a["tokens"]["access_token"]
    token_b = student_b["tokens"]["access_token"]

    # Retrieve own profile
    get_a = client_with_working_db.get("/api/v1/learners/me", headers=_auth_header(token_a))
    assert get_a.status_code == status.HTTP_200_OK
    assert get_a.json()["account"]["email"] == "ananya@quickbite.edu"

    # Update editable fields on Student A
    patch_a = client_with_working_db.patch(
        "/api/v1/learners/me",
        headers=_auth_header(token_a),
        json={
            "full_name": "Ananya R.",
            "institution": "IIM Bengaluru",
            "academic_level": "mba",
            "experience_level": "intermediate",
            "learning_goals": "Master unit economics and growth strategy.",
            "preferred_language": "en",
        },
    )
    assert patch_a.status_code == status.HTTP_200_OK
    updated_a = patch_a.json()
    assert updated_a["account"]["full_name"] == "Ananya R."
    assert updated_a["profile"]["institution"] == "IIM Bengaluru"
    assert updated_a["profile"]["experience_level"] == "intermediate"

    # Mass-assignment of restricted fields rejected with 422
    mass_assign = client_with_working_db.patch(
        "/api/v1/learners/me",
        headers=_auth_header(token_a),
        json={"role": "admin"},
    )
    assert mass_assign.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    # Cross-user isolation: Student B sees only Student B's untouched data
    get_b = client_with_working_db.get("/api/v1/learners/me", headers=_auth_header(token_b))
    assert get_b.status_code == status.HTTP_200_OK
    assert get_b.json()["account"]["email"] == "karthik@quickbite.edu"
    assert get_b.json()["profile"]["institution"] is None

    # Change password rejects wrong current password
    bad_cp = client_with_working_db.post(
        "/api/v1/learners/me/change-password",
        headers=_auth_header(token_a),
        json={"current_password": "WrongPassword!1", "new_password": NEW_STRONG_PASSWORD},
    )
    assert bad_cp.status_code == status.HTTP_401_UNAUTHORIZED

    # Open a second session for Student A before changing password
    second_login_a = client_with_working_db.post(
        "/api/v1/auth/login",
        json={"email": "ananya@quickbite.edu", "password": STRONG_PASSWORD},
    ).json()
    second_token_a = second_login_a["tokens"]["access_token"]

    # Change password succeeds and revokes other active sessions
    ok_cp = client_with_working_db.post(
        "/api/v1/learners/me/change-password",
        headers=_auth_header(token_a),
        json={"current_password": STRONG_PASSWORD, "new_password": NEW_STRONG_PASSWORD},
    )
    assert ok_cp.status_code == status.HTTP_200_OK

    # Current session stays valid; other session is revoked
    assert client_with_working_db.get("/api/v1/auth/me", headers=_auth_header(token_a)).status_code == 200
    assert client_with_working_db.get("/api/v1/auth/me", headers=_auth_header(second_token_a)).status_code == 401

    # Old password fails; new password succeeds
    assert (
        client_with_working_db.post(
            "/api/v1/auth/login",
            json={"email": "ananya@quickbite.edu", "password": STRONG_PASSWORD},
        ).status_code
        == 401
    )
    assert (
        client_with_working_db.post(
            "/api/v1/auth/login",
            json={"email": "ananya@quickbite.edu", "password": NEW_STRONG_PASSWORD},
        ).status_code
        == 200
    )


# ---------------------------------------------------------------------------
# Live PostgreSQL 18 End-to-End Integration Test (isolated TEST_DATABASE_URL)
# ---------------------------------------------------------------------------


def test_postgres_auth_and_learner_full_lifecycle(postgres_test_url: str) -> None:
    """End-to-end Phase 2 authentication & learner workflow on live PostgreSQL 18 test DB."""
    # Ensure TEST_DATABASE_URL schema is upgraded to latest Alembic revision
    alembic_cfg = _make_alembic_config(postgres_test_url)
    command.upgrade(alembic_cfg, "head")

    pg_settings = Settings(
        app_name="VentureVerse PG Integration Test",
        app_version="0.1.0-pg-test",
        environment="test",
        database_url=SecretStr(postgres_test_url),
        jwt_secret_key=SecretStr("x" * 40),
    )
    pg_engine = create_db_engine(postgres_test_url)
    pg_manager = DatabaseManager(engine=pg_engine)
    test_email = f"pg.learner.{uuid.uuid4().hex[:8]}@quickbite.edu"

    try:
        application = create_app(settings=pg_settings, db_manager=pg_manager)
        with TestClient(application) as client:
            # 1. Register
            reg = client.post(
                "/api/v1/auth/register",
                json={
                    "full_name": "PG Live Learner",
                    "email": test_email,
                    "password": STRONG_PASSWORD,
                },
            )
            assert reg.status_code == status.HTTP_201_CREATED
            reg_body = reg.json()
            access_token = reg_body["tokens"]["access_token"]
            refresh_token = reg_body["tokens"]["refresh_token"]

            # 2. Protected /auth/me & /learners/me
            assert client.get("/api/v1/auth/me", headers=_auth_header(access_token)).status_code == 200
            patch = client.patch(
                "/api/v1/learners/me",
                headers=_auth_header(access_token),
                json={"institution": "IISc Bengaluru", "experience_level": "advanced"},
            )
            assert patch.status_code == status.HTTP_200_OK
            assert patch.json()["profile"]["institution"] == "IISc Bengaluru"

            # 3. Refresh token rotation
            refreshed = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
            assert refreshed.status_code == status.HTTP_200_OK
            new_access = refreshed.json()["access_token"]
            new_refresh = refreshed.json()["refresh_token"]

            # 4. Change password & re-login
            cp = client.post(
                "/api/v1/learners/me/change-password",
                headers=_auth_header(new_access),
                json={"current_password": STRONG_PASSWORD, "new_password": NEW_STRONG_PASSWORD},
            )
            assert cp.status_code == status.HTTP_200_OK

            login_new = client.post(
                "/api/v1/auth/login",
                json={"email": test_email, "password": NEW_STRONG_PASSWORD},
            )
            assert login_new.status_code == status.HTTP_200_OK
            final_access = login_new.json()["tokens"]["access_token"]

            # 5. Logout & verify immediate revocation
            logout_resp = client.post(
                "/api/v1/auth/logout",
                headers=_auth_header(final_access),
                json={"refresh_token": new_refresh},
            )
            assert logout_resp.status_code == status.HTTP_200_OK
            assert client.get("/api/v1/auth/me", headers=_auth_header(final_access)).status_code == 401
    finally:
        # Clean up test user (CASCADE cleans learner_profiles and auth_sessions in ventureverse_test)
        with pg_manager.session_factory() as session:
            session.execute(delete(User).where(User.email == test_email))
            session.commit()
        pg_manager.dispose()
