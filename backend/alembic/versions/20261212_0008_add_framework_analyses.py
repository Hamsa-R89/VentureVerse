"""Add framework_analyses table for Theory-to-Reality business frameworks (SWOT, Segmentation, Break-Even).

Revision ID: 20261212_0008
Revises: 20261212_0007
Create Date: 2026-12-12 19:20:00
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20261212_0008"
down_revision: str | None = "20261212_0007"
branch_labels: str | None = None
depends_on: str | None = None


def _json_type() -> sa.JSON:
    return sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql")


def upgrade() -> None:
    op.create_table(
        "framework_analyses",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("mission_id", sa.Uuid(), nullable=True),
        sa.Column("framework_type", sa.String(length=40), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("content_json", _json_type(), nullable=False),
        sa.Column("calculated_metrics_json", _json_type(), nullable=False),
        sa.Column("summary_notes", sa.Text(), nullable=False),
        sa.Column("revision_number", sa.Integer(), server_default="1", nullable=False),
        sa.Column("revision_history", _json_type(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.CheckConstraint(
            "framework_type IN ('swot', 'customer_segmentation', 'break_even')",
            name=op.f("ck_framework_analyses_framework_type_valid"),
        ),
        sa.CheckConstraint(
            "revision_number >= 1",
            name=op.f("ck_framework_analyses_framework_revision_number_positive"),
        ),
        sa.ForeignKeyConstraint(
            ["mission_id"],
            ["missions.id"],
            name=op.f("fk_framework_analyses_mission_id_missions"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["session_id"],
            ["game_sessions.id"],
            name=op.f("fk_framework_analyses_session_id_game_sessions"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_framework_analyses_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_framework_analyses")),
    )
    op.create_index(op.f("ix_framework_analyses_session_id"), "framework_analyses", ["session_id"], unique=False)
    op.create_index(op.f("ix_framework_analyses_user_id"), "framework_analyses", ["user_id"], unique=False)
    op.create_index(op.f("ix_framework_analyses_mission_id"), "framework_analyses", ["mission_id"], unique=False)
    op.create_index(op.f("ix_framework_analyses_framework_type"), "framework_analyses", ["framework_type"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_framework_analyses_framework_type"), table_name="framework_analyses")
    op.drop_index(op.f("ix_framework_analyses_mission_id"), table_name="framework_analyses")
    op.drop_index(op.f("ix_framework_analyses_user_id"), table_name="framework_analyses")
    op.drop_index(op.f("ix_framework_analyses_session_id"), table_name="framework_analyses")
    op.drop_table("framework_analyses")
