"""Pydantic v2 schemas for educator classrooms, memberships, assignments, analytics, and admin."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class ClassroomCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=2, max_length=150)
    description: str | None = Field(default=None, max_length=2000)
    institution: str | None = Field(default=None, max_length=200)
    scenario_slug: str = Field(default="quickbite-bengaluru", min_length=2, max_length=100)


class ClassroomResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID
    educator_id: uuid.UUID
    scenario_id: uuid.UUID
    scenario_slug: str | None = None
    name: str
    description: str | None
    institution: str | None
    join_code: str
    is_active: bool
    member_count: int = 0
    assignment_count: int = 0
    my_membership_status: str | None = None
    created_at: datetime
    updated_at: datetime


class ClassroomInviteRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    student_email: EmailStr


class ClassroomJoinRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    join_code: str = Field(min_length=4, max_length=24)


class MembershipUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["approved", "revoked"]


class ClassroomMembershipResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID
    classroom_id: uuid.UUID
    student_id: uuid.UUID
    student_name: str
    student_email: str
    status: str
    joined_at: datetime | None
    revoked_at: datetime | None
    created_at: datetime


class ClassroomAssignmentCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=3, max_length=200)
    instructions: str | None = Field(default=None, max_length=3000)
    mission_code: str | None = Field(default=None, max_length=60)
    due_at: datetime | None = None
    is_published: bool = True


class ClassroomAssignmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID
    classroom_id: uuid.UUID
    scenario_id: uuid.UUID
    mission_id: uuid.UUID | None
    mission_code: str | None = None
    title: str
    instructions: str | None
    due_at: datetime | None
    is_published: bool
    submissions_count: int = 0
    my_submission_status: str | None = None
    created_at: datetime


class AssignmentSubmissionCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    submission_notes: str = Field(min_length=10, max_length=4000)
    game_session_id: uuid.UUID | None = None


class AssignmentSubmissionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID
    assignment_id: uuid.UUID
    classroom_id: uuid.UUID
    student_id: uuid.UUID
    student_name: str
    student_email: str
    game_session_id: uuid.UUID | None
    submission_notes: str
    status: str
    submitted_at: datetime
    created_at: datetime


class StudentProgressRow(BaseModel):
    model_config = ConfigDict(extra="forbid")

    student_id: uuid.UUID
    student_name: str
    student_email: str
    sessions_count: int
    completed_sessions: int
    missions_completed: int
    decisions_count: int
    assignments_submitted: int = 0
    latest_cash_balance: Decimal | None
    average_rubric_score: Decimal | None
    last_activity_at: datetime | None


class ClassroomAnalyticsResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    classroom_id: uuid.UUID
    classroom_name: str
    days_window: int
    approved_students: int
    pending_students: int
    total_sessions: int
    completed_sessions: int
    total_decisions: int
    total_missions_completed: int
    total_submissions: int = 0
    average_rubric_score: Decimal | None
    average_cash_balance: Decimal | None
    assignments_count: int
    students: list[StudentProgressRow]


class AdminUserSummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID
    email: str
    full_name: str
    role: str
    is_active: bool
    created_at: datetime
    last_login_at: datetime | None


class AdminUserRoleUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: Literal["learner", "educator", "admin"]
    is_active: bool | None = None


class AdminAuditLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID
    actor_user_id: uuid.UUID | None
    action: str
    target_type: str
    target_id: str | None
    details_json: dict[str, Any]
    created_at: datetime


class AdminPlatformOverviewResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    total_users: int
    learners_count: int
    educators_count: int
    admins_count: int
    total_classrooms: int
    total_game_sessions: int
    total_decisions: int
    total_ai_interactions: int
    total_ai_tokens_used: int
