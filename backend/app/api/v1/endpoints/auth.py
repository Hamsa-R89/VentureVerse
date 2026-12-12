"""Authentication endpoints under /api/v1/auth."""

from __future__ import annotations

from fastapi import APIRouter, Body, Depends, Request, status
from sqlalchemy.orm import Session

from app.api.deps import (
    AuthContext,
    get_app_settings,
    get_current_auth_context,
    get_current_user,
    get_db_session,
    get_login_rate_limiter,
)
from app.core.config import Settings
from app.core.rate_limiter import LoginRateLimiter
from app.models.user import User
from app.schemas.auth import (
    LoginRequest,
    LoginResponse,
    LogoutRequest,
    MessageResponse,
    RefreshTokenRequest,
    RegisterRequest,
    RegisterResponse,
    TokenResponse,
)
from app.schemas.learner import AuthUserResponse
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _client_metadata(request: Request) -> tuple[str | None, str | None]:
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")
    return ip_address, user_agent


@router.post(
    "/register",
    response_model=RegisterResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new student account",
)
def register(
    payload: RegisterRequest,
    request: Request,
    db: Session = Depends(get_db_session),
    settings: Settings = Depends(get_app_settings),
) -> RegisterResponse:
    """Create a user account, learner profile, and initial authenticated session."""
    ip_address, user_agent = _client_metadata(request)
    return auth_service.register_student(
        db,
        payload,
        settings=settings,
        ip_address=ip_address,
        user_agent=user_agent,
    )


@router.post(
    "/login",
    response_model=LoginResponse,
    status_code=status.HTTP_200_OK,
    summary="Authenticate student and issue tokens",
)
def login(
    payload: LoginRequest,
    request: Request,
    db: Session = Depends(get_db_session),
    settings: Settings = Depends(get_app_settings),
    rate_limiter: LoginRateLimiter = Depends(get_login_rate_limiter),
) -> LoginResponse:
    """Verify student credentials and return signed JWT access + refresh tokens."""
    ip_address, user_agent = _client_metadata(request)
    return auth_service.login_student(
        db,
        payload,
        settings=settings,
        rate_limiter=rate_limiter,
        ip_address=ip_address,
        user_agent=user_agent,
    )


@router.get(
    "/me",
    response_model=AuthUserResponse,
    status_code=status.HTTP_200_OK,
    summary="Get authenticated account identity",
)
def get_me(current_user: User = Depends(get_current_user)) -> AuthUserResponse:
    """Return the authenticated user's account details."""
    return AuthUserResponse.model_validate(current_user)


@router.post(
    "/refresh",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Rotate refresh token and issue a new access token",
)
def refresh_tokens(
    payload: RefreshTokenRequest,
    request: Request,
    db: Session = Depends(get_db_session),
    settings: Settings = Depends(get_app_settings),
) -> TokenResponse:
    """Rotate refresh token securely; revokes the entire token family if reuse is detected."""
    ip_address, user_agent = _client_metadata(request)
    return auth_service.refresh_session(
        db,
        payload.refresh_token,
        settings=settings,
        ip_address=ip_address,
        user_agent=user_agent,
    )


@router.post(
    "/logout",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Log out and revoke active authentication session",
)
def logout(
    payload: LogoutRequest | None = Body(default=None),
    auth: AuthContext = Depends(get_current_auth_context),
    db: Session = Depends(get_db_session),
) -> MessageResponse:
    """Revoke the current authentication session (invalidating its access and refresh tokens)."""
    auth_service.logout_session(
        db,
        current_session=auth.session,
        raw_refresh_token=payload.refresh_token if payload else None,
    )
    return MessageResponse(message="Logged out successfully.")
