"""Scenario, business concept graph, and mission ORM models."""

from __future__ import annotations

import uuid
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, JSONBType, TimestampMixin, default_json_dict

if TYPE_CHECKING:
    from app.models.crisis import CrisisEvent, StudentDecision
    from app.models.learning import AgentInteraction, LearningEvaluation, SessionResult
    from app.models.marketing import Campaign
    from app.models.session import GameSession


class Department(TimestampMixin, Base):
    """Functional business department within a scenario (e.g. Marketing, Finance, Operations, HR, Technology)."""

    __tablename__ = "departments"
    __table_args__ = (
        UniqueConstraint("scenario_id", "slug", name="uq_departments_scenario_slug"),
        CheckConstraint("display_order >= 1", name="display_order_positive"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    scenario_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("scenarios.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    slug: Mapped[str] = mapped_column(String(60), nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    responsibilities: Mapped[list[str]] = mapped_column(
        JSONBType,
        nullable=False,
        default=list,
    )
    kpis_owned: Mapped[list[str]] = mapped_column(
        JSONBType,
        nullable=False,
        default=list,
    )
    display_order: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")

    # Relationships
    scenario: Mapped[Scenario] = relationship(back_populates="departments")
    concepts: Mapped[list[BusinessConcept]] = relationship(back_populates="department")
    outgoing_relationships: Mapped[list[DepartmentRelationship]] = relationship(
        foreign_keys="DepartmentRelationship.source_department_id",
        back_populates="source_department",
        cascade="all, delete-orphan",
    )
    incoming_relationships: Mapped[list[DepartmentRelationship]] = relationship(
        foreign_keys="DepartmentRelationship.target_department_id",
        back_populates="target_department",
        cascade="all, delete-orphan",
    )


class DepartmentRelationship(TimestampMixin, Base):
    """Directed operational or financial dependency between two departments."""

    __tablename__ = "department_relationships"
    __table_args__ = (
        UniqueConstraint(
            "source_department_id",
            "target_department_id",
            "relationship_type",
            name="uq_department_relationships_edge",
        ),
        CheckConstraint("source_department_id <> target_department_id", name="no_self_loop"),
        CheckConstraint(
            "relationship_type IN ('depends_on', 'funds', 'enables', 'constrains', 'collaborates_with')",
            name="relationship_type_valid",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    source_department_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("departments.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    target_department_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("departments.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    relationship_type: Mapped[str] = mapped_column(String(50), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)

    # Relationships
    source_department: Mapped[Department] = relationship(
        foreign_keys=[source_department_id],
        back_populates="outgoing_relationships",
    )
    target_department: Mapped[Department] = relationship(
        foreign_keys=[target_department_id],
        back_populates="incoming_relationships",
    )


class Scenario(TimestampMixin, Base):
    """Reusable business simulation scenario (e.g., QuickBite Bengaluru)."""

    __tablename__ = "scenarios"
    __table_args__ = (
        CheckConstraint("initial_capital > 0", name="initial_capital_positive"),
        CheckConstraint("total_turns > 0", name="total_turns_positive"),
        CheckConstraint(
            "difficulty_level IN ('beginner', 'standard', 'advanced')",
            name="difficulty_level_valid",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    subtitle: Mapped[str | None] = mapped_column(String(300), nullable=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    industry: Mapped[str] = mapped_column(String(100), nullable=False)
    city: Mapped[str] = mapped_column(String(100), nullable=False)
    currency_code: Mapped[str] = mapped_column(
        String(3),
        nullable=False,
        default="INR",
        server_default="INR",
    )
    initial_capital: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    total_turns: Mapped[int] = mapped_column(Integer, nullable=False, default=12, server_default="12")
    difficulty_level: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="standard",
        server_default="standard",
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true", index=True)
    initial_state_config: Mapped[dict[str, Any]] = mapped_column(
        JSONBType,
        nullable=False,
        default=default_json_dict,
    )

    # Relationships
    departments: Mapped[list[Department]] = relationship(
        back_populates="scenario",
        cascade="all, delete-orphan",
        order_by="Department.display_order",
    )
    missions: Mapped[list[Mission]] = relationship(
        back_populates="scenario",
        cascade="all, delete-orphan",
        order_by="Mission.sequence_order",
    )
    business_concepts: Mapped[list[BusinessConcept]] = relationship(back_populates="scenario")
    game_sessions: Mapped[list[GameSession]] = relationship(back_populates="scenario")
    session_results: Mapped[list[SessionResult]] = relationship(back_populates="scenario")


class BusinessConcept(TimestampMixin, Base):
    """Business concept taught and connected during VentureVerse gameplay."""

    __tablename__ = "business_concepts"
    __table_args__ = (
        CheckConstraint(
            "difficulty_level IN ('foundational', 'intermediate', 'advanced')",
            name="difficulty_level_valid",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    scenario_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("scenarios.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    department_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("departments.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    category: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    detailed_explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    formula_expression: Mapped[str | None] = mapped_column(String(255), nullable=True)
    difficulty_level: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="foundational",
        server_default="foundational",
    )

    # Relationships
    scenario: Mapped[Scenario | None] = relationship(back_populates="business_concepts")
    department: Mapped[Department | None] = relationship(back_populates="concepts")
    outgoing_relationships: Mapped[list[ConceptRelationship]] = relationship(
        foreign_keys="ConceptRelationship.source_concept_id",
        back_populates="source_concept",
        cascade="all, delete-orphan",
    )
    incoming_relationships: Mapped[list[ConceptRelationship]] = relationship(
        foreign_keys="ConceptRelationship.target_concept_id",
        back_populates="target_concept",
        cascade="all, delete-orphan",
    )
    missions: Mapped[list[Mission]] = relationship(back_populates="primary_concept")
    learning_evaluations: Mapped[list[LearningEvaluation]] = relationship(back_populates="concept")


class ConceptRelationship(TimestampMixin, Base):
    """Directed relationship connecting two business concepts."""

    __tablename__ = "concept_relationships"
    __table_args__ = (
        UniqueConstraint(
            "source_concept_id",
            "target_concept_id",
            "relationship_type",
            name="uq_concept_relationships_edge",
        ),
        CheckConstraint(
            "source_concept_id <> target_concept_id",
            name="no_self_loop",
        ),
        CheckConstraint(
            "relationship_type IN ('prerequisite', 'impacts', 'tradeoff', 'reinforces', 'component_of', 'contrasts_with')",
            name="relationship_type_valid",
        ),
        CheckConstraint(
            "strength > 0 AND strength <= 1",
            name="strength_range",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    source_concept_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("business_concepts.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    target_concept_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("business_concepts.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    relationship_type: Mapped[str] = mapped_column(String(50), nullable=False)
    strength: Mapped[Decimal] = mapped_column(
        Numeric(3, 2),
        nullable=False,
        default=Decimal("1.00"),
        server_default="1.00",
    )
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationships
    source_concept: Mapped[BusinessConcept] = relationship(
        foreign_keys=[source_concept_id],
        back_populates="outgoing_relationships",
    )
    target_concept: Mapped[BusinessConcept] = relationship(
        foreign_keys=[target_concept_id],
        back_populates="incoming_relationships",
    )


class Mission(TimestampMixin, Base):
    """Structured stage or learning objective within a scenario."""

    __tablename__ = "missions"
    __table_args__ = (
        UniqueConstraint("scenario_id", "code", name="uq_missions_scenario_code"),
        UniqueConstraint("scenario_id", "sequence_order", name="uq_missions_scenario_order"),
        CheckConstraint(
            "mission_type IN ('concept_discovery', 'marketing_arena', 'operations', 'boardroom_crisis', 'strategy_review')",
            name="mission_type_valid",
        ),
        CheckConstraint("sequence_order >= 1", name="sequence_order_positive"),
        CheckConstraint("target_turn >= 1", name="target_turn_positive"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    scenario_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("scenarios.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    primary_concept_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("business_concepts.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    code: Mapped[str] = mapped_column(String(60), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    mission_type: Mapped[str] = mapped_column(String(40), nullable=False)
    sequence_order: Mapped[int] = mapped_column(Integer, nullable=False)
    target_turn: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    objectives_json: Mapped[dict[str, Any]] = mapped_column(
        JSONBType,
        nullable=False,
        default=default_json_dict,
    )

    # Relationships
    scenario: Mapped[Scenario] = relationship(back_populates="missions")
    primary_concept: Mapped[BusinessConcept | None] = relationship(back_populates="missions")
    campaigns: Mapped[list[Campaign]] = relationship(back_populates="mission")
    crisis_events: Mapped[list[CrisisEvent]] = relationship(back_populates="mission")
    decisions: Mapped[list[StudentDecision]] = relationship(back_populates="mission")
    agent_interactions: Mapped[list[AgentInteraction]] = relationship(back_populates="mission")
