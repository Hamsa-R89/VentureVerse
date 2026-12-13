"""Database-backed authentication, JWT session, and refresh-token rotation service."""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timedelta, timezone

from jwt import ExpiredSignatureError, InvalidTokenError
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.exceptions import (
    AuthenticationError,
    AuthorizationError,
    ConflictError,
    RateLimitExceededError,
)
from app.core.rate_limiter import RateLimiter
from app.core.security import (
    create_access_token,
    decode_access_token,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    normalize_email,
    verify_dummy_password,
    verify_password,
)
from app.models.auth import AuthSession
from app.models.user import LearnerProfile, User
from app.schemas.auth import (
    LoginRequest,
    LoginResponse,
    RegisterRequest,
    RegisterResponse,
    TokenResponse,
)
from app.schemas.learner import AuthUserResponse, LearnerProfileResponse

logger = logging.getLogger(__name__)


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _ensure_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _issue_session_tokens(
    db: Session,
    *,
    user: User,
    settings: Settings,
    token_family_id: uuid.UUID | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> tuple[AuthSession, TokenResponse]:
    """Create an AuthSession row with hashed refresh token and mint a signed access JWT."""
    now = _utc_now()
    raw_refresh, refresh_hash = generate_refresh_token()
    expires_at = now + timedelta(days=settings.jwt_refresh_token_expire_days)

    auth_session = AuthSession(
        user_id=user.id,
        token_family_id=token_family_id or uuid.uuid4(),
        refresh_token_hash=refresh_hash,
        expires_at=expires_at,
        user_agent=user_agent[:300] if user_agent else None,
        ip_address=ip_address[:64] if ip_address else None,
    )
    db.add(auth_session)
    db.flush()

    access_token, expires_in = create_access_token(
        user_id=user.id,
        session_id=auth_session.id,
        role=user.role,
        settings=settings,
    )
    tokens = TokenResponse(
        access_token=access_token,
        refresh_token=raw_refresh,
        token_type="bearer",
        expires_in=expires_in,
    )
    return auth_session, tokens


def register_student(
    db: Session,
    payload: RegisterRequest,
    *,
    settings: Settings,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> RegisterResponse:
    """Register a new learner account, profile, and initial auth session atomically."""
    normalized_email = normalize_email(str(payload.email))

    existing = db.scalar(select(User).where(User.email == normalized_email))
    if existing is not None:
        raise ConflictError("An account with this email address already exists.")

    now = _utc_now()
    user = User(
        email=normalized_email,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name,
        role=payload.role,
        is_active=True,
        is_verified=False,
        last_login_at=now,
    )
    profile = LearnerProfile(user=user)
    db.add_all([user, profile])

    try:
        db.flush()
        _, tokens = _issue_session_tokens(
            db,
            user=user,
            settings=settings,
            ip_address=ip_address,
            user_agent=user_agent,
        )
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        logger.info("Duplicate registration conflict handled safely.")
        raise ConflictError("An account with this email address already exists.") from exc

    db.refresh(user)
    db.refresh(profile)
    logger.info("Registered new learner account user_id=%s", user.id)
    return RegisterResponse(
        user=AuthUserResponse.model_validate(user),
        profile=LearnerProfileResponse.model_validate(profile),
        tokens=tokens,
    )


def login_student(
    db: Session,
    payload: LoginRequest,
    *,
    settings: Settings,
    rate_limiter: RateLimiter,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> LoginResponse:
    """Authenticate a learner by email and password with rate limiting and session issuance."""
    normalized_email = normalize_email(str(payload.email))
    client_ip = ip_address or "unknown"
    rate_key = f"login:{client_ip}:{normalized_email}"

    allowed, retry_after = rate_limiter.check_allowed(rate_key)
    if not allowed:
        logger.warning("Login rate limit exceeded for client_ip=%s", client_ip)
        raise RateLimitExceededError(
            "Too many failed login attempts. Please wait before trying again.",
            retry_after=retry_after,
        )

    user = db.scalar(select(User).where(User.email == normalized_email))
    if user is None:
        verify_dummy_password(payload.password)
        rate_limiter.record_failure(rate_key)
        raise AuthenticationError("Invalid email or password.")

    if not verify_password(payload.password, user.password_hash):
        rate_limiter.record_failure(rate_key)
        raise AuthenticationError("Invalid email or password.")

    if not user.is_active:
        raise AuthorizationError("This account is inactive or disabled.")

    rate_limiter.reset(rate_key)
    user.last_login_at = _utc_now()
    _, tokens = _issue_session_tokens(
        db,
        user=user,
        settings=settings,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    db.commit()
    db.refresh(user)
    logger.info("Authenticated learner user_id=%s", user.id)
    return LoginResponse(
        user=AuthUserResponse.model_validate(user),
        tokens=tokens,
    )


def refresh_session(
    db: Session,
    raw_refresh_token: str,
    *,
    settings: Settings,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> TokenResponse:
    """Rotate a refresh token, revoking the entire token family if reuse is detected."""
    token_hash = hash_refresh_token(raw_refresh_token)
    auth_session = db.scalar(
        select(AuthSession)
        .where(AuthSession.refresh_token_hash == token_hash)
        .with_for_update()
    )
    if auth_session is None:
        raise AuthenticationError("Invalid or expired refresh token.")

    now = _utc_now()
    if auth_session.revoked_at is not None:
        # Refresh token reuse detected — revoke every session in this token family.
        db.execute(
            update(AuthSession)
            .where(
                AuthSession.token_family_id == auth_session.token_family_id,
                AuthSession.revoked_at.is_(None),
            )
            .values(revoked_at=now)
        )
        db.commit()
        logger.warning(
            "Refresh token reuse detected for user_id=%s family_id=%s; family revoked.",
            auth_session.user_id,
            auth_session.token_family_id,
        )
        raise AuthenticationError("Refresh token reuse detected. Please log in again.")

    if _ensure_utc(auth_session.expires_at) <= now:
        auth_session.revoked_at = now
        db.commit()
        raise AuthenticationError("Refresh token has expired. Please log in again.")

    user = db.get(User, auth_session.user_id)
    if user is None or not user.is_active:
        auth_session.revoked_at = now
        db.commit()
        raise AuthorizationError("This account is inactive or disabled.")

    new_session, tokens = _issue_session_tokens(
        db,
        user=user,
        settings=settings,
        token_family_id=auth_session.token_family_id,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    auth_session.revoked_at = now
    auth_session.replaced_by_session_id = new_session.id
    db.commit()
    logger.info("Rotated auth session for user_id=%s", user.id)
    return tokens


def logout_session(
    db: Session,
    *,
    current_session: AuthSession,
    raw_refresh_token: str | None = None,
) -> None:
    """Revoke the active authentication session (and optional matching refresh token)."""
    now = _utc_now()
    if current_session.revoked_at is None:
        current_session.revoked_at = now

    if raw_refresh_token:
        token_hash = hash_refresh_token(raw_refresh_token)
        supplied_session = db.scalar(
            select(AuthSession).where(
                AuthSession.refresh_token_hash == token_hash,
                AuthSession.user_id == current_session.user_id,
            )
        )
        if supplied_session is not None and supplied_session.revoked_at is None:
            supplied_session.revoked_at = now

    db.commit()
    logger.info("Revoked auth session_id=%s user_id=%s", current_session.id, current_session.user_id)


def authenticate_access_token(
    db: Session,
    token: str,
    *,
    settings: Settings,
) -> tuple[User, AuthSession]:
    """Validate an access JWT and confirm its backing AuthSession and User are active."""
    try:
        payload = decode_access_token(token, settings)
        user_id = uuid.UUID(str(payload["sub"]))
        session_id = uuid.UUID(str(payload["sid"]))
    except ExpiredSignatureError as exc:
        raise AuthenticationError("Access token has expired.") from exc
    except (InvalidTokenError, ValueError, KeyError) as exc:
        raise AuthenticationError("Invalid authentication credentials.") from exc

    auth_session = db.get(AuthSession, session_id)
    if auth_session is None or auth_session.user_id != user_id:
        raise AuthenticationError("Authentication session is invalid.")
    if auth_session.revoked_at is not None:
        raise AuthenticationError("Authentication session has been revoked.")
    if _ensure_utc(auth_session.expires_at) <= _utc_now():
        raise AuthenticationError("Authentication session has expired.")

    user = db.get(User, user_id)
    if user is None:
        raise AuthenticationError("User account no longer exists.")
    if not user.is_active:
        raise AuthorizationError("This account is inactive or disabled.")

    return user, auth_session
