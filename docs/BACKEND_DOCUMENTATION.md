# VentureVerse — Backend Documentation

**Authoritative Backend Technical Reference**  
Stack: **Python 3.12 · FastAPI · SQLAlchemy 2.x · Alembic · PostgreSQL 18 · Redis 7 · Pydantic v2 · Google Gen AI (`google-genai`)**

> **Current Verified Baseline (2026-12-14):** **16 domain routers** exposing **104 OpenAPI paths** under `/api/v1` (including `/api/v1/company/*` for the 3-floor 17-cabin 3D HQ company life, delegation, HR hiring, boardroom & crisis workflows, and `/api/v1/game/*` for 8-mode Startup Rush runs, XP, levels & leaderboards), **50 PostgreSQL 18 tables** (Alembic head `20261214_0015`), and **87 passing `pytest` tests**. See [docs/README.md](./README.md) for the complete documentation index.

---

## Table of Contents

1. [Backend Architecture Overview](#1-backend-architecture-overview)
2. [FastAPI Application Structure & Module Map](#2-fastapi-application-structure--module-map)
3. [API Routers & Complete Endpoint Reference (71 OpenAPI Paths + `/metrics`)](#3-api-routers--complete-endpoint-reference-71-openapi-paths--metrics)
4. [Request & Response Schemas](#4-request--response-schemas)
5. [Services & Deterministic Business Logic](#5-services--deterministic-business-logic)
6. [Authentication, JWT Lifecycle, Cookies & CSRF](#6-authentication-jwt-lifecycle-cookies--csrf)
7. [Role-Based Access Control (RBAC) & Admin Governance](#7-role-based-access-control-rbac--admin-governance)
8. [Security Controls & Redis Fail-Closed Rate Limiting](#8-security-controls--redis-fail-closed-rate-limiting)
9. [Error Handling, Validation & Idempotency](#9-error-handling-validation--idempotency)
10. [Concurrency & Background / Scheduled Operations](#10-concurrency--background--scheduled-operations)
11. [Structured Logging, Metrics, Alerting & Error Tracking](#11-structured-logging-metrics-alerting--error-tracking)
12. [Google Gemini API Integration Overview](#12-google-gemini-api-integration-overview)
13. [Backend Testing, Static Analysis & Load Testing](#13-backend-testing-static-analysis--load-testing)
14. [Docker Backend Configuration & Production Deployment](#14-docker-backend-configuration--production-deployment)
15. [Backend Environment Variables](#15-backend-environment-variables)
16. [Backend Setup & Execution](#16-backend-setup--execution)
17. [Backend Limitations](#17-backend-limitations)

---

## 1. Backend Architecture Overview

The VentureVerse backend is a modular FastAPI REST API engineered around a strict architectural boundary:

- **Authoritative Deterministic Simulation (`app/simulator/`):** All financial, demand, fulfillment, marketing attribution, and crisis detection calculations execute in pure Python using exact `Decimal` arithmetic (`ROUND_HALF_UP`, 2 decimal places) inside PostgreSQL transactions protected by `SELECT FOR UPDATE` row locks.
- **Grounded AI Layer (`app/agents/`, `app/orchestrator/`):** Three specialized Google Gemini agents read persisted PostgreSQL records to evaluate concept connections, deliver Socratic business mentoring, and grade reflections against a 5-criterion rubric. AI agents **cannot** mutate simulation state or invent financial metrics.
- **Zero-Trust Security Layer (`app/core/`):** Short-lived JWT access tokens, rotating `HttpOnly` refresh cookies with token-family reuse detection, double-submit CSRF tokens, fail-closed Redis 7 distributed rate limiting, strict role enforcement (`learner`, `educator`, `admin`), and immutable administrative audit logging.

```mermaid
flowchart LR
    Client["Nginx / Caddy Reverse Proxy"] --> MW["FastAPI Middleware<br/>CORS · Security Headers · Correlation ID · Metrics"]
    MW --> Routers["API v1 Routers<br/>(12 Router Modules · 71 Paths)"]
    Routers --> Auth["Auth & RBAC Dependencies<br/>JWT · Cookies · CSRF · Redis Rate Limiter"]
    Routers --> Services["Domain Services<br/>Auth · Sessions · Marketing · Crises · Missions · Classrooms · Admin"]
    Services --> Sim["Deterministic Simulation Engine<br/>(Decimal · Pure Functions)"]
    Services --> Orch["Central AI Orchestrator<br/>(Budgets · Circuit Breaker · Gemini SDK)"]
    Services --> DB[("PostgreSQL 18<br/>34 App Tables · SELECT FOR UPDATE")]
    Auth --> Redis[("Redis 7<br/>Fail-Closed Rate Limits")]
    Orch --> Gemini["Google Gemini API"]
```

---

## 2. FastAPI Application Structure & Module Map

```text
backend/
├── alembic/
│   ├── env.py                           # Loads DATABASE_URL & Base.metadata
│   └── versions/                        # 11 linear migrations (0001 -> 20261213_0011)
├── app/
│   ├── main.py                          # App factory, middleware, exception handlers, /metrics
│   ├── agents/                          # GeminiProvider, circuit breaker, 3 specialized agents
│   │   ├── provider.py                  # Official google-genai SDK, wire schemas, retries, breaker
│   │   ├── concept_connector.py         # Concept Connector Agent
│   │   ├── business_mentor.py           # Socratic Business Mentor Agent
│   │   └── learning_evaluator.py        # 5-criterion Learning Evaluator Agent
│   ├── api/
│   │   ├── deps.py                      # get_db, get_current_user, require_role, get_ai_provider
│   │   └── v1/
│   │       ├── router.py                # Registers all 12 domain routers under /api/v1
│   │       └── endpoints/
│   │           ├── admin.py             # Admin overview, users, role updates, audit logs
│   │           ├── ai.py                # Concept connect, mentor, evaluate, history
│   │           ├── auth.py              # Register, login, refresh, logout, me
│   │           ├── classrooms.py        # Classrooms, join, invites, approvals, assignments, submissions, analytics
│   │           ├── crises.py            # Crisis detect, active, report, stakeholders, options, respond, consequences
│   │           ├── frameworks.py        # SWOT, Customer Segmentation, Break-Even CRUD
│   │           ├── health.py            # /health (liveness) & /ready (DB readiness)
│   │           ├── learners.py          # Profile read/update, password change, learning progress
│   │           ├── marketing.py         # Audiences, channels, budget validation, drafts, launch, history
│   │           ├── reflections.py       # Reflection submission, listing, revision updates
│   │           ├── scenarios.py         # Scenarios, journeys, departments, concepts, concept graph
│   │           └── sessions.py          # Sessions, decisions, snapshots, missions, replay, compare, results
│   ├── core/
│   │   ├── config.py                    # Pydantic Settings (validated env config)
│   │   ├── exceptions.py                # Typed AppError hierarchy & JSON error handlers
│   │   ├── logging.py                   # JSONFormatter, ContextVar request_id, secret redaction
│   │   ├── metrics.py                   # 15 Prometheus metrics + live DB/Redis/pool probes
│   │   ├── observability.py             # Optional Sentry SDK init + sensitive data scrubbing
│   │   ├── rate_limiter.py              # Redis fail-closed sliding-window & memory rate limiters
│   │   └── security.py                  # bcrypt, HS256 JWT, SHA-256 refresh tokens, CSRF helpers
│   ├── database/
│   │   ├── base.py                      # DeclarativeBase, UUIDMixin, TimestampMixin
│   │   └── session.py                   # SQLAlchemy 2.x Engine & SessionLocal factory
│   ├── models/                          # 34 normalized ORM models across 8 files
│   ├── orchestrator/
│   │   ├── context_builder.py           # Grounded PostgreSQL context assembly for AI
│   │   └── orchestrator.py              # CentralAIOrchestrator (ownership, budgets, persistence)
│   ├── schemas/                         # Strict Pydantic v2 request/response contracts
│   ├── services/                        # Transactional business logic & domain services
│   └── simulator/
│       ├── engine.py                    # Core deterministic turn simulation (Decimal)
│       ├── marketing_engine.py          # Deterministic Marketing Arena calculations
│       └── crisis_engine.py             # Deterministic crisis detection, 5 briefs & consequences
├── tests/                               # 80 automated pytest tests
├── Dockerfile                           # Multi-stage python:3.12-slim non-root container
├── pyproject.toml                       # Ruff lint rules
├── requirements.txt                     # Production dependencies
└── requirements-dev.txt                 # Dev/CI dependencies (ruff, pip-audit, locust)
```

---

## 3. API Routers & Complete Endpoint Reference (71 OpenAPI Paths + `/metrics`)

All versioned REST endpoints are mounted under `/api/v1` via `backend/app/api/v1/router.py`.

### System & Observability (4 Endpoints)

| Method | Path | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/` | Public | Service metadata (name, version, environment) |
| `GET` | `/api/v1/health` | Public | Lightweight application liveness check |
| `GET` | `/api/v1/ready` | Public | Live PostgreSQL `SELECT 1` readiness probe |
| `GET` | `/metrics` | Internal-only | Prometheus metrics exposition (excluded from OpenAPI & blocked by public proxy) |

### Authentication (`/api/v1/auth` — 5 Endpoints)

| Method | Path | Auth | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/auth/register` | Public | Register a `learner` or `educator` account (blocks `admin`), create `learner_profiles`, issue JWT + `HttpOnly` refresh cookie + CSRF cookie |
| `POST` | `/api/v1/auth/login` | Public (Rate-limited) | Authenticate credentials, issue access JWT + refresh/CSRF cookies |
| `POST` | `/api/v1/auth/refresh` | Refresh cookie + `X-CSRF-Token` (or body) | Atomically rotate refresh token, detect reuse, issue fresh access JWT |
| `POST` | `/api/v1/auth/logout` | Optional Bearer / Refresh cookie | Revoke active `auth_sessions` row and clear auth cookies |
| `GET` | `/api/v1/auth/me` | Bearer JWT | Return authenticated account identity (`id`, `email`, `full_name`, `role`, `is_active`) |

### Learners (`/api/v1/learners` — 4 Endpoints)

| Method | Path | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/learners/me` | Bearer JWT | Retrieve authenticated learner account + `learner_profiles` |
| `PATCH` | `/api/v1/learners/me` | Bearer JWT | Update editable profile fields (`full_name`, `institution`, `academic_level`, `experience_level`, `learning_goals`, `preferred_language`) |
| `POST` | `/api/v1/learners/me/change-password` | Bearer JWT | Verify current password, update bcrypt hash, revoke other active refresh sessions |
| `GET` | `/api/v1/learners/me/progress` | Bearer JWT | Database-backed learning progress dashboard (3 mastery dimensions, rubric history, activity totals) |

### Scenarios & Concept Graph (`/api/v1/scenarios` — 6 Endpoints)

| Method | Path | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/scenarios` | Bearer JWT | List active simulation scenarios (auto-seeds QuickBite Bengaluru on first read) |
| `GET` | `/api/v1/scenarios/journeys` | Bearer JWT | List the 3 official learning journeys (*Connect the Dots*, *Decision Arena*, *Theory to Reality*) |
| `GET` | `/api/v1/scenarios/{slug}` | Bearer JWT | Retrieve full scenario metadata, starting capital (`₹5,00,000`), and initial assumptions |
| `GET` | `/api/v1/scenarios/{slug}/departments` | Bearer JWT | List the 5 departments (*Marketing, Finance, Operations, HR, Technology*) and inter-department edges |
| `GET` | `/api/v1/scenarios/{slug}/concepts` | Bearer JWT | List persisted business concepts for the scenario |
| `GET` | `/api/v1/scenarios/{slug}/concept-graph` | Bearer JWT | Full node/edge graph of concepts, departments, and weighted causal relationships |

### Game Sessions, Simulation & Missions (`/api/v1/sessions` — 14 Endpoints)

| Method | Path | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/sessions` | Bearer JWT | List all game sessions owned by the authenticated user |
| `POST` | `/api/v1/sessions` | Bearer JWT | Create a new game session with initialized `BusinessState` (`turn_number = 1`, `₹5,00,000`) and `Turn 0` snapshot |
| `GET` | `/api/v1/sessions/compare` | Bearer JWT | Side-by-side comparison of 2–4 owned sessions (`session_ids` query param) |
| `GET` | `/api/v1/sessions/{session_id}` | Owner | Retrieve session metadata + current `BusinessState` |
| `GET` | `/api/v1/sessions/{session_id}/state` | Owner | Retrieve current `BusinessState` |
| `POST` | `/api/v1/sessions/{session_id}/resume` | Owner | Resume an active or paused session |
| `POST` | `/api/v1/sessions/{session_id}/complete` | Owner | Finalize session and persist `session_results` |
| `POST` | `/api/v1/sessions/{session_id}/replay` | Owner | Launch a fresh independent replay session for the same scenario |
| `POST` | `/api/v1/sessions/{session_id}/decisions` | Owner | Submit a turn decision (`Idempotency-Key` supported), execute deterministic turn under row lock |
| `GET` | `/api/v1/sessions/{session_id}/decisions` | Owner | List persisted `student_decisions` history |
| `GET` | `/api/v1/sessions/{session_id}/snapshots` | Owner | List turn-by-turn `business_metric_snapshots` |
| `GET` | `/api/v1/sessions/{session_id}/missions` | Owner | List ordered missions with live evidence-gated progress status |
| `POST` | `/api/v1/sessions/{session_id}/missions/{mission_id}/resume` | Owner | Set active mission focus |
| `POST` | `/api/v1/sessions/{session_id}/missions/{mission_id}/complete` | Owner | Verify persisted activity evidence in PostgreSQL and mark mission `completed` |
| `GET` | `/api/v1/sessions/{session_id}/result` | Owner | Comprehensive session result strictly separating simulation facts from AI observations |

### Marketing Arena (`/api/v1/marketing` — 11 Endpoints)

| Method | Path | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/marketing/audiences` | Bearer JWT | List seeded target audiences (5 Bengaluru segments) |
| `GET` | `/api/v1/marketing/channels` | Bearer JWT | List seeded marketing channels (CPM, CTR, conversion, min/max allocation bounds) |
| `POST` | `/api/v1/marketing/sessions/{session_id}/campaigns/validate-budget` | Owner | Validate ₹1,00,000 budget & cash constraints and preview deterministic estimates |
| `POST` | `/api/v1/marketing/sessions/{session_id}/campaigns` | Owner | Save a draft marketing campaign with channel allocations |
| `GET` | `/api/v1/marketing/sessions/{session_id}/campaigns` | Owner | List all campaigns for a session |
| `GET` | `/api/v1/marketing/campaigns/{campaign_id}` | Owner | Retrieve a single campaign and its allocations |
| `PATCH` | `/api/v1/marketing/campaigns/{campaign_id}` | Owner | Edit a `draft` campaign before launch |
| `POST` | `/api/v1/marketing/campaigns/{campaign_id}/launch` | Owner | Launch campaign (`Idempotency-Key` supported), execute deterministic impact on `BusinessState` |
| `GET` | `/api/v1/marketing/campaigns/{campaign_id}/performance` | Owner | Retrieve executed campaign results and structured BI insights |
| `GET` | `/api/v1/marketing/campaigns/{campaign_id}/channels` | Owner | Channel-by-channel estimated vs. actual attribution breakdown |
| `GET` | `/api/v1/marketing/sessions/{session_id}/history` | Owner | Chronological history of launched campaigns and ROI |

### Boardroom Crisis (`/api/v1/crises` — 10 Endpoints)

| Method | Path | Auth | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/crises/sessions/{session_id}/detect` | Owner | Evaluate persisted business state against 6 deterministic crisis thresholds |
| `GET` | `/api/v1/crises/sessions/{session_id}/active` | Owner | List currently active or escalated crises |
| `GET` | `/api/v1/crises/sessions/{session_id}/history` | Owner | List all detected and resolved crises for a session |
| `GET` | `/api/v1/crises/{crisis_id}` | Owner | Retrieve full crisis event details |
| `GET` | `/api/v1/crises/{crisis_id}/report` | Owner | Retrieve persisted `boardroom_reports` record |
| `GET` | `/api/v1/crises/{crisis_id}/stakeholders` | Owner | Retrieve all 5 deterministic executive perspectives (CFO, COO, CMO, HR, Technology) |
| `GET` | `/api/v1/crises/{crisis_id}/options` | Owner | List available response strategies with estimated costs and risk levels |
| `POST` | `/api/v1/crises/{crisis_id}/respond` | Owner | Submit executive response + rationale (`Idempotency-Key` supported) and apply consequences |
| `GET` | `/api/v1/crises/{crisis_id}/consequences` | Owner | Retrieve before/after state delta and calculated consequences |
| `GET` | `/api/v1/crises/{crisis_id}/status` | Owner | Retrieve current crisis resolution status |

### AI Learning Agents (`/api/v1/ai` — 5 Endpoints)

| Method | Path | Auth | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/ai/sessions/{session_id}/concept-connect` | Owner (Rate-limited) | Evaluate a learner's concept connection via Concept Connector Agent |
| `POST` | `/api/v1/ai/sessions/{session_id}/mentor` | Owner (Rate-limited) | Ask the Socratic Business Mentor Agent grounded in live session state |
| `POST` | `/api/v1/ai/sessions/{session_id}/evaluate` | Owner (Rate-limited) | Submit learner work/reflection to the 5-criterion Learning Evaluator Agent |
| `GET` | `/api/v1/ai/sessions/{session_id}/interactions` | Owner | Paginated history of `agent_interactions` |
| `GET` | `/api/v1/ai/sessions/{session_id}/evaluations` | Owner | Paginated history of versioned `learning_evaluations` |

### Reflections & Business Frameworks (`/api/v1/reflections`, `/api/v1/frameworks` — 6 Endpoints)

| Method | Path | Auth | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/sessions/{session_id}/reflections` | Owner | Submit a 6-part structured learner reflection |
| `GET` | `/api/v1/sessions/{session_id}/reflections` | Owner | List reflections for a session |
| `PATCH` | `/api/v1/reflections/{reflection_id}` | Owner | Update an owned reflection (archives prior revision into `revision_history`) |
| `POST` | `/api/v1/sessions/{session_id}/frameworks` | Owner | Save a `swot`, `customer_segmentation`, or `break_even` analysis (computes deterministic break-even metrics) |
| `GET` | `/api/v1/sessions/{session_id}/frameworks` | Owner | List saved framework analyses for a session |
| `PATCH` | `/api/v1/frameworks/{analysis_id}` | Owner | Update an owned framework analysis (archives prior revision) |

### Educator Classrooms & Assignment Submissions (`/api/v1/classrooms` — 12 Endpoints)

| Method | Path | Auth | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/classrooms` | `educator` / `admin` | Create a classroom with a unique `VV-XXXXXX` join code |
| `GET` | `/api/v1/classrooms` | Bearer JWT | List classrooms owned by educator or joined by learner (with `membership_status`) |
| `POST` | `/api/v1/classrooms/join` | Bearer JWT | Join a classroom by join code (creates `pending` membership) |
| `GET` | `/api/v1/classrooms/{classroom_id}` | Owner / Approved Member / Admin | Retrieve classroom details |
| `POST` | `/api/v1/classrooms/{classroom_id}/invitations` | Owner Educator / Admin | Invite a registered learner by email |
| `GET` | `/api/v1/classrooms/{classroom_id}/memberships` | Owner Educator / Admin | List student roster (`pending`, `invited`, `approved`, `revoked`) |
| `PATCH` | `/api/v1/classrooms/{classroom_id}/memberships/{membership_id}` | Owner Educator / Admin | Approve or revoke a student membership |
| `POST` | `/api/v1/classrooms/{classroom_id}/assignments` | Owner Educator / Admin | Publish a scenario/mission assignment |
| `GET` | `/api/v1/classrooms/{classroom_id}/assignments` | Owner Educator / Approved Member / Admin | List published assignments (returns `403` for pending/revoked members) |
| `POST` | `/api/v1/classrooms/{classroom_id}/assignments/{assignment_id}/submissions` | Approved Student | Submit assignment notes + optional linked `game_session_id` |
| `GET` | `/api/v1/classrooms/{classroom_id}/assignments/{assignment_id}/submissions` | Owner Educator / Approved Student / Admin | Educators see all cohort submissions; students see only their own |
| `GET` | `/api/v1/classrooms/{classroom_id}/analytics` | Owner Educator / Admin | Live database-backed cohort analytics (student scores, sessions, reflections, submissions) |

### Administration (`/api/v1/admin` — 4 Endpoints)

| Method | Path | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/admin/overview` | `admin` only | Platform totals: users by role, sessions, AI token usage, classrooms |
| `GET` | `/api/v1/admin/users` | `admin` only | Paginated user listing without password hashes or tokens |
| `PATCH` | `/api/v1/admin/users/{user_id}/role` | `admin` only | Change user role or `is_active` status; writes an immutable `admin_audit_logs` record |
| `GET` | `/api/v1/admin/audit-logs` | `admin` only | Query immutable administrative audit trail |

---

## 4. Request & Response Schemas

All schemas in `backend/app/schemas/` use **Pydantic v2** with strict validation (`ConfigDict(extra="forbid")` on request models and `from_attributes=True` on ORM response models):

- **Financial Precision:** Monetary fields (`cash_balance`, `marketing_spend`, `total_budget`, `price_per_order`, `allocated_amount`) use `Decimal` with explicit bounds (`ge=Decimal("0.00")`) and are serialized consistently in JSON without IEEE-754 floating-point drift.
- **Role Restrictions:** `RegisterRequest.role` uses `Literal["learner", "educator"] = "learner"`, rejecting `"admin"` at schema validation time with HTTP `422`.
- **Password Policy:** Minimum 8 characters, requiring uppercase, lowercase, and numeric characters; normalized emails (`strip().lower()`).
- **Consistent Error Envelope:** All errors return `{ "error": { "code": "...", "message": "...", "request_id": "..." } }`.

---

## 5. Services & Deterministic Business Logic

- **Endpoints Added (84 OpenAPI Paths + `/metrics`):**
  - **Guided Tutorial (`/api/v1/tutorial` — 4 endpoints):** `GET /quickbite`, `POST /quickbite/start`, `PATCH /quickbite/progress`, `POST /quickbite/restart` (9-lesson QuickBite Bengaluru beginner tutorial with safe restart preserving all prior user data).
  - **Startups & Industry Studio (`/api/v1/industries`, `/api/v1/startups` — 7 endpoints):** `GET /industries` (7 reusable configs: FoodTech, SaaS, FinTech, EdTech, E-commerce, AgriTech, Custom), `POST /startups/analyze-idea` (creates editable draft), `GET /startups`, `GET /startups/{id}`, `PATCH /startups/{id}`, `POST /startups/{id}/approve` (explicit founder approval launching independent playable session), `PATCH /startups/{id}/status` (archive/reopen).
  - **Specialist AI Advisors (`/api/v1/ai/sessions/{id}/advisors` — 2 endpoints):** `POST` & `GET` for Strategy, Finance, Marketing, Operations, HR, and Technology advisors persisted to `agent_interactions` and `advisor_recommendations`.

### 5.1 Core Turn Simulation (`app/simulator/engine.py`)

Guaranteed **100% deterministic**, using `Decimal` quantized to `0.01` (`ROUND_HALF_UP`). Supports **7 reusable industry revenue models** (`commission_delivery`, `subscription_saas`, `transaction_fintech`, `course_edtech`, `ecommerce_margin`, `agri_yield_sales`, `generic_unit_sales`) via `SimulationConfig`, computing industry-specific KPIs (`mrr`, `arr`, `monthly_churn_rate`, `ltv`, `ltv_cac_ratio` for SaaS; `transaction_volume`, `transaction_success_rate`, `fraud_exposure_rate`, `compliance_cost` for FinTech; etc.) while preserving QuickBite Bengaluru's exact `commission_delivery` formulas. `allow_negative_cash = False` is enforced both pre-simulation and post-simulation.

**Validated Inputs:** `marketing_spend >= 0`, `delivery_capacity_investment >= 0`, `team_investment >= 0`, `tech_investment >= 0`, `price_per_order ∈ [₹150, ₹800]` (default `₹320`), `discount_percent ∈ [0%, 40%]`.

**Key Formulas:**
1. **Capacity:** `delivery_capacity' = delivery_capacity + floor(delivery_inv / 250)`; `team_capacity' = team_capacity + floor(team_inv / 300)`; `effective_capacity = min(delivery_capacity', team_capacity')`; `tech_efficiency' = clamp(tech_efficiency + tech_inv / 2500, 0, 100)`.
2. **Acquisition & Retention:** `effective_cac = max(120, 220 - (satisfaction - 50) - discount_percent * 1.5)`; `acquired = floor(marketing_spend / effective_cac)`; `retained = round(active_customers * retention_rate / 100)`.
3. **Demand & Fulfillment:** `price_factor = max(0.50, 1.00 + (320 - price) / 640 + (discount / 100) * 0.60)`; `demand = round(active_customers' * 2.20 * price_factor)`; `orders_fulfilled = min(demand, effective_capacity)`; `delivery_performance = clamp(fulfilment_rate * 0.75 + tech_efficiency' * 0.25, 0, 100)`.
4. **Financials:** `net_aov = price * (1 - discount / 100)`; `turn_revenue = orders_fulfilled * (net_aov * 0.22 + 25.00)`; `var_cost_per_order = max(24.00, 38.00 - max(0, (tech_efficiency' - 50) * 0.20))`; `operating_expenses = 65000.00 + orders_fulfilled * var_cost_per_order`; `ending_cash = starting_cash + turn_revenue - operating_expenses - discretionary_spend`.
5. **Health Indicators:** Satisfaction gains `+3.00` when `fulfilment_rate >= 95%` (else `-0.35 * (100 - fulfilment_rate)`), plus `+2.00` if `tech_investment >= ₹10,000`; `retention_rate' = clamp(35 + satisfaction' * 0.55, 20, 95)`; `team_morale'` shifts `+4` for `team_investment >= ₹10,000` and `-5` when utilization `>= 95%`.

### 5.2 Marketing Arena Engine (`app/simulator/marketing_engine.py`)

- **Budget Cap:** `MAX_CAMPAIGN_BUDGET_INR = ₹1,00,000.00`. Allocations must be strictly `> 0`, within `[channel.min_allocation_inr, channel.max_allocation_inr]`, non-duplicate per campaign, and `<= business_state.cash_balance` at launch.
- **Channel Attribution:** Combines objective `(ctr_mult, conv_mult)` modifiers, satisfaction modifier `clamp(1 + (sat - 50) * 0.004, 0.75, 1.20)`, and audience `channel_affinities[slug]` to compute impressions, reach (capped by `estimated_market_size`), clicks, conversions, CAC, and campaign demand.
- **Capacity Integration:** Campaign launch executes through `simulate_turn(...)`, so excess demand beyond `effective_capacity` results in `unfulfilled_orders`, `capacity_constrained = True`, and lower satisfaction. Attributable orders and revenue are distributed proportionally across channels to compute exact per-channel `actual_revenue` and `actual_roi`, plus structured BI insights in `campaign_execution_results.insights_json`.

### 5.3 Boardroom Crisis Engine (`app/simulator/crisis_engine.py`)

Six deterministic crisis rules evaluated strictly from persisted `BusinessState`, `BusinessMetricSnapshot`, `CampaignExecutionResult`, and `StudentDecision` data (zero random crises; duplicate active/escalated crises per `(session_id, crisis_code)` are prevented):

| Category | Crisis Code | Trigger Condition | Severity |
| :--- | :--- | :--- | :--- |
| `financial` | `CRISIS_CASH_RUNWAY_PRESSURE` | `cash_balance < ₹2,00,000` (40% of seed) OR `runway_turns < 3.0` | `critical` (<25% seed) else `high` |
| `operational` | `CRISIS_DELIVERY_CAPACITY_OVERFLOW` | `unfulfilled_orders > 0` AND `fulfilment_rate < 85%` | `critical` (<60%) else `high` |
| `customer_satisfaction` | `CRISIS_CUSTOMER_SATISFACTION_DROP` | `customer_satisfaction < 65` OR `retention_rate < 60%` | `high` (<55) else `medium` |
| `marketing_demand` | `CRISIS_INEFFICIENT_MARKETING_ROI` | `latest_campaign_roi < -25%` OR (`spend > ₹50,000` AND `unfulfilled_orders > 0`) | `high` (<-50%) else `medium` |
| `human_resource` | `CRISIS_TEAM_CAPACITY_BURNOUT` | `team_utilization >= 95%` OR `team_morale < 65` | `high` (<55) else `medium` |
| `technology` | `CRISIS_PLATFORM_TECH_DEGRADATION` | `delivery_performance < 75` AND `tech_efficiency < 55` | `high` (<60) else `medium` |

Each detected crisis generates a persisted `boardroom_reports` snapshot, **5 deterministic stakeholder briefings** (`cfo`, `coo`, `cmo`, `hr_lead`, `tech_lead` — structured business perspectives, not AI agents), and selectable `crisis_response_options` whose execution deterministically mutates `BusinessState`.

### 5.4 Evidence-Gated Missions, Frameworks & Analytics

- **Missions (`mission_service.py`):** Every mission returns live PostgreSQL-verified `objective_checks` (`key`, `label`, `is_met`, `required_action`, `target_route_suffix`, `current_value`, `required_value`, `missing_explanation`) and `ready_to_complete` so learners always see exact observed vs. missing evidence before verification. Missions cannot be bypassed on the frontend.
- **Frameworks (`framework_service.py`):** Persists SWOT, Customer Segmentation, and Break-Even analyses with deterministic break-even unit/revenue calculation (`fixed_costs / (price - variable_cost)`) and revision archiving.
- **Session Results & Comparison:** `session_results` separates deterministic financial/operational facts from AI evaluation insights.

---

## 6. Authentication, JWT Lifecycle, Cookies & CSRF

- **Password Hashing:** `bcrypt` via `app/core/security.py`. Plaintext passwords are never stored or logged.
- **Access Tokens:** Short-lived HS256 JWTs (`JWT_ACCESS_TOKEN_EXPIRE_MINUTES=15`) validating `sub`, `role`, `iss`, `aud`, `iat`, `exp`, and `type="access"`. Held strictly in frontend browser memory (never in `localStorage`).
- **Refresh Tokens:** Opaque cryptographically random tokens stored as **64-char SHA-256 hex digests** in `auth_sessions` and delivered in an `HttpOnly` cookie (`vv_refresh_token`, `SameSite=Lax`, `Secure=true` in production, path `/api/v1/auth`).
- **Rotation & Reuse Detection:** Every `POST /api/v1/auth/refresh` revokes the used row, links `replaced_by_session_id`, and issues a new token in the same `token_family_id`. If a previously revoked token is replayed, the entire `token_family_id` is immediately revoked (`401 Unauthorized`).
- **Double-Submit CSRF Protection:** Login/register/refresh set a non-HttpOnly `vv_csrf_token` cookie; cookie-based refresh and logout require a matching `X-CSRF-Token` request header validated with constant-time comparison (`hmac.compare_digest`).

---

## 7. Role-Based Access Control (RBAC) & Admin Governance

Three roles are enforced by `users.role` (`CHECK role IN ('learner', 'educator', 'admin')`) and `require_role(...)` FastAPI dependencies:

- **`learner`:** Full access to own game sessions, simulations, AI agents, reflections, frameworks, joining classrooms, viewing assignments for *approved* memberships only, and submitting own assignment work.
- **`educator`:** Everything a learner can do, plus creating classrooms, inviting/approving/revoking students, publishing assignments, viewing all cohort submissions, and viewing classroom analytics. Ownership of each classroom is verified against `classroom.educator_id == current_user.id`.
- **`admin`:** Platform-wide overview, user listing, role/status management, and audit log viewing. Every privileged mutation writes an immutable row to `admin_audit_logs` (`actor_user_id`, `action`, `target_type`, `target_id`, `details_json`).
- **Public Registration Guard:** `POST /api/v1/auth/register` permits only `learner` or `educator`; `admin` accounts can only be promoted via an existing admin or controlled backend provisioning.

---

## 8. Security Controls & Redis Fail-Closed Rate Limiting

- **Distributed Rate Limiting (`app/core/rate_limiter.py`):**
  - Uses Redis 7 sliding-window sorted sets (`ZREMRANGEBYSCORE`, `ZCARD`, `ZADD`, `EXPIRE`) across login (per-IP & per-account), registration, refresh, and AI endpoints.
  - **Fail-Closed Auth Protection:** When `RATE_LIMIT_BACKEND=redis` and Redis is unreachable or times out, authentication endpoints explicitly return **HTTP `503` (`rate_limiter_unavailable`)** rather than silently disabling brute-force protection.
  - Default login threshold: `5` failed attempts per `300s` window (`LOGIN_RATE_LIMIT_MAX_ATTEMPTS`, `LOGIN_RATE_LIMIT_WINDOW_SECONDS`), returning `429 Too Many Requests` with `Retry-After`.
- **HTTP Security Headers (`app/main.py`):** `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy`, and `Strict-Transport-Security` in production.
- **CORS:** Explicit allowlist via `CORS_ORIGINS` with `allow_credentials=True`; wildcards (`*`) are disallowed with credentials.
- **Production Startup Guards (`app/core/config.py`):** In `ENVIRONMENT=production`, startup fails fast if `JWT_SECRET_KEY` is shorter than 32 characters or contains placeholder strings, or if `RATE_LIMIT_BACKEND != "redis"`. Interactive `/docs` and `/redoc` are automatically disabled in production.

---

## 9. Error Handling, Validation & Idempotency

- **Typed Exceptions (`app/core/exceptions.py`):** `BadRequestError` (`400`), `AuthenticationError` (`401`), `AuthorizationError` (`403`), `NotFoundError` (`404`), `ConflictError` (`409`), `RateLimitError` (`429`), `RateLimiterUnavailableError` (`503`), `AIProviderRateLimitError` (`429`), `AIProviderUnavailableError` (`503`), and `AIProviderResponseError` (`502`).
- **Unhandled Exceptions:** Caught globally, logged with stack trace and `request_id`, and returned as sanitized `500 internal_server_error` without leaking tracebacks or SQL details.
- **Idempotency Keys:** `student_decisions`, `campaigns` (launch), and `crisis_responses` accept an `Idempotency-Key` header (or body field) enforced by composite unique constraints on `(session_id, idempotency_key)`, rejecting duplicate submissions with `409 Conflict`.

---

## 10. Concurrency & Background / Scheduled Operations

- **Transactional Row Locking:** Decision execution, campaign launches, and crisis responses acquire PostgreSQL `SELECT FOR UPDATE` locks on `game_sessions` and `business_states` before computing state deltas, preventing lost updates or double-spend race conditions under concurrent requests.
- **Background & Scheduled Operations:** The FastAPI backend itself does not run an external Celery/RQ worker queue; all core simulation, AI, and classroom operations execute synchronously within bounded request timeouts. Scheduled operational tasks run in dedicated sidecar containers:
  - `migrate`: One-shot Alembic schema upgrade before backend startup.
  - `backup`: Scheduled `pg_dump` + SHA-256 verification loop (`ops/backup/backup_scheduler.sh`).

---

## 11. Structured Logging, Metrics, Alerting & Error Tracking

- **JSON Structured Logging (`app/core/logging.py`):** Every HTTP request assigns or propagates `X-Request-ID` via `ContextVar` and logs `timestamp`, `level`, `logger`, `request_id`, `http_method`, `route`, `status_code`, `duration_ms`, and `error_category`. `redact_secrets()` strips bearer tokens, cookies, API keys, and DSN credentials before output.
- **Prometheus Metrics (`app/core/metrics.py` — 15 Metrics at `/metrics`):**
  - HTTP: `ventureverse_http_requests_total`, `ventureverse_http_request_duration_seconds`, `ventureverse_http_errors_total`, `ventureverse_http_in_flight_requests`
  - Infrastructure: `ventureverse_db_up`, `ventureverse_redis_up`, `ventureverse_db_pool_checked_out`, `ventureverse_db_pool_size`, `ventureverse_db_pool_overflow`
  - Gemini AI: `ventureverse_gemini_requests_total`, `ventureverse_gemini_latency_seconds`, `ventureverse_gemini_failures_total`, `ventureverse_gemini_tokens_total`, `ventureverse_gemini_budget_rejections_total`, `ventureverse_gemini_circuit_breaker_open`
- **Prometheus & Alertmanager:** `ops/prometheus/prometheus.yml` scrapes `backend:8000/metrics` every `15s` and evaluates **8 PromQL alert rules** (`ops/prometheus/alert_rules.yml`: backend down, high 5xx rate, p95 latency > 1.5s, DB down, Redis down, Gemini error rate, circuit breaker open, DB pool exhaustion), routing alerts to Alertmanager (`ops/alertmanager/alertmanager.yml`).
- **Grafana:** Auto-provisioned Prometheus datasource and 10-panel dashboard (`ops/grafana/dashboards/ventureverse-overview.json`).
- **Optional Sentry (`app/core/observability.py`):** Activated only when `SENTRY_DSN` is configured, with `sentry_before_send` scrubbing `Authorization`, `Cookie`, `X-CSRF-Token`, and secret fields.

---

## 12. Google Gemini API Integration Overview

The backend integrates the official `google-genai` SDK (`GeminiProvider` in `backend/app/agents/provider.py`, default model `gemini-flash-lite-latest`) through `CentralAIOrchestrator`:

- **Structured JSON Output:** Uses Gemini-compatible wire schemas (stripping unsupported `additionalProperties`) followed by strict local Pydantic v2 validation.
- **Budgets & Protection:** Enforces per-user daily request limits (`100`), per-user daily token budgets (`100,000`), global daily token budgets (`2,000,000`), bounded jittered retries (`GEMINI_MAX_RETRIES=2`), `30s` timeouts, and a `GeminiCircuitBreaker` (`5` consecutive failures → `60s` cooldown).
- **Honest Failure:** Never fabricates AI output; returns `503 ai_provider_unavailable` when unconfigured or unreachable.

For full agent prompts, grounding rules, schemas, and planned future multi-agent architecture, see [AI_AGENTS_DOCUMENTATION.md](AI_AGENTS_DOCUMENTATION.md).

---

## 13. Backend Testing, Static Analysis & Load Testing

Verified local baseline:
- **Automated Test Suite (`pytest`):** **82 passed, 0 failed, 0 skipped** across `backend/tests/` covering health/DB, auth/cookies/CSRF/rate-limiting, scenarios/concepts, deterministic multi-industry simulation (QuickBite, SaaS, FinTech) & concurrency, Marketing Arena, Boardroom Crisis, AI orchestrator/wire schemas/budgets/circuit breaker, 6 Specialist Advisors, Startup Idea Studio & multi-startup isolation, 9-lesson QuickBite tutorial & live mission objective checklists, educator classrooms/assignments/submissions, admin RBAC/audit logs, and observability/metrics.
- **Static Type Checking:** `npx --yes pyright` → **0 errors**.
- **Linting:** `ruff check app tests` → **0 errors**.
- **Dependency Vulnerability Audit:** `pip-audit --progress-spinner off` → **0 known vulnerabilities**.
- **Controlled Load Testing (`ops/load/locustfile.py`):** Executed with Locust against the Docker stack confirming stable latency and zero 5xx errors under concurrent simulation traffic.

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -q -o faulthandler_timeout=60
.\.venv\Scripts\ruff.exe check app tests
npx --yes pyright
.\.venv\Scripts\pip-audit.exe --progress-spinner off
```

---

## 14. Docker Backend Configuration & Production Deployment

- **Dockerfile (`backend/Dockerfile`):** Multi-stage build based on `python:3.12-slim`. Installs wheels into `/opt/venv` in the builder stage, copies runtime artifacts into a minimal runtime stage, and executes as non-root `appuser` (`uid=10001`).
- **Entrypoint:** `uvicorn app.main:app --host 0.0.0.0 --port 8000 --proxy-headers --forwarded-allow-ips="*"` (with configurable workers in production).
- **Healthcheck:** Python probe against `http://127.0.0.1:8000/api/v1/ready` every `15s`.
- **Container Scan (Trivy `--ignore-unfixed`):** `0 CRITICAL, 0 HIGH` Debian OS CVEs (`1 HIGH` remains in the unused base-image `setuptools 70.3.0` package).
- **Cloud Production Deployment (`docker-compose.prod.yml` + `ops/deploy/deploy.sh`):** Exposes only Caddy (`:80`, `:443`) with automatic HTTPS/Let's Encrypt, HSTS, and 10 MB body limit; keeps PostgreSQL, Redis, Prometheus, Alertmanager, and Grafana strictly internal. Rollback procedure: redeploy prior tagged image, restore verified `pg_dump` archive if a destructive schema change occurred, and verify `/api/v1/ready`.

---

## 15. Backend Environment Variables

Configured via `backend/.env` (template at `backend/.env.example`; real `.env` is gitignored and never baked into Docker images):

| Category | Variables |
| :--- | :--- |
| **Application** | `APP_NAME`, `APP_VERSION`, `ENVIRONMENT` (`development` / `production`), `DEBUG`, `ENABLE_API_DOCS`, `CORS_ORIGINS` |
| **Database** | `DATABASE_URL`, `TEST_DATABASE_URL`, `DB_POOL_SIZE`, `DB_MAX_OVERFLOW` |
| **Auth & Cookies** | `JWT_SECRET_KEY`, `JWT_ALGORITHM`, `JWT_ISSUER`, `JWT_AUDIENCE`, `JWT_ACCESS_TOKEN_EXPIRE_MINUTES`, `REFRESH_TOKEN_EXPIRE_DAYS`, `COOKIE_SECURE`, `COOKIE_SAMESITE` |
| **Rate Limiting & Redis** | `RATE_LIMIT_BACKEND` (`redis` / `memory`), `REDIS_URL`, `REDIS_SOCKET_TIMEOUT_SECONDS`, `LOGIN_RATE_LIMIT_MAX_ATTEMPTS`, `LOGIN_RATE_LIMIT_WINDOW_SECONDS` |
| **Google Gemini AI** | `GEMINI_API_KEY`, `GEMINI_MODEL`, `GEMINI_TIMEOUT_SECONDS`, `GEMINI_MAX_RETRIES`, `GEMINI_DAILY_USER_REQUEST_LIMIT`, `GEMINI_DAILY_USER_TOKEN_BUDGET`, `GEMINI_DAILY_GLOBAL_TOKEN_BUDGET`, `GEMINI_CIRCUIT_BREAKER_THRESHOLD`, `GEMINI_CIRCUIT_BREAKER_COOLDOWN_SECONDS` |
| **Observability** | `METRICS_ENABLED`, `LOG_LEVEL`, `SENTRY_DSN`, `SENTRY_TRACES_SAMPLE_RATE` |

---

## 16. Backend Setup & Execution

### Docker (Recommended)

```powershell
Copy-Item backend\.env.example backend\.env
# Edit backend\.env with your PostgreSQL, Redis, JWT, and Gemini values
docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d --build
```

### Native Local Development (Windows PowerShell)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-dev.txt
.\.venv\Scripts\alembic.exe upgrade head
.\.venv\Scripts\uvicorn.exe app.main:app --reload --host 127.0.0.1 --port 8000
```

---

## 17. Backend Limitations

- **External Email Delivery:** Email verification tokens and password-reset emails are not yet connected to an external SMTP/transactional email provider (`users.is_verified` defaults to `False`).
- **Base-Image `setuptools` CVE:** One `HIGH` Trivy finding exists in the unused `setuptools 70.3.0` bundled in the upstream `python:3.12-slim` base image; application dependencies have `0` `pip-audit` vulnerabilities.
- **External Alerting Receiver:** Alertmanager is configured and running, but live Slack/email/PagerDuty delivery requires setting `ALERTMANAGER_WEBHOOK_URL` to an external endpoint.
- **Cloud Host Deployment:** `docker-compose.prod.yml` and `ops/caddy/Caddyfile` are validated locally but have not yet been deployed to a public cloud VM with a live DNS domain.


---

## BACKEND SYSTEM ARCHITECTURE

> **Baseline Reconciliation Note (Code as Source of Truth):** Earlier sections of this document reflected the v1.0 baseline (`12` routers, `71` OpenAPI paths, `34` tables, `11` migrations, `80` tests). As of `20261213_0012 (head)`, the actual verified backend contains **14 API v1 router modules** (adding `startups.py` and `tutorial.py`), **84 OpenAPI paths + `/metrics`**, **40 normalized PostgreSQL application tables** across 9 ORM model modules, **12 linear Alembic migrations**, and **82 passing pytest tests**.
> **Cross-References:** See [AI_AGENTS_DOCUMENTATION.md](./AI_AGENTS_DOCUMENTATION.md#ai-agent-system-architecture), [DATABASE_DOCUMENTATION.md](./DATABASE_DOCUMENTATION.md#database-architecture-and-data-model-design), and [FRONTEND_DOCUMENTATION.md](./FRONTEND_DOCUMENTATION.md#frontend-system-architecture).

### 1. Overall Backend Architecture

VentureVerse uses a **modular, layered monolith** built on Python 3.12 and FastAPI. Rather than introducing premature microservice splits, domain boundaries are enforced through strict package separation under `backend/app/`:

```mermaid
flowchart TB
    CLIENT["Nginx / Caddy Reverse Proxy"]
    MW["Middleware Stack (app/main.py)<br/>CORS · Security Headers (CSP/HSTS/Frame) · Request Correlation ID · Prometheus Timing"]
    API["API Layer (app/api/v1/endpoints/ — 14 Routers · 84 Paths)<br/>Thin HTTP Controllers + Pydantic v2 Request/Response Schemas (app/schemas/)"]
    DEPS["Dependency & Security Layer (app/api/deps.py · app/core/)<br/>get_db · get_current_user · require_role · CSRF · Redis Fail-Closed Rate Limiter"]
    SVC["Application Service Layer (app/services/)<br/>Auth · Learner · Scenario · Startup · Tutorial · Session · Marketing · Crisis ·<br/>Mission · Framework · Reflection · Analytics · Classroom · Admin"]
    DOMAIN["Pure Domain Engines (app/simulator/)<br/>engine.py (7 Revenue Models) · marketing_engine.py · crisis_engine.py"]
    AI["AI Orchestration Layer (app/orchestrator/ · app/agents/)<br/>CentralAIOrchestrator · ContextBuilder · GeminiProvider · 10 Agent Roles"]
    DATA["Persistence & Infrastructure (app/models/ · app/database/)<br/>SQLAlchemy 2.x (40 Tables) · Alembic (12 Migrations) · Redis 7 · Prometheus"]

    CLIENT --> MW --> API
    API --> DEPS
    API --> SVC
    SVC --> DOMAIN
    SVC --> AI
    SVC --> DATA
    AI --> DATA
    DEPS --> DATA
```

| Layer | Actual Directory | Responsibilities | Status |
| :--- | :--- | :--- | :--- |
| **HTTP Entry & Middleware** | `app/main.py` | FastAPI factory, security headers, CORS, correlation IDs, typed `AppError` handlers, `/metrics` | **Implemented and verified** |
| **API Routers & Dependencies** | `app/api/deps.py`, `app/api/v1/router.py`, `app/api/v1/endpoints/` (14 files) | Route registration, JWT/cookie extraction, RBAC guards, dependency injection | **Implemented and verified** |
| **Schemas** | `app/schemas/` (12 files) | Strict Pydantic v2 validation (`ConfigDict(extra="forbid")` on sensitive inputs, Decimal serialization) | **Implemented and verified** |
| **Services** | `app/services/` | Transactional business workflows, ownership checks, `SELECT FOR UPDATE` row locking, idempotency | **Implemented and verified** |
| **Deterministic Simulators** | `app/simulator/` (`engine.py`, `types.py`, `marketing_engine.py`, `crisis_engine.py`) | Pure Python `Decimal` financial/operational math with zero DB/network side effects | **Implemented and verified** |
| **AI Agents & Orchestrator** | `app/agents/`, `app/orchestrator/` | Grounded Gemini SDK calls, wire schemas, retries, circuit breaker, token budgets | **Implemented and verified** |
| **Background / Scheduled Jobs** | Docker `backup` container (`ops/backup/`), `migrate` one-shot container | Automated `pg_dump` + SHA-256 + restore verify; no in-process Celery/RQ worker queue yet | **Implemented (Docker cron) / Async worker queue Planned** |

### 2. Backend Component Architecture

| Component | Primary Module(s) | Interactions | Status |
| :--- | :--- | :--- | :--- |
| **Authentication & Sessions** | `endpoints/auth.py`, `services/auth_service.py`, `core/security.py` | Writes `users`, `learner_profiles`, `auth_sessions`; checks Redis `LoginRateLimiter` | **Implemented and verified** |
| **User & Learner Management** | `endpoints/learners.py`, `services/learner_service.py` | Manages `learner_profiles`, password changes, session revocation, aggregated progress | **Implemented and verified** |
| **Startup & Membership Management** | `endpoints/startups.py`, `services/startup_service.py`, `models/startup.py` | Manages `startups`, `startup_memberships`, `startup_business_models`, cross-user isolation (`403`) | **Implemented and verified** |
| **Industry Configuration** | `models/startup.py` (`IndustryConfiguration`), `services/startup_service.py` | Seeds & serves 7 industry templates driving `SimulationConfig` | **Implemented and verified** |
| **Tutorial Progression** | `endpoints/tutorial.py`, `services/tutorial_service.py` | Tracks 9-lesson QuickBite Bengaluru state (`tutorial_progress`) linked to dedicated tutorial session | **Implemented and verified** |
| **Mission Progression** | `endpoints/sessions.py`, `services/mission_service.py` | Computes live PostgreSQL-verified `objective_checks` and `ready_to_complete` before unlocking next mission | **Implemented and verified** |
| **Simulation & Decision Execution** | `endpoints/sessions.py`, `services/session_service.py`, `simulator/engine.py` | Locks `game_sessions` + `business_states`, runs `simulate_turn`, writes `student_decisions` + `business_metric_snapshots` | **Implemented and verified** |
| **Department Workspaces** | `endpoints/marketing.py`, `crises.py`, `frameworks.py`, `scenarios.py` | Powers Marketing Arena, Boardroom Crisis, Finance break-even/SWOT frameworks, Concept Graph | **Implemented and verified** |
| **AI Agents & Specialist Advisors** | `endpoints/ai.py`, `orchestrator/orchestrator.py`, `agents/*.py` | Routes Concept Connector, Mentor, Evaluator, 6 Advisors; writes `agent_interactions`, `learning_evaluations`, `advisor_recommendations` | **Implemented and verified** |
| **Classrooms, Assignments & Submissions** | `endpoints/classrooms.py`, `services/classroom_service.py` | Educator RBAC, join codes, pending→approved membership workflow, assignments, student submissions, cohort analytics | **Implemented and verified** |
| **Admin Governance & Analytics** | `endpoints/admin.py`, `services/analytics_service.py` | Admin-only user/role management with immutable `admin_audit_logs`; session comparisons & learner trends | **Implemented and verified** |
| **Notifications (Email / Push / In-App)** | — | No SMTP, webhook-user notification, or in-app notification table exists yet | **Planned / not implemented** |

### 3. API Architecture

- **Versioning & Routing:** All application endpoints are mounted under `/api/v1` in `backend/app/api/v1/router.py` across 14 domain routers (`health`, `admin`, `ai`, `auth`, `classrooms`, `crises`, `frameworks`, `learners`, `marketing`, `reflections`, `scenarios`, `sessions`, `startups`, `tutorial`). `/metrics` is exposed at root on the internal backend port (`8000`) and blocked at Nginx.
- **Request Lifecycle:**

```mermaid
sequenceDiagram
    participant C as Client / Nginx
    participant MW as FastAPI Middleware
    participant DEP as Auth / CSRF / RateLimit Deps
    participant RT as Router + Pydantic Schema
    participant SVC as Domain Service
    participant DB as PostgreSQL 18

    C->>MW: HTTP Request (/api/v1/...)
    MW->>MW: Attach X-Request-ID, start Prometheus timer
    MW->>DEP: Validate Bearer JWT, Cookie CSRF, RBAC role, Redis limit
    DEP->>RT: Inject authenticated User & scoped Session (get_db)
    RT->>RT: Validate request payload (Pydantic v2)
    RT->>SVC: Execute transactional business logic
    SVC->>DB: SQLAlchemy 2.x queries / SELECT FOR UPDATE / COMMIT
    DB-->>SVC: Persisted ORM entities
    SVC-->>MW: Typed response model
    MW-->>C: JSON response + Security Headers + X-Request-ID
```

- **Error Handling:** `app/core/exceptions.py` maps typed `AppError` subclasses (`BadRequestError` `400`, `AuthenticationError` `401`, `AuthorizationError` `403`, `NotFoundError` `404`, `ConflictError` `409`, `InsufficientFundsError` `400`, `RateLimitExceededError` `429`, `AIProviderUnavailableError` `503`) into consistent JSON error envelopes (`{ "error": { "code", "message", "details", "request_id" } }`).
- **Pagination & Filtering:** Supported on list endpoints such as `GET /api/v1/admin/users`, `GET /api/v1/admin/audit-logs`, `GET /api/v1/ai/sessions/{id}/interactions`, and `GET /api/v1/startups` (status/archive filters); full cursor-based pagination across all secondary list endpoints is **Partially implemented**.

### 4. Simulation Engine Architecture

Implemented in `backend/app/simulator/engine.py` and `types.py` as pure, side-effect-free functions operating exclusively on `Decimal` (`ROUND_HALF_UP`, 2 decimal places).

- **Verified Supported Revenue Models (`industry_configurations.revenue_model` CHECK constraint & `_compute_revenue_and_industry_kpis`):**
  1. `commission_delivery` — QuickBite Bengaluru food-delivery GMV commission + delivery fee model.
  2. `subscription_saas` — Computes MRR, ARR, monthly churn, LTV, and LTV:CAC ratio.
  3. `transaction_fintech` — Computes Gross Transaction Volume (GTV), take-rate + per-tx fee, transaction success rate, fraud exposure, and compliance cost.
  4. `course_edtech` — Computes course enrolment GMV revenue, enrolled learners, and completion rate.
  5. `ecommerce_margin` — Computes product gross margin, fulfilment throughput, and return rate impact.
  6. `agri_yield_sales` — Computes harvest/supply yield sales, spoilage impact, and fulfillment efficiency.
  7. `generic_unit_sales` — Configurable baseline unit-economics model for custom industries.
- **QuickBite vs. Multi-Industry Support:** QuickBite Bengaluru (`commission_delivery`, ₹5,00,000 seed capital) runs on the exact same `simulate_turn()` engine as user-created startups; its 9-lesson guided tutorial (`tutorial_progress`) wraps a dedicated tutorial `Startup` and `GameSession` without hardcoding food-delivery logic into other industries.

```mermaid
sequenceDiagram
    participant U as Founder
    participant API as sessions.py
    participant SVC as SessionService
    participant DB as PostgreSQL 18
    participant SIM as simulator/engine.py

    U->>API: POST /api/v1/sessions/{id}/decisions (Idempotency-Key + TurnDecisionInput)
    API->>SVC: execute_turn_decision(user, session_id, payload)
    SVC->>DB: SELECT game_sessions & business_states FOR UPDATE
    SVC->>DB: Check Idempotency-Key uniqueness (409 on replay)
    SVC->>SVC: Load IndustryConfiguration -> build SimulationConfig
    SVC->>SIM: validate_decision_inputs() & simulate_turn(state, decision, config)
    SIM-->>SVC: TurnSimulationResult (new_state, period P&L, industry_kpis)
    SVC->>DB: INSERT student_decisions + business_metric_snapshots; UPDATE business_states & game_sessions.current_turn
    SVC->>DB: COMMIT transaction
    SVC-->>U: 201 Created (Updated BusinessState + Snapshot + Turn Result)
```

### 5. Authentication and Security Architecture

- **Password Hashing:** `bcrypt` via `app/core/security.py`; plaintext passwords are never logged or stored.
- **Token & Cookie Lifecycle:** Short-lived HS256 JWT access tokens (`15m` default) held in frontend memory only; opaque refresh tokens stored as SHA-256 hashes in `auth_sessions` inside `HttpOnly`, `SameSite=Lax` (configurable `COOKIE_SECURE=true` in production) cookies with rotation and **token-family reuse detection** (reusing a rotated token revokes the entire `token_family_id`).
- **CSRF Protection:** Double-submit cookie (`vv_csrf_token` cookie compared against `X-CSRF-Token` header) enforced on cookie-authenticated refresh and logout endpoints.
- **RBAC & Isolation:** `require_role("educator", "admin")` and `require_role("admin")` guard privileged endpoints; learner registration restricts self-selected roles strictly to `learner` or `educator` (never `admin`). Startup and session services verify `user_id` ownership or active `startup_memberships` on every read/write.
- **Fail-Closed Rate Limiting:** `RedisRateLimiter` (`app/core/rate_limiter.py`) enforces per-IP and per-account sliding windows in Redis 7; if Redis is unavailable during authentication, login/register fail closed (`503`) rather than disabling brute-force protection.
- **Security Headers & Secrets:** `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Content-Security-Policy`, and `Strict-Transport-Security` (in production) applied in `app/main.py`; all secrets typed as `SecretStr` in `app/core/config.py`.

### 6. Infrastructure Architecture

```mermaid
flowchart TB
    USER["Microsoft Edge / Web Browser"]
    PROXY["Nginx (frontend:8080 -> host:8088)<br/>or Caddy HTTPS (prod)"]
    API["FastAPI + Uvicorn<br/>(ventureverse-backend:8000)"]
    MIG["One-Shot Alembic Migrate<br/>(ventureverse-migrate)"]
    PG[("PostgreSQL 18<br/>(ventureverse-postgres)<br/>Named Volume: ventureverse_pgdata")]
    REDIS[("Redis 7<br/>(ventureverse-redis)<br/>Auth-Protected Rate Limits")]
    BKP["Automated Backup Container<br/>(ventureverse-backup)<br/>pg_dump + SHA-256 + verify_restore.sh"]
    PROM["Prometheus<br/>(Scrapes /metrics every 15s)"]
    GRAF["Grafana<br/>(Provisioned Dashboards)"]
    ALERT["Alertmanager<br/>(Webhook Alert Routing)"]
    GEMINI["Google Gemini API<br/>(External HTTPS)"]

    USER --> PROXY --> API
    MIG --> PG
    API --> PG
    API --> REDIS
    API --> GEMINI
    BKP --> PG
    PROM --> API
    PROM --> ALERT
    GRAF --> PROM
```

- **CI/CD:** `.github/workflows/ci.yml` executes Ruff lint, Pyright typecheck, `pip-audit`, pytest against PostgreSQL 18 + Redis 7, frontend `tsc --noEmit` + Vitest + `vite build`, Docker image builds, and Trivy container vulnerability scanning.

### 7. Backend Operational Flows

```mermaid
sequenceDiagram
    participant U as User (Student / Educator)
    participant API as FastAPI v1
    participant R as Redis 7
    participant DB as PostgreSQL 18

    Note over U,DB: 1. User Login
    U->>API: POST /api/v1/auth/login
    API->>R: Check IP + account sliding window (fail-closed)
    API->>DB: Verify bcrypt hash; INSERT auth_sessions(token_family_id)
    API-->>U: 200 OK (Access JWT in JSON + HttpOnly Refresh Cookie + CSRF Cookie)

    Note over U,DB: 2. Tutorial Progression
    U->>API: POST /api/v1/tutorial/quickbite/start & /lessons/{n}/complete
    API->>DB: Upsert tutorial_progress + dedicated QuickBite Startup & GameSession
    API-->>U: 200 OK (Updated lesson state & unlocked next lesson)

    Note over U,DB: 3. Classroom Assignment Submission
    U->>API: POST /api/v1/classrooms/{cid}/assignments/{aid}/submissions
    API->>DB: Verify approved classroom_memberships + owned session; UPSERT assignment_submissions
    API-->>U: 201 Created (Persisted submission reflected in Educator Analytics)
```

*(Startup Creation & Idea Analysis, Decision Execution, and AI Advisor Consultation flows are detailed in Sections 4 and [AI_AGENTS_DOCUMENTATION.md](./AI_AGENTS_DOCUMENTATION.md#6-agent-communication--data-flow-sequence-diagrams).)*

### 8. Error Handling, Concurrency and Reliability

- **Transactional Atomicity:** Every mutating service commits a single SQLAlchemy unit of work and rolls back on `IntegrityError` or `AppError`.
- **Concurrency Control:** `SELECT FOR UPDATE` row locks on `game_sessions` and `business_states` prevent race conditions when concurrent decision, campaign launch, or crisis response requests arrive.
- **Idempotency:** `student_decisions`, `campaigns`, and `crisis_responses` enforce composite unique `(session_id, idempotency_key)` indexes so network retries never double-deduct cash (`409 Conflict` on replay).
- **Resilience Summary:** Redis outage fails closed on auth (`503`); Gemini outage returns `503 ai_provider_unavailable` without affecting deterministic simulation; PostgreSQL readiness is continuously probed by `/api/v1/ready` and Prometheus pool gauges.
