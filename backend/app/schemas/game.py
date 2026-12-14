"""Pydantic v2 schemas for 3D Startup City world state, challenges, progression & leaderboards."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

ChallengeMode = Literal[
    "startup_rush",
    "customer_acquisition",
    "investor_funding",
    "cashflow_survival",
    "compliance_run",
    "competitor_avoidance",
    "business_crisis",
    "final_founder",
]

EnvironmentCode = Literal[
    "startup_city",
    "financial_district",
    "technology_park",
    "retail_restaurant",
    "investor_district",
    "corporate_district",
]

HQTheme = Literal["emerald", "cyan", "violet", "gold"]


class WorldBuildingState(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    name: str
    district: EnvironmentCode
    department: str
    description: str
    unlocked: bool
    unlock_requirement: str
    route: str
    challenge_mode: ChallengeMode | None = None
    color: str
    position: list[float]


class DailyChallengeInfo(BaseModel):
    model_config = ConfigDict(extra="forbid")

    date: date
    challenge_mode: ChallengeMode
    environment_code: EnvironmentCode
    title: str
    bonus_xp: int
    completed_today: bool


class GameWorldStateResponse(BaseModel):
    """Shared world state consumed identically by Full 3D Startup City and Miniature 3D World."""

    model_config = ConfigDict(extra="forbid")

    level: int
    level_title: str
    xp: int
    xp_for_next_level: int
    hq_tier: int
    hq_theme: HQTheme
    unlocked_districts: list[str]
    unlocked_buildings: list[str]
    achievements: list[str]
    total_runs: int
    best_score: int
    total_customers_acquired: int
    total_funding_raised_inr: Decimal
    active_session_id: uuid.UUID | None
    active_startup_name: str
    active_industry_code: str
    active_cash_balance: Decimal | None
    active_turn_number: int | None
    daily_challenge: DailyChallengeInfo
    buildings: list[WorldBuildingState]


class GameRunSubmitRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    idempotency_key: str = Field(min_length=6, max_length=80)
    challenge_mode: ChallengeMode
    environment_code: EnvironmentCode
    session_id: uuid.UUID | None = None
    score: int = Field(ge=0, le=5000000)
    distance_meters: int = Field(ge=0, le=200000)
    customers_collected: int = Field(ge=0, le=5000)
    investors_collected: int = Field(ge=0, le=1000)
    funding_raised_inr: Decimal = Field(ge=Decimal("0.00"), le=Decimal("100000000.00"))
    obstacles_hit: int = Field(ge=0, le=100)
    survived: bool
    objectives_completed: int = Field(ge=0, le=10)
    achievements_unlocked: list[str] = Field(default_factory=list, max_length=20)
    events_triggered: list[str] = Field(default_factory=list, max_length=30)
    learning_feedback: list[str] = Field(default_factory=list, max_length=15)


class GameRunRecordResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID
    challenge_mode: str
    environment_code: str
    session_id: uuid.UUID | None
    score: int
    distance_meters: int
    customers_collected: int
    investors_collected: int
    funding_raised_inr: Decimal
    obstacles_hit: int
    survived: bool
    objectives_completed: int
    xp_awarded: int
    achievements_unlocked_json: list[str]
    events_triggered_json: list[str]
    learning_feedback_json: list[str]
    created_at: datetime


class GameRunSubmitResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    run: GameRunRecordResponse
    xp_awarded: int
    leveled_up: bool
    new_level: int
    newly_unlocked_districts: list[str]
    newly_unlocked_achievements: list[str]
    recommended_simulation_action: dict[str, Any]
    world_state: GameWorldStateResponse


class HQCustomizeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    hq_theme: HQTheme | None = None
    upgrade_hq_tier: bool = False


class LeaderboardEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rank: int
    display_name: str
    is_current_user: bool
    level: int
    xp: int
    best_score: int
    total_runs: int


class GameLeaderboardResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scope: str
    entries: list[LeaderboardEntry]
    note: str
