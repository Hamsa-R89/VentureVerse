"""Add learner_reflections, session_mission_progress, and evaluation versioning columns.

Revision ID: 20261212_0007
Revises: 20261212_0006
Create Date: 2026-12-12 19:15:00
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "20261212_0007"
down_revision: str | Sequence[str] | None = "20261212_0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

JSONBType = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql")


def upgrade() -> None:
    """Create learner_reflections and session_mission_progress, and add versioning to learning_evaluations."""
    # 1. learner_reflections
    op.create_table(
        "learner_reflections",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("mission_id", sa.Uuid(), nullable=True),
        sa.Column("decision_id", sa.Uuid(), nullable=True),
        sa.Column("decision_made", sa.Text(), nullable=False),
        sa.Column("decision_reasoning", sa.Text(), nullable=False),
        sa.Column("expected_outcome", sa.Text(), nullable=False),
        sa.Column("actual_outcome", sa.Text(), nullable=False),
        sa.Column("key_learning", sa.Text(), nullable=False),
        sa.Column("next_time_change", sa.Text(), nullable=False),
        sa.Column("revision_number", sa.Integer(), server_default="1", nullable=False),
        sa.Column("revision_history", JSONBType, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.CheckConstraint("revision_number >= 1", name="revision_number_positive"),
        sa.ForeignKeyConstraint(
            ["decision_id"],
            ["student_decisions.id"],
            name="fk_learner_reflections_decision_id_student_decisions",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["mission_id"],
            ["missions.id"],
            name="fk_learner_reflections_mission_id_missions",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["session_id"],
            ["game_sessions.id"],
            name="fk_learner_reflections_session_id_game_sessions",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_learner_reflections_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_learner_reflections"),
    )
    op.create_index("ix_learner_reflections_session_id", "learner_reflections", ["session_id"], unique=False)
    op.create_index("ix_learner_reflections_user_id", "learner_reflections", ["user_id"], unique=False)
    op.create_index("ix_learner_reflections_mission_id", "learner_reflections", ["mission_id"], unique=False)
    op.create_index("ix_learner_reflections_decision_id", "learner_reflections", ["decision_id"], unique=False)

    # 2. session_mission_progress
    op.create_table(
        "session_mission_progress",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("mission_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("status", sa.String(length=30), server_default="locked", nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completion_evidence", JSONBType, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.CheckConstraint("status IN ('locked', 'in_progress', 'completed')", name="status_valid"),
        sa.ForeignKeyConstraint(
            ["mission_id"],
            ["missions.id"],
            name="fk_session_mission_progress_mission_id_missions",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["session_id"],
            ["game_sessions.id"],
            name="fk_session_mission_progress_session_id_game_sessions",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_session_mission_progress_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_session_mission_progress"),
        sa.UniqueConstraint("session_id", "mission_id", name="uq_session_mission_progress_session_mission"),
    )
    op.create_index("ix_session_mission_progress_session_id", "session_mission_progress", ["session_id"], unique=False)
    op.create_index("ix_session_mission_progress_mission_id", "session_mission_progress", ["mission_id"], unique=False)
    op.create_index("ix_session_mission_progress_user_id", "session_mission_progress", ["user_id"], unique=False)

    # 3. Extend learning_evaluations with reflection link, duplicate submission hash, and versioning
    with op.batch_alter_table("learning_evaluations") as batch_op:
        batch_op.add_column(sa.Column("reflection_id", sa.Uuid(), nullable=True))
        batch_op.add_column(sa.Column("supersedes_evaluation_id", sa.Uuid(), nullable=True))
        batch_op.add_column(sa.Column("source_submission_hash", sa.String(length=64), nullable=True))
        batch_op.add_column(sa.Column("evaluation_version", sa.Integer(), server_default="1", nullable=False))
        batch_op.add_column(sa.Column("is_latest", sa.Boolean(), server_default="true", nullable=False))
        batch_op.create_index("ix_learning_evaluations_reflection_id", ["reflection_id"], unique=False)
        batch_op.create_index("ix_learning_evaluations_is_latest", ["is_latest"], unique=False)
        batch_op.create_foreign_key(
            "fk_learning_evaluations_reflection_id_learner_reflections",
            "learner_reflections",
            ["reflection_id"],
            ["id"],
            ondelete="SET NULL",
        )
        batch_op.create_foreign_key(
            "fk_learning_evaluations_supersedes_id",
            "learning_evaluations",
            ["supersedes_evaluation_id"],
            ["id"],
            ondelete="SET NULL",
        )
        batch_op.create_check_constraint("evaluation_version_positive", "evaluation_version >= 1")
        batch_op.create_unique_constraint(
            "uq_learning_evaluations_session_submission_hash",
            ["session_id", "source_submission_hash"],
        )


def downgrade() -> None:
    """Revert Phase 8 schema additions cleanly."""
    with op.batch_alter_table("learning_evaluations") as batch_op:
        batch_op.drop_constraint("uq_learning_evaluations_session_submission_hash", type_="unique")
        batch_op.drop_constraint("evaluation_version_positive", type_="check")
        batch_op.drop_constraint(
            "fk_learning_evaluations_supersedes_id",
            type_="foreignkey",
        )
        batch_op.drop_constraint(
            "fk_learning_evaluations_reflection_id_learner_reflections",
            type_="foreignkey",
        )
        batch_op.drop_index("ix_learning_evaluations_is_latest")
        batch_op.drop_index("ix_learning_evaluations_reflection_id")
        batch_op.drop_column("is_latest")
        batch_op.drop_column("evaluation_version")
        batch_op.drop_column("source_submission_hash")
        batch_op.drop_column("supersedes_evaluation_id")
        batch_op.drop_column("reflection_id")

    op.drop_table("session_mission_progress")
    op.drop_table("learner_reflections")
