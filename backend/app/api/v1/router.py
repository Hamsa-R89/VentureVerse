"""API v1 router aggregating all versioned endpoints."""

from fastapi import APIRouter

from app.api.v1.endpoints.admin import router as admin_router
from app.api.v1.endpoints.ai import router as ai_router
from app.api.v1.endpoints.auth import router as auth_router
from app.api.v1.endpoints.classrooms import router as classrooms_router
from app.api.v1.endpoints.company import router as company_router
from app.api.v1.endpoints.crises import router as crises_router
from app.api.v1.endpoints.frameworks import router as frameworks_router
from app.api.v1.endpoints.game import router as game_router
from app.api.v1.endpoints.health import router as health_router
from app.api.v1.endpoints.learners import router as learners_router
from app.api.v1.endpoints.marketing import router as marketing_router
from app.api.v1.endpoints.reflections import router as reflections_router
from app.api.v1.endpoints.scenarios import router as scenarios_router
from app.api.v1.endpoints.sessions import router as sessions_router
from app.api.v1.endpoints.startups import router as startups_router
from app.api.v1.endpoints.tutorial import router as tutorial_router

api_v1_router = APIRouter()
api_v1_router.include_router(health_router)
api_v1_router.include_router(admin_router)
api_v1_router.include_router(ai_router)
api_v1_router.include_router(auth_router)
api_v1_router.include_router(classrooms_router)
api_v1_router.include_router(company_router)
api_v1_router.include_router(crises_router)
api_v1_router.include_router(frameworks_router)
api_v1_router.include_router(game_router)
api_v1_router.include_router(learners_router)
api_v1_router.include_router(marketing_router)
api_v1_router.include_router(reflections_router)
api_v1_router.include_router(scenarios_router)
api_v1_router.include_router(sessions_router)
api_v1_router.include_router(startups_router)
api_v1_router.include_router(tutorial_router)
