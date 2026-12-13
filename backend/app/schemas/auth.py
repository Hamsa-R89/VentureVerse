"""Pydantic v2 request and response schemas for authentication endpoints."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.core.security import normalize_email, validate_password_strength
from app.schemas.learner import AuthUserResponse, LearnerProfileResponse


class RegisterRequest(BaseModel):
    """Student registration payload."""

    model_config = ConfigDict(extra="forbid")

    full_name: str = Field(min_length=2, max_length=150)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    role: Literal["learner", "educator"] = "learner"

    @field_validator("full_name")
    @classmethod
    def clean_full_name(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Full name must be at least 2 characters long.")
        return cleaned

    @field_validator("email")
    @classmethod
    def normalize_user_email(cls, value: EmailStr) -> str:
        return normalize_email(str(value))

    @field_validator("password")
    @classmethod
    def check_password_strength(cls, value: str) -> str:
        return validate_password_strength(value)


class LoginRequest(BaseModel):
    """Student login payload."""

    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_user_email(cls, value: EmailStr) -> str:
        return normalize_email(str(value))


class RefreshTokenRequest(BaseModel):
    """Refresh token rotation payload."""

    model_config = ConfigDict(extra="forbid")

    refresh_token: str = Field(min_length=20, max_length=512)


class LogoutRequest(BaseModel):
    """Optional logout payload; current session is always revoked from the Bearer token."""

    model_config = ConfigDict(extra="forbid")

    refresh_token: str | None = Field(default=None, min_length=20, max_length=512)


class TokenResponse(BaseModel):
    """Issued access and refresh tokens."""

    model_config = ConfigDict(extra="forbid")

    access_token: str
    refresh_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int


class RegisterResponse(BaseModel):
    """Response returned upon successful student registration."""

    model_config = ConfigDict(extra="forbid")

    user: AuthUserResponse
    profile: LearnerProfileResponse
    tokens: TokenResponse


class LoginResponse(BaseModel):
    """Response returned upon successful login."""

    model_config = ConfigDict(extra="forbid")

    user: AuthUserResponse
    tokens: TokenResponse


class MessageResponse(BaseModel):
    """Generic confirmation message response."""

    model_config = ConfigDict(extra="forbid")

    message: str
