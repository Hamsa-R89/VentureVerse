# VentureVerse

**AI-Powered Startup Creation, Entrepreneurship Learning, Business Simulation & Intelligence Platform**

> **"Learn business by building and running a business."**

VentureVerse is a full-stack, industry-independent educational startup simulation platform. Learners bring their own startup ideas across any industry (SaaS, FinTech, EdTech, E-commerce, AgriTech, FoodTech, HealthTech, TravelTech, CleanTech, or custom models), collaborate with Google Gemini AI to structure an editable Business Model Canvas, approve and launch playable companies, explore interactive **3D miniature business worlds**, operate departments, navigate deterministic financial and operational consequences, attend miniature boardroom meetings, and track measurable entrepreneurship mastery.

**QuickBite Bengaluru** (a ₹5,00,000 seed-funded hyperlocal food-delivery startup) is included as a **9-lesson guided beginner tutorial**—not the sole business supported by the platform.

---

## Table of Contents

1. [Project Identity & Objectives](#1-project-identity--objectives)
2. [Project Preview & Visual Design](#2-project-preview--visual-design)
3. [Project Information](#3-project-information)
4. [Project URLs & Service Endpoints](#4-project-urls--service-endpoints)
5. [The Problem VentureVerse Solves](#5-the-problem-ventureverse-solves)
6. [Complete Platform Features](#6-complete-platform-features)
7. [How VentureVerse Works](#7-how-ventureverse-works)
8. [System Architecture](#8-system-architecture)
9. [AI Agent Architecture](#9-ai-agent-architecture)
10. [Backend Architecture](#10-backend-architecture)
11. [Database Architecture](#11-database-architecture)
12. [Frontend Architecture](#12-frontend-architecture)
13. [Technology Stack](#13-technology-stack)
14. [Repository Structure](#14-repository-structure)
15. [Local Development Setup](#15-local-development-setup)
16. [Environment Variables](#16-environment-variables)
17. [Testing & Quality Assurance](#17-testing--quality-assurance)
18. [Security](#18-security)
19. [Deployment & Infrastructure](#19-deployment--infrastructure)
20. [Documentation Directory](#20-documentation-directory)
21. [Project Status & Roadmap](#21-project-status--roadmap)
22. [Contribution Guidelines & License](#22-contribution-guidelines--license)

---

## 1. Project Identity & Objectives

| Dimension | Description |
| :--- | :--- |
| **Core Concept** | *Learn business by building and running a business*—combining real startup ideation, deterministic unit economics, 3D miniature company exploration, and grounded AI coaching. |
| **Primary Objectives** | Bridge entrepreneurship theory and practice; let learners test ideas risk-free with exact `Decimal` math; connect every business decision to multi-department trade-offs; provide rubric-based learning assessment and educator cohort analytics. |
| **Target Users** | University & high-school entrepreneurship students, aspiring founders, startup incubators, and educators managing classroom cohorts and assignments. |
| **What Makes VentureVerse Different** | Strict architectural separation between **deterministic Python `Decimal` simulation** (source of truth for all money, demand, capacity, ROI, and crises) and **read-only Google Gemini AI agents** (coaching, analysis, and rubric evaluation). AI never fabricates financial outcomes. |

---

## 2. Project Preview & Visual Design

VentureVerse pairs a **dark navy glassmorphic interface** (`#0B1020`, `#111A2E`, `#0B132B`) with **Three.js realistic 3D miniature architectural environments**:

- **Implemented 3D Visuals:** Nighttime glass startup HQ (`/login`, `/register`), grounded 10-building miniature startup campus (`/`, `/dashboard`, `/universe`, `/sessions/:id/hub`), cutaway glass-walled miniature executive boardroom with speaker highlighting (`/sessions/:id/boardroom-crisis`), and industry-aware miniature department offices (`/choose-journey`, `/startup-studio`, `/sessions/:id/finance`, `/marketing-arena`, `/results`). All 3D scenes include keyboard-accessible 2D directory fallbacks and `prefers-reduced-motion` support.
- **Planned Visual Enhancements:** Licensed third-party rigged `.glb` human character avatars (`GLTFLoader` + `THREE.AnimationMixer` integration is already built in `CharacterSystem.ts`; currently renders clearly labeled articulated architectural miniature stand-ins—see [ASSETS.md](./ASSETS.md)).

### Verified Live Application Screenshots (Captured Locally in Microsoft Edge)

| View | Preview | View | Preview |
| :--- | :---: | :--- | :---: |
| **Landing & 3D Miniature Campus** | ![Landing Page](artifacts/local-verification/01_landing.png) | **Login (Nighttime Miniature HQ)** | ![Login Night HQ](artifacts/local-verification/02_login_night_hq.png) |
| **Registration (Student / Educator)** | ![Registration](artifacts/local-verification/03_register.png) | **Student Command Dashboard** | ![Student Dashboard](artifacts/local-verification/04_student_dashboard.png) |
| **3D Startup Universe (10 Buildings)** | ![3D Startup Universe](artifacts/local-verification/05_startup_universe_3d.png) | **QuickBite Guided Tutorial** | ![QuickBite Tutorial](artifacts/local-verification/06_quickbite_tutorial.png) |
| **Startup Idea Studio (Any Industry)** | ![Startup Idea Studio](artifacts/local-verification/07_startup_idea_studio.png) | **Startup Workspace Hub** | ![Workspace Hub](artifacts/local-verification/08_workspace_hub.png) |
| **Decision Arena (Simulation)** | ![Decision Arena](artifacts/local-verification/09_decision_arena.png) | **Executive Boardroom & Crisis** | ![Boardroom Crisis](artifacts/local-verification/10_boardroom_crisis.png) |
| **Marketing Arena** | ![Marketing Arena](artifacts/live-playtest/10_marketing_arena_edge.png) | **Finance Control Room** | ![Finance Workspace](artifacts/live-playtest/12_finance_dept_edge.png) |
| **Socratic AI Business Mentor** | ![AI Mentor](artifacts/live-playtest/14_ai_mentor_edge.png) | **Educator Cohort Analytics** | ![Educator Analytics](artifacts/live-playtest/31_educator_analytics_closure_edge.png) |

---

## 3. Project Information

| Field | Information |
| :--- | :--- |
| **Project Name** | VentureVerse |
| **Repository** | `https://github.com/Hamsa-R89/VentureVerse` |
| **Category** | AI-powered startup simulation & entrepreneurship learning platform |
| **Application Type** | Full-stack web application (SPA + REST API) |
| **Frontend** | React 19, TypeScript (strict), Vite 6, Tailwind CSS v4, React Router v7, TanStack Query v5 |
| **Backend** | Python 3.12, FastAPI, SQLAlchemy 2.x, Alembic, Pydantic v2 |
| **Database** | PostgreSQL 18 (50 normalized application tables + `alembic_version`, Alembic head `20261214_0015`) |
| **Cache & Rate Limiting** | Redis 7 (fail-closed distributed sliding-window rate limits) |
| **AI Integration** | Official Google Gen AI Python SDK (`google-genai`, default `gemini-flash-lite-latest`) |
| **3D & Visualization** | Three.js (`0.187.0`), Recharts, React Flow (`@xyflow/react`), Lucide React |
| **Containerization & Ops** | Docker Compose, Nginx (`nginx:stable-alpine`), Prometheus, Grafana, Alertmanager, Caddy (prod template) |
| **Testing & QA** | Pytest (87 backend tests), Vitest (30 frontend tests), Playwright E2E, Microsoft Edge live playtesting, Pyright, Ruff, Locust, `pip-audit`, Trivy |

---

## 4. Project URLs & Service Endpoints

> **Local-Only Notice:** All `localhost` / `127.0.0.1` URLs below are **local development endpoints only** and are **not** publicly deployed or externally accessible. **No public production deployment exists yet** (`docker-compose.prod.yml` and `ops/caddy/Caddyfile` are local templates only).

| Service | Local URL / Port | Purpose & Availability |
| :--- | :--- | :--- |
| **GitHub Repository** | `https://github.com/Hamsa-R89/VentureVerse` | Source repository |
| **Development Frontend (Vite HMR)** | `http://localhost:5173` | Native React + Vite dev server (`npm run dev`), hot-reloading source edits and proxying `/api` → `http://127.0.0.1:8000` |
| **Docker Nginx Frontend** | `http://localhost:8088` *(or `:8080` default)* | Production-like static SPA build served by `ventureverse-frontend` (`nginx:stable-alpine`), reverse-proxying `/api/` → `backend:8000` |
| **Backend REST API** | `http://127.0.0.1:8000` | FastAPI backend (`84` OpenAPI paths under `/api/v1`) |
| **Health Endpoint (Liveness)** | `http://127.0.0.1:8000/api/v1/health` | Process liveness check (`{"status":"ok"}`) |
| **Readiness Endpoint (DB + Redis)** | `http://127.0.0.1:8000/api/v1/ready` | Active PostgreSQL (`SELECT 1`) + Redis connectivity check (`{"status":"ready"}`) |
| **Swagger API Docs** | `http://127.0.0.1:8000/docs` | Enabled in dev (`ENABLE_API_DOCS=true` in `docker-compose.dev.yml`); disabled by default in production |
| **ReDoc API Reference** | `http://127.0.0.1:8000/redoc` | Enabled when `ENABLE_API_DOCS=true` |
| **OpenAPI JSON Schema** | `http://127.0.0.1:8000/openapi.json` | Enabled when `ENABLE_API_DOCS=true` |
| **PostgreSQL 18 (Docker)** | `127.0.0.1:5433` | Host-mapped PostgreSQL 18 (`ventureverse`, Alembic head `20261213_0012`) |
| **Redis 7 (Docker)** | `127.0.0.1:6380` | Host-mapped Redis 7 (authenticated fail-closed rate limiting) |
| **Prometheus Metrics (Internal)** | `http://127.0.0.1:8000/metrics` | Backend Prometheus scrape endpoint (blocked at Nginx) |
| **Prometheus UI** | `http://localhost:9090` | Metrics collection & alerting rules (`docker-compose.dev.yml`) |
| **Grafana Dashboards** | `http://localhost:3001` | Provisioned backend, DB, Redis & Gemini dashboards (`docker-compose.dev.yml`) |
| **Alertmanager** | `http://localhost:9093` | Alert routing & webhook dispatch (`docker-compose.dev.yml`) |

---

## 5. The Problem VentureVerse Solves

Conventional entrepreneurship education suffers from six structural gaps:

1. **Theory disconnected from consequences:** Students memorize frameworks (SWOT, BMC, CAC/LTV) without experiencing how pricing, hiring, or marketing spend drains cash runway or overloads capacity.
2. **Rigid single-scenario simulations:** Most academic games lock every student into one hardcoded business rather than letting them test their own startup idea.
3. **Unstructured idea validation:** Founders jump from a vague idea to assumptions without separating verified facts from hypotheses.
4. **Opaque cross-department trade-offs:** Learners rarely see how a Marketing surge triggers an Operations bottleneck, drops satisfaction, hurts HR morale, and forces an Executive Boardroom crisis.
5. **Separated learning and performance:** Simulation scores are rarely linked to rubric-based reflections and concept mastery trends.
6. **Ungrounded AI advice:** Generic chatbots hallucinate metrics and give advice detached from real business telemetry.

**VentureVerse solves this** by uniting a multi-industry deterministic `Decimal` simulation engine, a 3D miniature company workspace, structured rubric evaluations, educator classroom management, and read-only Google Gemini agents grounded strictly in persisted PostgreSQL state.

---

## 6. Complete Platform Features

Legend: **Implemented** = verified in code & tests · **Partial** = implemented with documented scope limits · **Planned** = not yet implemented.

### User & Authentication
- **Implemented:** Student (`learner`) and Educator (`educator`) registration (never exposes `admin`), login, short-lived in-memory JWT access tokens, rotating `HttpOnly` refresh cookies with token-family reuse detection, double-submit CSRF protection, logout revocation, password change, profile management, and backend RBAC (`learner`, `educator`, `admin`).

### Startup Creation & Portfolio
- **Implemented:** Submit any startup idea across 7+ industry templates (`foodtech`, `saas`, `fintech`, `edtech`, `ecommerce`, `agritech`, `custom`), Gemini-generated editable Business Model Canvas separating user facts from AI assumptions, explicit founder approval gate before launch, multi-startup portfolio management (`/startups`), archive/reopen, and strict cross-user `403` isolation.

### Playable 3D Company-Life Simulator & Realistic Miniature Headquarters
- **Implemented — Full Playable 3D Company Headquarters (`/play/hq`):** Third-person articulated 3D Founder character (`WASD`/Arrows, `Shift` sprint, `Space` jump, `F` sit at workstation with typing animation, `E` talk to managers/employees, mouse-drag camera orbit, `Esc` pause) across 16+ connected company zones (CEO Office, Finance Arena, Marketing Arena, Boardroom, Crisis Room, Decision Arena, Sales, Product/Tech, HR, Operations, Customer Support, Learning & Mentoring Center, Cafeteria, Expansion Wing) with 11+ persistent AI managers/employees rendered live inside their departments.
- **Implemented — Realistic Cutaway 3D Miniature Headquarters (`/universe`):** Detailed multi-floor architectural diorama with translucent reflective glass walls, exposed interiors (oval Boardroom conference table, red-alert Crisis command wall, holographic Decision table, Finance control room, Marketing studio, Sales CRM wing, Product server racks, Operations shelves, HR lounge, Mentoring center), landscaped trees, roads, parking lot with cars, Orbit/Pan/Zoom, smooth click-to-focus camera transitions, Day/Night mode, Full-Screen mode, and real FPS/draw-call/triangle telemetry synchronized live with PostgreSQL company state.
- **Implemented — Company Messaging, AI Employees & Natural-Language Decision Engine (`/api/v1/company/*`):** PostgreSQL tables `company_employees`, `company_assignments`, `company_messages`, and `natural_language_decisions` (migration `20261214_0014`). Founders chat naturally with role-specific managers (powered by Google Gemini when configured, with honest grounded fallback), receive real department work assignments, hire new employees with cash-runway validation, and type natural-language business instructions (e.g., *"Reduce unnecessary operating costs by 10%, but don't reduce employee salaries"*) that are parsed, constraint-validated, explicitly confirmed by the founder, and executed atomically in the deterministic business simulation engine.
- **Implemented — 15-Stage Guided Founder Journey, Real Delegation, Stakeholder Boardroom, Multi-Department Crisis & 7-Department Workflows (`/api/v1/company/*`, migration `20261214_0015`):** PostgreSQL tables `founder_journey_progress`, `delegated_tasks`, `stakeholder_meetings`, and `multi_dept_crises` powering a beginner-friendly 15-stage founder progression, Finance Manager Project Budget builder, department-validated task delegation with deadline/late consequences, interactive Boardroom investor Q&A & term negotiation affecting live cash balance, state-driven 6-department crisis response, and real operational actions across Finance, Marketing, Sales, Product, Operations, HR, and Customer Support—all integrated directly inside the `/play/hq` Founder Workstation Terminal alongside every existing AI assistant.
- **Implemented — Full 3D Startup City (`/play/city`) & Startup Rush (`/play/startup-rush`):** Preserves the explorable 10-building 3D city, persistent HQ theme/tier customization, all 8 Startup Rush challenge modes across 6 3D districts, procedural Web Audio SFX, and real PostgreSQL cohort leaderboards.

### Business Simulation Engine
- **Implemented:** Pure Python `Decimal` simulation engine supporting **7 revenue models** (`commission_delivery`, `subscription_saas`, `transaction_fintech`, `course_edtech`, `ecommerce_margin`, `agri_yield_sales`, `generic_unit_sales`), turn decision execution under PostgreSQL `SELECT FOR UPDATE` locks, `Idempotency-Key` protection, industry-specific KPIs, full decision history, and turn-by-turn metric snapshots.

### Learning Experience
- **Implemented:** 9-lesson **QuickBite Bengaluru Guided Tutorial** (`/tutorial`) with pause/resume/skip/restart, live PostgreSQL-verified mission checklists (`objective_checks`, `ready_to_complete`), backend-derived Level/XP progression HUD, interactive React Flow Concept Graph, SWOT/Segmentation/Break-Even frameworks, reflections, and 5-criterion AI rubric evaluations with strict mastery gating.

### AI Agent System (10 Grounded Roles)
- **Implemented:** **Concept Connector**, **Socratic Business Mentor**, **Learning Evaluator**, **Startup Idea Studio Architect**, and **6 Specialist AI Advisors** (**Strategy**, **Finance**, **Marketing**, **Operations**, **HR**, **Technology**)—all using Gemini JSON wire schemas (zero `additionalProperties`), bounded retries, circuit breaker, and daily user/global token budgets.

### Business Departments & Simulation Experiences
- **Implemented:** **Finance** (Control Room & Decimal Break-Even), **Marketing** (₹1,00,000 segmented Marketing Arena), **Operations** (Decision Arena & capacity/fulfilment engine), **HR & Executive Boardroom** (deterministic Crisis Detection, 5 executive stakeholder briefings, interactive 3D miniature boardroom), **Technology** (AI Mentor Hall & Specialist Advisors), **Strategy** (Concept Graph & Frameworks), and **Analytics** (Progress Dashboard, Session Results, Replay & Compare).

### Educator & Classroom Management
- **Implemented:** Classroom creation, join codes, invite links, pending→approved/revoked student membership workflows, pending-state query guards, assignment publishing, student assignment submissions persisted in PostgreSQL, and live educator cohort analytics.
- **Partial:** Educators can inspect student submissions and cohort analytics; inline numeric gradebook scoring and CSV export are **Planned**.

### Analytics, Reporting & Governance
- **Implemented:** Persisted cash/revenue/expense/profit charts, concept mastery breakdown, 3 learning dimension averages, multi-session strategy comparison, and backend Admin governance + immutable `admin_audit_logs`.
- **Planned:** Dedicated browser Admin Console UI, automated PDF report export, and SMTP email notifications.

---

## 7. How VentureVerse Works

```mermaid
flowchart LR
    A["1. Register / Login<br/>(Student or Educator)"] --> B["2. Onboarding &<br/>Choose Journey"]
    B --> C1["QuickBite Guided Tutorial<br/>(9 Lessons · ₹5,00,000)"]
    B --> C2["Startup Idea Studio<br/>(Any Industry)"]
    C2 --> D["AI Business Model Analysis<br/>(Edit & Explicit Approval)"]
    C1 & D --> E["3D Miniature Campus &<br/>Startup Hub"]
    E --> F["Operate Departments<br/>(Decision · Marketing · Finance ·<br/>Miniature Boardroom)"]
    F --> G["Deterministic Simulation Turn<br/>(Decimal Engine + PostgreSQL)"]
    G --> H["Consult AI Mentor &<br/>6 Specialist Advisors"]
    H --> I["Reflections, Rubric Evaluation,<br/>Analytics & Final Results"]
```

- **QuickBite Guided Tutorial (`/tutorial`):** Designed for first-time learners. Walks through 9 structured lessons—from reading initial seed capital (`₹5,00,000`) and mapping concept dependencies to executing Turn 1, launching a marketing campaign, handling a boardroom crisis, consulting AI mentors, and completing verified missions—in an isolated tutorial startup that never overwrites custom startups.

---

## 8. System Architecture

```mermaid
flowchart TB
    subgraph FE["Frontend (React 19 · TypeScript · Vite 6 · Three.js · Recharts)"]
        UI["30 Lazy Routes · 3D Miniature World · TanStack Query · In-Memory JWT"]
    end

    subgraph PROXY["Reverse Proxy"]
        NGX["Nginx (Dev/Docker) · Caddy HTTPS (Prod Template)"]
    end

    subgraph BE["Backend (Python 3.12 · FastAPI · 14 Routers · 84 Paths)"]
        API["API v1 + Auth/RBAC + CSRF + Middleware"]
        SVC["Domain Services (Startups · Sessions · Marketing · Crises · Tutorial · Classrooms)"]
        SIM["Deterministic Simulation Engine (Decimal · 7 Revenue Models)"]
        ORCH["Central AI Orchestrator (10 Grounded Agent Roles · Budgets · Circuit Breaker)"]
    end

    subgraph DATA["Data, Cache & Observability"]
        PG[("PostgreSQL 18<br/>40 Tables · SQLAlchemy 2.x · 12 Alembic Migrations")]
        RD[("Redis 7<br/>Fail-Closed Rate Limits")]
        OPS["Prometheus · Grafana · Alertmanager · Backup Container · GitHub Actions CI"]
    end

    GEMINI["Google Gemini API<br/>(gemini-flash-lite-latest)"]

    UI --> NGX --> API
    API --> SVC
    API --> RD
    SVC --> SIM
    SVC --> ORCH
    SVC --> PG
    ORCH --> PG
    ORCH --> GEMINI
    OPS -.->|"Scrapes /metrics · Backs up PG"| BE
    OPS -.-> PG
```

---

## 9. AI Agent Architecture

```mermaid
flowchart LR
    REQ["Authenticated AI Request<br/>(/api/v1/ai/... or /startups/analyze-idea)"] --> RL["Redis Rate Limit +<br/>Daily PG Token Budgets"]
    RL --> ORCH["CentralAIOrchestrator / StartupService<br/>(Ownership & Context Builder)"]
    ORCH --> AG["10 Grounded Agents<br/>Concept Connector · Socratic Mentor · Learning Evaluator ·<br/>6 Specialist Advisors · Startup Studio Architect"]
    AG --> PROV["GeminiProvider<br/>(Wire Schema · Retries · Circuit Breaker)"]
    PROV --> GEM["Google Gemini API"]
    ORCH --> DB[("PostgreSQL 18<br/>agent_interactions · learning_evaluations ·<br/>advisor_recommendations")]
```

- **Strict Boundary:** AI agents are strictly **read-only** over simulation state. They provide explanations, Socratic guidance, editable Business Model Canvas drafts, specialist advice, and rubric scoring—never mutating cash, demand, ROI, or crisis outcomes. When Gemini is unavailable, endpoints return `503 ai_provider_unavailable` without fabricating responses.
- Full technical reference: [docs/AI_AGENTS_DOCUMENTATION.md](./docs/AI_AGENTS_DOCUMENTATION.md)

---

## 10. Backend Architecture

```mermaid
flowchart LR
    MW["FastAPI Middleware<br/>CORS · Security Headers · Request ID · Metrics"] --> R["14 API v1 Routers<br/>(Pydantic v2 Schemas)"]
    R --> D["Auth / RBAC / CSRF / Redis Deps"]
    R --> S["Transactional Domain Services<br/>(SELECT FOR UPDATE · Idempotency-Key)"]
    S --> SIM["Pure Decimal Simulators<br/>(engine · marketing · crisis)"]
    S --> PG[("PostgreSQL 18")]
```

- Built with Python 3.12, FastAPI, SQLAlchemy 2.x, and Pydantic v2 across 14 router modules (`84` OpenAPI paths + `/metrics`), enforcing fail-closed Redis rate limiting on auth, typed `AppError` JSON responses, and transactional `SELECT FOR UPDATE` concurrency control.
- Full technical reference: [docs/BACKEND_DOCUMENTATION.md](./docs/BACKEND_DOCUMENTATION.md)

---

## 11. Database Architecture

```mermaid
erDiagram
    users ||--|| learner_profiles : "has"
    users ||--o{ auth_sessions : "rotates refresh"
    users ||--o{ startups : "owns"
    users ||--o{ startup_memberships : "collaborates"
    users ||--o{ tutorial_progress : "tracks 9 lessons"
    industry_configurations ||--o{ startups : "configures"
    startups ||--o| startup_business_models : "editable canvas"
    startups ||--o{ game_sessions : "runs"
    game_sessions ||--|| business_states : "current state"
    game_sessions ||--o{ student_decisions : "logs turns"
    game_sessions ||--o{ business_metric_snapshots : "turn history"
    game_sessions ||--o{ campaigns : "marketing"
    game_sessions ||--o{ crisis_events : "boardroom crises"
    game_sessions ||--o{ agent_interactions : "AI audit"
    game_sessions ||--o{ learning_evaluations : "rubric grades"
    game_sessions ||--o{ advisor_recommendations : "specialist advice"
    classrooms ||--o{ classroom_memberships : "enrolls"
    classrooms ||--o{ classroom_assignments : "publishes"
    classroom_assignments ||--o{ assignment_submissions : "collects"
```

- **PostgreSQL 18** with **40 normalized application tables** (+ `alembic_version` = 41), **12 linear Alembic migrations** (`20261212_0001` → `20261213_0012 (head)`), **zero `FLOAT` financial columns** (exact `NUMERIC` everywhere), and database-enforced `CHECK`/`UNIQUE` constraints.
- Full technical reference: [docs/DATABASE_DOCUMENTATION.md](./docs/DATABASE_DOCUMENTATION.md)

---

## 12. Frontend Architecture

```mermaid
flowchart LR
    APP["App.tsx (30 Lazy Routes)<br/>AuthContext · AccessibilityContext · TanStack Query"] --> SHELL["AppShell (Role-Aware Nav · HUD · 3D/Motion Toggles)"]
    SHELL --> PAGES["Pages (Auth · Universe · Studio · Hub · Arenas · Boardroom · AI · Classrooms)"]
    PAGES --> THREE["3D Miniature Engine (src/components/three/)<br/>Night HQ · 10-Building Campus · Boardroom · Department Offices + 2D Fallback"]
    PAGES --> API["src/api/ (client.ts · services.ts · startups.ts · classrooms.ts)"]
```

- React 19 + strict TypeScript + Vite 6 + Tailwind CSS v4 + Three.js (`0.187.0`), with in-memory JWT storage, single-flight refresh retry, GPU resource disposal on unmount, keyboard-accessible 2D fallbacks, and verified zero horizontal overflow on Desktop, Tablet, and Mobile.
- Full technical reference: [docs/FRONTEND_DOCUMENTATION.md](./docs/FRONTEND_DOCUMENTATION.md)

---

## 13. Technology Stack

| Layer | Technologies | Role in VentureVerse |
| :--- | :--- | :--- |
| **Frontend** | React 19, TypeScript 5.7, Vite 6, Tailwind CSS v4, React Router v7, TanStack Query v5 | Code-split SPA, strict API contracts, server-state caching |
| **3D & Visualization** | Three.js `0.187.0`, Recharts, React Flow (`@xyflow/react`), Lucide React | 3D miniature campus/HQ/boardroom/offices, financial charts, concept graph |
| **Backend** | Python 3.12, FastAPI, Uvicorn, Pydantic v2, `bcrypt`, `PyJWT` | REST API v1, validation, auth, deterministic `Decimal` simulation |
| **AI** | Official Google Gen AI Python SDK (`google-genai`) | Structured-output calls to `gemini-flash-lite-latest` |
| **Database** | PostgreSQL 18, SQLAlchemy 2.x, `psycopg`, Alembic | 40-table relational store, exact `NUMERIC` precision, migrations |
| **Caching & Limits** | Redis 7 (`redis-py`) | Distributed fail-closed sliding-window rate limiting |
| **Infrastructure** | Docker, Docker Compose, Nginx (`nginx:stable-alpine`), Caddy (prod template) | Reproducible multi-container runtime & reverse proxy |
| **Monitoring & Ops** | Prometheus, Grafana, Alertmanager, Sentry SDK (optional), `pg_dump` backup container | `/metrics` telemetry, dashboards, alerting, verified backups |
| **Testing & QA** | Pytest, Vitest, Testing Library, Playwright, Locust, Pyright, Ruff, `pip-audit`, Trivy | Automated unit, integration, E2E, load, static & security checks |

---

## 14. Repository Structure

```text
VentureVerse/
├── .devcontainer/                  # GitHub Codespaces devcontainer.json & startup script
├── .github/workflows/ci.yml        # GitHub Actions CI (Ruff, Pyright, pytest, Vitest, build, Trivy)
├── artifacts/live-playtest/        # Verified Microsoft Edge E2E screenshots
├── backend/
│   ├── alembic/versions/           # 12 linear migrations (20261212_0001 -> 20261213_0012)
│   ├── app/
│   │   ├── agents/                 # GeminiProvider + Concept Connector, Mentor, Evaluator, 6 Advisors, Studio Architect
│   │   ├── api/v1/endpoints/       # 14 FastAPI router modules (84 OpenAPI paths)
│   │   ├── core/                   # Config, security, rate limiter, exceptions, JSON logging, metrics, Sentry
│   │   ├── database/               # SQLAlchemy 2.x engine, session & Base
│   │   ├── models/                 # 40 normalized ORM models across 9 modules
│   │   ├── orchestrator/           # CentralAIOrchestrator & grounded ContextBuilder
│   │   ├── schemas/                # Strict Pydantic v2 contracts
│   │   ├── services/               # Transactional domain services
│   │   └── simulator/              # Pure Decimal simulation, marketing & crisis engines
│   ├── tests/                      # 82 pytest tests + Locust load tests
│   ├── .env.example                # Backend environment template
│   └── Dockerfile                  # Multi-stage non-root Python 3.12 image
├── docs/                           # 4 master technical docs + LIVE_WEBSITE_TEST_REPORT.md
├── frontend/
│   ├── e2e/                        # Playwright real-browser tests
│   ├── src/
│   │   ├── api/                    # client.ts, services.ts, startups.ts, classrooms.ts
│   │   ├── components/three/       # Realistic 3D miniature world engine & CharacterSystem
│   │   ├── components/             # AppShell, ProtectedRoute, Primitives, AICharacterCard, IsometricScene
│   │   ├── context/                # AuthContext, AccessibilityContext
│   │   ├── pages/                  # 30 lazy-loaded route views
│   │   └── test/                   # 18 Vitest unit/component tests
│   ├── .env.example                # Non-secret frontend environment template
│   ├── nginx.conf                  # SPA routing & /api/ reverse proxy
│   └── Dockerfile                  # Multi-stage Node 22 -> non-root Nginx Alpine image
├── ops/                            # Prometheus, Grafana, Alertmanager, Caddy, backup/restore scripts
├── ASSETS.md                       # Visual assets & .glb rigged avatar drop-in specification
├── CHANGELOG.md                    # Release history
├── docker-compose.yml              # Base multi-container stack
├── docker-compose.codespaces.yml   # GitHub Codespaces 5-service override (single-port HTTPS)
├── docker-compose.dev.yml          # Local development ports & Swagger docs override
├── docker-compose.prod.yml         # Production-oriented template (requires external domain/TLS)
└── README.md                       # This file
```

---

## 15. Local Development Setup

### Option A: Zero-Install Cloud Development with GitHub Codespaces (Recommended for Teammates)

Teammates can run the complete VentureVerse stack (PostgreSQL 18, Redis 7, Alembic migrations, FastAPI backend, React 19 + Three.js frontend, and optional Google Gemini AI) directly in a browser without installing Docker Desktop, Python, or Node.js:

1. Open the repository on GitHub (`https://github.com/Hamsa-R89/VentureVerse`).
2. Click **`<> Code`**.
3. Select the **`Codespaces`** tab.
4. Click **`Create codespace on main`**.
5. Wait **2–4 minutes** for the 5 core services to build, migrate, and pass `/api/v1/ready`.
6. Open the forwarded **`8080` (`VentureVerse App`)** URL in your browser (private visibility by default; database and Redis stay internal).

To enable live Google Gemini AI inside your personal Codespace, add a GitHub Codespaces User Secret named `GEMINI_API_KEY`. Full setup, troubleshooting, and free-quota guidance: [docs/GITHUB_CODESPACES_SETUP.md](./docs/GITHUB_CODESPACES_SETUP.md).

### Option B: Local Machine Setup

### Prerequisites
- **Git**
- **Docker Desktop** with **Docker Compose v2** (recommended)
- Optional for native host development: **Python 3.12** and **Node.js 22+**

### Quick Start with Docker Compose (Windows PowerShell)

```powershell
# 1. Clone the repository
git clone https://github.com/Hamsa-R89/VentureVerse.git
cd VentureVerse

# 2. Create local environment files from templates (never commit .env files)
Copy-Item backend\.env.example backend\.env
Copy-Item frontend\.env.example frontend\.env

# 3. Edit backend\.env to set JWT_SECRET_KEY (32+ chars) and GEMINI_API_KEY (optional for deterministic-only use)

# 4. Start the Docker stack (PostgreSQL 18 on 5433, Redis 7 on 6380, Alembic migrations, FastAPI on 8000, Docker Nginx frontend on 8088, plus monitoring)
$env:FRONTEND_HOST_PORT="8088"
$env:CORS_ORIGINS="http://localhost:8088,http://127.0.0.1:8088,http://localhost:5173,http://127.0.0.1:5173"
docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d --build

# 5. Verify backend health, database + Redis readiness, and Alembic migration head (expected: 20261213_0012 (head))
Invoke-RestMethod http://127.0.0.1:8000/api/v1/health
Invoke-RestMethod http://127.0.0.1:8000/api/v1/ready
docker exec ventureverse-backend alembic current

# 6. (Optional) Start the native Vite development frontend on http://localhost:5173 for HMR
cd frontend
npm install
npm run dev -- --host localhost --port 5173
```

- **Development Frontend (Vite HMR):** Open **`http://localhost:5173`** (proxies `/api` to `http://127.0.0.1:8000`).
- **Docker Nginx Frontend (Production-like Local Build):** Open **`http://localhost:8088`**.
- **Interactive Swagger API Docs (Dev Only):** Open **`http://127.0.0.1:8000/docs`**.

---

## 16. Environment Variables

All backend variables are templated in [`backend/.env.example`](./backend/.env.example) and frontend variables in [`frontend/.env.example`](./frontend/.env.example). Never place secrets in `frontend/.env`.

| Group | Variable | Required | Purpose & Placeholder Example |
| :--- | :--- | :---: | :--- |
| **Backend App** | `APP_NAME`, `APP_VERSION`, `ENVIRONMENT`, `DEBUG`, `API_V1_PREFIX`, `CORS_ORIGINS`, `ENABLE_API_DOCS` | Optional (defaults) | App metadata, CORS origins (`http://localhost:8088`), Swagger docs toggle (`true` in dev, `false` in prod) |
| **Database** | `DATABASE_URL`, `TEST_DATABASE_URL`, `DB_POOL_SIZE`, `DB_MAX_OVERFLOW`, `DB_POOL_TIMEOUT`, `DB_POOL_RECYCLE`, `DB_ECHO` | **Required** (`DATABASE_URL`) | PostgreSQL 18 / Supabase psycopg URL (`postgresql+psycopg://postgres:<PASS>@localhost:5432/ventureverse`) & pool tuning |
| **Authentication** | `JWT_SECRET_KEY`, `JWT_ALGORITHM`, `JWT_ISSUER`, `JWT_AUDIENCE`, `JWT_ACCESS_TOKEN_EXPIRE_MINUTES`, `JWT_REFRESH_TOKEN_EXPIRE_DAYS`, `AUTH_REFRESH_COOKIE_NAME`, `AUTH_CSRF_COOKIE_NAME`, `AUTH_CSRF_HEADER_NAME`, `AUTH_COOKIE_SECURE`, `AUTH_COOKIE_SAMESITE`, `AUTH_COOKIE_DOMAIN`, `AUTH_COOKIE_PATH`, `HSTS_MAX_AGE_SECONDS` | **Required** (`JWT_SECRET_KEY`) | HS256 JWT signing (`32+` char random string), rotating `HttpOnly` refresh cookie & CSRF settings |
| **Redis & Rate Limits** | `RATE_LIMIT_BACKEND`, `REDIS_URL`, `REDIS_SOCKET_TIMEOUT_SECONDS`, `LOGIN_RATE_LIMIT_ATTEMPTS`, `LOGIN_RATE_LIMIT_WINDOW_SECONDS` | Required in Docker/Prod (`redis`) | `redis://:<PASS>@redis:6379/0` (injected by Compose); fails closed (`503`) on auth if Redis is unreachable |
| **Google Gemini AI** | `GEMINI_API_KEY`, `GEMINI_MODEL`, `GEMINI_TIMEOUT_SECONDS`, `GEMINI_MAX_RETRIES`, `AI_RATE_LIMIT_REQUESTS`, `AI_RATE_LIMIT_WINDOW_SECONDS`, `GEMINI_DAILY_USER_TOKEN_BUDGET`, `GEMINI_DAILY_GLOBAL_TOKEN_BUDGET`, `GEMINI_DAILY_USER_REQUEST_LIMIT`, `GEMINI_CIRCUIT_BREAKER_THRESHOLD`, `GEMINI_CIRCUIT_BREAKER_COOLDOWN_SECONDS` | Required for live AI | Official `google-genai` API key, default `gemini-flash-lite-latest`, retries, budgets & circuit breaker |
| **Monitoring & Logs** | `LOG_LEVEL`, `LOG_FORMAT`, `METRICS_ENABLED`, `SENTRY_DSN`, `SENTRY_TRACES_SAMPLE_RATE` | Optional | JSON structured logging, Prometheus `/metrics`, optional Sentry error tracking |
| **Frontend** | `VITE_API_BASE_URL` | **Required** | Relative API prefix (`/api/v1`)—sole frontend runtime env var |
| **Backups (Compose)** | `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `REDIS_PASSWORD`, `BACKUP_ENCRYPTION_KEY`, `BACKUP_S3_BUCKET`, `BACKUP_RETENTION_DAYS` | Optional (dev defaults in Compose) | Container credentials & optional AES-256/S3 backup hooks (email SMTP variables are not yet implemented) |

---

## 17. Testing & Quality Assurance

| Test Category | Command | Latest Verified Result |
| :--- | :--- | :--- |
| **Backend Suite (Unit, DB, Auth, Simulation, AI, Classrooms)** | `cd backend; .\.venv\Scripts\python.exe -m pytest -v` | **82 passed** against PostgreSQL 18 |
| **Backend Static Analysis & Audit** | `pyright`, `ruff check .`, `pip-audit` | **0 Pyright errors · 0 Ruff errors · 0 `pip-audit` CVEs** |
| **Frontend Typecheck** | `cd frontend; npm run typecheck` | **0 TypeScript errors** |
| **Frontend Unit & Component Tests** | `cd frontend; npm test` | **18 passed (18)** (`App.test.tsx` + `MiniatureWorld.test.tsx`) |
| **Frontend Production Build** | `cd frontend; npm run build` | **Succeeded** (`2,141` modules) |
| **Playwright E2E & Local Microsoft Edge Verification** | `cd frontend; $env:E2E_BASE_URL="http://127.0.0.1:8088"; npm run test:e2e` | **18/18 E2E workflows PASS** ([LIVE_WEBSITE_TEST_REPORT.md](./docs/LIVE_WEBSITE_TEST_REPORT.md)) + **10/10 verified local Edge workflows PASS** on `http://localhost:5173` (Landing, Registration, Login, Student Dashboard, 3D Startup Universe, QuickBite Tutorial, Startup Idea Studio, Workspace Hub, Decision Arena, Boardroom Crisis; `0` page errors, `0` API 4xx/5xx/CORS errors) |
| **Load Testing (Locust)** | `locust -f backend/tests/load/locustfile.py` | Load test script implemented in repo |

---

## 18. Security

- **Implemented:** `bcrypt` password hashing; short-lived in-memory JWTs; rotating `HttpOnly` refresh cookies with `token_family_id` reuse detection; double-submit CSRF tokens (`X-CSRF-Token`); fail-closed Redis 7 distributed rate limiting; strict RBAC (`learner`, `educator`, `admin`) blocking self-registered admins; strict per-user & per-startup `403` isolation; Pydantic v2 input validation; `SecretStr` secret redaction in logs and Sentry; CSP/HSTS/X-Frame-Options headers; non-root Docker containers.
- **Incomplete / Planned:** External SMTP email verification (`users.is_verified` defaults to `False`), automated GDPR account hard-erasure, and live cloud TLS deployment.

---

## 19. Deployment & Infrastructure

- **Local Development (`docker-compose.yml` + `docker-compose.dev.yml`):** Runs 8 healthy containers (`postgres`, `redis`, `migrate`, `backend`, `frontend`, `prometheus`, `grafana`, `alertmanager`, plus `backup` on schedule) with persistent named PostgreSQL volume `ventureverse_pgdata`.
- **Backups & Restore Verification:** Automated `pg_dump --format=custom` + SHA-256 verification via `ops/backup/backup_postgres.sh`, and non-destructive isolated restore testing via `ops/backup/verify_restore.sh`.
- **CI/CD:** `.github/workflows/ci.yml` automates backend/frontend linting, typechecking, tests, Docker builds, and Trivy scanning.
- **Staging & Production:** `docker-compose.prod.yml`, `ops/caddy/Caddyfile`, and `ops/deploy/deploy.sh` are provided as production templates, but **no live public cloud deployment is currently hosted**.

---

## 20. Documentation Directory

| Documentation | Description |
| :--- | :--- |
| [AI Agents Documentation](./docs/AI_AGENTS_DOCUMENTATION.md) | Complete AI agent system architecture, 10 grounded agent specs, wire schemas, budgets, retries, circuit breaker & sequence diagrams |
| [Backend Documentation](./docs/BACKEND_DOCUMENTATION.md) | FastAPI layered architecture, 14 routers / 84 endpoints, 7-model Decimal simulation engine, auth/CSRF/RBAC, Redis & infrastructure |
| [Database Documentation](./docs/DATABASE_DOCUMENTATION.md) | PostgreSQL 18 40-table schema, ER diagrams, constraints, ownership isolation, 12 Alembic migrations & backup/restore |
| [Frontend Documentation](./docs/FRONTEND_DOCUMENTATION.md) | React 19 SPA architecture, 30 lazy routes, 3D miniature world engine, TanStack Query, accessibility & testing |
| [Live Website Test Report](./docs/LIVE_WEBSITE_TEST_REPORT.md) | Evidence-backed Microsoft Edge end-to-end playtest report (18/18 PASS) |
| [GitHub Codespaces Setup](./docs/GITHUB_CODESPACES_SETUP.md) | Zero-install browser development setup, Codespaces secrets, troubleshooting & quota guide |
| [Assets & Licensing](./ASSETS.md) | Procedural 3D assets, icon licenses & `.glb` rigged human character drop-in specification |

---

## 21. Project Status & Roadmap

- **Current Status:** Full-stack v2.1 application verified locally in Docker and Microsoft Edge across authentication, QuickBite 9-lesson tutorial, multi-industry Startup Idea Studio, 7-model deterministic simulation, 10 grounded Gemini AI agents, realistic 3D miniature campus/HQ/boardroom/department scenes, and educator classroom workflows.
- **Partially Implemented:** In-process `GeminiCircuitBreaker` (per-worker rather than Redis-shared), educator inline numeric grading/CSV export, and optional S3 backup uploads.
- **Planned Roadmap:**
  - Drop-in licensed rigged `.glb` animated human characters for boardroom and department interiors.
  - Streaming AI responses (SSE/WebSockets) and shared Redis circuit-breaker state.
  - Dedicated browser Admin Console UI and SMTP email verification/notifications.
  - Expanded industry templates, automated PDF executive reports, and live cloud HTTPS deployment.

---

## 22. Contribution Guidelines & License

### Contributing
1. Fork the repository on GitHub (`https://github.com/Hamsa-R89/VentureVerse`).
2. Create a feature branch (`git checkout -b feat/your-change`).
3. Keep business simulation calculations deterministic (`Decimal` in Python) and preserve strict separation from AI advisory outputs.
4. Run backend (`pytest`, `ruff check .`, `pyright`) and frontend (`npm run typecheck`, `npm test`, `npm run build`) checks before opening a pull request.
5. Never commit `.env` files, API keys, passwords, or database dumps.

### License
**No open-source license has been specified yet** (there is currently no `LICENSE` file in this repository). All rights remain with the repository owner until an explicit license is added.
