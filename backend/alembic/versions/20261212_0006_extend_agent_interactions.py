"""Extend agent_interactions for Phase 7 specialized agents and provider metadata.

Revision ID: 20261212_0006
Revises: 20261212_0005
Create Date: 2026-12-12 18:35:00
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "20261212_0006"
down_revision: str | Sequence[str] | None = "20261212_0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Add concept_connector/evaluation types and provider metadata columns to agent_interactions."""
    with op.batch_alter_table("agent_interactions") as batch_op:
        batch_op.drop_constraint("agent_type_valid", type_="check")
        batch_op.drop_constraint("interaction_type_valid", type_="check")
        batch_op.create_check_constraint(
            "agent_type_valid",
            "agent_type IN ('orchestrator', 'concept_connector', 'mentor', 'market_analyst', 'boardroom_challenger', 'evaluator')",
        )
        batch_op.create_check_constraint(
            "interaction_type_valid",
            "interaction_type IN ('chat', 'hint', 'feedback', 'crisis_briefing', 'debrief', 'concept_connection', 'evaluation')",
        )
        batch_op.add_column(sa.Column("provider_model", sa.String(length=100), nullable=True))
        batch_op.add_column(
            sa.Column("status", sa.String(length=30), server_default="succeeded", nullable=False)
        )
        batch_op.create_check_constraint("status_valid", "status IN ('succeeded', 'failed')")


def downgrade() -> None:
    """Revert agent_interactions Phase 7 additions cleanly."""
    with op.batch_alter_table("agent_interactions") as batch_op:
        batch_op.drop_constraint("status_valid", type_="check")
        batch_op.drop_column("status")
        batch_op.drop_column("provider_model")
        batch_op.drop_constraint("interaction_type_valid", type_="check")
        batch_op.drop_constraint("agent_type_valid", type_="check")
        batch_op.create_check_constraint(
            "agent_type_valid",
            "agent_type IN ('orchestrator', 'mentor', 'market_analyst', 'boardroom_challenger', 'evaluator')",
        )
        batch_op.create_check_constraint(
            "interaction_type_valid",
            "interaction_type IN ('chat', 'hint', 'feedback', 'crisis_briefing', 'debrief')",
        )
