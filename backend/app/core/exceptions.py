"""Centralized application exceptions and FastAPI error handlers."""

from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from app.core.logging import get_request_id

logger = logging.getLogger(__name__)


class AppException(Exception):
    """Base application exception with structured HTTP error metadata."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR,
        code: str = "application_error",
        details: Any | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code
        self.details = details


class DatabaseConnectionError(AppException):
    """Raised when the application cannot establish or use a database connection."""

    def __init__(
        self,
        message: str = "Database service is currently unavailable.",
        details: Any | None = None,
    ) -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            code="database_unavailable",
            details=details,
        )


class AuthenticationError(AppException):
    """Raised when authentication credentials or tokens are missing, invalid, or revoked."""

    def __init__(self, message: str = "Authentication required.") -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="authentication_error",
        )


class AuthorizationError(AppException):
    """Raised when an authenticated user is not permitted to perform an action."""

    def __init__(self, message: str = "You do not have permission to perform this action.") -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_403_FORBIDDEN,
            code="authorization_error",
        )


class ConflictError(AppException):
    """Raised when a resource conflicts with existing state (e.g., duplicate email)."""

    def __init__(self, message: str = "Resource already exists.") -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_409_CONFLICT,
            code="conflict_error",
        )


class NotFoundError(AppException):
    """Raised when a requested resource does not exist."""

    def __init__(self, message: str = "Requested resource was not found.") -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_404_NOT_FOUND,
            code="not_found",
        )


class BadRequestError(AppException):
    """Raised when a domain or simulation rule rejects a client request."""

    def __init__(
        self,
        message: str = "Invalid business request.",
        *,
        code: str = "bad_request",
        details: Any | None = None,
    ) -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_400_BAD_REQUEST,
            code=code,
            details=details,
        )


class InsufficientFundsError(BadRequestError):
    """Raised when a decision exceeds available cash or would result in negative cash."""

    def __init__(self, message: str, *, details: Any | None = None) -> None:
        super().__init__(
            message=message,
            code="insufficient_funds",
            details=details,
        )


class AIProviderUnavailableError(AppException):
    """Raised when the Gemini AI provider is unconfigured, unreachable, or times out."""

    def __init__(self, message: str = "AI service is currently unavailable.", *, details: Any | None = None) -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            code="ai_provider_unavailable",
            details=details,
        )


class AIProviderRateLimitError(AppException):
    """Raised when the upstream Gemini API rate-limits requests."""

    def __init__(self, message: str = "AI provider rate limit exceeded. Please try again shortly.") -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            code="ai_provider_rate_limited",
        )


class AIProviderResponseError(AppException):
    """Raised when the upstream Gemini API returns an invalid or unparseable structured response."""

    def __init__(
        self,
        message: str = "AI provider returned an invalid response.",
        *,
        details: Any | None = None,
    ) -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_502_BAD_GATEWAY,
            code="ai_provider_invalid_response",
            details=details,
        )


class RateLimitExceededError(AppException):
    """Raised when a client exceeds an endpoint rate limit."""

    def __init__(
        self,
        message: str = "Too many attempts. Please try again later.",
        *,
        retry_after: int = 60,
    ) -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            code="rate_limit_exceeded",
        )
        self.retry_after = retry_after


class RateLimiterUnavailableError(AppException):
    """Raised when distributed Redis rate limiting is required and unreachable (fail-closed)."""

    def __init__(
        self,
        message: str = "Authentication rate-limiting service is temporarily unavailable.",
    ) -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            code="rate_limiter_unavailable",
        )


class AIBudgetExceededError(AppException):
    """Raised when per-user or global daily Gemini AI token/request budget is exhausted."""

    def __init__(
        self,
        message: str = "Daily AI usage budget has been reached. Please try again tomorrow.",
        *,
        details: Any | None = None,
    ) -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            code="ai_budget_exceeded",
            details=details,
        )


def _error_payload(code: str, message: str, details: Any | None = None) -> dict[str, Any]:
    body: dict[str, Any] = {"error": {"code": code, "message": message}}
    if details is not None:
        body["error"]["details"] = details
    return body


def register_exception_handlers(app: FastAPI) -> None:
    """Attach centralized exception handlers to the FastAPI instance."""

    @app.exception_handler(AppException)
    async def handle_app_exception(request: Request, exc: AppException) -> JSONResponse:
        request.state.error_category = exc.code
        logger.warning("Application exception [%s]: %s", exc.code, exc.message)
        headers: dict[str, str] = {"X-Request-ID": get_request_id()}
        if isinstance(exc, AuthenticationError):
            headers["WWW-Authenticate"] = "Bearer"
        elif isinstance(exc, RateLimitExceededError):
            headers["Retry-After"] = str(exc.retry_after)
        return JSONResponse(
            status_code=exc.status_code,
            content=_error_payload(exc.code, exc.message, exc.details),
            headers=headers,
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        request.state.error_category = "validation_error"
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content=_error_payload(
                code="validation_error",
                message="Request validation failed.",
                details=jsonable_encoder(exc.errors()),
            ),
            headers={"X-Request-ID": get_request_id()},
        )

    @app.exception_handler(SQLAlchemyError)
    async def handle_sqlalchemy_error(request: Request, exc: SQLAlchemyError) -> JSONResponse:
        request.state.error_category = "database_error"
        orig = getattr(exc, "orig", None)
        sqlstate = getattr(orig, "sqlstate", None) or getattr(orig, "pgcode", None)
        logger.error(
            "Database operation failed: %s (sqlstate=%s)",
            exc.__class__.__name__,
            sqlstate or "unknown",
        )
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=_error_payload(
                code="database_error",
                message="A database error occurred while processing the request.",
            ),
            headers={"X-Request-ID": get_request_id()},
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        request.state.error_category = "internal_server_error"
        logger.exception("Unhandled server exception: %s", exc.__class__.__name__)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=_error_payload(
                code="internal_server_error",
                message="An unexpected internal server error occurred.",
            ),
            headers={"X-Request-ID": get_request_id()},
        )
