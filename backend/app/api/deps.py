"""Shared FastAPI dependency injection providers (settings, DB, rate limiter, auth)."""

from __future__ import annotations

from collections.abc import Generator
from dataclasses import dataclass

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.agents import AIProvider, GeminiProvider
from app.core.config import Settings, get_settings
from app.core.exceptions import AuthenticationError
from app.core.rate_limiter import LoginRateLimiter
from app.database.session import DatabaseManager, get_db_manager
from app.models.auth import AuthSession
from app.models.user import User
from app.services import auth_service

_bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class AuthContext:
    """Authenticated learner identity and active AuthSession for the current request."""

    user: User
    session: AuthSession


def get_app_settings(request: Request) -> Settings:
    """Return the Settings instance attached to the FastAPI app (or global default)."""
    settings: Settings | None = getattr(request.app.state, "settings", None)
    return settings if settings is not None else get_settings()


def get_database_manager(request: Request) -> DatabaseManager:
    """Return the DatabaseManager attached to the FastAPI app (or global default)."""
    db_manager: DatabaseManager | None = getattr(request.app.state, "db_manager", None)
    return db_manager if db_manager is not None else get_db_manager()


def get_db_session(request: Request) -> Generator[Session, None, None]:
    """Yield a request-scoped SQLAlchemy database session."""
    db_manager = get_database_manager(request)
    yield from db_manager.get_session()


def get_login_rate_limiter(request: Request) -> LoginRateLimiter:
    """Return the LoginRateLimiter attached to the FastAPI app."""
    limiter: LoginRateLimiter | None = getattr(request.app.state, "login_rate_limiter", None)
    if limiter is None:
        settings = get_app_settings(request)
        limiter = LoginRateLimiter(
            max_attempts=settings.login_rate_limit_attempts,
            window_seconds=settings.login_rate_limit_window_seconds,
        )
        request.app.state.login_rate_limiter = limiter
    return limiter


def get_ai_rate_limiter(request: Request) -> LoginRateLimiter:
    """Return the AI endpoint sliding-window rate limiter attached to the FastAPI app."""
    limiter: LoginRateLimiter | None = getattr(request.app.state, "ai_rate_limiter", None)
    if limiter is None:
        settings = get_app_settings(request)
        limiter = LoginRateLimiter(
            max_attempts=settings.ai_rate_limit_requests,
            window_seconds=settings.ai_rate_limit_window_seconds,
        )
        request.app.state.ai_rate_limiter = limiter
    return limiter


def get_ai_provider(request: Request) -> AIProvider:
    """Return the AIProvider attached to app.state or construct the real GeminiProvider."""
    provider: AIProvider | None = getattr(request.app.state, "ai_provider", None)
    if provider is not None:
        return provider
    return GeminiProvider(get_app_settings(request))


def get_current_auth_context(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    db: Session = Depends(get_db_session),
    settings: Settings = Depends(get_app_settings),
) -> AuthContext:
    """Authenticate Bearer JWT and verify active database AuthSession and User."""
    if credentials is None or credentials.scheme.lower() != "bearer" or not credentials.credentials:
        raise AuthenticationError("Missing or invalid Authorization header.")

    user, auth_session = auth_service.authenticate_access_token(
        db,
        credentials.credentials,
        settings=settings,
    )
    return AuthContext(user=user, session=auth_session)


def get_current_user(auth: AuthContext = Depends(get_current_auth_context)) -> User:
    """Return the authenticated active User for the current request."""
    return auth.user
