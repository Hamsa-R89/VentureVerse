"""Add company-life workplace tables (employees, assignments, messages, natural-language decisions).

Revision ID: 20261214_0014
Revises: 20261214_0013
Create Date: 2026-12-14 18:22:00+05:30
"""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "20261214_0014"
down_revision: Union[str, None] = "20261214_0013"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "company_employees",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("session_id", sa.Uuid(), sa.ForeignKey("game_sessions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("startup_id", sa.Uuid(), sa.ForeignKey("startups.id", ondelete="SET NULL"), nullable=True),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("role_key", sa.String(60), nullable=False),
        sa.Column("role_title", sa.String(120), nullable=False),
        sa.Column("department", sa.String(60), nullable=False),
        sa.Column("room_id", sa.String(60), nullable=False),
        sa.Column("responsibilities", sa.Text(), nullable=False),
        sa.Column("work_status", sa.String(30), nullable=False, server_default="working"),
        sa.Column("current_task", sa.String(240), nullable=False, server_default=""),
        sa.Column("salary_inr", sa.Numeric(14, 2), nullable=False, server_default="45000.00"),
        sa.Column("morale", sa.Integer(), nullable=False, server_default="78"),
        sa.Column("avatar_color", sa.String(24), nullable=False, server_default="#37D6C0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint(
            "work_status IN ('working', 'in_meeting', 'waiting_for_founder', 'crisis_response', 'available')",
            name="company_employee_status_valid",
        ),
        sa.UniqueConstraint("session_id", "role_key", name="uq_company_employee_session_role"),
    )
    op.create_index("ix_company_employees_user_id", "company_employees", ["user_id"])
    op.create_index("ix_company_employees_session_id", "company_employees", ["session_id"])
    op.create_index("ix_company_employees_startup_id", "company_employees", ["startup_id"])
    op.create_index("ix_company_employees_room_id", "company_employees", ["room_id"])

    op.create_table(
        "company_assignments",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("session_id", sa.Uuid(), sa.ForeignKey("game_sessions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("startup_id", sa.Uuid(), sa.ForeignKey("startups.id", ondelete="SET NULL"), nullable=True),
        sa.Column("employee_id", sa.Uuid(), sa.ForeignKey("company_employees.id", ondelete="SET NULL"), nullable=True),
        sa.Column("department", sa.String(60), nullable=False),
        sa.Column("room_id", sa.String(60), nullable=False),
        sa.Column("title", sa.String(180), nullable=False),
        sa.Column("context", sa.Text(), nullable=False),
        sa.Column("objective", sa.Text(), nullable=False),
        sa.Column("budget_limit_inr", sa.Numeric(14, 2), nullable=False, server_default="0.00"),
        sa.Column("status", sa.String(20), nullable=False, server_default="open"),
        sa.Column("due_turn", sa.Integer(), nullable=False, server_default="2"),
        sa.Column("reward_xp", sa.Integer(), nullable=False, server_default="75"),
        sa.Column("result_summary", sa.Text(), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint(
            "status IN ('open', 'in_progress', 'completed')",
            name="company_assignment_status_valid",
        ),
    )
    op.create_index("ix_company_assignments_user_id", "company_assignments", ["user_id"])
    op.create_index("ix_company_assignments_session_id", "company_assignments", ["session_id"])
    op.create_index("ix_company_assignments_startup_id", "company_assignments", ["startup_id"])
    op.create_index("ix_company_assignments_employee_id", "company_assignments", ["employee_id"])
    op.create_index("ix_company_assignments_room_id", "company_assignments", ["room_id"])

    op.create_table(
        "natural_language_decisions",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("session_id", sa.Uuid(), sa.ForeignKey("game_sessions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("startup_id", sa.Uuid(), sa.ForeignKey("startups.id", ondelete="SET NULL"), nullable=True),
        sa.Column("assignment_id", sa.Uuid(), sa.ForeignKey("company_assignments.id", ondelete="SET NULL"), nullable=True),
        sa.Column("idempotency_key", sa.String(128), nullable=False),
        sa.Column("raw_text", sa.Text(), nullable=False),
        sa.Column("parsed_intent", sa.String(80), nullable=False),
        sa.Column("department", sa.String(60), nullable=False),
        sa.Column("proposed_operation_json", sa.JSON(), nullable=False),
        sa.Column("validation_status", sa.String(20), nullable=False),
        sa.Column("validation_notes", sa.Text(), nullable=False),
        sa.Column("requires_confirmation", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("status", sa.String(30), nullable=False, server_default="pending_confirmation"),
        sa.Column("confirmed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("executed_decision_id", sa.Uuid(), sa.ForeignKey("student_decisions.id", ondelete="SET NULL"), nullable=True),
        sa.Column("simulation_outcome_json", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint(
            "validation_status IN ('valid', 'rejected')",
            name="nl_decision_validation_status_valid",
        ),
        sa.CheckConstraint(
            "status IN ('pending_confirmation', 'executed', 'cancelled', 'rejected')",
            name="nl_decision_status_valid",
        ),
        sa.UniqueConstraint("user_id", "idempotency_key", name="uq_nl_decision_user_idempotency"),
    )
    op.create_index("ix_natural_language_decisions_user_id", "natural_language_decisions", ["user_id"])
    op.create_index("ix_natural_language_decisions_session_id", "natural_language_decisions", ["session_id"])
    op.create_index("ix_natural_language_decisions_startup_id", "natural_language_decisions", ["startup_id"])

    op.create_table(
        "company_messages",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("session_id", sa.Uuid(), sa.ForeignKey("game_sessions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("startup_id", sa.Uuid(), sa.ForeignKey("startups.id", ondelete="SET NULL"), nullable=True),
        sa.Column("employee_id", sa.Uuid(), sa.ForeignKey("company_employees.id", ondelete="SET NULL"), nullable=True),
        sa.Column("assignment_id", sa.Uuid(), sa.ForeignKey("company_assignments.id", ondelete="SET NULL"), nullable=True),
        sa.Column("proposed_decision_id", sa.Uuid(), sa.ForeignKey("natural_language_decisions.id", ondelete="SET NULL"), nullable=True),
        sa.Column("sender_type", sa.String(20), nullable=False),
        sa.Column("sender_name", sa.String(120), nullable=False),
        sa.Column("sender_role", sa.String(120), nullable=False),
        sa.Column("department", sa.String(60), nullable=False),
        sa.Column("room_id", sa.String(60), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("ai_source", sa.String(30), nullable=False, server_default="system"),
        sa.Column("is_read", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint(
            "sender_type IN ('employee', 'founder', 'system')",
            name="company_message_sender_type_valid",
        ),
    )
    op.create_index("ix_company_messages_user_id", "company_messages", ["user_id"])
    op.create_index("ix_company_messages_session_id", "company_messages", ["session_id"])
    op.create_index("ix_company_messages_startup_id", "company_messages", ["startup_id"])
    op.create_index("ix_company_messages_employee_id", "company_messages", ["employee_id"])
    op.create_index("ix_company_messages_room_id", "company_messages", ["room_id"])


def downgrade() -> None:
    op.drop_table("company_messages")
    op.drop_table("natural_language_decisions")
    op.drop_table("company_assignments")
    op.drop_table("company_employees")
