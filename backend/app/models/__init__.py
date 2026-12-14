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
from app.models.company import (
    CompanyAssignment,
    CompanyEmployee,
    CompanyMessage,
    CompanyScenarioEvent,
    DelegatedTask,
    FounderJourneyProgress,
    MultiDeptCrisis,
    NaturalLanguageDecision,
    StakeholderMeeting,
)
from app.models.crisis import (
    BoardroomReport,
    CrisisEvent,
    CrisisResponse,
    CrisisResponseOption,
    StakeholderReport,
    StudentDecision,
)
from app.models.game import GameChallengeRun, GamePlayerProgress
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
    "CompanyAssignment",
    "CompanyEmployee",
    "CompanyMessage",
    "CompanyScenarioEvent",
    "ConceptRelationship",
    "CrisisEvent",
    "CrisisResponse",
    "CrisisResponseOption",
    "DelegatedTask",
    "Department",
    "DepartmentRelationship",
    "FounderJourneyProgress",
    "FrameworkAnalysis",
    "GameChallengeRun",
    "GamePlayerProgress",
    "GameSession",
    "IndustryConfiguration",
    "LearnerProfile",
    "LearnerReflection",
    "LearningEvaluation",
    "MarketingAudience",
    "MarketingChannel",
    "Mission",
    "MultiDeptCrisis",
    "NaturalLanguageDecision",
    "Scenario",
    "SessionMissionProgress",
    "SessionResult",
    "StakeholderMeeting",
    "StakeholderReport",
    "Startup",
    "StartupBusinessModel",
    "StartupMembership",
    "StudentDecision",
    "TutorialProgress",
    "User",
]
