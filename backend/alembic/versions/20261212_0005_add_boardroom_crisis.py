"""Add Boardroom Crisis tables (boardroom_reports, crisis_response_options, crisis_responses) and extend crisis_events/stakeholder_reports.

Revision ID: 20261212_0005
Revises: 20261212_0004
Create Date: 2026-12-12 19:00:00
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "20261212_0005"
down_revision: str | Sequence[str] | None = "20261212_0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

JSONBType = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql")


def upgrade() -> None:
    """Extend crisis_events & stakeholder_reports and create boardroom_reports, crisis_response_options, crisis_responses."""
    # 1. Extend crisis_events
    with op.batch_alter_table("crisis_events") as batch_op:
        batch_op.add_column(sa.Column("user_id", sa.Uuid(), nullable=True))
        batch_op.add_column(sa.Column("category", sa.String(length=40), nullable=True))
        batch_op.add_column(sa.Column("trigger_metrics", JSONBType, server_default=sa.text("'{}'"), nullable=False))
        batch_op.add_column(
            sa.Column("contributing_decision_ids", JSONBType, server_default=sa.text("'[]'"), nullable=False)
        )
        batch_op.create_index("ix_crisis_events_user_id", ["user_id"], unique=False)
        batch_op.create_index("ix_crisis_events_category", ["category"], unique=False)
        batch_op.create_foreign_key("fk_crisis_events_user_id_users", "users", ["user_id"], ["id"], ondelete="CASCADE")
        batch_op.create_check_constraint(
            "category_valid",
            "category IS NULL OR category IN ('financial', 'operational', 'customer_satisfaction', 'marketing_demand', 'human_resource', 'technology')",
        )

    # 2. Extend stakeholder_reports role check to include boardroom executive roles
    with op.batch_alter_table("stakeholder_reports") as batch_op:
        batch_op.drop_constraint("stakeholder_role_valid", type_="check")
        batch_op.create_check_constraint(
            "stakeholder_role_valid",
            "stakeholder_role IN ('investor', 'co_founder', 'operations_lead', 'marketing_lead', 'customer_voice', 'board_member', 'regulator', 'cfo', 'coo', 'cmo', 'hr_lead', 'tech_lead')",
        )

    # 3. boardroom_reports
    op.create_table(
        "boardroom_reports",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("crisis_event_id", sa.Uuid(), nullable=False),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("turn_number", sa.Integer(), nullable=False),
        sa.Column("headline", sa.String(length=200), nullable=False),
        sa.Column("crisis_summary", sa.Text(), nullable=False),
        sa.Column("triggering_conditions", JSONBType, nullable=False),
        sa.Column("financial_metrics", JSONBType, nullable=False),
        sa.Column("operational_metrics", JSONBType, nullable=False),
        sa.Column("customer_impact", JSONBType, nullable=False),
        sa.Column("department_impact", JSONBType, nullable=False),
        sa.Column("contributing_decisions", JSONBType, nullable=False),
        sa.Column("business_risks", JSONBType, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.CheckConstraint("turn_number >= 1", name="turn_number_positive"),
        sa.ForeignKeyConstraint(
            ["crisis_event_id"],
            ["crisis_events.id"],
            name="fk_boardroom_reports_crisis_event_id_crisis_events",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["session_id"],
            ["game_sessions.id"],
            name="fk_boardroom_reports_session_id_game_sessions",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_boardroom_reports_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_boardroom_reports"),
    )
    op.create_index("ix_boardroom_reports_crisis_event_id", "boardroom_reports", ["crisis_event_id"], unique=True)
    op.create_index("ix_boardroom_reports_session_id", "boardroom_reports", ["session_id"], unique=False)
    op.create_index("ix_boardroom_reports_user_id", "boardroom_reports", ["user_id"], unique=False)

    # 4. crisis_response_options
    op.create_table(
        "crisis_response_options",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("crisis_event_id", sa.Uuid(), nullable=False),
        sa.Column("option_code", sa.String(length=60), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("strategy_type", sa.String(length=50), nullable=False),
        sa.Column("estimated_cost", sa.Numeric(precision=14, scale=2), server_default="0.00", nullable=False),
        sa.Column("expected_effects", JSONBType, nullable=False),
        sa.Column("risk_level", sa.String(length=20), nullable=False),
        sa.Column("resolution_outcome", sa.String(length=30), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.CheckConstraint("estimated_cost >= 0", name="estimated_cost_non_negative"),
        sa.CheckConstraint("risk_level IN ('low', 'medium', 'high')", name="risk_level_valid"),
        sa.CheckConstraint(
            "resolution_outcome IN ('resolved', 'mitigated', 'escalated')",
            name="resolution_outcome_valid",
        ),
        sa.ForeignKeyConstraint(
            ["crisis_event_id"],
            ["crisis_events.id"],
            name="fk_crisis_response_options_crisis_event_id_crisis_events",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_crisis_response_options"),
        sa.UniqueConstraint("crisis_event_id", "option_code", name="uq_crisis_response_options_code"),
    )
    op.create_index(
        "ix_crisis_response_options_crisis_event_id",
        "crisis_response_options",
        ["crisis_event_id"],
        unique=False,
    )

    # 5. crisis_responses
    op.create_table(
        "crisis_responses",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("crisis_event_id", sa.Uuid(), nullable=False),
        sa.Column("response_option_id", sa.Uuid(), nullable=False),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("decision_id", sa.Uuid(), nullable=True),
        sa.Column("idempotency_key", sa.String(length=128), nullable=True),
        sa.Column("executed_turn", sa.Integer(), nullable=False),
        sa.Column("reasoning", sa.Text(), nullable=False),
        sa.Column("cost_incurred", sa.Numeric(precision=14, scale=2), server_default="0.00", nullable=False),
        sa.Column("outcome_status", sa.String(length=30), nullable=False),
        sa.Column("state_before", JSONBType, nullable=False),
        sa.Column("state_after", JSONBType, nullable=False),
        sa.Column("consequences_json", JSONBType, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.CheckConstraint("executed_turn >= 1", name="executed_turn_positive"),
        sa.CheckConstraint("cost_incurred >= 0", name="cost_incurred_non_negative"),
        sa.CheckConstraint(
            "outcome_status IN ('resolved', 'mitigated', 'escalated')",
            name="outcome_status_valid",
        ),
        sa.ForeignKeyConstraint(
            ["crisis_event_id"],
            ["crisis_events.id"],
            name="fk_crisis_responses_crisis_event_id_crisis_events",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["decision_id"],
            ["student_decisions.id"],
            name="fk_crisis_responses_decision_id_student_decisions",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["response_option_id"],
            ["crisis_response_options.id"],
            name="fk_crisis_responses_response_option_id_crisis_response_options",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["session_id"],
            ["game_sessions.id"],
            name="fk_crisis_responses_session_id_game_sessions",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_crisis_responses_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_crisis_responses"),
        sa.UniqueConstraint("session_id", "idempotency_key", name="uq_crisis_responses_session_idempotency"),
    )
    op.create_index("ix_crisis_responses_crisis_event_id", "crisis_responses", ["crisis_event_id"], unique=True)
    op.create_index("ix_crisis_responses_session_id", "crisis_responses", ["session_id"], unique=False)
    op.create_index("ix_crisis_responses_user_id", "crisis_responses", ["user_id"], unique=False)


def downgrade() -> None:
    """Revert Phase 6 Boardroom Crisis schema additions cleanly."""
    op.drop_table("crisis_responses")
    op.drop_table("crisis_response_options")
    op.drop_table("boardroom_reports")

    with op.batch_alter_table("stakeholder_reports") as batch_op:
        batch_op.drop_constraint("stakeholder_role_valid", type_="check")
        batch_op.create_check_constraint(
            "stakeholder_role_valid",
            "stakeholder_role IN ('investor', 'co_founder', 'operations_lead', 'marketing_lead', 'customer_voice', 'board_member', 'regulator')",
        )

    with op.batch_alter_table("crisis_events") as batch_op:
        batch_op.drop_constraint("category_valid", type_="check")
        batch_op.drop_constraint("fk_crisis_events_user_id_users", type_="foreignkey")
        batch_op.drop_index("ix_crisis_events_category")
        batch_op.drop_index("ix_crisis_events_user_id")
        batch_op.drop_column("contributing_decision_ids")
        batch_op.drop_column("trigger_metrics")
        batch_op.drop_column("category")
        batch_op.drop_column("user_id")
