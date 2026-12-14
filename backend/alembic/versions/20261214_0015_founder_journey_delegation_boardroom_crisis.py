"""Add 15-stage founder journey, real delegation, stakeholder boardroom meetings, and multi-dept crises.

Revision ID: 20261214_0015
Revises: 20261214_0014
Create Date: 2026-12-14 19:12:00+05:30
"""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "20261214_0015"
down_revision: Union[str, None] = "20261214_0014"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "founder_journey_progress",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("session_id", sa.Uuid(), sa.ForeignKey("game_sessions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("current_stage", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("completed_stages_json", sa.JSON(), nullable=False),
        sa.Column("stage_outcomes_json", sa.JSON(), nullable=False),
        sa.Column("project_name", sa.String(160), nullable=True),
        sa.Column("project_budget_json", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("session_id", name="uq_founder_journey_session"),
    )
    op.create_index("ix_founder_journey_progress_user_id", "founder_journey_progress", ["user_id"])
    op.create_index("ix_founder_journey_progress_session_id", "founder_journey_progress", ["session_id"])

    op.create_table(
        "delegated_tasks",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("session_id", sa.Uuid(), sa.ForeignKey("game_sessions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("employee_id", sa.Uuid(), sa.ForeignKey("company_employees.id", ondelete="CASCADE"), nullable=False),
        sa.Column("department", sa.String(60), nullable=False),
        sa.Column("title", sa.String(180), nullable=False),
        sa.Column("instructions", sa.Text(), nullable=False),
        sa.Column("priority", sa.String(20), nullable=False, server_default="medium"),
        sa.Column("due_turn", sa.Integer(), nullable=False, server_default="2"),
        sa.Column("status", sa.String(20), nullable=False, server_default="assigned"),
        sa.Column("progress_percent", sa.Integer(), nullable=False, server_default="15"),
        sa.Column("employee_response", sa.Text(), nullable=False, server_default=""),
        sa.Column("outcome_summary", sa.Text(), nullable=True),
        sa.Column("consequence_json", sa.JSON(), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint(
            "status IN ('assigned', 'in_progress', 'completed', 'late', 'failed')",
            name="delegated_task_status_valid",
        ),
        sa.CheckConstraint(
            "priority IN ('low', 'medium', 'high')",
            name="delegated_task_priority_valid",
        ),
    )
    op.create_index("ix_delegated_tasks_user_id", "delegated_tasks", ["user_id"])
    op.create_index("ix_delegated_tasks_session_id", "delegated_tasks", ["session_id"])
    op.create_index("ix_delegated_tasks_employee_id", "delegated_tasks", ["employee_id"])

    op.create_table(
        "stakeholder_meetings",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("session_id", sa.Uuid(), sa.ForeignKey("game_sessions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(180), nullable=False),
        sa.Column("stakeholder_name", sa.String(120), nullable=False),
        sa.Column("stakeholder_role", sa.String(120), nullable=False),
        sa.Column("project_proposal_summary", sa.Text(), nullable=False),
        sa.Column("proposed_budget_inr", sa.Numeric(14, 2), nullable=False, server_default="100000.00"),
        sa.Column("expected_revenue_inr", sa.Numeric(14, 2), nullable=False, server_default="180000.00"),
        sa.Column("funding_requested_inr", sa.Numeric(14, 2), nullable=False, server_default="150000.00"),
        sa.Column("status", sa.String(20), nullable=False, server_default="invited"),
        sa.Column("questions_json", sa.JSON(), nullable=False),
        sa.Column("founder_responses_json", sa.JSON(), nullable=False),
        sa.Column("negotiated_terms_json", sa.JSON(), nullable=False),
        sa.Column("final_decision", sa.String(60), nullable=True),
        sa.Column("simulation_impact_json", sa.JSON(), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint(
            "status IN ('invited', 'in_progress', 'approved', 'rejected', 'negotiated')",
            name="stakeholder_meeting_status_valid",
        ),
    )
    op.create_index("ix_stakeholder_meetings_user_id", "stakeholder_meetings", ["user_id"])
    op.create_index("ix_stakeholder_meetings_session_id", "stakeholder_meetings", ["session_id"])

    op.create_table(
        "multi_dept_crises",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("session_id", sa.Uuid(), sa.ForeignKey("game_sessions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("crisis_type", sa.String(60), nullable=False),
        sa.Column("severity", sa.String(20), nullable=False, server_default="high"),
        sa.Column("title", sa.String(180), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("trigger_metrics_json", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="active"),
        sa.Column("department_contributions_json", sa.JSON(), nullable=False),
        sa.Column("selected_actions_json", sa.JSON(), nullable=False),
        sa.Column("delegated_task_ids_json", sa.JSON(), nullable=False),
        sa.Column("final_outcome_json", sa.JSON(), nullable=True),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint(
            "status IN ('active', 'responding', 'resolved')",
            name="multi_dept_crisis_status_valid",
        ),
        sa.CheckConstraint(
            "severity IN ('medium', 'high', 'critical')",
            name="multi_dept_crisis_severity_valid",
        ),
    )
    op.create_index("ix_multi_dept_crises_user_id", "multi_dept_crises", ["user_id"])
    op.create_index("ix_multi_dept_crises_session_id", "multi_dept_crises", ["session_id"])


def downgrade() -> None:
    op.drop_table("multi_dept_crises")
    op.drop_table("stakeholder_meetings")
    op.drop_table("delegated_tasks")
    op.drop_table("founder_journey_progress")
