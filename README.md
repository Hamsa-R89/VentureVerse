# VentureVerse

**AI-Powered 3D Startup Creation, Entrepreneurship Learning, Business Simulation & Intelligence Platform**

> **"Learn business by building and running a real simulated company."**

VentureVerse is a full-stack, industry-independent educational startup simulation and 3D experiential learning platform. Instead of memorizing isolated textbook frameworks, learners found and operate simulated startups inside a **3-floor 3D corporate headquarters**, explore an interactive **3D Startup City**, play **8 entrepreneurship arcade simulation modes**, execute deterministic financial and marketing decisions backed by exact `Decimal` math, collaborate with AI department managers and **6 specialist Google Gemini AI advisors**, and track measurable competency mastery in PostgreSQL 18.

**QuickBite Bengaluru** (a ₹5,00,000 seed-funded hyperlocal food-delivery startup) is included as a guided multi-lesson beginner tutorial alongside open-ended startup creation for any industry.

---

## Table of Contents

1. [Overview, Problem & Solution](#1-overview-problem--solution)
2. [Product Experience & Key Differentiators](#2-product-experience--key-differentiators)
3. [Implemented Platform Features](#3-implemented-platform-features)
4. [Visual Showcase (Live Microsoft Edge Screenshots)](#4-visual-showcase-live-microsoft-edge-screenshots)
5. [System Architecture](#5-system-architecture)
6. [Technology Stack](#6-technology-stack)
7. [Repository Structure](#7-repository-structure)
8. [Local Development Setup (Windows & Docker)](#8-local-development-setup-windows--docker)
9. [Environment Configuration](#9-environment-configuration)
10. [Testing & Quality Assurance](#10-testing--quality-assurance)
11. [Security & Data Isolation](#11-security--data-isolation)
12. [Documentation Index](#12-documentation-index)
13. [Current Limitations & Roadmap](#13-current-limitations--roadmap)
14. [Contribution & License](#14-contribution--license)

---

## 1. Overview, Problem & Solution

### The Problem
Conventional entrepreneurship education often separates theory from execution:
- Students study SWOT, Lean Canvas, unit economics, and CAC/LTV in static slides without seeing how hiring, pricing, or marketing spend impacts real cash runway and operational capacity.
- Single-scenario classroom games lock every learner into one fixed business instead of letting them build and test their own startup ideas.
- Generic AI chatbots can hallucinate numbers and disconnect advice from actual financial state.

### The VentureVerse Solution
VentureVerse combines **interactive 3D company gameplay**, **deterministic Python `Decimal` business simulation**, and **strictly grounded read-only Google Gemini AI coaching**:
- **Deterministic Source of Truth:** All cash balances, revenue, expenses, marketing ROI, capacity utilization, crisis detection, hiring payroll, and game scores are calculated deterministically on the FastAPI backend and persisted across **50 PostgreSQL 18 tables**.
- **Grounded AI Intelligence:** AI agents (Socratic Business Mentor, 6 Specialist Advisors, Concept Connector, Learning Evaluator, and HQ AI Managers) read actual persisted metrics and never fabricate or bypass financial calculations.
- **Role-Based Education:** Dedicated workflows for **Learners/Founders** and **Educators** (classroom creation, join codes, membership approvals, assignment publishing, student submissions, and cohort analytics).

### Target Users
- University and high-school entrepreneurship students.
- Aspiring founders testing startup ideas and unit economics risk-free.
- Startup incubators, bootcamps, and business educators running cohort simulations.

---

## 2. Product Experience & Key Differentiators

| Differentiator | Implementation in VentureVerse |
| :--- | :--- |
| **Playable 3-Floor 3D Corporate HQ** | Walk through **17 enclosed glass-walled office cabins** across Ground, First, and Second Floors, sit at workstations (`F`), talk to the Secretary and AI department managers, delegate tasks, hire employees, and hold boardroom sessions. |
| **8 Playable Startup Rush Modes** | Eight distinct 3D entrepreneurship runner/challenge modes across **6 themed business districts**, with live scoring, XP, levels, leaderboards, and persisted run history (`POST /api/v1/game/runs`). |
| **Industry-Independent Startup Studio** | Create and manage multiple custom startups across any industry alongside the guided **QuickBite Bengaluru** tutorial. |
| **Strict AI vs. Math Separation** | Python `Decimal` simulation engine owns all financial outcomes; Google Gemini (`google-genai`) provides Socratic coaching, specialist advice, and rubric evaluation with automatic deterministic fallback when Gemini is unavailable. |
| **Complete Educator-Student Loop** | Educators create classrooms, share join codes, approve pending students, publish scenario assignments, review student submissions, and monitor cohort progress on the Educator Dashboard. |

---

## 3. Implemented Platform Features

### Founder Experience & 3D Worlds
- **3-Floor 3D Corporate Headquarters (`/play/hq`):** 17 navigable glass cabins across 3 floors:
  - *Ground Floor:* Reception & Visitor Lobby, Marketing Studio, Sales & CRM Office, Customer Support Center, Operations & Logistics, Cafeteria & Collaboration Lounge.
  - *First Floor:* Private CEO Office, Secretary & Executive Desk, Finance Department, Human Resources Cabin, Product & Technology Lab, Employee Meeting Room.
  - *Second Floor:* Executive Boardroom, Crisis Command Centre, Decision Arena & Strategy Room, Investor Meeting Suite, Learning & Mentoring Centre.
- **HQ Founder Workstation & Company Terminal:** Secretary daily briefing, inbox messaging with AI managers, natural-language business decision parsing with explicit confirmation, 15-stage Founder Journey & project budgets, employee task delegation, HR hiring, executive boardroom review, and multi-department crisis response.
- **3D Startup Universe (`/universe`):** Sunlit 3D miniature headquarters campus with smooth orbit controls and direct workspace entry.
- **3D Startup City (`/play/city`):** Explorable 3D business city with WASD movement, camera rotation, jumping, collision physics, and interactive district buildings.
- **Startup Setup, Studio & Multi-Startup Portfolio (`/startup-setup`, `/startup-studio`, `/startups`):** Create, configure, and manage multiple startups with persisted Business Model Canvas and unit-economics assumptions.

### All 8 Startup Rush Game Modes (`/play/startup-rush`)
| # | Mode | Default Environment | Focus & Business Skill |
| :-: | :--- | :--- | :--- |
| 1 | **Startup Rush** (`startup_rush`) | Startup City | Balanced customer growth, funding & risk management |
| 2 | **Customer Acquisition Sprint** (`customer_acquisition`) | Retail & Restaurant District | High-velocity acquisition while dodging rival blockers |
| 3 | **Investor Funding Pitch Run** (`investor_funding`) | Investor District | Capturing Investor Gems to meet fundraising targets |
| 4 | **Cashflow Survival** (`cashflow_survival`) | Financial District | 2-life burn-rate discipline over cash-burn hurdles |
| 5 | **Compliance Gauntlet** (`compliance_run`) | Corporate District | Sliding under overhead regulatory compliance gates |
| 6 | **Competitor Pivot Challenge** (`competitor_avoidance`) | Technology Park | Rapid lane switching past aggressive competitor walls |
| 7 | **Timed Business Crisis** (`business_crisis`) | Corporate District | High-speed 45s crisis endurance under market shocks |
| 8 | **Final Founder Challenge** (`final_founder`) | Investor District | 75s executive gauntlet combining all events at max speed |

### Deterministic Business Simulation Arenas
- **Startup Workspace Hub & Mission Map (`/sessions/:id/hub`, `/missions`):** Live KPIs, starting capital (₹5,00,000 for QuickBite), and progressive startup missions.
- **Decision Arena (`/sessions/:id/decision-arena`):** Multi-turn strategic business decisions with idempotent submission and persisted metric snapshots.
- **Marketing Arena (`/sessions/:id/marketing-arena`):** ₹1,00,000 campaign budget allocation across acquisition channels with deterministic CAC, impressions, conversions, and ROI.
- **Finance Control (`/sessions/:id/finance`):** Exact `Decimal` cash flow, revenue, expenses, runway, and budget ledger.
- **Boardroom Crisis (`/sessions/:id/boardroom-crisis`):** Dynamic crisis detection driven by actual company state, with executive response selection and persisted consequences.
- **Session Results (`/sessions/:id/results`):** End-of-run financial summary and rubric evaluation.

### AI Intelligence & Learning Tools
- **Socratic Business Mentor (`/sessions/:id/mentor`):** Grounded multi-turn coaching referencing real persisted session metrics.
- **6 Specialist AI Business Advisors (`/sessions/:id/advisors`):** Dedicated Strategy, Finance, Marketing, Operations, HR, and Technology advisors separating cited metrics from labeled assumptions.
- **Concept Connector (`/sessions/:id/connect-the-dots`):** Interactive React Flow knowledge graph connecting concepts across Marketing, Finance, Operations, HR, and Technology.
- **Business Frameworks (`/sessions/:id/frameworks`):** Structured SWOT, Lean Canvas, and Unit Economics analyses saved to PostgreSQL.

### Learning, Analytics & Educator Portal
- **Learning Journeys & QuickBite Tutorial (`/onboarding`, `/tutorial`):** Guided beginner track and scenario launcher.
- **Progress Journey, Learning Analytics & Compare Sessions (`/journey`, `/progress`, `/compare`):** XP/level tracking, Recharts competency mastery graphs, and side-by-side multi-session benchmarking.
- **Classrooms & Educator Dashboard (`/classrooms`, `/educator`):** Role-based classroom creation, join codes, pending student approval, assignment publishing, student assignment submission, and cohort progress analytics.
- **Profile & Settings (`/profile`):** Learner profile management, password updates, and accessibility preferences.

---

## 4. Visual Showcase (Live Microsoft Edge Screenshots)

All screenshots below were captured directly from the running VentureVerse application in Microsoft Edge (`1920×1080`).

### Landing, Dashboard & Startup Creation
| Landing Page | Student Command Dashboard |
| :---: | :---: |
| ![Landing Page](docs/screenshots/landing-page.png) | ![Dashboard](docs/screenshots/dashboard.png) |

| Startup Setup | Startup Idea Studio |
| :---: | :---: |
| ![Startup Setup](docs/screenshots/startup-setup.png) | ![Startup Studio](docs/screenshots/startup-studio.png) |

| Multi-Startup Portfolio | 3D Startup Universe (Miniature HQ) |
| :---: | :---: |
| ![Startup Portfolio](docs/screenshots/startup-portfolio.png) | ![3D Startup Universe](docs/screenshots/3d-startup-universe.png) |

### 3-Floor 3D Corporate Headquarters, Startup City & Startup Rush
| 3D Corporate HQ (Ground Floor) | First Floor Private CEO Office |
| :---: | :---: |
| ![3D Corporate Headquarters](docs/screenshots/3d-headquarters.png) | ![HQ CEO Office](docs/screenshots/hq-ceo-office.png) |

| HQ Founder Workstation & Company Terminal | Second Floor Executive Boardroom |
| :---: | :---: |
| ![HQ Founder Workstation](docs/screenshots/hq-founder-workstation.png) | ![HQ Executive Boardroom](docs/screenshots/hq-boardroom-floor2.png) |

| 3D Startup City | Startup Rush (8 Modes & 6 Districts) |
| :---: | :---: |
| ![3D Startup City](docs/screenshots/startup-city.png) | ![Startup Rush](docs/screenshots/startup-rush.png) |

### Business Simulation Arenas
| Decision Arena | Marketing Arena |
| :---: | :---: |
| ![Decision Arena](docs/screenshots/decision-arena.png) | ![Marketing Arena](docs/screenshots/marketing-arena.png) |

| Finance Control Room | Boardroom & Crisis Command Centre |
| :---: | :---: |
| ![Finance Arena](docs/screenshots/finance-arena.png) | ![Crisis Command Centre](docs/screenshots/crisis-command-centre.png) |

### AI Intelligence & Business Frameworks
| Socratic AI Business Mentor | 6 Specialist AI Business Advisors |
| :---: | :---: |
| ![AI Business Mentor](docs/screenshots/ai-business-mentor.png) | ![AI Specialist Advisors](docs/screenshots/ai-specialist-advisors.png) |

| Concept Connector | Business Frameworks Workspace |
| :---: | :---: |
| ![Concept Connector](docs/screenshots/concept-connector.png) | ![Business Frameworks](docs/screenshots/business-frameworks.png) |

### Learning, Analytics & Educator Experience
| Learning Journeys | QuickBite Guided Tutorial |
| :---: | :---: |
| ![Learning Journeys](docs/screenshots/learning-journeys.png) | ![QuickBite Tutorial](docs/screenshots/quickbite-tutorial.png) |

| Learning Analytics | Compare Sessions |
| :---: | :---: |
| ![Learning Analytics](docs/screenshots/learning-analytics.png) | ![Compare Sessions](docs/screenshots/compare-sessions.png) |

| Classrooms & Assignments Portal | Educator Dashboard |
| :---: | :---: |
| ![Classrooms Portal](docs/screenshots/classrooms-portal.png) | ![Educator Dashboard](docs/screenshots/educator-dashboard.png) |

| Session Results | Profile & Settings |
| :---: | :---: |
| ![Session Results](docs/screenshots/session-results.png) | ![Profile and Settings](docs/screenshots/profile-settings.png) |

---

## 5. System Architecture

```mermaid
flowchart TB
    User["Learner / Founder / Educator Browser (Microsoft Edge / Chrome)"]

    subgraph Frontend["Frontend SPA (React 19 + TypeScript + Vite 6 + Three.js)"]
        Router["React Router v7 (33 Protected & Public Routes)"]
        Query["TanStack Query v5 + Axios API Client"]
        ThreeD["Three.js 3D Engines (3-Floor HQ, Startup City, 8-Mode Rush, Miniature Campus)"]
        Charts["Recharts Analytics + React Flow Concept Graph"]
        Router --> Query
        Router --> ThreeD
        Router --> Charts
    end

    subgraph Backend["Backend REST API (FastAPI + Python 3.12 — 104 OpenAPI Paths)"]
        Auth["Auth & RBAC (JWT + HttpOnly Refresh Cookie + CSRF)"]
        Sim["Deterministic Decimal Simulation Engine (Decisions, Marketing, Finance, Crises)"]
        GameSvc["Company Life & Game Services (17 HQ Cabins, Tasks, Hiring, Rush Runs)"]
        AISvc["AI Orchestrator (Mentor, 6 Advisors, Connector, Evaluator + Fallback)"]
        EduSvc["Learning Analytics & Educator Classrooms Service"]
    end

    subgraph Data["Persistence, Cache & External AI"]
        PG[("PostgreSQL 18 (50 App Tables + Alembic 20261214_0015)")]
        Redis[("Redis 7 (Fail-Closed Sliding-Window Rate Limiting)")]
        Gemini["Google Gemini API (google-genai SDK)"]
    end

    User --> Frontend
    Query -->|"/api/v1 (JSON + Cookies)"| Backend
    Auth --> PG
    Auth --> Redis
    Sim --> PG
    GameSvc --> PG
    EduSvc --> PG
    AISvc --> PG
    AISvc --> Redis
    AISvc -->|"Structured Output + Circuit Breaker"| Gemini
```

---

## 6. Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | React 19, TypeScript (strict), Vite 6, Tailwind CSS v4, React Router v7, TanStack Query v5, Axios, Three.js (`0.187.0`), Recharts, React Flow (`@xyflow/react`), Lucide React |
| **Backend** | Python 3.12, FastAPI, Uvicorn, SQLAlchemy 2.x, Alembic, Pydantic v2, PyJWT, Passlib (`bcrypt`) |
| **Database & Cache** | PostgreSQL 18 (`psycopg` v3, 50 application tables), Redis 7 (distributed rate limiting) |
| **AI Integration** | Official Google Gen AI Python SDK (`google-genai`, default model `gemini-flash-lite-latest`), circuit breaker, daily token/request budgets, deterministic fallback |
| **Infrastructure & Ops** | Docker Compose (`docker-compose.yml`, `docker-compose.dev.yml`, `docker-compose.prod.yml`, `docker-compose.codespaces.yml`), Nginx (`nginx:stable-alpine`), Prometheus, Grafana, Alertmanager, Caddy (production template) |
| **Testing & Quality** | Pytest (87 backend tests), Vitest (30 frontend tests), Playwright E2E, Pyright, Ruff, Locust |

---

## 7. Repository Structure

```text
VentureVerse/
├── backend/
│   ├── alembic/versions/        # 15 linear PostgreSQL migrations (0001 -> 20261214_0015)
│   ├── app/
│   │   ├── agents/              # Gemini provider, Mentor, Advisors, Connector, Evaluator
│   │   ├── api/v1/endpoints/    # 16 domain routers (104 OpenAPI paths)
│   │   ├── core/                # Settings, JWT/CSRF security, Redis rate limiter, logging
│   │   ├── db/                  # SQLAlchemy 2.x engine, session, declarative Base
│   │   ├── models/              # 50 normalized ORM tables
│   │   ├── schemas/             # Pydantic v2 request/response contracts
│   │   ├── services/            # Deterministic simulation, company life, game & analytics logic
│   │   └── main.py              # FastAPI app factory & middleware
│   ├── tests/                   # 87 automated pytest tests
│   └── .env.example             # Backend environment template
├── frontend/
│   ├── src/
│   │   ├── api/                 # Typed Axios API clients
│   │   ├── components/          # 3D scenes, company HQ panels, layout shell, UI primitives
│   │   ├── game/                # Three.js engines (companyHQ, startupCity, startupRush, audio)
│   │   ├── pages/               # 33 route views (Founder, 3D worlds, Simulations, AI, Educator)
│   │   └── test/                # 30 Vitest unit & integration tests
│   └── .env.example             # Frontend environment template
├── docs/
│   ├── README.md                # Documentation index
│   ├── BACKEND_DOCUMENTATION.md
│   ├── FRONTEND_DOCUMENTATION.md
│   ├── DATABASE_DOCUMENTATION.md
│   ├── AI_AGENTS_DOCUMENTATION.md
│   ├── GITHUB_CODESPACES_SETUP.md
│   ├── LIVE_WEBSITE_TEST_REPORT.md
│   └── screenshots/             # 29 genuine Microsoft Edge screenshots
├── .devcontainer/               # GitHub Codespaces configuration
├── docker-compose.yml           # Full stack container orchestration
├── docker-compose.dev.yml       # Local development + Prometheus/Grafana/Alertmanager
├── docker-compose.prod.yml      # Production hardened template
├── CHANGELOG.md
└── README.md
```

---

## 8. Local Development Setup (Windows & Docker)

> **Local-Only Notice:** All `localhost` / `127.0.0.1` URLs below are local development endpoints. No public cloud production deployment is currently hosted.

### Prerequisites
- Windows 10/11 (PowerShell 5.1+)
- Python 3.12+
- Node.js 20+ and npm
- PostgreSQL 18 (or Docker Desktop for PostgreSQL 18 + Redis 7)
- Optional: Google Gemini API key (`GEMINI_API_KEY`) for live AI responses (deterministic fallback runs automatically if omitted or unreachable)

### Option A: Native Local Dev Servers (Recommended for Development)

1. **Start PostgreSQL 18 and Redis 7 (via Docker Compose or local install):**
   ```powershell
   docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d db redis
   ```

2. **Configure environment files (never commit real `.env` files):**
   ```powershell
   Copy-Item backend\.env.example backend\.env
   Copy-Item frontend\.env.example frontend\.env
   ```
   Edit `backend\.env` with your local `DATABASE_URL`, `JWT_SECRET_KEY` (32+ random characters), `REDIS_URL`, and optional `GEMINI_API_KEY`.

3. **Set up backend virtual environment, apply migrations, and start FastAPI:**
   ```powershell
   cd backend
   python -m venv .venv
   .\.venv\Scripts\pip.exe install -r requirements.txt
   .\.venv\Scripts\alembic.exe upgrade head
   .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
   ```

4. **Install frontend dependencies and start Vite dev server (new terminal):**
   ```powershell
   cd frontend
   npm install
   npm run dev -- --host localhost --port 5173
   ```

### Option B: Full Docker Compose Stack
```powershell
docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d --build
```
- **Docker Nginx Frontend:** `http://localhost:8088` (or `:8080` default)
- **Vite Dev Frontend (Option A):** `http://localhost:5173`
- **FastAPI Backend:** `http://127.0.0.1:8000`
- **Swagger OpenAPI Docs (Dev):** `http://127.0.0.1:8000/docs`

### Option C: GitHub Codespaces
See [docs/GITHUB_CODESPACES_SETUP.md](docs/GITHUB_CODESPACES_SETUP.md) for running the complete stack in a cloud devcontainer.

### Health & Readiness Endpoints
- **Liveness:** `GET http://127.0.0.1:8000/api/v1/health` → `{"status":"ok"}`
- **Readiness (PostgreSQL + Redis):** `GET http://127.0.0.1:8000/api/v1/ready` → `{"status":"ready"}`

---

## 9. Environment Configuration

All variables are templated in [backend/.env.example](backend/.env.example) and [frontend/.env.example](frontend/.env.example). Never place secrets in `frontend/.env`.

| Group | Key Variables | Purpose |
| :--- | :--- | :--- |
| **Database** | `DATABASE_URL`, `TEST_DATABASE_URL`, `DB_POOL_SIZE` | PostgreSQL 18 connection string (`postgresql+psycopg://postgres:<PASS>@localhost:5432/ventureverse`) |
| **Auth & Security** | `JWT_SECRET_KEY`, `JWT_ACCESS_TOKEN_EXPIRE_MINUTES`, `AUTH_COOKIE_SECURE`, `CORS_ORIGINS` | HS256 JWT signing, rotating `HttpOnly` refresh cookies, CSRF protection |
| **Redis & Rate Limits** | `RATE_LIMIT_BACKEND`, `REDIS_URL`, `LOGIN_RATE_LIMIT_ATTEMPTS` | Distributed sliding-window rate limiting (`redis` in Docker/Prod, `memory` optional for local unit tests) |
| **Google Gemini AI** | `GEMINI_API_KEY`, `GEMINI_MODEL`, `GEMINI_TIMEOUT_SECONDS`, `GEMINI_CIRCUIT_BREAKER_THRESHOLD` | Live `google-genai` integration, timeouts, daily budgets, and circuit breaker |
| **Observability** | `LOG_LEVEL`, `METRICS_ENABLED`, `SENTRY_DSN` | Structured JSON logging, Prometheus `/metrics`, optional Sentry |
| **Frontend** | `VITE_API_BASE_URL` | Relative API prefix (`/api/v1`) |

---

## 10. Testing & Quality Assurance

Verified locally against PostgreSQL 18 and Microsoft Edge:

| Suite | Command | Latest Verified Result |
| :--- | :--- | :--- |
| **Backend Pytest** | `cd backend; $env:RATE_LIMIT_BACKEND="memory"; .\.venv\Scripts\python.exe -m pytest -q` | **87 passed**, 0 failed |
| **Frontend TypeScript** | `cd frontend; npm run typecheck` | **Passed** (0 errors) |
| **Frontend Vitest** | `cd frontend; npx vitest run` | **30 passed** (5 test files) |
| **Frontend Production Build** | `cd frontend; npm run build` | **Passed** (`tsc -b && vite build`, chunk-split via `manualChunks`) |
| **Live End-to-End Verification** | Microsoft Edge full product walkthrough | Verified all 17 HQ cabins, all 8 Startup Rush modes (scores persisted), all 6 AI advisors, simulations, and full Educator ↔ Student classroom lifecycle |

---

## 11. Security & Data Isolation

- **Authentication:** Short-lived JWT access tokens + rotating `HttpOnly` refresh-token cookies backed by persisted `auth_sessions` rows (supports session revocation and logout).
- **CSRF & Headers:** Double-submit CSRF cookie/header validation on state-changing cookie flows, security headers, and strict CORS allowlists.
- **Role-Based Access Control (RBAC):** Server-side enforcement distinguishing `learner`, `educator`, and `admin` roles. Public registration only permits `learner` and `educator` (never `admin`).
- **Tenant / User Isolation:** Every session, startup, decision, campaign, crisis, HQ company state, and classroom membership enforces ownership checks at the backend service layer.
- **Rate Limiting:** Redis-backed fail-closed sliding-window rate limits on authentication and AI endpoints.
- **Secret Hygiene:** `.env` files are excluded via `.gitignore`; no credentials or API keys are committed to Git.

---

## 12. Documentation Index

Complete technical documentation lives under [docs/README.md](docs/README.md):

- [docs/README.md](docs/README.md) — Master documentation index and reading guide
- [docs/BACKEND_DOCUMENTATION.md](docs/BACKEND_DOCUMENTATION.md) — FastAPI architecture, 104 endpoints, services, security, and testing
- [docs/FRONTEND_DOCUMENTATION.md](docs/FRONTEND_DOCUMENTATION.md) — React 19, 33 routes, Three.js 3D HQ/City/Rush engines, state management
- [docs/DATABASE_DOCUMENTATION.md](docs/DATABASE_DOCUMENTATION.md) — 50 PostgreSQL 18 tables, ER architecture, and 15 Alembic migrations
- [docs/AI_AGENTS_DOCUMENTATION.md](docs/AI_AGENTS_DOCUMENTATION.md) — Gemini SDK integration, Mentor, 6 Specialist Advisors, Concept Connector, Evaluator, circuit breaker & fallback
- [docs/GITHUB_CODESPACES_SETUP.md](docs/GITHUB_CODESPACES_SETUP.md) — Running VentureVerse in GitHub Codespaces
- [docs/LIVE_WEBSITE_TEST_REPORT.md](docs/LIVE_WEBSITE_TEST_REPORT.md) — Live Microsoft Edge end-to-end verification report
- [CHANGELOG.md](CHANGELOG.md) — Version and milestone history
- [ASSETS.md](ASSETS.md) — 3D visual asset and procedural geometry notes

---

## 13. Current Limitations & Roadmap

### Current Honest Limitations
- **Gemini Upstream Availability:** Live Gemini responses depend on a valid `GEMINI_API_KEY` and network reachability to Google's API. When unreachable, rate-limited, or timed out, VentureVerse automatically serves grounded deterministic fallback responses so gameplay and learning continue without crashing.
- **Public Cloud Deployment:** Production Docker/Caddy templates exist (`docker-compose.prod.yml`, `ops/caddy/Caddyfile`), but no public cloud instance is currently hosted.
- **3D Character Models:** The Three.js scenes use procedural articulated character meshes (`GLTFLoader` support is wired in `CharacterSystem.ts`, ready for licensed `.glb` avatars when added).
- **Email / SMTP Notifications:** Classroom invite and password-reset emails are not yet wired to an external SMTP provider.

### Roadmap
- **Completed:** Phases 1–16 — Auth & RBAC, QuickBite scenario, 5 departments, concept graph, deterministic simulation, Marketing Arena, Boardroom Crisis, Gemini AI Mentor + 6 Specialist Advisors + Evaluator, Multi-Startup Studio & Portfolio, 3-Floor 3D Corporate HQ (17 cabins) & Company Terminal, 3D Startup City, All 8 Startup Rush modes (6 districts), Learning Analytics, Compare Sessions, Classrooms & Educator Dashboard, Docker/Observability stack, and 117 automated tests.
- **Planned Enhancements:** Hosted cloud deployment with TLS, licensed `.glb` rigged character packs, SMTP email notifications, and multiplayer cohort competitions.

---

## 14. Contribution & License

### Contributing
1. Fork the repository and create a feature branch from `main`.
2. Keep `.env` files, API keys, and local database dumps out of Git.
3. Add or update backend `pytest` and/or frontend `vitest` tests for any behavioral change.
4. Run `pytest`, `npm run typecheck`, `npx vitest run`, and `npm run build` before opening a pull request.

### License
No open-source license file (`LICENSE`) has been added to this repository yet. All rights are reserved by the repository owner until an explicit license is published.
