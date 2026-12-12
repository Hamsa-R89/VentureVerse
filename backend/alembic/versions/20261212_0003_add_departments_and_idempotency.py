"""Add departments, department_relationships, concept department link, and decision idempotency.

Revision ID: 20261212_0003
Revises: 20261212_0002
Create Date: 2026-12-12 18:00:00
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "20261212_0003"
down_revision: str | Sequence[str] | None = "20261212_0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

JSONBType = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql")


def upgrade() -> None:
    """Create departments, department_relationships, and add Phase 3/4 columns."""
    # 1. departments
    op.create_table(
        "departments",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("scenario_id", sa.Uuid(), nullable=False),
        sa.Column("slug", sa.String(length=60), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("responsibilities", JSONBType, nullable=False),
        sa.Column("kpis_owned", JSONBType, nullable=False),
        sa.Column("display_order", sa.Integer(), server_default="1", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.CheckConstraint("display_order >= 1", name="display_order_positive"),
        sa.ForeignKeyConstraint(
            ["scenario_id"],
            ["scenarios.id"],
            name="fk_departments_scenario_id_scenarios",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_departments"),
        sa.UniqueConstraint("scenario_id", "slug", name="uq_departments_scenario_slug"),
    )
    op.create_index("ix_departments_scenario_id", "departments", ["scenario_id"], unique=False)

    # 2. department_relationships
    op.create_table(
        "department_relationships",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("source_department_id", sa.Uuid(), nullable=False),
        sa.Column("target_department_id", sa.Uuid(), nullable=False),
        sa.Column("relationship_type", sa.String(length=50), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.CheckConstraint("source_department_id <> target_department_id", name="no_self_loop"),
        sa.CheckConstraint(
            "relationship_type IN ('depends_on', 'funds', 'enables', 'constrains', 'collaborates_with')",
            name="relationship_type_valid",
        ),
        sa.ForeignKeyConstraint(
            ["source_department_id"],
            ["departments.id"],
            name="fk_department_relationships_source_department_id_departments",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["target_department_id"],
            ["departments.id"],
            name="fk_department_relationships_target_department_id_departments",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_department_relationships"),
        sa.UniqueConstraint(
            "source_department_id",
            "target_department_id",
            "relationship_type",
            name="uq_department_relationships_edge",
        ),
    )
    op.create_index(
        "ix_department_relationships_source_department_id",
        "department_relationships",
        ["source_department_id"],
        unique=False,
    )
    op.create_index(
        "ix_department_relationships_target_department_id",
        "department_relationships",
        ["target_department_id"],
        unique=False,
    )

    # 3. business_concepts.department_id
    with op.batch_alter_table("business_concepts") as batch_op:
        batch_op.add_column(sa.Column("department_id", sa.Uuid(), nullable=True))
        batch_op.create_index("ix_business_concepts_department_id", ["department_id"], unique=False)
        batch_op.create_foreign_key(
            "fk_business_concepts_department_id_departments",
            "departments",
            ["department_id"],
            ["id"],
            ondelete="SET NULL",
        )

    # 4. student_decisions.idempotency_key + unique (session_id, idempotency_key)
    with op.batch_alter_table("student_decisions") as batch_op:
        batch_op.add_column(sa.Column("idempotency_key", sa.String(length=128), nullable=True))
        batch_op.create_unique_constraint(
            "uq_student_decisions_session_idempotency",
            ["session_id", "idempotency_key"],
        )


def downgrade() -> None:
    """Revert Phase 3/4 schema additions cleanly."""
    with op.batch_alter_table("student_decisions") as batch_op:
        batch_op.drop_constraint("uq_student_decisions_session_idempotency", type_="unique")
        batch_op.drop_column("idempotency_key")

    with op.batch_alter_table("business_concepts") as batch_op:
        batch_op.drop_constraint("fk_business_concepts_department_id_departments", type_="foreignkey")
        batch_op.drop_index("ix_business_concepts_department_id")
        batch_op.drop_column("department_id")

    op.drop_table("department_relationships")
    op.drop_table("departments")
