"""Add generic multi-industry startup platform tables, tutorial progress, and advisor recommendations.

Revision ID: 20261213_0012
Revises: 20261213_0011
Create Date: 2026-12-13
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20261213_0012"
down_revision: str | None = "20261213_0011"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

JSONB = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql")


def upgrade() -> None:
    op.create_table(
        "industry_configurations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("code", sa.String(length=60), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("revenue_model", sa.String(length=50), nullable=False),
        sa.Column("default_currency", sa.String(length=3), server_default="INR", nullable=False),
        sa.Column("pricing_unit_label", sa.String(length=80), server_default="Price per Unit", nullable=False),
        sa.Column("capacity_unit_label", sa.String(length=80), server_default="Operational Capacity", nullable=False),
        sa.Column("default_departments_json", JSONB, nullable=False),
        sa.Column("simulation_defaults_json", JSONB, nullable=False),
        sa.Column("kpi_definitions_json", JSONB, nullable=False),
        sa.Column("crisis_rules_json", JSONB, nullable=False),
        sa.Column("mission_templates_json", JSONB, nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "revenue_model IN ('commission_delivery', 'subscription_saas', 'transaction_fintech', "
            "'course_edtech', 'ecommerce_margin', 'agri_yield_sales', 'generic_unit_sales')",
            name="ck_industry_configurations_revenue_model_valid",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("code", name="uq_industry_configurations_code"),
    )
    op.create_index("ix_industry_configurations_code", "industry_configurations", ["code"])
    op.create_index("ix_industry_configurations_is_active", "industry_configurations", ["is_active"])

    op.create_table(
        "startups",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("owner_user_id", sa.Uuid(), nullable=False),
        sa.Column("industry_config_id", sa.Uuid(), nullable=False),
        sa.Column("scenario_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("slug", sa.String(length=120), nullable=False),
        sa.Column("tagline", sa.String(length=300), nullable=True),
        sa.Column("idea_summary", sa.Text(), nullable=False),
        sa.Column("problem_statement", sa.Text(), nullable=True),
        sa.Column("target_customers", sa.Text(), nullable=True),
        sa.Column("proposed_solution", sa.Text(), nullable=True),
        sa.Column("industry_name", sa.String(length=100), nullable=False),
        sa.Column("business_model_type", sa.String(length=60), server_default="hybrid", nullable=False),
        sa.Column("geographic_market", sa.String(length=120), server_default="Bengaluru, India", nullable=False),
        sa.Column("revenue_model", sa.String(length=60), server_default="generic_unit_sales", nullable=False),
        sa.Column("initial_capital", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("currency_code", sa.String(length=3), server_default="INR", nullable=False),
        sa.Column("is_tutorial", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("status", sa.String(length=20), server_default="draft", nullable=False),
        sa.Column("configuration_json", JSONB, nullable=False),
        sa.Column("assumptions_json", JSONB, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("initial_capital > 0", name="ck_startups_initial_capital_positive"),
        sa.CheckConstraint("status IN ('draft', 'active', 'archived')", name="ck_startups_status_valid"),
        sa.ForeignKeyConstraint(["owner_user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["industry_config_id"], ["industry_configurations.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["scenario_id"], ["scenarios.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("slug", name="uq_startups_slug"),
    )
    op.create_index("ix_startups_owner_user_id", "startups", ["owner_user_id"])
    op.create_index("ix_startups_industry_config_id", "startups", ["industry_config_id"])
    op.create_index("ix_startups_scenario_id", "startups", ["scenario_id"])
    op.create_index("ix_startups_slug", "startups", ["slug"])
    op.create_index("ix_startups_status", "startups", ["status"])

    op.create_table(
        "startup_memberships",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("startup_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("member_role", sa.String(length=30), server_default="founder", nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "member_role IN ('founder', 'co_founder', 'operator', 'viewer')",
            name="ck_startup_memberships_member_role_valid",
        ),
        sa.ForeignKeyConstraint(["startup_id"], ["startups.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("startup_id", "user_id", name="uq_startup_memberships_startup_user"),
    )
    op.create_index("ix_startup_memberships_startup_id", "startup_memberships", ["startup_id"])
    op.create_index("ix_startup_memberships_user_id", "startup_memberships", ["user_id"])

    op.create_table(
        "startup_business_models",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("startup_id", sa.Uuid(), nullable=False),
        sa.Column("value_proposition", sa.Text(), nullable=False),
        sa.Column("customer_segments_json", JSONB, nullable=False),
        sa.Column("channels_json", JSONB, nullable=False),
        sa.Column("customer_relationships_json", JSONB, nullable=False),
        sa.Column("revenue_streams_json", JSONB, nullable=False),
        sa.Column("key_resources_json", JSONB, nullable=False),
        sa.Column("key_activities_json", JSONB, nullable=False),
        sa.Column("key_partners_json", JSONB, nullable=False),
        sa.Column("cost_structure_json", JSONB, nullable=False),
        sa.Column("products_services_json", JSONB, nullable=False),
        sa.Column("competitor_assumptions_json", JSONB, nullable=False),
        sa.Column("key_risks_json", JSONB, nullable=False),
        sa.Column("ai_recommendations_json", JSONB, nullable=False),
        sa.Column("follow_up_questions_json", JSONB, nullable=False),
        sa.Column("user_approved", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revision_number", sa.Integer(), server_default="1", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("revision_number >= 1", name="ck_startup_business_models_revision_number_positive"),
        sa.ForeignKeyConstraint(["startup_id"], ["startups.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("startup_id", name="uq_startup_business_models_startup_id"),
    )
    op.create_index("ix_startup_business_models_startup_id", "startup_business_models", ["startup_id"])

    op.create_table(
        "tutorial_progress",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("startup_id", sa.Uuid(), nullable=True),
        sa.Column("session_id", sa.Uuid(), nullable=True),
        sa.Column("tutorial_slug", sa.String(length=100), server_default="quickbite-bengaluru", nullable=False),
        sa.Column("current_lesson", sa.Integer(), server_default="1", nullable=False),
        sa.Column("completed_lessons_json", JSONB, nullable=False),
        sa.Column("skipped_lessons_json", JSONB, nullable=False),
        sa.Column("status", sa.String(length=20), server_default="in_progress", nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("restart_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("current_lesson >= 1 AND current_lesson <= 9", name="ck_tutorial_progress_current_lesson_range"),
        sa.CheckConstraint(
            "status IN ('not_started', 'in_progress', 'paused', 'completed')",
            name="ck_tutorial_progress_status_valid",
        ),
        sa.CheckConstraint("restart_count >= 0", name="ck_tutorial_progress_restart_count_non_negative"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["startup_id"], ["startups.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["session_id"], ["game_sessions.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "tutorial_slug", name="uq_tutorial_progress_user_slug"),
    )
    op.create_index("ix_tutorial_progress_user_id", "tutorial_progress", ["user_id"])

    op.create_table(
        "advisor_recommendations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("startup_id", sa.Uuid(), nullable=True),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("interaction_id", sa.Uuid(), nullable=True),
        sa.Column("advisor_role", sa.String(length=30), nullable=False),
        sa.Column("turn_number", sa.Integer(), server_default="1", nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("recommendations_json", JSONB, nullable=False),
        sa.Column("cited_metrics_json", JSONB, nullable=False),
        sa.Column("assumptions_json", JSONB, nullable=False),
        sa.Column("missing_info_json", JSONB, nullable=False),
        sa.Column("status", sa.String(length=20), server_default="pending_review", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "advisor_role IN ('strategy', 'finance', 'marketing', 'operations', 'hr', 'technology')",
            name="ck_advisor_recommendations_advisor_role_valid",
        ),
        sa.CheckConstraint("turn_number >= 1", name="ck_advisor_recommendations_turn_number_positive"),
        sa.CheckConstraint(
            "status IN ('pending_review', 'approved', 'dismissed')",
            name="ck_advisor_recommendations_status_valid",
        ),
        sa.ForeignKeyConstraint(["startup_id"], ["startups.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["session_id"], ["game_sessions.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["interaction_id"], ["agent_interactions.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_advisor_recommendations_startup_id", "advisor_recommendations", ["startup_id"])
    op.create_index("ix_advisor_recommendations_session_id", "advisor_recommendations", ["session_id"])
    op.create_index("ix_advisor_recommendations_user_id", "advisor_recommendations", ["user_id"])
    op.create_index("ix_advisor_recommendations_advisor_role", "advisor_recommendations", ["advisor_role"])

    with op.batch_alter_table("game_sessions") as batch_op:
        batch_op.add_column(sa.Column("startup_id", sa.Uuid(), nullable=True))
        batch_op.create_foreign_key(
            "fk_game_sessions_startup_id_startups",
            "startups",
            ["startup_id"],
            ["id"],
            ondelete="SET NULL",
        )
        batch_op.create_index("ix_game_sessions_startup_id", ["startup_id"])

    # Extend agent_interactions check constraints for Startup Studio & 6 specialist advisors
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.drop_constraint("agent_type_valid", "agent_interactions", type_="check")
        op.drop_constraint("interaction_type_valid", "agent_interactions", type_="check")
        op.create_check_constraint(
            "agent_type_valid",
            "agent_interactions",
            "agent_type IN ('orchestrator', 'concept_connector', 'mentor', 'market_analyst', "
            "'boardroom_challenger', 'evaluator', 'startup_studio', 'strategy_advisor', "
            "'finance_advisor', 'marketing_advisor', 'operations_advisor', 'hr_advisor', 'technology_advisor')",
        )
        op.create_check_constraint(
            "interaction_type_valid",
            "agent_interactions",
            "interaction_type IN ('chat', 'hint', 'feedback', 'crisis_briefing', 'debrief', "
            "'concept_connection', 'evaluation', 'idea_analysis', 'advisor_recommendation')",
        )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.drop_constraint("agent_type_valid", "agent_interactions", type_="check")
        op.drop_constraint("interaction_type_valid", "agent_interactions", type_="check")
        op.create_check_constraint(
            "agent_type_valid",
            "agent_interactions",
            "agent_type IN ('orchestrator', 'concept_connector', 'mentor', 'market_analyst', 'boardroom_challenger', 'evaluator')",
        )
        op.create_check_constraint(
            "interaction_type_valid",
            "agent_interactions",
            "interaction_type IN ('chat', 'hint', 'feedback', 'crisis_briefing', 'debrief', 'concept_connection', 'evaluation')",
        )

    with op.batch_alter_table("game_sessions") as batch_op:
        batch_op.drop_index("ix_game_sessions_startup_id")
        batch_op.drop_constraint("fk_game_sessions_startup_id_startups", type_="foreignkey")
        batch_op.drop_column("startup_id")
    op.drop_table("advisor_recommendations")
    op.drop_table("tutorial_progress")
    op.drop_table("startup_business_models")
    op.drop_table("startup_memberships")
    op.drop_table("startups")
    op.drop_table("industry_configurations")
