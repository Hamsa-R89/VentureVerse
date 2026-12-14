"""Add persistent 3D game progression and challenge run tables.

Revision ID: 20261214_0013
Revises: 20261213_0012
Create Date: 2026-12-14 16:32:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20261214_0013"
down_revision: str | None = "20261213_0012"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _json_type() -> sa.JSON:
    return sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql")


def upgrade() -> None:
    op.create_table(
        "game_player_progress",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("level", sa.Integer(), server_default="1", nullable=False),
        sa.Column("xp", sa.Integer(), server_default="0", nullable=False),
        sa.Column("hq_tier", sa.Integer(), server_default="1", nullable=False),
        sa.Column("hq_theme", sa.String(length=30), server_default="emerald", nullable=False),
        sa.Column("unlocked_districts_json", _json_type(), nullable=False),
        sa.Column("unlocked_buildings_json", _json_type(), nullable=False),
        sa.Column("achievements_json", _json_type(), nullable=False),
        sa.Column("total_runs", sa.Integer(), server_default="0", nullable=False),
        sa.Column("best_score", sa.Integer(), server_default="0", nullable=False),
        sa.Column("total_customers_acquired", sa.Integer(), server_default="0", nullable=False),
        sa.Column("total_funding_raised_inr", sa.Numeric(precision=14, scale=2), server_default="0.00", nullable=False),
        sa.Column("daily_challenge_date", sa.Date(), nullable=True),
        sa.Column("daily_challenge_completed", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("level >= 1", name="ck_game_player_progress_level_positive"),
        sa.CheckConstraint("xp >= 0", name="ck_game_player_progress_xp_non_negative"),
        sa.CheckConstraint("hq_tier >= 1 AND hq_tier <= 5", name="ck_game_player_progress_hq_tier_range"),
        sa.CheckConstraint(
            "hq_theme IN ('emerald', 'cyan', 'violet', 'gold')",
            name="ck_game_player_progress_hq_theme_valid",
        ),
        sa.CheckConstraint("total_runs >= 0", name="ck_game_player_progress_total_runs_non_negative"),
        sa.CheckConstraint("best_score >= 0", name="ck_game_player_progress_best_score_non_negative"),
        sa.CheckConstraint("total_customers_acquired >= 0", name="ck_game_player_progress_total_customers_non_negative"),
        sa.CheckConstraint("total_funding_raised_inr >= 0", name="ck_game_player_progress_total_funding_non_negative"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", name="uq_game_player_progress_user_id"),
    )
    op.create_index("ix_game_player_progress_user_id", "game_player_progress", ["user_id"], unique=True)

    op.create_table(
        "game_challenge_runs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("session_id", sa.Uuid(), nullable=True),
        sa.Column("startup_id", sa.Uuid(), nullable=True),
        sa.Column("idempotency_key", sa.String(length=80), nullable=False),
        sa.Column("challenge_mode", sa.String(length=40), nullable=False),
        sa.Column("environment_code", sa.String(length=40), nullable=False),
        sa.Column("score", sa.Integer(), nullable=False),
        sa.Column("distance_meters", sa.Integer(), nullable=False),
        sa.Column("customers_collected", sa.Integer(), nullable=False),
        sa.Column("investors_collected", sa.Integer(), nullable=False),
        sa.Column("funding_raised_inr", sa.Numeric(precision=14, scale=2), server_default="0.00", nullable=False),
        sa.Column("obstacles_hit", sa.Integer(), nullable=False),
        sa.Column("survived", sa.Boolean(), nullable=False),
        sa.Column("objectives_completed", sa.Integer(), nullable=False),
        sa.Column("xp_awarded", sa.Integer(), nullable=False),
        sa.Column("achievements_unlocked_json", _json_type(), nullable=False),
        sa.Column("events_triggered_json", _json_type(), nullable=False),
        sa.Column("learning_feedback_json", _json_type(), nullable=False),
        sa.Column("extra_payload_json", _json_type(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint(
            "challenge_mode IN ('startup_rush', 'customer_acquisition', 'investor_funding', "
            "'cashflow_survival', 'compliance_run', 'competitor_avoidance', 'business_crisis', 'final_founder')",
            name="ck_game_challenge_runs_challenge_mode_valid",
        ),
        sa.CheckConstraint(
            "environment_code IN ('startup_city', 'financial_district', 'technology_park', "
            "'retail_restaurant', 'investor_district', 'corporate_district')",
            name="ck_game_challenge_runs_environment_code_valid",
        ),
        sa.CheckConstraint("score >= 0", name="ck_game_challenge_runs_score_non_negative"),
        sa.CheckConstraint("distance_meters >= 0", name="ck_game_challenge_runs_distance_non_negative"),
        sa.CheckConstraint("xp_awarded >= 0", name="ck_game_challenge_runs_xp_awarded_non_negative"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["session_id"], ["game_sessions.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["startup_id"], ["startups.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "idempotency_key", name="uq_game_challenge_runs_user_idempotency"),
    )
    op.create_index("ix_game_challenge_runs_user_id", "game_challenge_runs", ["user_id"])
    op.create_index("ix_game_challenge_runs_session_id", "game_challenge_runs", ["session_id"])
    op.create_index("ix_game_challenge_runs_startup_id", "game_challenge_runs", ["startup_id"])
    op.create_index("ix_game_challenge_runs_challenge_mode", "game_challenge_runs", ["challenge_mode"])
    op.create_index("ix_game_challenge_runs_environment_code", "game_challenge_runs", ["environment_code"])


def downgrade() -> None:
    op.drop_index("ix_game_challenge_runs_environment_code", table_name="game_challenge_runs")
    op.drop_index("ix_game_challenge_runs_challenge_mode", table_name="game_challenge_runs")
    op.drop_index("ix_game_challenge_runs_startup_id", table_name="game_challenge_runs")
    op.drop_index("ix_game_challenge_runs_session_id", table_name="game_challenge_runs")
    op.drop_index("ix_game_challenge_runs_user_id", table_name="game_challenge_runs")
    op.drop_table("game_challenge_runs")

    op.drop_index("ix_game_player_progress_user_id", table_name="game_player_progress")
    op.drop_table("game_player_progress")
