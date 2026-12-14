"""Add company_scenario_events table for dynamic startup-specific questions, conversations & problems.

Revision ID: 20261214_0016
Revises: 20261214_0015
Create Date: 2026-12-14 23:10:00.000000+00:00
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "20261214_0016"
down_revision = "20261214_0015"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "company_scenario_events",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column(
            "user_id",
            sa.Uuid(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "session_id",
            sa.Uuid(),
            sa.ForeignKey("game_sessions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "startup_id",
            sa.Uuid(),
            sa.ForeignKey("startups.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("template_key", sa.String(length=100), nullable=False),
        sa.Column("industry_code", sa.String(length=40), nullable=False, server_default="general"),
        sa.Column("category", sa.String(length=60), nullable=False),
        sa.Column("department", sa.String(length=60), nullable=False),
        sa.Column("stakeholder_type", sa.String(length=40), nullable=False),
        sa.Column("stakeholder_name", sa.String(length=120), nullable=False),
        sa.Column("stakeholder_role", sa.String(length=120), nullable=False),
        sa.Column("customer_personality", sa.String(length=40), nullable=True),
        sa.Column("severity", sa.String(length=20), nullable=False, server_default="medium"),
        sa.Column("difficulty", sa.String(length=20), nullable=False, server_default="beginner"),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="open"),
        sa.Column("turn_triggered", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("situation", sa.Text(), nullable=False),
        sa.Column("why_it_matters", sa.Text(), nullable=False),
        sa.Column("founder_prompt", sa.Text(), nullable=False),
        sa.Column("options_json", sa.JSON(), nullable=False),
        sa.Column("conversation_json", sa.JSON(), nullable=False),
        sa.Column("selected_option_key", sa.String(length=60), nullable=True),
        sa.Column("custom_response", sa.Text(), nullable=True),
        sa.Column("cash_delta_inr", sa.Numeric(14, 2), nullable=False, server_default="0.00"),
        sa.Column("revenue_delta_inr", sa.Numeric(14, 2), nullable=False, server_default="0.00"),
        sa.Column("expense_delta_inr", sa.Numeric(14, 2), nullable=False, server_default="0.00"),
        sa.Column("consequences_json", sa.JSON(), nullable=True),
        sa.Column("learning_feedback", sa.Text(), nullable=True),
        sa.Column("ai_source", sa.String(length=40), nullable=False, server_default="deterministic_engine"),
        sa.Column("escalation_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("unlocked_opportunity_key", sa.String(length=100), nullable=True),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "status IN ('open', 'in_discussion', 'resolved', 'escalated', 'expired')",
            name="company_scenario_event_status_valid",
        ),
        sa.CheckConstraint(
            "severity IN ('low', 'medium', 'high', 'critical')",
            name="company_scenario_event_severity_valid",
        ),
        sa.CheckConstraint(
            "difficulty IN ('beginner', 'intermediate', 'advanced')",
            name="company_scenario_event_difficulty_valid",
        ),
    )
    op.create_index("ix_company_scenario_events_user_id", "company_scenario_events", ["user_id"])
    op.create_index("ix_company_scenario_events_session_id", "company_scenario_events", ["session_id"])
    op.create_index("ix_company_scenario_events_startup_id", "company_scenario_events", ["startup_id"])
    op.create_index("ix_company_scenario_events_template_key", "company_scenario_events", ["template_key"])
    op.create_index("ix_company_scenario_events_category", "company_scenario_events", ["category"])
    op.create_index("ix_company_scenario_events_department", "company_scenario_events", ["department"])


def downgrade() -> None:
    op.drop_index("ix_company_scenario_events_department", table_name="company_scenario_events")
    op.drop_index("ix_company_scenario_events_category", table_name="company_scenario_events")
    op.drop_index("ix_company_scenario_events_template_key", table_name="company_scenario_events")
    op.drop_index("ix_company_scenario_events_startup_id", table_name="company_scenario_events")
    op.drop_index("ix_company_scenario_events_session_id", table_name="company_scenario_events")
    op.drop_index("ix_company_scenario_events_user_id", table_name="company_scenario_events")
    op.drop_table("company_scenario_events")
