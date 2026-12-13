"""Educator classroom management, enrollment lifecycle, learning analytics, and admin governance."""

from __future__ import annotations

import secrets
import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import AuthorizationError, BadRequestError, ConflictError, NotFoundError
from app.core.security import normalize_email
from app.models.classroom import (
    AdminAuditLog,
    AssignmentSubmission,
    Classroom,
    ClassroomAssignment,
    ClassroomMembership,
)
from app.models.crisis import StudentDecision
from app.models.learning import AgentInteraction, LearningEvaluation, SessionMissionProgress
from app.models.scenario import Mission, Scenario
from app.models.session import BusinessState, GameSession
from app.models.user import User
from app.schemas.classroom import (
    AdminAuditLogResponse,
    AdminPlatformOverviewResponse,
    AdminUserRoleUpdateRequest,
    AdminUserSummaryResponse,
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
    StudentProgressRow,
)


def _record_audit(
    db: Session,
    *,
    actor_user_id: uuid.UUID | None,
    action: str,
    target_type: str,
    target_id: str | None = None,
    details: dict[str, Any] | None = None,
) -> None:
    db.add(
        AdminAuditLog(
            actor_user_id=actor_user_id,
            action=action,
            target_type=target_type,
            target_id=target_id,
            details_json=details or {},
        )
    )


def _generate_join_code(db: Session) -> str:
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    for _ in range(10):
        code = "VV-" + "".join(secrets.choice(alphabet) for _ in range(6))
        exists = db.scalar(select(Classroom.id).where(Classroom.join_code == code))
        if exists is None:
            return code
    raise ConflictError("Unable to allocate a unique classroom join code. Please retry.")


def _get_owned_classroom(db: Session, classroom_id: uuid.UUID, actor: User) -> Classroom:
    classroom = db.get(Classroom, classroom_id)
    if classroom is None:
        raise NotFoundError("Classroom not found.")
    if actor.role != "admin" and classroom.educator_id != actor.id:
        raise AuthorizationError("You do not have permission to manage this classroom.")
    return classroom


def _serialize_classroom(
    db: Session,
    classroom: Classroom,
    *,
    my_membership_status: str | None = None,
) -> ClassroomResponse:
    scenario = db.get(Scenario, classroom.scenario_id)
    member_count = int(
        db.scalar(
            select(func.count(ClassroomMembership.id)).where(
                ClassroomMembership.classroom_id == classroom.id,
                ClassroomMembership.status == "approved",
            )
        )
        or 0
    )
    assignment_count = int(
        db.scalar(
            select(func.count(ClassroomAssignment.id)).where(
                ClassroomAssignment.classroom_id == classroom.id,
            )
        )
        or 0
    )
    return ClassroomResponse(
        id=classroom.id,
        educator_id=classroom.educator_id,
        scenario_id=classroom.scenario_id,
        scenario_slug=scenario.slug if scenario is not None else None,
        name=classroom.name,
        description=classroom.description,
        institution=classroom.institution,
        join_code=classroom.join_code,
        is_active=classroom.is_active,
        member_count=member_count,
        assignment_count=assignment_count,
        my_membership_status=my_membership_status,
        created_at=classroom.created_at,
        updated_at=classroom.updated_at,
    )


def create_classroom(
    db: Session,
    educator: User,
    payload: ClassroomCreateRequest,
) -> ClassroomResponse:
    scenario = db.scalar(select(Scenario).where(Scenario.slug == payload.scenario_slug))
    if scenario is None:
        raise NotFoundError(f"Scenario '{payload.scenario_slug}' not found.")

    classroom = Classroom(
        educator_id=educator.id,
        scenario_id=scenario.id,
        name=payload.name.strip(),
        description=payload.description.strip() if payload.description else None,
        institution=payload.institution.strip() if payload.institution else None,
        join_code=_generate_join_code(db),
        is_active=True,
    )
    db.add(classroom)
    db.flush()
    _record_audit(
        db,
        actor_user_id=educator.id,
        action="classroom.create",
        target_type="classroom",
        target_id=str(classroom.id),
        details={"name": classroom.name, "scenario_slug": scenario.slug},
    )
    db.commit()
    db.refresh(classroom)
    return _serialize_classroom(db, classroom)


def list_classrooms(db: Session, user: User) -> list[ClassroomResponse]:
    if user.role == "admin":
        rows = db.scalars(select(Classroom).order_by(Classroom.created_at.desc())).all()
        return [_serialize_classroom(db, row) for row in rows]
    if user.role == "educator":
        rows = db.scalars(
            select(Classroom)
            .where(Classroom.educator_id == user.id)
            .order_by(Classroom.created_at.desc())
        ).all()
        return [_serialize_classroom(db, row) for row in rows]

    joined_rows = db.execute(
        select(Classroom, ClassroomMembership.status)
        .join(ClassroomMembership, ClassroomMembership.classroom_id == Classroom.id)
        .where(
            ClassroomMembership.student_id == user.id,
            ClassroomMembership.status.in_(("invited", "pending", "approved")),
        )
        .order_by(Classroom.created_at.desc())
    ).all()
    return [_serialize_classroom(db, row, my_membership_status=status) for row, status in joined_rows]


def get_classroom(db: Session, classroom_id: uuid.UUID, user: User) -> ClassroomResponse:
    classroom = db.get(Classroom, classroom_id)
    if classroom is None:
        raise NotFoundError("Classroom not found.")
    if user.role == "admin" or classroom.educator_id == user.id:
        return _serialize_classroom(db, classroom)

    membership = db.scalar(
        select(ClassroomMembership).where(
            ClassroomMembership.classroom_id == classroom.id,
            ClassroomMembership.student_id == user.id,
            ClassroomMembership.status == "approved",
        )
    )
    if membership is None:
        raise AuthorizationError("You do not have access to this classroom.")
    return _serialize_classroom(db, classroom)


def invite_student(
    db: Session,
    classroom_id: uuid.UUID,
    educator: User,
    payload: ClassroomInviteRequest,
) -> ClassroomMembershipResponse:
    classroom = _get_owned_classroom(db, classroom_id, educator)
    email = normalize_email(str(payload.student_email))
    student = db.scalar(select(User).where(User.email == email))
    if student is None:
        raise NotFoundError("No registered learner found with that email address.")
    if student.id == classroom.educator_id:
        raise BadRequestError("Classroom owner cannot be invited as a student.")

    existing = db.scalar(
        select(ClassroomMembership).where(
            ClassroomMembership.classroom_id == classroom.id,
            ClassroomMembership.student_id == student.id,
        )
    )
    if existing is not None:
        if existing.status == "revoked":
            existing.status = "invited"
            existing.revoked_at = None
            existing.invited_by_id = educator.id
        else:
            raise ConflictError("Student already has an active or pending membership in this classroom.")
        membership = existing
    else:
        membership = ClassroomMembership(
            classroom_id=classroom.id,
            student_id=student.id,
            status="invited",
            invited_by_id=educator.id,
        )
        db.add(membership)
        db.flush()

    _record_audit(
        db,
        actor_user_id=educator.id,
        action="classroom.invite_student",
        target_type="classroom_membership",
        target_id=str(membership.id),
        details={"classroom_id": str(classroom.id), "student_id": str(student.id)},
    )
    db.commit()
    db.refresh(membership)
    return ClassroomMembershipResponse(
        id=membership.id,
        classroom_id=membership.classroom_id,
        student_id=student.id,
        student_name=student.full_name,
        student_email=student.email,
        status=membership.status,
        joined_at=membership.joined_at,
        revoked_at=membership.revoked_at,
        created_at=membership.created_at,
    )


def join_classroom_by_code(
    db: Session,
    student: User,
    payload: ClassroomJoinRequest,
) -> ClassroomMembershipResponse:
    code = payload.join_code.strip().upper()
    classroom = db.scalar(select(Classroom).where(Classroom.join_code == code, Classroom.is_active.is_(True)))
    if classroom is None:
        raise NotFoundError("Invalid or inactive classroom join code.")
    if classroom.educator_id == student.id:
        raise BadRequestError("You own this classroom and cannot join it as a student.")

    now = datetime.now(timezone.utc)
    existing = db.scalar(
        select(ClassroomMembership).where(
            ClassroomMembership.classroom_id == classroom.id,
            ClassroomMembership.student_id == student.id,
        )
    )
    if existing is not None:
        if existing.status == "revoked":
            raise AuthorizationError("Your membership in this classroom was revoked by the educator.")
        if existing.status == "invited":
            existing.status = "approved"
            existing.joined_at = now
        membership = existing
    else:
        membership = ClassroomMembership(
            classroom_id=classroom.id,
            student_id=student.id,
            status="pending",
            joined_at=None,
        )
        db.add(membership)
        db.flush()

    db.commit()
    db.refresh(membership)
    return ClassroomMembershipResponse(
        id=membership.id,
        classroom_id=membership.classroom_id,
        student_id=student.id,
        student_name=student.full_name,
        student_email=student.email,
        status=membership.status,
        joined_at=membership.joined_at,
        revoked_at=membership.revoked_at,
        created_at=membership.created_at,
    )


def list_memberships(
    db: Session,
    classroom_id: uuid.UUID,
    educator: User,
) -> list[ClassroomMembershipResponse]:
    classroom = _get_owned_classroom(db, classroom_id, educator)
    rows = db.execute(
        select(ClassroomMembership, User)
        .join(User, User.id == ClassroomMembership.student_id)
        .where(ClassroomMembership.classroom_id == classroom.id)
        .order_by(ClassroomMembership.created_at.desc())
    ).all()
    return [
        ClassroomMembershipResponse(
            id=m.id,
            classroom_id=m.classroom_id,
            student_id=u.id,
            student_name=u.full_name,
            student_email=u.email,
            status=m.status,
            joined_at=m.joined_at,
            revoked_at=m.revoked_at,
            created_at=m.created_at,
        )
        for m, u in rows
    ]


def update_membership_status(
    db: Session,
    classroom_id: uuid.UUID,
    membership_id: uuid.UUID,
    educator: User,
    payload: MembershipUpdateRequest,
) -> ClassroomMembershipResponse:
    classroom = _get_owned_classroom(db, classroom_id, educator)
    membership = db.get(ClassroomMembership, membership_id)
    if membership is None or membership.classroom_id != classroom.id:
        raise NotFoundError("Classroom membership not found.")
    if membership.status == payload.status:
        raise ConflictError(f"Student membership is already '{payload.status}'.")

    now = datetime.now(timezone.utc)
    membership.status = payload.status
    if payload.status == "approved":
        membership.joined_at = membership.joined_at or now
        membership.revoked_at = None
    elif payload.status == "revoked":
        membership.revoked_at = now

    _record_audit(
        db,
        actor_user_id=educator.id,
        action=f"classroom.membership_{payload.status}",
        target_type="classroom_membership",
        target_id=str(membership.id),
        details={"classroom_id": str(classroom.id), "student_id": str(membership.student_id)},
    )
    db.commit()
    db.refresh(membership)
    student = db.get(User, membership.student_id)
    assert student is not None
    return ClassroomMembershipResponse(
        id=membership.id,
        classroom_id=membership.classroom_id,
        student_id=student.id,
        student_name=student.full_name,
        student_email=student.email,
        status=membership.status,
        joined_at=membership.joined_at,
        revoked_at=membership.revoked_at,
        created_at=membership.created_at,
    )


def create_assignment(
    db: Session,
    classroom_id: uuid.UUID,
    educator: User,
    payload: ClassroomAssignmentCreateRequest,
) -> ClassroomAssignmentResponse:
    classroom = _get_owned_classroom(db, classroom_id, educator)
    mission: Mission | None = None
    if payload.mission_code:
        mission = db.scalar(
            select(Mission).where(
                Mission.scenario_id == classroom.scenario_id,
                Mission.code == payload.mission_code.strip(),
            )
        )
        if mission is None:
            raise NotFoundError(f"Mission '{payload.mission_code}' not found for this classroom's scenario.")

    assignment = ClassroomAssignment(
        classroom_id=classroom.id,
        scenario_id=classroom.scenario_id,
        mission_id=mission.id if mission is not None else None,
        title=payload.title.strip(),
        instructions=payload.instructions.strip() if payload.instructions else None,
        due_at=payload.due_at,
        is_published=payload.is_published,
        created_by_id=educator.id,
    )
    db.add(assignment)
    db.flush()
    _record_audit(
        db,
        actor_user_id=educator.id,
        action="classroom.create_assignment",
        target_type="classroom_assignment",
        target_id=str(assignment.id),
        details={"classroom_id": str(classroom.id), "title": assignment.title},
    )
    db.commit()
    db.refresh(assignment)
    return ClassroomAssignmentResponse(
        id=assignment.id,
        classroom_id=assignment.classroom_id,
        scenario_id=assignment.scenario_id,
        mission_id=assignment.mission_id,
        mission_code=mission.code if mission is not None else None,
        title=assignment.title,
        instructions=assignment.instructions,
        due_at=assignment.due_at,
        is_published=assignment.is_published,
        created_at=assignment.created_at,
    )


def list_assignments(
    db: Session,
    classroom_id: uuid.UUID,
    user: User,
) -> list[ClassroomAssignmentResponse]:
    classroom = db.get(Classroom, classroom_id)
    if classroom is None:
        raise NotFoundError("Classroom not found.")

    is_owner_or_admin = user.role == "admin" or classroom.educator_id == user.id
    if not is_owner_or_admin:
        membership = db.scalar(
            select(ClassroomMembership).where(
                ClassroomMembership.classroom_id == classroom.id,
                ClassroomMembership.student_id == user.id,
                ClassroomMembership.status == "approved",
            )
        )
        if membership is None:
            raise AuthorizationError("Only approved classroom members can view assignments.")

    stmt = (
        select(ClassroomAssignment, Mission)
        .outerjoin(Mission, Mission.id == ClassroomAssignment.mission_id)
        .where(ClassroomAssignment.classroom_id == classroom.id)
        .order_by(ClassroomAssignment.created_at.desc())
    )
    if not is_owner_or_admin:
        stmt = stmt.where(ClassroomAssignment.is_published.is_(True))

    rows = db.execute(stmt).all()
    results: list[ClassroomAssignmentResponse] = []
    for a, m in rows:
        sub_count = int(
            db.scalar(
                select(func.count(AssignmentSubmission.id)).where(
                    AssignmentSubmission.assignment_id == a.id
                )
            )
            or 0
        )
        my_sub_status: str | None = None
        if not is_owner_or_admin:
            my_sub = db.scalar(
                select(AssignmentSubmission).where(
                    AssignmentSubmission.assignment_id == a.id,
                    AssignmentSubmission.student_id == user.id,
                )
            )
            my_sub_status = my_sub.status if my_sub is not None else None
        results.append(
            ClassroomAssignmentResponse(
                id=a.id,
                classroom_id=a.classroom_id,
                scenario_id=a.scenario_id,
                mission_id=a.mission_id,
                mission_code=m.code if m is not None else None,
                title=a.title,
                instructions=a.instructions,
                due_at=a.due_at,
                is_published=a.is_published,
                submissions_count=sub_count,
                my_submission_status=my_sub_status,
                created_at=a.created_at,
            )
        )
    return results


def submit_assignment(
    db: Session,
    classroom_id: uuid.UUID,
    assignment_id: uuid.UUID,
    student: User,
    payload: AssignmentSubmissionCreateRequest,
) -> AssignmentSubmissionResponse:
    """Allow an approved classroom student to submit work for a published assignment."""
    classroom = db.get(Classroom, classroom_id)
    if classroom is None:
        raise NotFoundError("Classroom not found.")

    membership = db.scalar(
        select(ClassroomMembership).where(
            ClassroomMembership.classroom_id == classroom.id,
            ClassroomMembership.student_id == student.id,
            ClassroomMembership.status == "approved",
        )
    )
    if membership is None:
        raise AuthorizationError("Only approved classroom members can submit assignments.")

    assignment = db.get(ClassroomAssignment, assignment_id)
    if assignment is None or assignment.classroom_id != classroom.id or not assignment.is_published:
        raise NotFoundError("Published assignment not found in this classroom.")

    existing = db.scalar(
        select(AssignmentSubmission).where(
            AssignmentSubmission.assignment_id == assignment.id,
            AssignmentSubmission.student_id == student.id,
        )
    )
    if existing is not None:
        raise ConflictError("You have already submitted this assignment.")

    if payload.game_session_id is not None:
        gs = db.get(GameSession, payload.game_session_id)
        if gs is None or gs.user_id != student.id:
            raise AuthorizationError("Linked game session does not belong to your account.")

    now = datetime.now(timezone.utc)
    submission = AssignmentSubmission(
        assignment_id=assignment.id,
        classroom_id=classroom.id,
        student_id=student.id,
        game_session_id=payload.game_session_id,
        submission_notes=payload.submission_notes.strip(),
        status="submitted",
        submitted_at=now,
    )
    db.add(submission)
    db.flush()
    _record_audit(
        db,
        actor_user_id=student.id,
        action="classroom.submit_assignment",
        target_type="assignment_submission",
        target_id=str(submission.id),
        details={"classroom_id": str(classroom.id), "assignment_id": str(assignment.id)},
    )
    db.commit()
    db.refresh(submission)
    return AssignmentSubmissionResponse(
        id=submission.id,
        assignment_id=submission.assignment_id,
        classroom_id=submission.classroom_id,
        student_id=student.id,
        student_name=student.full_name,
        student_email=student.email,
        game_session_id=submission.game_session_id,
        submission_notes=submission.submission_notes,
        status=submission.status,
        submitted_at=submission.submitted_at,
        created_at=submission.created_at,
    )


def list_assignment_submissions(
    db: Session,
    classroom_id: uuid.UUID,
    assignment_id: uuid.UUID,
    user: User,
) -> list[AssignmentSubmissionResponse]:
    """List submissions for an assignment (educator owner/admin sees all; approved student sees own)."""
    classroom = db.get(Classroom, classroom_id)
    if classroom is None:
        raise NotFoundError("Classroom not found.")

    assignment = db.get(ClassroomAssignment, assignment_id)
    if assignment is None or assignment.classroom_id != classroom.id:
        raise NotFoundError("Assignment not found in this classroom.")

    is_owner_or_admin = user.role == "admin" or classroom.educator_id == user.id
    if not is_owner_or_admin:
        membership = db.scalar(
            select(ClassroomMembership).where(
                ClassroomMembership.classroom_id == classroom.id,
                ClassroomMembership.student_id == user.id,
                ClassroomMembership.status == "approved",
            )
        )
        if membership is None:
            raise AuthorizationError("Only approved classroom members or the classroom educator can view submissions.")

    stmt = (
        select(AssignmentSubmission, User)
        .join(User, User.id == AssignmentSubmission.student_id)
        .where(AssignmentSubmission.assignment_id == assignment.id)
        .order_by(AssignmentSubmission.submitted_at.desc())
    )
    if not is_owner_or_admin:
        stmt = stmt.where(AssignmentSubmission.student_id == user.id)

    rows = db.execute(stmt).all()
    return [
        AssignmentSubmissionResponse(
            id=sub.id,
            assignment_id=sub.assignment_id,
            classroom_id=sub.classroom_id,
            student_id=u.id,
            student_name=u.full_name,
            student_email=u.email,
            game_session_id=sub.game_session_id,
            submission_notes=sub.submission_notes,
            status=sub.status,
            submitted_at=sub.submitted_at,
            created_at=sub.created_at,
        )
        for sub, u in rows
    ]


def get_classroom_analytics(
    db: Session,
    classroom_id: uuid.UUID,
    educator: User,
    *,
    days: int = 30,
) -> ClassroomAnalyticsResponse:
    """Compute real database-backed learning analytics for an educator's classroom."""
    classroom = _get_owned_classroom(db, classroom_id, educator)
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)

    members = db.execute(
        select(ClassroomMembership, User)
        .join(User, User.id == ClassroomMembership.student_id)
        .where(ClassroomMembership.classroom_id == classroom.id)
    ).all()

    approved = [(m, u) for m, u in members if m.status == "approved"]
    pending_count = sum(1 for m, _u in members if m.status in ("invited", "pending"))

    assignments_count = int(
        db.scalar(
            select(func.count(ClassroomAssignment.id)).where(ClassroomAssignment.classroom_id == classroom.id)
        )
        or 0
    )

    student_rows: list[StudentProgressRow] = []
    total_sessions = 0
    total_completed_sessions = 0
    total_decisions = 0
    total_missions_completed = 0
    total_submissions = 0
    rubric_scores: list[Decimal] = []
    cash_balances: list[Decimal] = []

    for _m, student in approved:
        sessions = db.scalars(
            select(GameSession).where(
                GameSession.user_id == student.id,
                GameSession.scenario_id == classroom.scenario_id,
                GameSession.created_at >= cutoff,
            )
        ).all()
        session_ids = [s.id for s in sessions]
        completed_sess = sum(1 for s in sessions if s.status == "completed")

        decisions_cnt = 0
        missions_done = 0
        latest_cash: Decimal | None = None
        avg_rubric: Decimal | None = None
        last_activity: datetime | None = max((s.updated_at for s in sessions), default=None)

        if session_ids:
            decisions_cnt = int(
                db.scalar(
                    select(func.count(StudentDecision.id)).where(StudentDecision.session_id.in_(session_ids))
                )
                or 0
            )
            missions_done = int(
                db.scalar(
                    select(func.count(SessionMissionProgress.id)).where(
                        SessionMissionProgress.session_id.in_(session_ids),
                        SessionMissionProgress.status == "completed",
                    )
                )
                or 0
            )
            latest_state = db.scalar(
                select(BusinessState)
                .where(BusinessState.session_id.in_(session_ids))
                .order_by(BusinessState.updated_at.desc())
                .limit(1)
            )
            if latest_state is not None:
                latest_cash = Decimal(latest_state.cash_balance)
                cash_balances.append(latest_cash)

            eval_avg = db.scalar(
                select(func.avg(LearningEvaluation.score)).where(
                    LearningEvaluation.session_id.in_(session_ids)
                )
            )
            if eval_avg is not None:
                avg_rubric = Decimal(str(round(float(eval_avg), 2)))
                rubric_scores.append(avg_rubric)

        total_sessions += len(sessions)
        total_completed_sessions += completed_sess
        total_decisions += decisions_cnt
        total_missions_completed += missions_done

        student_submissions = int(
            db.scalar(
                select(func.count(AssignmentSubmission.id)).where(
                    AssignmentSubmission.classroom_id == classroom.id,
                    AssignmentSubmission.student_id == student.id,
                )
            )
            or 0
        )
        total_submissions += student_submissions

        student_rows.append(
            StudentProgressRow(
                student_id=student.id,
                student_name=student.full_name,
                student_email=student.email,
                sessions_count=len(sessions),
                completed_sessions=completed_sess,
                missions_completed=missions_done,
                decisions_count=decisions_cnt,
                assignments_submitted=student_submissions,
                latest_cash_balance=latest_cash,
                average_rubric_score=avg_rubric,
                last_activity_at=last_activity,
            )
        )

    avg_rubric_overall = (
        (sum(rubric_scores) / Decimal(len(rubric_scores))).quantize(Decimal("0.01"))
        if rubric_scores
        else None
    )
    avg_cash_overall = (
        (sum(cash_balances) / Decimal(len(cash_balances))).quantize(Decimal("0.01"))
        if cash_balances
        else None
    )

    _record_audit(
        db,
        actor_user_id=educator.id,
        action="classroom.view_analytics",
        target_type="classroom",
        target_id=str(classroom.id),
        details={"days": days, "approved_students": len(approved)},
    )
    db.commit()

    return ClassroomAnalyticsResponse(
        classroom_id=classroom.id,
        classroom_name=classroom.name,
        days_window=days,
        approved_students=len(approved),
        pending_students=pending_count,
        total_sessions=total_sessions,
        completed_sessions=total_completed_sessions,
        total_decisions=total_decisions,
        total_missions_completed=total_missions_completed,
        total_submissions=total_submissions,
        average_rubric_score=avg_rubric_overall,
        average_cash_balance=avg_cash_overall,
        assignments_count=assignments_count,
        students=student_rows,
    )


# ---------------------------------------------------------------------------
# Role-based Administration (strictly admin-only & audited)
# ---------------------------------------------------------------------------
def get_admin_platform_overview(db: Session) -> AdminPlatformOverviewResponse:
    total_users = int(db.scalar(select(func.count(User.id))) or 0)
    learners_count = int(db.scalar(select(func.count(User.id)).where(User.role == "learner")) or 0)
    educators_count = int(db.scalar(select(func.count(User.id)).where(User.role == "educator")) or 0)
    admins_count = int(db.scalar(select(func.count(User.id)).where(User.role == "admin")) or 0)
    total_classrooms = int(db.scalar(select(func.count(Classroom.id))) or 0)
    total_sessions = int(db.scalar(select(func.count(GameSession.id))) or 0)
    total_decisions = int(db.scalar(select(func.count(StudentDecision.id))) or 0)
    total_ai = int(db.scalar(select(func.count(AgentInteraction.id))) or 0)
    total_tokens = int(db.scalar(select(func.coalesce(func.sum(AgentInteraction.tokens_used), 0))) or 0)

    return AdminPlatformOverviewResponse(
        total_users=total_users,
        learners_count=learners_count,
        educators_count=educators_count,
        admins_count=admins_count,
        total_classrooms=total_classrooms,
        total_game_sessions=total_sessions,
        total_decisions=total_decisions,
        total_ai_interactions=total_ai,
        total_ai_tokens_used=total_tokens,
    )


def list_admin_users(db: Session, *, limit: int = 100) -> list[AdminUserSummaryResponse]:
    users = db.scalars(select(User).order_by(User.created_at.desc()).limit(limit)).all()
    return [AdminUserSummaryResponse.model_validate(u) for u in users]


def update_user_role(
    db: Session,
    *,
    actor: User,
    target_user_id: uuid.UUID,
    payload: AdminUserRoleUpdateRequest,
) -> AdminUserSummaryResponse:
    target = db.get(User, target_user_id)
    if target is None:
        raise NotFoundError("Target user not found.")
    if target.id == actor.id and payload.role != "admin":
        raise BadRequestError("Administrators cannot demote their own active account.")

    previous_role = target.role
    target.role = payload.role
    if payload.is_active is not None:
        target.is_active = payload.is_active

    _record_audit(
        db,
        actor_user_id=actor.id,
        action="admin.update_user_role",
        target_type="user",
        target_id=str(target.id),
        details={"previous_role": previous_role, "new_role": target.role, "is_active": target.is_active},
    )
    db.commit()
    db.refresh(target)
    return AdminUserSummaryResponse.model_validate(target)


def list_audit_logs(db: Session, *, limit: int = 100) -> list[AdminAuditLogResponse]:
    logs = db.scalars(select(AdminAuditLog).order_by(AdminAuditLog.created_at.desc()).limit(limit)).all()
    return [AdminAuditLogResponse.model_validate(entry) for entry in logs]
