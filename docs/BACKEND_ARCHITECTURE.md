# VentureVerse — Backend Architecture

## 1. Architectural Overview

The VentureVerse backend is built with **Python 3.12+**, **FastAPI**, **SQLAlchemy 2.x**, **Alembic**, and **PostgreSQL (Supabase)**. It follows a clean, layered modular monolith architecture that keeps HTTP transport, configuration, persistence, domain services, deterministic simulation, and AI orchestration strictly separated.

```mermaid
flowchart TD
    Client["Frontend / API Client (Future Phase)"] --> API["api/v1 Routers & Endpoints"]
    API --> Schemas["schemas/ (Pydantic v2 Validation)"]
    API --> Deps["api/deps.py & database/session.py (DI)"]
    API --> Services["services/ (Application & Domain Logic)"]
    Services --> Simulator["simulator/ (Deterministic Engine — Future Phase)"]
    Services --> Orchestrator["orchestrator/ (AI Coordinator — Future Phase)"]
    Orchestrator --> Agents["agents/ (3 Specialized AI Agents — Future Phase)"]
    Services --> Models["models/ (SQLAlchemy 2.x ORM)"]
    Models --> Database["database/ (Engine, SessionLocal, PostgreSQL)"]
    Core["core/ (Settings, Logging, Exceptions, Security)"] -.-> API
    Core -.-> Database
    Core -.-> Services
```

## 2. Directory Structure

```text
backend/
├── alembic/                      # Alembic migration environment & revision scripts
│   ├── versions/                 # Generated SQL migration revisions
│   ├── env.py                    # SQLAlchemy metadata + environment URL wiring
│   └── script.py.mako            # Revision template
├── alembic.ini                   # Alembic configuration
├── app/
│   ├── __init__.py
│   ├── main.py                   # FastAPI application factory & ASGI entrypoint
│   ├── api/                      # HTTP layer (versioned routers, deps, health)
│   │   ├── __init__.py
│   │   ├── deps.py               # Shared FastAPI dependencies (DB session, settings)
│   │   └── v1/
│   │       ├── __init__.py
│   │       ├── router.py         # Aggregates all v1 sub-routers
│   │       └── endpoints/
│   │           ├── __init__.py
│   │           └── health.py     # /health and /ready endpoints
│   ├── core/                     # Cross-cutting infrastructure
│   │   ├── __init__.py
│   │   ├── config.py             # Centralized Pydantic Settings
│   │   ├── exceptions.py         # Domain/database exceptions & HTTP handlers
│   │   ├── logging.py            # Structured logging setup (no secret leakage)
│   │   └── security.py           # Phase 2 JWT/password security boundary placeholders
│   ├── database/                 # Persistence infrastructure
│   │   ├── __init__.py
│   │   ├── base.py               # DeclarativeBase, NamingConvention, TimestampMixin
│   │   └── session.py            # Engine factory, SessionLocal, get_db, health check
│   ├── models/                   # SQLAlchemy 2.x ORM entities (17 tables)
│   │   ├── __init__.py           # Imports all models for Alembic metadata discovery
│   │   ├── user.py               # users, learner_profiles
│   │   ├── scenario.py           # scenarios, business_concepts, concept_relationships, missions
│   │   ├── session.py            # game_sessions, business_states, business_metric_snapshots
│   │   ├── marketing.py          # campaigns, campaign_allocations
│   │   ├── crisis.py             # crisis_events, student_decisions, stakeholder_reports
│   │   └── learning.py           # agent_interactions, learning_evaluations, session_results
│   ├── schemas/                  # Pydantic v2 request/response DTOs
│   │   ├── __init__.py
│   │   └── system.py             # Root, Health, Readiness, Error response schemas
│   ├── services/                 # Application services (Health/System now; domain in Phase 2+)
│   │   └── __init__.py
│   ├── agents/                   # Reserved for Phase 4+ specialized AI learning agents
│   │   └── __init__.py
│   ├── orchestrator/             # Reserved for Phase 4+ central AI orchestrator
│   │   └── __init__.py
│   └── simulator/                # Reserved for Phase 3+ deterministic business simulator
│       └── __init__.py
├── tests/                        # Automated unit & integration tests
├── .env.example                  # Documented environment template
├── .gitignore                    # Ignores .env, caches, local artifacts
├── requirements.txt              # Pinned, minimal Python dependencies
└── README.md                     # Developer setup & operations guide
```

## 3. Key Architectural Decisions

### 3.1 Application Factory Pattern (`create_app()`)
`app/main.py` exposes `create_app(settings: Settings | None = None) -> FastAPI` alongside the default `app = create_app()` ASGI instance. This allows tests to instantiate isolated FastAPI apps with custom settings or database overrides cleanly.

### 3.2 Separation of Health vs. Readiness
- `GET /api/v1/health` (liveness): Verifies the FastAPI process is up and responsive without touching external dependencies. Always returns `200 OK` when the process is running.
- `GET /api/v1/ready` (readiness): Actively verifies database connectivity (`SELECT 1`). Returns `200 OK` only when the database connection succeeds, and `503 Service Unavailable` with a sanitized error message when the database is unreachable or unconfigured.

### 3.3 Database Driver & Supabase Compatibility
- Uses **SQLAlchemy 2.x** with **psycopg v3** (`postgresql+psycopg://`).
- `Settings.sqlalchemy_database_url` automatically normalizes `postgres://` and `postgresql://` URLs (commonly copied from Supabase dashboards) to `postgresql+psycopg://`, while preserving SQLite URLs for isolated unit testing.
- Connection pooling uses `pool_pre_ping=True` and configurable `pool_size`, `max_overflow`, `pool_timeout`, and `pool_recycle` to handle idle connection drops in hosted PostgreSQL / Supabase environments gracefully.
- For Supabase Transaction Pooler (port `6543`), prepared statements can be disabled if needed, whereas Alembic migrations should always target the direct PostgreSQL connection (port `5432`).

### 3.4 Centralized Configuration & Secret Hygiene
- All runtime configuration is managed via `pydantic-settings` in `app/core/config.py`.
- Sensitive fields (`DATABASE_URL`, `JWT_SECRET_KEY`, `GEMINI_API_KEY`) use `SecretStr` or masked serializers so credentials are never accidentally logged or serialized in API responses.

### 3.5 Centralized Exception Handling
- `app/core/exceptions.py` registers handlers for `DatabaseConnectionError`, `SQLAlchemyError`, `RequestValidationError`, and unhandled `Exception` so clients always receive consistent JSON error envelopes without stack traces or database credentials leaking in responses.
