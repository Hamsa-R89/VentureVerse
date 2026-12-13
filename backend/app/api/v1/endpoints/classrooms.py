"""Educator & Classroom Management endpoints under /api/v1/classrooms."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db_session, require_role
from app.models.user import User
from app.schemas.classroom import (
    AssignmentSubmissionCreateRequest,
    AssignmentSubmissionResponse,
    ClassroomAnalyticsResponse,
    ClassroomAssignmentCreateRequest,
    ClassroomAssignmentResponse,
    ClassroomCreateRequest,
    ClassroomInviteRequest,
    ClassroomJoinRequest,
    ClassroomMembershipResponse,
    ClassroomResponse,
    MembershipUpdateRequest,
)
from app.services import classroom_service

router = APIRouter(prefix="/classrooms", tags=["Educator & Classrooms"])


@router.post(
    "",
    response_model=ClassroomResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new educator-owned classroom",
)
def create_classroom(
    payload: ClassroomCreateRequest,
    db: Session = Depends(get_db_session),
    educator: User = Depends(require_role("educator", "admin")),
) -> ClassroomResponse:
    return classroom_service.create_classroom(db, educator, payload)


@router.get(
    "",
    response_model=list[ClassroomResponse],
    status_code=status.HTTP_200_OK,
    summary="List classrooms owned by educator or joined by learner",
)
def list_classrooms(
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
) -> list[ClassroomResponse]:
    return classroom_service.list_classrooms(db, current_user)


@router.post(
    "/join",
    response_model=ClassroomMembershipResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Join a classroom using its join code",
)
def join_classroom(
    payload: ClassroomJoinRequest,
    db: Session = Depends(get_db_session),
    student: User = Depends(get_current_user),
) -> ClassroomMembershipResponse:
    return classroom_service.join_classroom_by_code(db, student, payload)


@router.get(
    "/{classroom_id}",
    response_model=ClassroomResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve classroom details (owner, admin, or approved member)",
)
def get_classroom(
    classroom_id: uuid.UUID,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
) -> ClassroomResponse:
    return classroom_service.get_classroom(db, classroom_id, current_user)


@router.post(
    "/{classroom_id}/invitations",
    response_model=ClassroomMembershipResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Invite a registered learner to a classroom by email",
)
def invite_student(
    classroom_id: uuid.UUID,
    payload: ClassroomInviteRequest,
    db: Session = Depends(get_db_session),
    educator: User = Depends(require_role("educator", "admin")),
) -> ClassroomMembershipResponse:
    return classroom_service.invite_student(db, classroom_id, educator, payload)


@router.get(
    "/{classroom_id}/memberships",
    response_model=list[ClassroomMembershipResponse],
    status_code=status.HTTP_200_OK,
    summary="List classroom memberships (educator owner or admin)",
)
def list_memberships(
    classroom_id: uuid.UUID,
    db: Session = Depends(get_db_session),
    educator: User = Depends(require_role("educator", "admin")),
) -> list[ClassroomMembershipResponse]:
    return classroom_service.list_memberships(db, classroom_id, educator)


@router.patch(
    "/{classroom_id}/memberships/{membership_id}",
    response_model=ClassroomMembershipResponse,
    status_code=status.HTTP_200_OK,
    summary="Approve or revoke a student's classroom membership",
)
def update_membership(
    classroom_id: uuid.UUID,
    membership_id: uuid.UUID,
    payload: MembershipUpdateRequest,
    db: Session = Depends(get_db_session),
    educator: User = Depends(require_role("educator", "admin")),
) -> ClassroomMembershipResponse:
    return classroom_service.update_membership_status(db, classroom_id, membership_id, educator, payload)


@router.post(
    "/{classroom_id}/assignments",
    response_model=ClassroomAssignmentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a scenario/mission assignment for a classroom",
)
def create_assignment(
    classroom_id: uuid.UUID,
    payload: ClassroomAssignmentCreateRequest,
    db: Session = Depends(get_db_session),
    educator: User = Depends(require_role("educator", "admin")),
) -> ClassroomAssignmentResponse:
    return classroom_service.create_assignment(db, classroom_id, educator, payload)


@router.get(
    "/{classroom_id}/assignments",
    response_model=list[ClassroomAssignmentResponse],
    status_code=status.HTTP_200_OK,
    summary="List assignments for a classroom",
)
def list_assignments(
    classroom_id: uuid.UUID,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
) -> list[ClassroomAssignmentResponse]:
    return classroom_service.list_assignments(db, classroom_id, current_user)


@router.post(
    "/{classroom_id}/assignments/{assignment_id}/submissions",
    response_model=AssignmentSubmissionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit student work for a published classroom assignment",
)
def submit_assignment(
    classroom_id: uuid.UUID,
    assignment_id: uuid.UUID,
    payload: AssignmentSubmissionCreateRequest,
    db: Session = Depends(get_db_session),
    student: User = Depends(get_current_user),
) -> AssignmentSubmissionResponse:
    return classroom_service.submit_assignment(db, classroom_id, assignment_id, student, payload)


@router.get(
    "/{classroom_id}/assignments/{assignment_id}/submissions",
    response_model=list[AssignmentSubmissionResponse],
    status_code=status.HTTP_200_OK,
    summary="List student submissions for an assignment (educator owner sees all; student sees own)",
)
def list_assignment_submissions(
    classroom_id: uuid.UUID,
    assignment_id: uuid.UUID,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
) -> list[AssignmentSubmissionResponse]:
    return classroom_service.list_assignment_submissions(db, classroom_id, assignment_id, current_user)


@router.get(
    "/{classroom_id}/analytics",
    response_model=ClassroomAnalyticsResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve real database-backed learning analytics for a classroom",
)
def get_classroom_analytics(
    classroom_id: uuid.UUID,
    days: int = Query(default=30, ge=1, le=365),
    db: Session = Depends(get_db_session),
    educator: User = Depends(require_role("educator", "admin")),
) -> ClassroomAnalyticsResponse:
    return classroom_service.get_classroom_analytics(db, classroom_id, educator, days=days)
