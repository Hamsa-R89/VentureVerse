"""SQLAlchemy ORM models registry.

Importing this package registers all 17 VentureVerse tables on ``Base.metadata``
for Alembic autogeneration and schema verification.
"""

from app.models.auth import AuthSession
from app.models.crisis import (
    BoardroomReport,
    CrisisEvent,
    CrisisResponse,
    CrisisResponseOption,
    StakeholderReport,
    StudentDecision,
)
from app.models.learning import (
    AgentInteraction,
    FrameworkAnalysis,
    LearnerReflection,
    LearningEvaluation,
    SessionMissionProgress,
    SessionResult,
)
from app.models.marketing import (
    Campaign,
    CampaignAllocation,
    CampaignExecutionResult,
    MarketingAudience,
    MarketingChannel,
)
from app.models.scenario import (
    BusinessConcept,
    ConceptRelationship,
    Department,
    DepartmentRelationship,
    Mission,
    Scenario,
)
from app.models.session import BusinessMetricSnapshot, BusinessState, GameSession
from app.models.user import LearnerProfile, User

__all__ = [
    "AgentInteraction",
    "AuthSession",
    "BoardroomReport",
    "BusinessConcept",
    "BusinessMetricSnapshot",
    "BusinessState",
    "Campaign",
    "CampaignAllocation",
    "CampaignExecutionResult",
    "ConceptRelationship",
    "CrisisEvent",
    "CrisisResponse",
    "CrisisResponseOption",
    "Department",
    "DepartmentRelationship",
    "FrameworkAnalysis",
    "GameSession",
    "LearnerProfile",
    "LearnerReflection",
    "LearningEvaluation",
    "MarketingAudience",
    "MarketingChannel",
    "Mission",
    "Scenario",
    "SessionMissionProgress",
    "SessionResult",
    "StakeholderReport",
    "StudentDecision",
    "User",
]
