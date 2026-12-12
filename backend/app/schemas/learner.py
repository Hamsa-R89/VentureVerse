"""Pydantic v2 request and response schemas for learner profiles and account settings."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.security import validate_password_strength


class AuthUserResponse(BaseModel):
    """Public account identity representation (never exposes password_hash)."""

    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID
    email: str
    full_name: str
    role: str
    is_active: bool
    is_verified: bool
    last_login_at: datetime | None
    created_at: datetime
    updated_at: datetime


class LearnerProfileResponse(BaseModel):
    """Learner educational profile and progress summary."""

    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID
    user_id: uuid.UUID
    institution: str | None
    academic_level: str | None
    experience_level: str
    learning_goals: str | None
    preferred_language: str
    total_sessions_completed: int
    highest_score: Decimal | None
    metadata_json: dict[str, Any]
    created_at: datetime
    updated_at: datetime


class LearnerMeResponse(BaseModel):
    """Combined account identity and learner profile payload."""

    model_config = ConfigDict(extra="forbid")

    account: AuthUserResponse
    profile: LearnerProfileResponse


class LearnerProfileUpdateRequest(BaseModel):
    """Editable fields a learner can update on their own profile."""

    model_config = ConfigDict(extra="forbid")

    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    institution: str | None = Field(default=None, max_length=200)
    academic_level: str | None = Field(default=None, max_length=50)
    experience_level: Literal["beginner", "intermediate", "advanced"] | None = None
    learning_goals: str | None = Field(default=None, max_length=2000)
    preferred_language: str | None = Field(default=None, min_length=2, max_length=20)
    metadata_json: dict[str, Any] | None = None

    @field_validator("full_name", "institution", "academic_level", "learning_goals", "preferred_language")
    @classmethod
    def strip_optional_strings(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        if not stripped:
            return None
        return stripped

    @field_validator("full_name")
    @classmethod
    def validate_full_name_if_present(cls, value: str | None) -> str | None:
        if value is not None and len(value) < 2:
            raise ValueError("Full name must be at least 2 characters long.")
        return value


class ChangePasswordRequest(BaseModel):
    """Request body for changing the authenticated learner's password."""

    model_config = ConfigDict(extra="forbid")

    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def check_new_password_strength(cls, value: str) -> str:
        return validate_password_strength(value)
