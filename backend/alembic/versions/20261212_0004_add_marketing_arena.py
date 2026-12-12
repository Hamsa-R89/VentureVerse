"""Add Marketing Arena catalog tables, execution results, and campaign launch idempotency.

Revision ID: 20261212_0004
Revises: 20261212_0003
Create Date: 2026-12-12 18:30:00
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "20261212_0004"
down_revision: str | Sequence[str] | None = "20261212_0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

JSONBType = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql")


def upgrade() -> None:
    """Create marketing_audiences, marketing_channels, campaign_execution_results, and extend campaigns/allocations."""
    # 1. marketing_audiences
    op.create_table(
        "marketing_audiences",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("slug", sa.String(length=60), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("estimated_market_size", sa.Integer(), nullable=False),
        sa.Column("avg_order_value", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("orders_per_customer", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("response_multiplier", sa.Numeric(precision=5, scale=2), server_default="1.00", nullable=False),
        sa.Column("channel_affinities", JSONBType, nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.CheckConstraint("estimated_market_size > 0", name="market_size_positive"),
        sa.CheckConstraint("avg_order_value > 0", name="avg_order_value_positive"),
        sa.CheckConstraint("orders_per_customer > 0", name="orders_per_customer_positive"),
        sa.CheckConstraint("response_multiplier > 0", name="response_multiplier_positive"),
        sa.PrimaryKeyConstraint("id", name="pk_marketing_audiences"),
    )
    op.create_index("ix_marketing_audiences_slug", "marketing_audiences", ["slug"], unique=True)
    op.create_index("ix_marketing_audiences_is_active", "marketing_audiences", ["is_active"], unique=False)

    # 2. marketing_channels
    op.create_table(
        "marketing_channels",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("slug", sa.String(length=60), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("cpm_inr", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("base_ctr_percent", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("base_conversion_rate_percent", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("reach_ratio", sa.Numeric(precision=4, scale=2), server_default="0.75", nullable=False),
        sa.Column("min_allocation_inr", sa.Numeric(precision=12, scale=2), server_default="1000.00", nullable=False),
        sa.Column("max_allocation_inr", sa.Numeric(precision=12, scale=2), server_default="100000.00", nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.CheckConstraint("cpm_inr > 0", name="cpm_positive"),
        sa.CheckConstraint("base_ctr_percent > 0 AND base_ctr_percent <= 100", name="ctr_range"),
        sa.CheckConstraint(
            "base_conversion_rate_percent > 0 AND base_conversion_rate_percent <= 100",
            name="conversion_rate_range",
        ),
        sa.CheckConstraint("reach_ratio > 0 AND reach_ratio <= 1", name="reach_ratio_range"),
        sa.CheckConstraint("min_allocation_inr >= 0", name="min_allocation_non_negative"),
        sa.CheckConstraint("max_allocation_inr > 0", name="max_allocation_positive"),
        sa.PrimaryKeyConstraint("id", name="pk_marketing_channels"),
    )
    op.create_index("ix_marketing_channels_slug", "marketing_channels", ["slug"], unique=True)
    op.create_index("ix_marketing_channels_is_active", "marketing_channels", ["is_active"], unique=False)

    # 3. Extend campaigns
    with op.batch_alter_table("campaigns") as batch_op:
        batch_op.add_column(sa.Column("user_id", sa.Uuid(), nullable=True))
        batch_op.add_column(sa.Column("audience_id", sa.Uuid(), nullable=True))
        batch_op.add_column(sa.Column("decision_id", sa.Uuid(), nullable=True))
        batch_op.add_column(sa.Column("launch_idempotency_key", sa.String(length=128), nullable=True))
        batch_op.add_column(sa.Column("launched_at", sa.DateTime(timezone=True), nullable=True))
        batch_op.create_index("ix_campaigns_user_id", ["user_id"], unique=False)
        batch_op.create_index("ix_campaigns_audience_id", ["audience_id"], unique=False)
        batch_op.create_foreign_key("fk_campaigns_user_id_users", "users", ["user_id"], ["id"], ondelete="CASCADE")
        batch_op.create_foreign_key(
            "fk_campaigns_audience_id_marketing_audiences",
            "marketing_audiences",
            ["audience_id"],
            ["id"],
            ondelete="SET NULL",
        )
        batch_op.create_foreign_key(
            "fk_campaigns_decision_id_student_decisions",
            "student_decisions",
            ["decision_id"],
            ["id"],
            ondelete="SET NULL",
        )
        batch_op.create_unique_constraint(
            "uq_campaigns_session_launch_idempotency",
            ["session_id", "launch_idempotency_key"],
        )

    # 4. Extend campaign_allocations (add content_marketing channel + estimated/actual metrics)
    with op.batch_alter_table("campaign_allocations") as batch_op:
        batch_op.drop_constraint("channel_valid", type_="check")
        batch_op.create_check_constraint(
            "channel_valid",
            "channel IN ('social_media', 'search_ads', 'influencer', 'referral', 'local_events', 'discount_coupons', 'pr_media', 'content_marketing')",
        )
        batch_op.add_column(sa.Column("estimated_impressions", sa.Integer(), server_default="0", nullable=False))
        batch_op.add_column(sa.Column("estimated_clicks", sa.Integer(), server_default="0", nullable=False))
        batch_op.add_column(sa.Column("estimated_conversions", sa.Integer(), server_default="0", nullable=False))
        batch_op.add_column(sa.Column("actual_impressions", sa.Integer(), server_default="0", nullable=False))
        batch_op.add_column(sa.Column("actual_clicks", sa.Integer(), server_default="0", nullable=False))
        batch_op.add_column(
            sa.Column("conversion_rate_percent", sa.Numeric(precision=5, scale=2), server_default="0.00", nullable=False)
        )
        batch_op.add_column(sa.Column("actual_cac", sa.Numeric(precision=10, scale=2), nullable=True))
        batch_op.add_column(
            sa.Column("actual_revenue", sa.Numeric(precision=14, scale=2), server_default="0.00", nullable=False)
        )
        batch_op.create_check_constraint("estimated_impressions_non_negative", "estimated_impressions >= 0")
        batch_op.create_check_constraint("estimated_clicks_non_negative", "estimated_clicks >= 0")
        batch_op.create_check_constraint("estimated_conversions_non_negative", "estimated_conversions >= 0")
        batch_op.create_check_constraint("actual_impressions_non_negative", "actual_impressions >= 0")
        batch_op.create_check_constraint("actual_clicks_non_negative", "actual_clicks >= 0")
        batch_op.create_check_constraint("actual_revenue_non_negative", "actual_revenue >= 0")
        batch_op.create_check_constraint(
            "conversion_rate_range",
            "conversion_rate_percent >= 0 AND conversion_rate_percent <= 100",
        )

    # 5. campaign_execution_results
    op.create_table(
        "campaign_execution_results",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("campaign_id", sa.Uuid(), nullable=False),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("executed_turn", sa.Integer(), nullable=False),
        sa.Column("total_spent", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("total_impressions", sa.Integer(), server_default="0", nullable=False),
        sa.Column("total_reach", sa.Integer(), server_default="0", nullable=False),
        sa.Column("total_clicks", sa.Integer(), server_default="0", nullable=False),
        sa.Column("blended_conversion_rate", sa.Numeric(precision=5, scale=2), server_default="0.00", nullable=False),
        sa.Column("customers_acquired", sa.Integer(), server_default="0", nullable=False),
        sa.Column("blended_cac", sa.Numeric(precision=10, scale=2), server_default="0.00", nullable=False),
        sa.Column("demand_generated", sa.Integer(), server_default="0", nullable=False),
        sa.Column("orders_fulfilled", sa.Integer(), server_default="0", nullable=False),
        sa.Column("unfulfilled_orders", sa.Integer(), server_default="0", nullable=False),
        sa.Column("attributable_revenue", sa.Numeric(precision=14, scale=2), server_default="0.00", nullable=False),
        sa.Column("marketing_roi", sa.Numeric(precision=8, scale=2), server_default="0.00", nullable=False),
        sa.Column("cash_before", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("cash_after", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("satisfaction_before", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("satisfaction_after", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("capacity_constrained", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("insights_json", JSONBType, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.CheckConstraint("executed_turn >= 1", name="executed_turn_positive"),
        sa.CheckConstraint("total_spent >= 0", name="total_spent_non_negative"),
        sa.CheckConstraint("total_impressions >= 0", name="total_impressions_non_negative"),
        sa.CheckConstraint("total_reach >= 0", name="total_reach_non_negative"),
        sa.CheckConstraint("total_clicks >= 0", name="total_clicks_non_negative"),
        sa.CheckConstraint(
            "blended_conversion_rate >= 0 AND blended_conversion_rate <= 100",
            name="blended_conversion_rate_range",
        ),
        sa.CheckConstraint("customers_acquired >= 0", name="customers_acquired_non_negative"),
        sa.CheckConstraint("blended_cac >= 0", name="blended_cac_non_negative"),
        sa.CheckConstraint("demand_generated >= 0", name="demand_generated_non_negative"),
        sa.CheckConstraint("orders_fulfilled >= 0", name="orders_fulfilled_non_negative"),
        sa.CheckConstraint("unfulfilled_orders >= 0", name="unfulfilled_orders_non_negative"),
        sa.CheckConstraint("attributable_revenue >= 0", name="attributable_revenue_non_negative"),
        sa.CheckConstraint(
            "satisfaction_before >= 0 AND satisfaction_before <= 100",
            name="satisfaction_before_range",
        ),
        sa.CheckConstraint(
            "satisfaction_after >= 0 AND satisfaction_after <= 100",
            name="satisfaction_after_range",
        ),
        sa.ForeignKeyConstraint(
            ["campaign_id"],
            ["campaigns.id"],
            name="fk_campaign_execution_results_campaign_id_campaigns",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["session_id"],
            ["game_sessions.id"],
            name="fk_campaign_execution_results_session_id_game_sessions",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_campaign_execution_results_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_campaign_execution_results"),
    )
    op.create_index("ix_campaign_execution_results_campaign_id", "campaign_execution_results", ["campaign_id"], unique=True)
    op.create_index("ix_campaign_execution_results_session_id", "campaign_execution_results", ["session_id"], unique=False)
    op.create_index("ix_campaign_execution_results_user_id", "campaign_execution_results", ["user_id"], unique=False)


def downgrade() -> None:
    """Revert Phase 5 Marketing Arena schema additions cleanly."""
    op.drop_table("campaign_execution_results")

    with op.batch_alter_table("campaign_allocations") as batch_op:
        batch_op.drop_constraint("conversion_rate_range", type_="check")
        batch_op.drop_constraint("actual_revenue_non_negative", type_="check")
        batch_op.drop_constraint("actual_clicks_non_negative", type_="check")
        batch_op.drop_constraint("actual_impressions_non_negative", type_="check")
        batch_op.drop_constraint("estimated_conversions_non_negative", type_="check")
        batch_op.drop_constraint("estimated_clicks_non_negative", type_="check")
        batch_op.drop_constraint("estimated_impressions_non_negative", type_="check")
        batch_op.drop_column("actual_revenue")
        batch_op.drop_column("actual_cac")
        batch_op.drop_column("conversion_rate_percent")
        batch_op.drop_column("actual_clicks")
        batch_op.drop_column("actual_impressions")
        batch_op.drop_column("estimated_conversions")
        batch_op.drop_column("estimated_clicks")
        batch_op.drop_column("estimated_impressions")
        batch_op.drop_constraint("channel_valid", type_="check")
        batch_op.create_check_constraint(
            "channel_valid",
            "channel IN ('social_media', 'search_ads', 'influencer', 'referral', 'local_events', 'discount_coupons', 'pr_media')",
        )

    with op.batch_alter_table("campaigns") as batch_op:
        batch_op.drop_constraint("uq_campaigns_session_launch_idempotency", type_="unique")
        batch_op.drop_constraint("fk_campaigns_decision_id_student_decisions", type_="foreignkey")
        batch_op.drop_constraint("fk_campaigns_audience_id_marketing_audiences", type_="foreignkey")
        batch_op.drop_constraint("fk_campaigns_user_id_users", type_="foreignkey")
        batch_op.drop_index("ix_campaigns_audience_id")
        batch_op.drop_index("ix_campaigns_user_id")
        batch_op.drop_column("launched_at")
        batch_op.drop_column("launch_idempotency_key")
        batch_op.drop_column("decision_id")
        batch_op.drop_column("audience_id")
        batch_op.drop_column("user_id")

    op.drop_table("marketing_channels")
    op.drop_table("marketing_audiences")
