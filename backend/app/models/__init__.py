"""SQLAlchemy ORM models registry.

Importing this package registers all 17 VentureVerse tables on ``Base.metadata``
for Alembic autogeneration and schema verification.
"""

from app.models.auth import AuthSession
from app.models.classroom import (
    AdminAuditLog,
    AssignmentSubmission,
    Classroom,
    ClassroomAssignment,
    ClassroomMembership,
)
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
from app.models.startup import (
    AdvisorRecommendation,
    IndustryConfiguration,
    Startup,
    StartupBusinessModel,
    StartupMembership,
    TutorialProgress,
)
from app.models.user import LearnerProfile, User

__all__ = [
    "AdminAuditLog",
    "AdvisorRecommendation",
    "AgentInteraction",
    "AssignmentSubmission",
    "AuthSession",
    "BoardroomReport",
    "BusinessConcept",
    "BusinessMetricSnapshot",
    "BusinessState",
    "Campaign",
    "CampaignAllocation",
    "CampaignExecutionResult",
    "Classroom",
    "ClassroomAssignment",
    "ClassroomMembership",
    "ConceptRelationship",
    "CrisisEvent",
    "CrisisResponse",
    "CrisisResponseOption",
    "Department",
    "DepartmentRelationship",
    "FrameworkAnalysis",
    "GameSession",
    "IndustryConfiguration",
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
    "Startup",
    "StartupBusinessModel",
    "StartupMembership",
    "StudentDecision",
    "TutorialProgress",
    "User",
]
