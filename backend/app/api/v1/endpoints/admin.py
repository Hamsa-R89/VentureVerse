"""Role-based Administration & Audit Log endpoints under /api/v1/admin."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_db_session, require_role
from app.models.user import User
from app.schemas.classroom import (
    AdminAuditLogResponse,
    AdminPlatformOverviewResponse,
    AdminUserRoleUpdateRequest,
    AdminUserSummaryResponse,
)
from app.services import classroom_service

router = APIRouter(prefix="/admin", tags=["Administration"])


@router.get(
    "/overview",
    response_model=AdminPlatformOverviewResponse,
    status_code=status.HTTP_200_OK,
    summary="Platform usage, user role counts, and AI consumption overview (admin only)",
)
def get_platform_overview(
    db: Session = Depends(get_db_session),
    _admin: User = Depends(require_role("admin")),
) -> AdminPlatformOverviewResponse:
    return classroom_service.get_admin_platform_overview(db)


@router.get(
    "/users",
    response_model=list[AdminUserSummaryResponse],
    status_code=status.HTTP_200_OK,
    summary="List platform users without sensitive credentials (admin only)",
)
def list_users(
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db_session),
    _admin: User = Depends(require_role("admin")),
) -> list[AdminUserSummaryResponse]:
    return classroom_service.list_admin_users(db, limit=limit)


@router.patch(
    "/users/{user_id}/role",
    response_model=AdminUserSummaryResponse,
    status_code=status.HTTP_200_OK,
    summary="Update a user's role or active status with immutable audit logging (admin only)",
)
def update_user_role(
    user_id: uuid.UUID,
    payload: AdminUserRoleUpdateRequest,
    db: Session = Depends(get_db_session),
    admin: User = Depends(require_role("admin")),
) -> AdminUserSummaryResponse:
    return classroom_service.update_user_role(db, actor=admin, target_user_id=user_id, payload=payload)


@router.get(
    "/audit-logs",
    response_model=list[AdminAuditLogResponse],
    status_code=status.HTTP_200_OK,
    summary="Retrieve immutable privileged action audit logs (admin only)",
)
def list_audit_logs(
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db_session),
    _admin: User = Depends(require_role("admin")),
) -> list[AdminAuditLogResponse]:
    return classroom_service.list_audit_logs(db, limit=limit)
