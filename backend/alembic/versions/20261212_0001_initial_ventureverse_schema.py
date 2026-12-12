"""Initial VentureVerse database schema (17 core entities).

Revision ID: 20261212_0001
Revises:
Create Date: 2026-12-12 12:00:00
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "20261212_0001"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

JSONBType = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql")


def upgrade() -> None:
    """Create all 17 VentureVerse tables, constraints, and indexes."""
    # 1. users
    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("full_name", sa.String(length=150), nullable=False),
        sa.Column("role", sa.String(length=30), server_default="learner", nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("is_verified", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.CheckConstraint("role IN ('learner', 'educator', 'admin')", name="role_valid"),
        sa.PrimaryKeyConstraint("id", name="pk_users"),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    # 2. learner_profiles
    op.create_table(
        "learner_profiles",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("institution", sa.String(length=200), nullable=True),
        sa.Column("academic_level", sa.String(length=50), nullable=True),
        sa.Column("experience_level", sa.String(length=30), server_default="beginner", nullable=False),
        sa.Column("learning_goals", sa.Text(), nullable=True),
        sa.Column("preferred_language", sa.String(length=20), server_default="en", nullable=False),
        sa.Column("total_sessions_completed", sa.Integer(), server_default="0", nullable=False),
        sa.Column("highest_score", sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column("metadata_json", JSONBType, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.CheckConstraint(
            "experience_level IN ('beginner', 'intermediate', 'advanced')",
            name="experience_level_valid",
        ),
        sa.CheckConstraint(
            "total_sessions_completed >= 0",
            name="total_sessions_completed_non_negative",
        ),
        sa.CheckConstraint(
            "highest_score IS NULL OR (highest_score >= 0 AND highest_score <= 100)",
            name="highest_score_range",
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name="fk_learner_profiles_user_id_users", ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_learner_profiles"),
    )
    op.create_index("ix_learner_profiles_user_id", "learner_profiles", ["user_id"], unique=True)

    # 3. scenarios
    op.create_table(
        "scenarios",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("slug", sa.String(length=100), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("subtitle", sa.String(length=300), nullable=True),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("industry", sa.String(length=100), nullable=False),
        sa.Column("city", sa.String(length=100), nullable=False),
        sa.Column("currency_code", sa.String(length=3), server_default="INR", nullable=False),
        sa.Column("initial_capital", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("total_turns", sa.Integer(), server_default="12", nullable=False),
        sa.Column("difficulty_level", sa.String(length=30), server_default="standard", nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("initial_state_config", JSONBType, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.CheckConstraint("initial_capital > 0", name="initial_capital_positive"),
        sa.CheckConstraint("total_turns > 0", name="total_turns_positive"),
        sa.CheckConstraint(
            "difficulty_level IN ('beginner', 'standard', 'advanced')",
            name="difficulty_level_valid",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_scenarios"),
    )
    op.create_index("ix_scenarios_slug", "scenarios", ["slug"], unique=True)
    op.create_index("ix_scenarios_is_active", "scenarios", ["is_active"], unique=False)

    # 4. business_concepts
    op.create_table(
        "business_concepts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("scenario_id", sa.Uuid(), nullable=True),
        sa.Column("slug", sa.String(length=100), nullable=False),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column("category", sa.String(length=80), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("detailed_explanation", sa.Text(), nullable=True),
        sa.Column("formula_expression", sa.String(length=255), nullable=True),
        sa.Column("difficulty_level", sa.String(length=30), server_default="foundational", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.CheckConstraint(
            "difficulty_level IN ('foundational', 'intermediate', 'advanced')",
            name="difficulty_level_valid",
        ),
        sa.ForeignKeyConstraint(
            ["scenario_id"],
            ["scenarios.id"],
            name="fk_business_concepts_scenario_id_scenarios",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_business_concepts"),
    )
    op.create_index("ix_business_concepts_scenario_id", "business_concepts", ["scenario_id"], unique=False)
    op.create_index("ix_business_concepts_slug", "business_concepts", ["slug"], unique=True)
    op.create_index("ix_business_concepts_category", "business_concepts", ["category"], unique=False)

    # 5. concept_relationships
    op.create_table(
        "concept_relationships",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("source_concept_id", sa.Uuid(), nullable=False),
        sa.Column("target_concept_id", sa.Uuid(), nullable=False),
        sa.Column("relationship_type", sa.String(length=50), nullable=False),
        sa.Column("strength", sa.Numeric(precision=3, scale=2), server_default="1.00", nullable=False),
        sa.Column("explanation", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.CheckConstraint("source_concept_id <> target_concept_id", name="no_self_loop"),
        sa.CheckConstraint(
            "relationship_type IN ('prerequisite', 'impacts', 'tradeoff', 'reinforces', 'component_of', 'contrasts_with')",
            name="relationship_type_valid",
        ),
        sa.CheckConstraint("strength > 0 AND strength <= 1", name="strength_range"),
        sa.ForeignKeyConstraint(
            ["source_concept_id"],
            ["business_concepts.id"],
            name="fk_concept_relationships_source_concept_id_business_concepts",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["target_concept_id"],
            ["business_concepts.id"],
            name="fk_concept_relationships_target_concept_id_business_concepts",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_concept_relationships"),
        sa.UniqueConstraint(
            "source_concept_id",
            "target_concept_id",
            "relationship_type",
            name="uq_concept_relationships_edge",
        ),
    )
    op.create_index(
        "ix_concept_relationships_source_concept_id",
        "concept_relationships",
        ["source_concept_id"],
        unique=False,
    )
    op.create_index(
        "ix_concept_relationships_target_concept_id",
        "concept_relationships",
        ["target_concept_id"],
        unique=False,
    )

    # 6. missions
    op.create_table(
        "missions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("scenario_id", sa.Uuid(), nullable=False),
        sa.Column("primary_concept_id", sa.Uuid(), nullable=True),
        sa.Column("code", sa.String(length=60), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("mission_type", sa.String(length=40), nullable=False),
        sa.Column("sequence_order", sa.Integer(), nullable=False),
        sa.Column("target_turn", sa.Integer(), server_default="1", nullable=False),
        sa.Column("objectives_json", JSONBType, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.CheckConstraint(
            "mission_type IN ('concept_discovery', 'marketing_arena', 'operations', 'boardroom_crisis', 'strategy_review')",
            name="mission_type_valid",
        ),
        sa.CheckConstraint("sequence_order >= 1", name="sequence_order_positive"),
        sa.CheckConstraint("target_turn >= 1", name="target_turn_positive"),
        sa.ForeignKeyConstraint(
            ["primary_concept_id"],
            ["business_concepts.id"],
            name="fk_missions_primary_concept_id_business_concepts",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["scenario_id"],
            ["scenarios.id"],
            name="fk_missions_scenario_id_scenarios",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_missions"),
        sa.UniqueConstraint("scenario_id", "code", name="uq_missions_scenario_code"),
        sa.UniqueConstraint("scenario_id", "sequence_order", name="uq_missions_scenario_order"),
    )
    op.create_index("ix_missions_scenario_id", "missions", ["scenario_id"], unique=False)
    op.create_index("ix_missions_primary_concept_id", "missions", ["primary_concept_id"], unique=False)

    # 7. game_sessions
    op.create_table(
        "game_sessions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("scenario_id", sa.Uuid(), nullable=False),
        sa.Column("current_mission_id", sa.Uuid(), nullable=True),
        sa.Column("session_number", sa.Integer(), server_default="1", nullable=False),
        sa.Column("status", sa.String(length=30), server_default="in_progress", nullable=False),
        sa.Column("current_turn", sa.Integer(), server_default="1", nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("settings_snapshot", JSONBType, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.CheckConstraint("session_number >= 1", name="session_number_positive"),
        sa.CheckConstraint("current_turn >= 1", name="current_turn_positive"),
        sa.CheckConstraint(
            "status IN ('in_progress', 'paused', 'completed', 'abandoned', 'bankrupt')",
            name="status_valid",
        ),
        sa.ForeignKeyConstraint(
            ["current_mission_id"],
            ["missions.id"],
            name="fk_game_sessions_current_mission_id_missions",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["scenario_id"],
            ["scenarios.id"],
            name="fk_game_sessions_scenario_id_scenarios",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_game_sessions_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_game_sessions"),
    )
    op.create_index("ix_game_sessions_user_id", "game_sessions", ["user_id"], unique=False)
    op.create_index("ix_game_sessions_scenario_id", "game_sessions", ["scenario_id"], unique=False)
    op.create_index("ix_game_sessions_status", "game_sessions", ["status"], unique=False)
    op.create_index(
        "ix_game_sessions_user_scenario_status",
        "game_sessions",
        ["user_id", "scenario_id", "status"],
        unique=False,
    )

    # 8. business_states
    op.create_table(
        "business_states",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("turn_number", sa.Integer(), server_default="1", nullable=False),
        sa.Column("cash_balance", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("cumulative_revenue", sa.Numeric(precision=14, scale=2), server_default="0.00", nullable=False),
        sa.Column("cumulative_expenses", sa.Numeric(precision=14, scale=2), server_default="0.00", nullable=False),
        sa.Column("monthly_burn_rate", sa.Numeric(precision=14, scale=2), server_default="0.00", nullable=False),
        sa.Column("active_customers", sa.Integer(), server_default="0", nullable=False),
        sa.Column("total_orders", sa.Integer(), server_default="0", nullable=False),
        sa.Column("average_order_value", sa.Numeric(precision=10, scale=2), server_default="0.00", nullable=False),
        sa.Column("customer_acquisition_cost", sa.Numeric(precision=10, scale=2), server_default="0.00", nullable=False),
        sa.Column("customer_retention_rate", sa.Numeric(precision=5, scale=2), server_default="0.00", nullable=False),
        sa.Column("brand_reputation", sa.Numeric(precision=5, scale=2), server_default="50.00", nullable=False),
        sa.Column("market_share", sa.Numeric(precision=5, scale=2), server_default="0.00", nullable=False),
        sa.Column("operational_capacity", sa.Integer(), server_default="100", nullable=False),
        sa.Column("team_morale", sa.Numeric(precision=5, scale=2), server_default="75.00", nullable=False),
        sa.Column("extra_metrics", JSONBType, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.CheckConstraint("turn_number >= 1", name="turn_number_positive"),
        sa.CheckConstraint("cumulative_revenue >= 0", name="cumulative_revenue_non_negative"),
        sa.CheckConstraint("cumulative_expenses >= 0", name="cumulative_expenses_non_negative"),
        sa.CheckConstraint("monthly_burn_rate >= 0", name="monthly_burn_rate_non_negative"),
        sa.CheckConstraint("active_customers >= 0", name="active_customers_non_negative"),
        sa.CheckConstraint("total_orders >= 0", name="total_orders_non_negative"),
        sa.CheckConstraint("average_order_value >= 0", name="average_order_value_non_negative"),
        sa.CheckConstraint("customer_acquisition_cost >= 0", name="cac_non_negative"),
        sa.CheckConstraint(
            "customer_retention_rate >= 0 AND customer_retention_rate <= 100",
            name="retention_rate_range",
        ),
        sa.CheckConstraint(
            "brand_reputation >= 0 AND brand_reputation <= 100",
            name="brand_reputation_range",
        ),
        sa.CheckConstraint(
            "market_share >= 0 AND market_share <= 100",
            name="market_share_range",
        ),
        sa.CheckConstraint("operational_capacity >= 0", name="operational_capacity_non_negative"),
        sa.CheckConstraint(
            "team_morale >= 0 AND team_morale <= 100",
            name="team_morale_range",
        ),
        sa.ForeignKeyConstraint(
            ["session_id"],
            ["game_sessions.id"],
            name="fk_business_states_session_id_game_sessions",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_business_states"),
    )
    op.create_index("ix_business_states_session_id", "business_states", ["session_id"], unique=True)

    # 9. business_metric_snapshots
    op.create_table(
        "business_metric_snapshots",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("turn_number", sa.Integer(), nullable=False),
        sa.Column("cash_balance", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("period_revenue", sa.Numeric(precision=14, scale=2), server_default="0.00", nullable=False),
        sa.Column("period_expenses", sa.Numeric(precision=14, scale=2), server_default="0.00", nullable=False),
        sa.Column("net_profit", sa.Numeric(precision=14, scale=2), server_default="0.00", nullable=False),
        sa.Column("active_customers", sa.Integer(), server_default="0", nullable=False),
        sa.Column("orders_fulfilled", sa.Integer(), server_default="0", nullable=False),
        sa.Column("customer_acquisition_cost", sa.Numeric(precision=10, scale=2), server_default="0.00", nullable=False),
        sa.Column("customer_retention_rate", sa.Numeric(precision=5, scale=2), server_default="0.00", nullable=False),
        sa.Column("brand_reputation", sa.Numeric(precision=5, scale=2), server_default="50.00", nullable=False),
        sa.Column("market_share", sa.Numeric(precision=5, scale=2), server_default="0.00", nullable=False),
        sa.Column("metrics_payload", JSONBType, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.CheckConstraint("turn_number >= 0", name="turn_number_non_negative"),
        sa.CheckConstraint("period_revenue >= 0", name="period_revenue_non_negative"),
        sa.CheckConstraint("period_expenses >= 0", name="period_expenses_non_negative"),
        sa.CheckConstraint("active_customers >= 0", name="active_customers_non_negative"),
        sa.CheckConstraint("orders_fulfilled >= 0", name="orders_fulfilled_non_negative"),
        sa.CheckConstraint("customer_acquisition_cost >= 0", name="cac_non_negative"),
        sa.CheckConstraint(
            "customer_retention_rate >= 0 AND customer_retention_rate <= 100",
            name="retention_rate_range",
        ),
        sa.CheckConstraint(
            "brand_reputation >= 0 AND brand_reputation <= 100",
            name="brand_reputation_range",
        ),
        sa.CheckConstraint(
            "market_share >= 0 AND market_share <= 100",
            name="market_share_range",
        ),
        sa.ForeignKeyConstraint(
            ["session_id"],
            ["game_sessions.id"],
            name="fk_business_metric_snapshots_session_id_game_sessions",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_business_metric_snapshots"),
        sa.UniqueConstraint("session_id", "turn_number", name="uq_snapshots_session_turn"),
    )
    op.create_index("ix_business_metric_snapshots_session_id", "business_metric_snapshots", ["session_id"], unique=False)

    # 10. campaigns
    op.create_table(
        "campaigns",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("mission_id", sa.Uuid(), nullable=True),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column("objective", sa.String(length=60), nullable=False),
        sa.Column("target_segment", sa.String(length=100), nullable=False),
        sa.Column("total_budget", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("spent_budget", sa.Numeric(precision=14, scale=2), server_default="0.00", nullable=False),
        sa.Column("start_turn", sa.Integer(), nullable=False),
        sa.Column("end_turn", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(length=30), server_default="draft", nullable=False),
        sa.Column("performance_summary", JSONBType, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.CheckConstraint(
            "objective IN ('awareness', 'acquisition', 'retention', 'reactivation', 'crisis_recovery')",
            name="objective_valid",
        ),
        sa.CheckConstraint("total_budget > 0", name="total_budget_positive"),
        sa.CheckConstraint("spent_budget >= 0", name="spent_budget_non_negative"),
        sa.CheckConstraint("spent_budget <= total_budget", name="spent_within_budget"),
        sa.CheckConstraint("start_turn >= 1", name="start_turn_positive"),
        sa.CheckConstraint("end_turn IS NULL OR end_turn >= start_turn", name="end_turn_after_start"),
        sa.CheckConstraint(
            "status IN ('draft', 'active', 'paused', 'completed', 'cancelled')",
            name="status_valid",
        ),
        sa.ForeignKeyConstraint(
            ["mission_id"],
            ["missions.id"],
            name="fk_campaigns_mission_id_missions",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["session_id"],
            ["game_sessions.id"],
            name="fk_campaigns_session_id_game_sessions",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_campaigns"),
    )
    op.create_index("ix_campaigns_session_id", "campaigns", ["session_id"], unique=False)
    op.create_index("ix_campaigns_mission_id", "campaigns", ["mission_id"], unique=False)
    op.create_index("ix_campaigns_status", "campaigns", ["status"], unique=False)

    # 11. campaign_allocations
    op.create_table(
        "campaign_allocations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("campaign_id", sa.Uuid(), nullable=False),
        sa.Column("channel", sa.String(length=60), nullable=False),
        sa.Column("allocated_amount", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("allocation_percentage", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("estimated_reach", sa.Integer(), server_default="0", nullable=False),
        sa.Column("actual_conversions", sa.Integer(), server_default="0", nullable=False),
        sa.Column("actual_roi", sa.Numeric(precision=8, scale=2), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.CheckConstraint(
            "channel IN ('social_media', 'search_ads', 'influencer', 'referral', 'local_events', 'discount_coupons', 'pr_media')",
            name="channel_valid",
        ),
        sa.CheckConstraint("allocated_amount >= 0", name="allocated_amount_non_negative"),
        sa.CheckConstraint(
            "allocation_percentage >= 0 AND allocation_percentage <= 100",
            name="allocation_percentage_range",
        ),
        sa.CheckConstraint("estimated_reach >= 0", name="estimated_reach_non_negative"),
        sa.CheckConstraint("actual_conversions >= 0", name="actual_conversions_non_negative"),
        sa.ForeignKeyConstraint(
            ["campaign_id"],
            ["campaigns.id"],
            name="fk_campaign_allocations_campaign_id_campaigns",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_campaign_allocations"),
        sa.UniqueConstraint("campaign_id", "channel", name="uq_campaign_allocations_channel"),
    )
    op.create_index("ix_campaign_allocations_campaign_id", "campaign_allocations", ["campaign_id"], unique=False)

    # 12. crisis_events
    op.create_table(
        "crisis_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("mission_id", sa.Uuid(), nullable=True),
        sa.Column("crisis_code", sa.String(length=60), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("severity", sa.String(length=20), nullable=False),
        sa.Column("triggered_turn", sa.Integer(), nullable=False),
        sa.Column("resolved_turn", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(length=30), server_default="active", nullable=False),
        sa.Column("impact_summary", JSONBType, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.CheckConstraint("severity IN ('low', 'medium', 'high', 'critical')", name="severity_valid"),
        sa.CheckConstraint("triggered_turn >= 1", name="triggered_turn_positive"),
        sa.CheckConstraint(
            "resolved_turn IS NULL OR resolved_turn >= triggered_turn",
            name="resolved_after_triggered",
        ),
        sa.CheckConstraint(
            "status IN ('active', 'mitigated', 'resolved', 'escalated', 'expired')",
            name="status_valid",
        ),
        sa.ForeignKeyConstraint(
            ["mission_id"],
            ["missions.id"],
            name="fk_crisis_events_mission_id_missions",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["session_id"],
            ["game_sessions.id"],
            name="fk_crisis_events_session_id_game_sessions",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_crisis_events"),
    )
    op.create_index("ix_crisis_events_session_id", "crisis_events", ["session_id"], unique=False)
    op.create_index("ix_crisis_events_status", "crisis_events", ["status"], unique=False)

    # 13. student_decisions
    op.create_table(
        "student_decisions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("mission_id", sa.Uuid(), nullable=True),
        sa.Column("crisis_event_id", sa.Uuid(), nullable=True),
        sa.Column("turn_number", sa.Integer(), nullable=False),
        sa.Column("decision_type", sa.String(length=50), nullable=False),
        sa.Column("summary", sa.String(length=300), nullable=False),
        sa.Column("rationale", sa.Text(), nullable=True),
        sa.Column("financial_impact", sa.Numeric(precision=14, scale=2), server_default="0.00", nullable=False),
        sa.Column("decision_payload", JSONBType, nullable=False),
        sa.Column("outcome_payload", JSONBType, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.CheckConstraint("turn_number >= 1", name="turn_number_positive"),
        sa.CheckConstraint(
            "decision_type IN ('pricing', 'marketing', 'operations', 'hiring', 'funding', 'crisis_response', 'product', 'strategy')",
            name="decision_type_valid",
        ),
        sa.ForeignKeyConstraint(
            ["crisis_event_id"],
            ["crisis_events.id"],
            name="fk_student_decisions_crisis_event_id_crisis_events",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["mission_id"],
            ["missions.id"],
            name="fk_student_decisions_mission_id_missions",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["session_id"],
            ["game_sessions.id"],
            name="fk_student_decisions_session_id_game_sessions",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_student_decisions_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_student_decisions"),
    )
    op.create_index("ix_student_decisions_session_id", "student_decisions", ["session_id"], unique=False)
    op.create_index("ix_student_decisions_user_id", "student_decisions", ["user_id"], unique=False)
    op.create_index("ix_student_decisions_mission_id", "student_decisions", ["mission_id"], unique=False)
    op.create_index("ix_student_decisions_crisis_event_id", "student_decisions", ["crisis_event_id"], unique=False)
    op.create_index("ix_student_decisions_decision_type", "student_decisions", ["decision_type"], unique=False)
    op.create_index(
        "ix_student_decisions_session_turn",
        "student_decisions",
        ["session_id", "turn_number"],
        unique=False,
    )

    # 14. stakeholder_reports
    op.create_table(
        "stakeholder_reports",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("crisis_event_id", sa.Uuid(), nullable=True),
        sa.Column("turn_number", sa.Integer(), nullable=False),
        sa.Column("stakeholder_role", sa.String(length=60), nullable=False),
        sa.Column("stakeholder_name", sa.String(length=120), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("sentiment", sa.String(length=20), server_default="neutral", nullable=False),
        sa.Column("is_read", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.CheckConstraint("turn_number >= 1", name="turn_number_positive"),
        sa.CheckConstraint(
            "stakeholder_role IN ('investor', 'co_founder', 'operations_lead', 'marketing_lead', 'customer_voice', 'board_member', 'regulator')",
            name="stakeholder_role_valid",
        ),
        sa.CheckConstraint(
            "sentiment IN ('positive', 'neutral', 'concerned', 'critical')",
            name="sentiment_valid",
        ),
        sa.ForeignKeyConstraint(
            ["crisis_event_id"],
            ["crisis_events.id"],
            name="fk_stakeholder_reports_crisis_event_id_crisis_events",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["session_id"],
            ["game_sessions.id"],
            name="fk_stakeholder_reports_session_id_game_sessions",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_stakeholder_reports"),
    )
    op.create_index("ix_stakeholder_reports_session_id", "stakeholder_reports", ["session_id"], unique=False)
    op.create_index("ix_stakeholder_reports_crisis_event_id", "stakeholder_reports", ["crisis_event_id"], unique=False)

    # 15. agent_interactions
    op.create_table(
        "agent_interactions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("mission_id", sa.Uuid(), nullable=True),
        sa.Column("turn_number", sa.Integer(), server_default="1", nullable=False),
        sa.Column("agent_type", sa.String(length=50), nullable=False),
        sa.Column("interaction_type", sa.String(length=40), server_default="chat", nullable=False),
        sa.Column("user_prompt", sa.Text(), nullable=False),
        sa.Column("agent_response", sa.Text(), nullable=False),
        sa.Column("context_snapshot", JSONBType, nullable=False),
        sa.Column("tokens_used", sa.Integer(), nullable=True),
        sa.Column("latency_ms", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.CheckConstraint("turn_number >= 1", name="turn_number_positive"),
        sa.CheckConstraint(
            "agent_type IN ('orchestrator', 'mentor', 'market_analyst', 'boardroom_challenger', 'evaluator')",
            name="agent_type_valid",
        ),
        sa.CheckConstraint(
            "interaction_type IN ('chat', 'hint', 'feedback', 'crisis_briefing', 'debrief')",
            name="interaction_type_valid",
        ),
        sa.CheckConstraint(
            "tokens_used IS NULL OR tokens_used >= 0",
            name="tokens_used_non_negative",
        ),
        sa.CheckConstraint(
            "latency_ms IS NULL OR latency_ms >= 0",
            name="latency_ms_non_negative",
        ),
        sa.ForeignKeyConstraint(
            ["mission_id"],
            ["missions.id"],
            name="fk_agent_interactions_mission_id_missions",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["session_id"],
            ["game_sessions.id"],
            name="fk_agent_interactions_session_id_game_sessions",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_agent_interactions_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_agent_interactions"),
    )
    op.create_index("ix_agent_interactions_session_id", "agent_interactions", ["session_id"], unique=False)
    op.create_index("ix_agent_interactions_user_id", "agent_interactions", ["user_id"], unique=False)
    op.create_index("ix_agent_interactions_agent_type", "agent_interactions", ["agent_type"], unique=False)
    op.create_index(
        "ix_agent_interactions_session_agent_created",
        "agent_interactions",
        ["session_id", "agent_type", "created_at"],
        unique=False,
    )

    # 16. learning_evaluations
    op.create_table(
        "learning_evaluations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("decision_id", sa.Uuid(), nullable=True),
        sa.Column("concept_id", sa.Uuid(), nullable=True),
        sa.Column("evaluation_scope", sa.String(length=40), nullable=False),
        sa.Column("score", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("mastery_level", sa.String(length=30), nullable=False),
        sa.Column("strengths", sa.Text(), nullable=True),
        sa.Column("improvements", sa.Text(), nullable=True),
        sa.Column("rubric_breakdown", JSONBType, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.CheckConstraint(
            "evaluation_scope IN ('decision', 'mission', 'concept', 'crisis', 'session_final')",
            name="evaluation_scope_valid",
        ),
        sa.CheckConstraint("score >= 0 AND score <= 100", name="score_range"),
        sa.CheckConstraint(
            "mastery_level IN ('novice', 'developing', 'proficient', 'mastery')",
            name="mastery_level_valid",
        ),
        sa.ForeignKeyConstraint(
            ["concept_id"],
            ["business_concepts.id"],
            name="fk_learning_evaluations_concept_id_business_concepts",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["decision_id"],
            ["student_decisions.id"],
            name="fk_learning_evaluations_decision_id_student_decisions",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["session_id"],
            ["game_sessions.id"],
            name="fk_learning_evaluations_session_id_game_sessions",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_learning_evaluations_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_learning_evaluations"),
    )
    op.create_index("ix_learning_evaluations_session_id", "learning_evaluations", ["session_id"], unique=False)
    op.create_index("ix_learning_evaluations_user_id", "learning_evaluations", ["user_id"], unique=False)
    op.create_index("ix_learning_evaluations_decision_id", "learning_evaluations", ["decision_id"], unique=False)
    op.create_index("ix_learning_evaluations_concept_id", "learning_evaluations", ["concept_id"], unique=False)

    # 17. session_results
    op.create_table(
        "session_results",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("scenario_id", sa.Uuid(), nullable=False),
        sa.Column("final_cash_balance", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("total_revenue", sa.Numeric(precision=14, scale=2), server_default="0.00", nullable=False),
        sa.Column("total_profit", sa.Numeric(precision=14, scale=2), server_default="0.00", nullable=False),
        sa.Column("final_market_share", sa.Numeric(precision=5, scale=2), server_default="0.00", nullable=False),
        sa.Column("overall_score", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("financial_score", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("marketing_score", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("crisis_score", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("learning_mastery_score", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("outcome_status", sa.String(length=30), nullable=False),
        sa.Column("executive_summary", sa.Text(), nullable=True),
        sa.Column("highlights_json", JSONBType, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.CheckConstraint("total_revenue >= 0", name="total_revenue_non_negative"),
        sa.CheckConstraint(
            "final_market_share >= 0 AND final_market_share <= 100",
            name="final_market_share_range",
        ),
        sa.CheckConstraint("overall_score >= 0 AND overall_score <= 100", name="overall_score_range"),
        sa.CheckConstraint("financial_score >= 0 AND financial_score <= 100", name="financial_score_range"),
        sa.CheckConstraint("marketing_score >= 0 AND marketing_score <= 100", name="marketing_score_range"),
        sa.CheckConstraint("crisis_score >= 0 AND crisis_score <= 100", name="crisis_score_range"),
        sa.CheckConstraint(
            "learning_mastery_score >= 0 AND learning_mastery_score <= 100",
            name="learning_mastery_score_range",
        ),
        sa.CheckConstraint(
            "outcome_status IN ('thriving', 'sustainable', 'struggling', 'bankrupt', 'incomplete')",
            name="outcome_status_valid",
        ),
        sa.ForeignKeyConstraint(
            ["scenario_id"],
            ["scenarios.id"],
            name="fk_session_results_scenario_id_scenarios",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["session_id"],
            ["game_sessions.id"],
            name="fk_session_results_session_id_game_sessions",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_session_results_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_session_results"),
    )
    op.create_index("ix_session_results_session_id", "session_results", ["session_id"], unique=True)
    op.create_index("ix_session_results_user_id", "session_results", ["user_id"], unique=False)
    op.create_index("ix_session_results_scenario_id", "session_results", ["scenario_id"], unique=False)


def downgrade() -> None:
    """Drop all 17 VentureVerse tables in reverse dependency order."""
    op.drop_table("session_results")
    op.drop_table("learning_evaluations")
    op.drop_table("agent_interactions")
    op.drop_table("stakeholder_reports")
    op.drop_table("student_decisions")
    op.drop_table("crisis_events")
    op.drop_table("campaign_allocations")
    op.drop_table("campaigns")
    op.drop_table("business_metric_snapshots")
    op.drop_table("business_states")
    op.drop_table("game_sessions")
    op.drop_table("missions")
    op.drop_table("concept_relationships")
    op.drop_table("business_concepts")
    op.drop_table("scenarios")
    op.drop_table("learner_profiles")
    op.drop_table("users")
