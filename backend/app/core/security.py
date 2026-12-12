"""Password hashing, email normalization, JWT signing/verification, and token utilities."""

from __future__ import annotations

import hashlib
import re
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

import bcrypt
import jwt
from jwt import InvalidTokenError

from app.core.config import DEFAULT_JWT_PLACEHOLDER, Settings

PASSWORD_MIN_LENGTH = 8
PASSWORD_MAX_LENGTH = 128

_UPPER_RE = re.compile(r"[A-Z]")
_LOWER_RE = re.compile(r"[a-z]")
_DIGIT_RE = re.compile(r"\d")
_SPECIAL_RE = re.compile(r"[^A-Za-z0-9]")

# Precomputed dummy bcrypt hash used for constant-time login mitigation when an email is unknown.
_DUMMY_PASSWORD_HASH: bytes = bcrypt.hashpw(b"VentureVerse!Dummy#2026", bcrypt.gensalt(rounds=12))


def is_jwt_configured(settings: Settings) -> bool:
    """Return True if JWT_SECRET_KEY has been customized from the default placeholder."""
    secret = settings.jwt_secret_key.get_secret_value()
    return bool(secret) and secret != DEFAULT_JWT_PLACEHOLDER and len(secret) >= 32


def normalize_email(email: str) -> str:
    """Normalize an email address consistently (trim whitespace + lowercase)."""
    return email.strip().lower()


def validate_password_strength(password: str) -> str:
    """Validate password complexity requirements and return the password if valid."""
    if len(password) < PASSWORD_MIN_LENGTH:
        raise ValueError(f"Password must be at least {PASSWORD_MIN_LENGTH} characters long.")
    if len(password) > PASSWORD_MAX_LENGTH:
        raise ValueError(f"Password must not exceed {PASSWORD_MAX_LENGTH} characters.")
    if not _UPPER_RE.search(password):
        raise ValueError("Password must include at least one uppercase letter.")
    if not _LOWER_RE.search(password):
        raise ValueError("Password must include at least one lowercase letter.")
    if not _DIGIT_RE.search(password):
        raise ValueError("Password must include at least one number.")
    if not _SPECIAL_RE.search(password):
        raise ValueError("Password must include at least one special character.")
    return password


def hash_password(password: str) -> str:
    """Hash a plaintext password using bcrypt with a per-password random salt."""
    password_bytes = password.encode("utf-8")
    hashed = bcrypt.hashpw(password_bytes, bcrypt.gensalt(rounds=12))
    return hashed.decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a plaintext password against a stored bcrypt hash safely."""
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), password_hash.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def verify_dummy_password(plain_password: str) -> None:
    """Run a dummy bcrypt verification to reduce timing differences on unknown emails."""
    try:
        bcrypt.checkpw(plain_password.encode("utf-8"), _DUMMY_PASSWORD_HASH)
    except ValueError:
        pass


def generate_refresh_token() -> tuple[str, str]:
    """Generate a high-entropy opaque refresh token and its SHA-256 hex digest."""
    raw_token = secrets.token_urlsafe(48)
    return raw_token, hash_refresh_token(raw_token)


def hash_refresh_token(raw_token: str) -> str:
    """Compute the SHA-256 hex digest of a refresh token for database storage."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def create_access_token(
    *,
    user_id: uuid.UUID,
    session_id: uuid.UUID,
    role: str,
    settings: Settings,
    expires_delta: timedelta | None = None,
) -> tuple[str, int]:
    """Create a signed JWT access token and return ``(encoded_token, expires_in_seconds)``."""
    now = datetime.now(timezone.utc)
    delta = expires_delta or timedelta(minutes=settings.jwt_access_token_expire_minutes)
    exp = now + delta

    payload: dict[str, Any] = {
        "sub": str(user_id),
        "sid": str(session_id),
        "role": role,
        "type": "access",
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_audience,
        "iat": int(now.timestamp()),
        "exp": int(exp.timestamp()),
        "jti": str(uuid.uuid4()),
    }
    encoded = jwt.encode(
        payload,
        settings.jwt_secret_key.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )
    return encoded, int(delta.total_seconds())


def decode_access_token(token: str, settings: Settings) -> dict[str, Any]:
    """Validate signature, expiry, issuer, audience, and claims of an access JWT.

    Raises ``jwt.InvalidTokenError`` if validation fails.
    """
    payload = jwt.decode(
        token,
        settings.jwt_secret_key.get_secret_value(),
        algorithms=[settings.jwt_algorithm],
        issuer=settings.jwt_issuer,
        audience=settings.jwt_audience,
        options={"require": ["sub", "sid", "role", "type", "iss", "aud", "iat", "exp", "jti"]},
    )
    if payload.get("type") != "access":
        raise InvalidTokenError("Invalid token type.")
    return payload
