"""Authentication endpoints under /api/v1/auth with HttpOnly refresh cookies and CSRF protection."""

from __future__ import annotations

import hmac
import secrets

from fastapi import APIRouter, Body, Depends, Request, Response, status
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
from app.core.exceptions import AuthenticationError, AuthorizationError
from app.core.rate_limiter import RateLimiter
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


def _set_auth_cookies(response: Response, refresh_token: str, settings: Settings) -> str:
    """Attach HttpOnly refresh cookie and double-submit CSRF token cookie."""
    max_age = settings.jwt_refresh_token_expire_days * 86400
    secure = settings.effective_cookie_secure
    csrf_token = secrets.token_urlsafe(32)

    response.set_cookie(
        key=settings.auth_refresh_cookie_name,
        value=refresh_token,
        httponly=True,
        secure=secure,
        samesite=settings.auth_cookie_samesite,
        domain=settings.auth_cookie_domain,
        path=settings.auth_cookie_path,
        max_age=max_age,
    )
    response.set_cookie(
        key=settings.auth_csrf_cookie_name,
        value=csrf_token,
        httponly=False,
        secure=secure,
        samesite=settings.auth_cookie_samesite,
        domain=settings.auth_cookie_domain,
        path="/",
        max_age=max_age,
    )
    return csrf_token


def _clear_auth_cookies(response: Response, settings: Settings) -> None:
    """Clear HttpOnly refresh cookie and CSRF token cookie on logout."""
    response.delete_cookie(
        key=settings.auth_refresh_cookie_name,
        domain=settings.auth_cookie_domain,
        path=settings.auth_cookie_path,
    )
    response.delete_cookie(
        key=settings.auth_csrf_cookie_name,
        domain=settings.auth_cookie_domain,
        path="/",
    )


def _verify_csrf_double_submit(request: Request, settings: Settings) -> None:
    """Enforce double-submit CSRF validation when authenticating via HttpOnly cookie."""
    cookie_csrf = request.cookies.get(settings.auth_csrf_cookie_name)
    header_csrf = request.headers.get(settings.auth_csrf_header_name)
    if not cookie_csrf or not header_csrf or not hmac.compare_digest(cookie_csrf, header_csrf):
        raise AuthorizationError("Invalid or missing CSRF token.")


@router.post(
    "/register",
    response_model=RegisterResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new student account",
)
def register(
    payload: RegisterRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db_session),
    settings: Settings = Depends(get_app_settings),
) -> RegisterResponse:
    """Create a user account, learner profile, and initial authenticated session."""
    ip_address, user_agent = _client_metadata(request)
    result = auth_service.register_student(
        db,
        payload,
        settings=settings,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    _set_auth_cookies(response, result.tokens.refresh_token, settings)
    return result


@router.post(
    "/login",
    response_model=LoginResponse,
    status_code=status.HTTP_200_OK,
    summary="Authenticate student and issue tokens",
)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db_session),
    settings: Settings = Depends(get_app_settings),
    rate_limiter: RateLimiter = Depends(get_login_rate_limiter),
) -> LoginResponse:
    """Verify student credentials, set HttpOnly refresh cookie + CSRF cookie, and return access JWT."""
    ip_address, user_agent = _client_metadata(request)
    result = auth_service.login_student(
        db,
        payload,
        settings=settings,
        rate_limiter=rate_limiter,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    _set_auth_cookies(response, result.tokens.refresh_token, settings)
    return result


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
    summary="Rotate refresh token (HttpOnly cookie + CSRF or body) and issue a new access token",
)
def refresh_tokens(
    request: Request,
    response: Response,
    payload: RefreshTokenRequest | None = Body(default=None),
    db: Session = Depends(get_db_session),
    settings: Settings = Depends(get_app_settings),
) -> TokenResponse:
    """Rotate refresh token securely; revokes the entire token family if reuse is detected."""
    raw_refresh: str | None = payload.refresh_token if payload is not None else None
    if raw_refresh is None:
        raw_refresh = request.cookies.get(settings.auth_refresh_cookie_name)
        if not raw_refresh:
            raise AuthenticationError("Missing refresh token.")
        _verify_csrf_double_submit(request, settings)

    ip_address, user_agent = _client_metadata(request)
    rotated = auth_service.refresh_session(
        db,
        raw_refresh,
        settings=settings,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    _set_auth_cookies(response, rotated.refresh_token, settings)
    return rotated


@router.post(
    "/logout",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Log out, revoke active session, and clear auth cookies",
)
def logout(
    request: Request,
    response: Response,
    payload: LogoutRequest | None = Body(default=None),
    auth: AuthContext = Depends(get_current_auth_context),
    db: Session = Depends(get_db_session),
    settings: Settings = Depends(get_app_settings),
) -> MessageResponse:
    """Revoke the current authentication session and clear HttpOnly refresh + CSRF cookies."""
    raw_refresh = (
        payload.refresh_token
        if payload and payload.refresh_token
        else request.cookies.get(settings.auth_refresh_cookie_name)
    )
    auth_service.logout_session(
        db,
        current_session=auth.session,
        raw_refresh_token=raw_refresh,
    )
    _clear_auth_cookies(response, settings)
    return MessageResponse(message="Logged out successfully.")
