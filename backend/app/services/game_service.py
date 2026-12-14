"""Transactional service for persistent 3D Startup City world state, challenge runs & leaderboards."""

from __future__ import annotations

from datetime import date, timezone, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import desc, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import AuthorizationError, BadRequestError, ConflictError
from app.models.classroom import ClassroomMembership
from app.models.game import GameChallengeRun, GamePlayerProgress
from app.models.session import BusinessState, GameSession
from app.models.startup import Startup
from app.models.user import User
from app.schemas.game import (
    ChallengeMode,
    DailyChallengeInfo,
    EnvironmentCode,
    GameLeaderboardResponse,
    GameRunRecordResponse,
    GameRunSubmitRequest,
    GameRunSubmitResponse,
    GameWorldStateResponse,
    HQCustomizeRequest,
    HQTheme,
    LeaderboardEntry,
    WorldBuildingState,
)

XP_PER_LEVEL = 250

LEVEL_TITLES = [
    "Aspiring Founder",
    "Seed Operator",
    "Growth Strategist",
    "Venture Architect",
    "Scale-Up CEO",
    "Startup Legend",
]

DISTRICT_UNLOCK_LEVELS: dict[EnvironmentCode, int] = {
    "startup_city": 1,
    "retail_restaurant": 1,
    "technology_park": 2,
    "financial_district": 2,
    "investor_district": 3,
    "corporate_district": 4,
}

DAILY_ROTATION: list[tuple[ChallengeMode, EnvironmentCode, str]] = [
    ("customer_acquisition", "retail_restaurant", "Daily Sprint: Retail Customer Surge"),
    ("cashflow_survival", "financial_district", "Daily Sprint: Financial District Runway Defense"),
    ("investor_funding", "investor_district", "Daily Sprint: Seed Investor Pitch Dash"),
    ("compliance_run", "corporate_district", "Daily Sprint: Regulatory Compliance Gauntlet"),
    ("competitor_avoidance", "technology_park", "Daily Sprint: Tech Park Market Pivot"),
    ("business_crisis", "startup_city", "Daily Sprint: Emergency Crisis Response"),
    ("startup_rush", "startup_city", "Daily Sprint: Startup City Endless Rush"),
]

SIMULATION_ACTION_BY_MODE: dict[str, dict[str, str]] = {
    "startup_rush": {
        "concept": "Balanced Startup Execution",
        "explanation": "Sustaining growth requires balancing customer acquisition, capital raising, and avoiding operational/financial pitfalls.",
        "action_label": "Apply Balanced Budget in Decision Arena",
        "route_suffix": "decision-arena",
    },
    "customer_acquisition": {
        "concept": "Customer Acquisition & Channel Strategy",
        "explanation": "Acquiring customers quickly grows revenue, but Marketing spend must align with CAC and operational capacity.",
        "action_label": "Launch Targeted Campaign in Marketing Arena",
        "route_suffix": "marketing-arena",
    },
    "investor_funding": {
        "concept": "Capital Raising & Runway Management",
        "explanation": "Investor capital extends runway, but founders must demonstrate unit economics and break-even discipline.",
        "action_label": "Model Break-Even & Runway in Finance Control",
        "route_suffix": "finance",
    },
    "cashflow_survival": {
        "concept": "Cash Flow & Burn Rate Discipline",
        "explanation": "Avoiding unexpected cash-burn spikes keeps your startup solvent through lean operating cycles.",
        "action_label": "Inspect Cash Trajectory in Finance Control",
        "route_suffix": "finance",
    },
    "compliance_run": {
        "concept": "Regulatory & Operational Risk Management",
        "explanation": "Proactive compliance prevents costly boardroom crises and protects brand reputation.",
        "action_label": "Review Risk Status in Executive Boardroom",
        "route_suffix": "boardroom-crisis",
    },
    "competitor_avoidance": {
        "concept": "Competitive Positioning & Strategic Pivoting",
        "explanation": "When competitors block a channel, agile founders pivot strategy instead of burning cash in price wars.",
        "action_label": "Consult Strategy Advisor AI",
        "route_suffix": "advisors",
    },
    "business_crisis": {
        "concept": "Executive Crisis Leadership",
        "explanation": "High-pressure disruptions test how well founders balance customer trust, team morale, and cash reserves.",
        "action_label": "Enter Executive Boardroom Crisis",
        "route_suffix": "boardroom-crisis",
    },
    "final_founder": {
        "concept": "Full-Spectrum CEO Mastery",
        "explanation": "Surviving the Final Founder Challenge proves integrated mastery across growth, finance, compliance, and competition.",
        "action_label": "Review Final Performance & Replay",
        "route_suffix": "results",
    },
}


def _today_utc() -> date:
    return datetime.now(timezone.utc).date()


def _compute_level(xp: int) -> tuple[int, str, int]:
    level = (xp // XP_PER_LEVEL) + 1
    title = LEVEL_TITLES[min(level - 1, len(LEVEL_TITLES) - 1)]
    next_level_xp = level * XP_PER_LEVEL
    return level, title, next_level_xp


def _get_or_create_progress(db: Session, user: User) -> GamePlayerProgress:
    prog = db.scalar(select(GamePlayerProgress).where(GamePlayerProgress.user_id == user.id))
    if prog is not None:
        return prog

    prog = GamePlayerProgress(
        user_id=user.id,
        level=1,
        xp=0,
        hq_tier=1,
        hq_theme="emerald",
        unlocked_districts_json=["startup_city", "retail_restaurant"],
        unlocked_buildings_json=[
            "hq",
            "restaurant",
            "marketing",
            "learning",
            "operations",
            "retail",
        ],
        achievements_json=[],
        total_runs=0,
        best_score=0,
        total_customers_acquired=0,
        total_funding_raised_inr=Decimal("0.00"),
    )
    db.add(prog)
    db.commit()
    db.refresh(prog)
    return prog


def _active_session_context(db: Session, user: User) -> tuple[GameSession | None, BusinessState | None, Startup | None]:
    session = db.scalar(
        select(GameSession)
        .where(GameSession.user_id == user.id)
        .order_by(desc(GameSession.updated_at))
    )
    if session is None:
        return None, None, None
    state = db.scalar(select(BusinessState).where(BusinessState.session_id == session.id))
    startup = (
        db.scalar(select(Startup).where(Startup.id == session.startup_id))
        if session.startup_id
        else None
    )
    return session, state, startup


def _compute_daily_challenge(prog: GamePlayerProgress) -> DailyChallengeInfo:
    today = _today_utc()
    idx = today.toordinal() % len(DAILY_ROTATION)
    mode, env_code, title = DAILY_ROTATION[idx]
    completed_today = prog.daily_challenge_date == today and prog.daily_challenge_completed
    return DailyChallengeInfo(
        date=today,
        challenge_mode=mode,
        environment_code=env_code,
        title=title,
        bonus_xp=120,
        completed_today=completed_today,
    )


def build_world_state(db: Session, user: User) -> GameWorldStateResponse:
    prog = _get_or_create_progress(db, user)
    session, state, startup = _active_session_context(db, user)
    level, level_title, xp_for_next = _compute_level(prog.xp)
    unlocked_districts = set(prog.unlocked_districts_json or ["startup_city", "retail_restaurant"])

    # Sync level-based district unlocks cleanly
    for dist, req_level in DISTRICT_UNLOCK_LEVELS.items():
        if level >= req_level:
            unlocked_districts.add(dist)

    sid = str(session.id) if session else None
    startup_name = startup.name if startup else "QuickBite Bengaluru"
    industry_code = (
        startup.industry_config.code
        if (startup and getattr(startup, "industry_config", None))
        else "foodtech"
    )

    buildings: list[WorldBuildingState] = [
        WorldBuildingState(
            id="hq",
            name=f"{startup_name} HQ",
            district="startup_city",
            department="Executive Headquarters",
            description="Your customizable startup headquarters. Inspect KPIs, customize HQ theme/tier, and launch missions.",
            unlocked=True,
            unlock_requirement="Always unlocked",
            route=f"/sessions/{sid}/hub" if sid else "/choose-journey",
            challenge_mode="startup_rush",
            color="#10b981",
            position=[0, 0, 0],
        ),
        WorldBuildingState(
            id="bank",
            name="Venture Bank",
            district="financial_district",
            department="Finance Control",
            description="Manage cash runway, Decimal P&L ledger, break-even modeling, and Cashflow Survival Challenge.",
            unlocked=("financial_district" in unlocked_districts) or (prog.total_runs >= 1) or bool(sid),
            unlock_requirement="Reach Level 2 or complete 1 Startup Rush run.",
            route=f"/sessions/{sid}/finance" if sid else "/choose-journey",
            challenge_mode="cashflow_survival",
            color="#39d9a5",
            position=[14, 0, -10],
        ),
        WorldBuildingState(
            id="investor",
            name="Apex Investor Tower",
            district="investor_district",
            department="Investor Relations",
            description="Pitch seed & Series-A backers in the Investor Funding Challenge and grow your startup valuation.",
            unlocked=("investor_district" in unlocked_districts) or (prog.total_runs >= 2),
            unlock_requirement="Reach Level 3 or complete 2 challenge runs.",
            route="/play/startup-rush?mode=investor_funding&env=investor_district",
            challenge_mode="investor_funding",
            color="#f6c453",
            position=[18, 0, 8],
        ),
        WorldBuildingState(
            id="marketing",
            name="Spark Marketing Agency",
            district="startup_city",
            department="Marketing Arena",
            description="Plan ₹1,00,000 multi-channel campaigns and play the Customer Acquisition Challenge.",
            unlocked=True,
            unlock_requirement="Always unlocked",
            route=f"/sessions/{sid}/marketing-arena" if sid else "/choose-journey",
            challenge_mode="customer_acquisition",
            color="#37d6c0",
            position=[-14, 0, -10],
        ),
        WorldBuildingState(
            id="retail",
            name="Metro Retail Store",
            district="retail_restaurant",
            department="Retail & Commerce",
            description="Test pricing, conversion, and store demand in the Retail & Restaurant District.",
            unlocked=True,
            unlock_requirement="Always unlocked",
            route="/play/startup-rush?mode=customer_acquisition&env=retail_restaurant",
            challenge_mode="customer_acquisition",
            color="#38bdf8",
            position=[-18, 0, 8],
        ),
        WorldBuildingState(
            id="restaurant",
            name="QuickBite Kitchen Hub",
            district="retail_restaurant",
            department="QuickBite Tutorial",
            description="Play the 9-lesson guided QuickBite Bengaluru startup training world.",
            unlocked=True,
            unlock_requirement="Always unlocked",
            route="/tutorial",
            challenge_mode="startup_rush",
            color="#f6b94b",
            position=[-12, 0, 16],
        ),
        WorldBuildingState(
            id="technology",
            name="Nova Tech & AI Lab",
            district="technology_park",
            department="Technology & AI Advisors",
            description="Consult Socratic Business Mentor & 6 Specialist AI Advisors or run Competitor Avoidance.",
            unlocked=("technology_park" in unlocked_districts) or bool(sid),
            unlock_requirement="Launch a startup session or reach Level 2.",
            route=f"/sessions/{sid}/advisors" if sid else "/choose-journey",
            challenge_mode="competitor_avoidance",
            color="#8b7cff",
            position=[0, 0, -18],
        ),
        WorldBuildingState(
            id="operations",
            name="Operations & Ops Center",
            district="startup_city",
            department="Decision Arena",
            description="Allocate capital across departments, expand operational capacity, and execute simulation turns.",
            unlocked=True,
            unlock_requirement="Always unlocked",
            route=f"/sessions/{sid}/decision-arena" if sid else "/choose-journey",
            challenge_mode="startup_rush",
            color="#fb923c",
            position=[-14, 0, -24],
        ),
        WorldBuildingState(
            id="compliance",
            name="Boardroom & Compliance Hall",
            district="corporate_district",
            department="Boardroom Crisis",
            description="Resolve executive crises in the 3D miniature boardroom or play the Compliance & Crisis Challenges.",
            unlocked=("corporate_district" in unlocked_districts) or (prog.total_runs >= 1) or bool(sid),
            unlock_requirement="Complete 1 challenge run or start a startup session.",
            route=f"/sessions/{sid}/boardroom-crisis" if sid else "/play/startup-rush?mode=compliance_run",
            challenge_mode="compliance_run",
            color="#ff647c",
            position=[14, 0, -24],
        ),
        WorldBuildingState(
            id="learning",
            name="Venture Academy",
            district="startup_city",
            department="Business Learning Center",
            description="Explore Concept Connector, Progress Journey, Learning Analytics, and Startup Idea Studio.",
            unlocked=True,
            unlock_requirement="Always unlocked",
            route="/journey",
            challenge_mode="final_founder",
            color="#a78bfa",
            position=[12, 0, 16],
        ),
    ]

    unlocked_b_ids = [b.id for b in buildings if b.unlocked]

    return GameWorldStateResponse(
        level=level,
        level_title=level_title,
        xp=prog.xp,
        xp_for_next_level=xp_for_next,
        hq_tier=prog.hq_tier,
        hq_theme=prog.hq_theme,  # type: ignore[arg-type]
        unlocked_districts=sorted(unlocked_districts),
        unlocked_buildings=unlocked_b_ids,
        achievements=list(prog.achievements_json or []),
        total_runs=prog.total_runs,
        best_score=prog.best_score,
        total_customers_acquired=prog.total_customers_acquired,
        total_funding_raised_inr=prog.total_funding_raised_inr,
        active_session_id=session.id if session else None,
        active_startup_name=startup_name,
        active_industry_code=industry_code,
        active_cash_balance=state.cash_balance if state else None,
        active_turn_number=state.turn_number if state else None,
        daily_challenge=_compute_daily_challenge(prog),
        buildings=buildings,
    )


def submit_game_run(db: Session, user: User, payload: GameRunSubmitRequest) -> GameRunSubmitResponse:
    # Verify idempotency (prevent duplicate XP farming on refresh/retry)
    existing = db.scalar(
        select(GameChallengeRun).where(
            GameChallengeRun.user_id == user.id,
            GameChallengeRun.idempotency_key == payload.idempotency_key,
        )
    )
    if existing is not None:
        raise ConflictError("This challenge run has already been recorded.")

    # Verify optional session ownership
    linked_startup_id = None
    if payload.session_id is not None:
        sess = db.scalar(select(GameSession).where(GameSession.id == payload.session_id))
        if sess is None or sess.user_id != user.id:
            raise AuthorizationError("You do not own the referenced game session.")
        linked_startup_id = sess.startup_id

    prog = _get_or_create_progress(db, user)
    prev_level = prog.level
    prev_districts = set(prog.unlocked_districts_json or ["startup_city", "retail_restaurant"])
    prev_achievements = set(prog.achievements_json or [])

    # Controlled server-side XP calculation (diminishing replay XP prevents abuse!)
    prior_same_mode = db.scalars(
        select(GameChallengeRun.id).where(
            GameChallengeRun.user_id == user.id,
            GameChallengeRun.challenge_mode == payload.challenge_mode,
        )
    ).all()
    first_time_mode_bonus = 80 if len(prior_same_mode) == 0 else 0
    base_xp = min(150, 25 + payload.objectives_completed * 30 + (40 if payload.survived else 10))
    replay_scale = 1.0 if len(prior_same_mode) < 3 else 0.5
    xp_awarded = int(round(base_xp * replay_scale)) + first_time_mode_bonus

    # Daily challenge bonus (at most once per UTC day)
    daily = _compute_daily_challenge(prog)
    if (
        not daily.completed_today
        and payload.challenge_mode == daily.challenge_mode
        and (payload.survived or payload.objectives_completed >= 1)
    ):
        xp_awarded += daily.bonus_xp
        prog.daily_challenge_date = daily.date
        prog.daily_challenge_completed = True

    # Update persistent progress
    prog.xp += xp_awarded
    new_level, _, _ = _compute_level(prog.xp)
    prog.level = new_level
    prog.total_runs += 1
    prog.best_score = max(prog.best_score, payload.score)
    prog.total_customers_acquired += payload.customers_collected
    prog.total_funding_raised_inr = prog.total_funding_raised_inr + payload.funding_raised_inr

    # Unlock districts automatically based on level & run milestones
    next_districts = set(prev_districts)
    for dist, req_level in DISTRICT_UNLOCK_LEVELS.items():
        if new_level >= req_level:
            next_districts.add(dist)
    if prog.total_runs >= 1:
        next_districts.add("financial_district")
        next_districts.add("technology_park")
    if prog.total_runs >= 2:
        next_districts.add("investor_district")
    if prog.total_runs >= 3:
        next_districts.add("corporate_district")

    newly_unlocked_districts = sorted(next_districts - prev_districts)
    prog.unlocked_districts_json = sorted(next_districts)

    # Merge verified achievements
    merged_achievements = set(prev_achievements)
    for a in payload.achievements_unlocked:
        cleaned = a.strip()
        if cleaned:
            merged_achievements.add(cleaned)
    if prog.total_runs == 1:
        merged_achievements.add("First 3D Run")
    if prog.best_score >= 2500:
        merged_achievements.add("High-Velocity Founder")
    newly_unlocked_achievements = sorted(merged_achievements - prev_achievements)
    prog.achievements_json = sorted(merged_achievements)

    run = GameChallengeRun(
        user_id=user.id,
        session_id=payload.session_id,
        startup_id=linked_startup_id,
        idempotency_key=payload.idempotency_key,
        challenge_mode=payload.challenge_mode,
        environment_code=payload.environment_code,
        score=payload.score,
        distance_meters=payload.distance_meters,
        customers_collected=payload.customers_collected,
        investors_collected=payload.investors_collected,
        funding_raised_inr=payload.funding_raised_inr,
        obstacles_hit=payload.obstacles_hit,
        survived=payload.survived,
        objectives_completed=payload.objectives_completed,
        xp_awarded=xp_awarded,
        achievements_unlocked_json=newly_unlocked_achievements,
        events_triggered_json=payload.events_triggered,
        learning_feedback_json=payload.learning_feedback,
        extra_payload_json={},
    )
    db.add(run)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError("Duplicate challenge run submission.", code="duplicate_game_run") from exc

    db.refresh(run)
    world_state = build_world_state(db, user)
    rec = dict(SIMULATION_ACTION_BY_MODE.get(payload.challenge_mode, SIMULATION_ACTION_BY_MODE["startup_rush"]))
    if world_state.active_session_id:
        rec["target_route"] = f"/sessions/{world_state.active_session_id}/{rec['route_suffix']}"
    else:
        rec["target_route"] = "/choose-journey"

    return GameRunSubmitResponse(
        run=GameRunRecordResponse.model_validate(run),
        xp_awarded=xp_awarded,
        leveled_up=new_level > prev_level,
        new_level=new_level,
        newly_unlocked_districts=newly_unlocked_districts,
        newly_unlocked_achievements=newly_unlocked_achievements,
        recommended_simulation_action=rec,
        world_state=world_state,
    )


def customize_hq(db: Session, user: User, payload: HQCustomizeRequest) -> GameWorldStateResponse:
    prog = _get_or_create_progress(db, user)
    if payload.hq_theme is not None:
        prog.hq_theme = payload.hq_theme

    if payload.upgrade_hq_tier:
        next_tier = prog.hq_tier + 1
        if next_tier > 5:
            raise BadRequestError("Your Startup Headquarters is already at maximum Tier 5.", code="hq_max_tier")
        required_level = next_tier
        if prog.level < required_level:
            raise BadRequestError(
                f"Reach Founder Level {required_level} (currently Level {prog.level}) to expand HQ to Tier {next_tier}.",
                code="hq_upgrade_locked",
            )
        prog.hq_tier = next_tier
        achievements = set(prog.achievements_json or [])
        achievements.add(f"HQ Tier {next_tier} Expansion")
        prog.achievements_json = sorted(achievements)

    db.commit()
    return build_world_state(db, user)


def list_user_runs(db: Session, user: User, limit: int = 20) -> list[GameRunRecordResponse]:
    rows = db.scalars(
        select(GameChallengeRun)
        .where(GameChallengeRun.user_id == user.id)
        .order_by(desc(GameChallengeRun.created_at))
        .limit(min(max(limit, 1), 50))
    ).all()
    return [GameRunRecordResponse.model_validate(r) for r in rows]


def get_leaderboard(db: Session, user: User, scope: str = "cohort") -> GameLeaderboardResponse:
    """Return real PostgreSQL leaderboard entries (classroom cohort or personal best). Zero fake players."""
    _get_or_create_progress(db, user)

    if scope == "personal":
        prog = _get_or_create_progress(db, user)
        return GameLeaderboardResponse(
            scope="personal",
            entries=[
                LeaderboardEntry(
                    rank=1,
                    display_name=user.full_name,
                    is_current_user=True,
                    level=prog.level,
                    xp=prog.xp,
                    best_score=prog.best_score,
                    total_runs=prog.total_runs,
                )
            ],
            note="Personal persisted bests from PostgreSQL.",
        )

    # Find real peer users in the same approved classroom(s), plus current user
    my_classrooms = db.scalars(
        select(ClassroomMembership.classroom_id).where(
            ClassroomMembership.student_id == user.id,
            ClassroomMembership.status == "approved",
        )
    ).all()

    peer_user_ids = {user.id}
    if my_classrooms:
        peers = db.scalars(
            select(ClassroomMembership.student_id).where(
                ClassroomMembership.classroom_id.in_(my_classrooms),
                ClassroomMembership.status == "approved",
            )
        ).all()
        peer_user_ids.update(peers)

    rows = db.execute(
        select(GamePlayerProgress, User.full_name)
        .join(User, User.id == GamePlayerProgress.user_id)
        .where(GamePlayerProgress.user_id.in_(peer_user_ids))
        .order_by(desc(GamePlayerProgress.best_score), desc(GamePlayerProgress.xp))
        .limit(25)
    ).all()

    entries = [
        LeaderboardEntry(
            rank=idx + 1,
            display_name=full_name,
            is_current_user=(prog.user_id == user.id),
            level=prog.level,
            xp=prog.xp,
            best_score=prog.best_score,
            total_runs=prog.total_runs,
        )
        for idx, (prog, full_name) in enumerate(rows)
    ]

    note = (
        "Real PostgreSQL classroom cohort leaderboard (no bots or fake players)."
        if my_classrooms
        else "Join an approved classroom to compare scores with real classmates (no fake players are shown)."
    )
    return GameLeaderboardResponse(scope="cohort", entries=entries, note=note)
