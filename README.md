# VentureVerse

**AI-Powered 3D Startup Creation, Entrepreneurship Learning & Business Simulation Platform**

> **"Don't Just Learn Business. Build It, Run It, and Experience It."**

![PromptEd 2026](https://img.shields.io/badge/Hackathon-PromptEd%202026%20%E2%80%93%20IIM%20Bangalore-087F80?style=flat-square)
![Python](https://img.shields.io/badge/Python-3.12-0B5552?style=flat-square)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-087F80?style=flat-square)
![React](https://img.shields.io/badge/React-19-12B8AE?style=flat-square)
![TypeScript](https://img.shields.io/badge/TypeScript-5.7-087F80?style=flat-square)
![Three.js](https://img.shields.io/badge/Three.js-0.187-073B3A?style=flat-square)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-18-0B5552?style=flat-square)
![Redis](https://img.shields.io/badge/Redis-7-087F80?style=flat-square)
![Gemini](https://img.shields.io/badge/AI-Google%20Gemini-12B8AE?style=flat-square)

VentureVerse helps students learn how to start, manage, and grow a real business through an interactive **3D startup simulation platform powered by AI**.

Instead of only reading business textbooks or memorizing formulas, a student steps into VentureVerse as a **company founder**. They can create their own startup in any industry, walk inside a **3-floor 3D corporate headquarters**, talk to AI managers and employees, reply to office messages, assign tasks, make financial and marketing decisions, solve unexpected boardroom crises, ask a **Google Gemini AI Business Mentor** for guidance, and play **Startup Rush** 3D business challenges — all without risking real money. Meanwhile, **educators** can create classrooms, approve students, publish assignments, review submissions, and track real student progress in one place.

---

## Table of Contents

1. [Problem Statement & Proposed Solution](#1-problem-statement--proposed-solution)
2. [Project Objectives](#2-project-objectives)
3. [How VentureVerse Works & User Journey](#3-how-ventureverse-works--user-journey)
4. [Implemented Features](#4-implemented-features)
5. [Visual Showcase (Live Application Screenshots)](#5-visual-showcase-live-application-screenshots)
6. [System & AI Architecture](#6-system--ai-architecture)
7. [Database Overview](#7-database-overview)
8. [Technology Stack](#8-technology-stack)
9. [Installation & Running Instructions](#9-installation--running-instructions)
10. [Testing, Quality & Known Limitations](#10-testing-quality--known-limitations)
11. [Security & Data Isolation](#11-security--data-isolation)
12. [Educational Impact & Future Scope](#12-educational-impact--future-scope)
13. [Documentation Index](#13-documentation-index)
14. [Hackathon, Team & License](#14-hackathon-team--license)

---

## 1. Problem Statement & Proposed Solution

### Problem Statement
Traditional entrepreneurship education often stays trapped in slides and theory:
- Students read definitions of cash flow, marketing ROI, customer retention, and unit economics, but rarely see how a single decision in one department affects the rest of a company.
- Most classroom case studies are static: every student reads the same scenario and cannot test their own startup idea.
- Generic AI chatbots do not know a student's real business numbers and can give vague or inaccurate advice.
- Teachers lack an easy way to see how students think through real business trade-offs over time.

### Proposed Solution
VentureVerse combines **playable 3D environments**, a **deterministic financial simulation engine**, **grounded Google Gemini AI coaching**, and **educator classroom tools**:
- **Learn by Doing:** Students create and operate virtual startups with real budgets, employees, customers, and operational capacity.
- **Exact Math + Grounded AI:** Every rupee of cash balance, revenue, expense, capacity, and crisis impact is calculated deterministically on the backend using Python `Decimal` math and saved in PostgreSQL 18. AI mentors and managers read those actual numbers so advice is always grounded in reality.
- **Built for Both Beginners and Educators:** Beginners can start with the guided **QuickBite Bengaluru** tutorial (a ₹5,00,000 hyperlocal food-delivery startup), while educators can run full classroom cohorts with join codes, assignments, and analytics.

---

## 2. Project Objectives

1. Make entrepreneurship practical, engaging, and easy to understand for school, college, and MBA students.
2. Let learners build startups across multiple industries rather than locking everyone into one fixed case study.
3. Connect every business department — Finance, Marketing, Operations, HR, Sales, Technology, and Strategy — inside one living virtual company.
4. Provide safe, read-only AI mentoring that teaches reasoning and trade-offs instead of giving away answers or inventing numbers.
5. Equip educators with classroom management, assignment workflows, and live cohort progress analytics.

---

## 3. How VentureVerse Works & User Journey

```mermaid
flowchart LR
    A["1. Sign Up / Sign In<br/>(Learner or Educator)"] --> B["2. Create a Startup<br/>(Startup Idea Studio or<br/>QuickBite Tutorial)"]
    B --> C["3. Enter 3D World<br/>(3D HQ, Miniature HQ,<br/>3D Startup City)"]
    C --> D["4. Manage Company<br/>(Inbox, AI Staff,<br/>Task Delegation)"]
    D --> E["5. Make Decisions<br/>(Decision Arena,<br/>Finance, Marketing,<br/>Boardroom Crisis)"]
    E --> F["6. Learn with AI<br/>(Business Mentor,<br/>6 Specialist Advisors,<br/>Concept Connector)"]
    F --> G["7. Play & Track<br/>(Startup Rush 3D,<br/>XP, Learning Analytics)"]
    G --> H["8. Educator Review<br/>(Classrooms, Assignments,<br/>Cohort Dashboard)"]
```

### Step-by-Step User Journey
1. **Become a Founder:** Register as a Student (or Educator), open the Founder Dashboard, and either launch the guided **QuickBite Bengaluru** tutorial or pitch your own startup idea in **Startup Idea Studio**.
2. **Design & Approve Your Business Model:** Gemini generates a structured Business Model Canvas (Customer Segments, Channels, Revenue Streams, Cost Structure, Key Risks, AI Recommendations). Nothing launches until the founder reviews and explicitly approves it.
3. **Walk Inside Your 3D Company:** Explore a 3-floor 3D Corporate Headquarters with 17 enclosed office cabins, inspect your company from above in the cutaway **Miniature 3D HQ**, or roam **3D Startup City**.
4. **Lead Your Team:** Read daily briefings from Secretary Meera Kapoor, reply to department managers in the company Inbox using natural language, delegate real tasks to employees, and hire new staff.
5. **Run Real Simulation Turns:** Allocate capital in Decision Arena, run campaigns in Marketing Arena, manage cash flow in Finance Control, and resolve Boardroom Crises triggered by your real metrics.
6. **Get Grounded AI Guidance:** Ask the Socratic **Business Mentor AI** or any of the **6 Specialist Advisors** about your live numbers, and map business cause-and-effect in **Concept Connector**.
7. **Practice Through Gameplay & Track Progress:** Play **Startup Rush** (8 entrepreneurship challenges across 6 3D districts) to earn XP, level up, unlock districts, and track mastery in **Learning Analytics**.
8. **Educator Supervision:** Educators create classrooms, share join codes, approve students, publish scenario assignments, review student submissions, and monitor cohort analytics.

---

## 4. Implemented Features

Every feature listed below is implemented and verified in the current repository:

### Authentication & Role-Based Access
- Student (`learner`) and Educator (`educator`) registration with role validation (admin self-registration is blocked).
- JWT access tokens, rotating HTTP-only refresh tokens, bcrypt password hashing, and CSRF protection.
- Role-aware sidebar navigation and backend RBAC enforcement across educator and student endpoints.

### Startup Creation & Portfolio
- **Startup Idea Studio (`/startup-studio`):** Enter any startup idea across multiple industries (SaaS, FinTech, EdTech, E-commerce, AgriTech, FoodTech, or Custom), generate an editable AI Business Model Canvas draft, customize seed capital and value proposition, and explicitly approve & launch a playable simulation session.
- **Startup Setup (`/startup-setup`) & Startup Portfolio (`/startups`):** Configure startup details and manage multiple independent startups under one account.
- **Beginner Tutorial (`/tutorial`):** Guided **QuickBite Bengaluru** hyperlocal food-delivery startup with ₹5,00,000 seed capital.

### Interactive 3D Worlds
- **3-Floor 3D Corporate Headquarters (`/play/hq`):** 17 navigable glass-walled office cabins across Ground, First, and Second Floors with third-person founder movement (`WASD`/Arrows, `Shift` run, `Space` jump, mouse orbit, `F` workstation terminal):
  - *Ground Floor:* Reception & Visitor Lobby, Marketing Studio, Sales & CRM Office, Customer Support Center, Operations & Logistics, Cafeteria & Collaboration Lounge.
  - *First Floor:* Private CEO Office, Secretary & Executive Desk, Finance Department, Human Resources Cabin, Product & Technology Lab, Employee Meeting Room.
  - *Second Floor:* Executive Boardroom, Crisis Command Centre, Decision Arena & Strategy Room, Investor Meeting Suite, Learning & Mentoring Centre.
- **Miniature 3D HQ (`/universe`):** Cutaway architectural 3D miniature campus with orbit/zoom camera controls, live department staff status, and one-click entry into rooms and arenas.
- **3D Startup City (`/play/city`):** Explorable 3D business city with mini-map, day/night toggle, customizable HQ tier/theme, and interactive district buildings.

### AI Employees, Communication & Delegation
- **Secretary & Company Inbox:** Daily briefing from Secretary Meera Kapoor, threaded conversations with AI department managers (Finance, Marketing, Sales, Operations, HR, Product, Support), and live natural-language business decision parsing with explicit founder confirmation before execution.
- **Employee Task Delegation & Hiring:** Assign real tasks with priority and due turns to department employees, track task progress, and hire new employees into the 3D company.

### Business Simulation Arenas
- **Decision Arena (`/sessions/:id/decision-arena`):** Multi-turn capital allocation across Marketing, Operational Capacity, Team & HR, Technology, Unit Price, and Discount %, with strategic rationale and atomic PostgreSQL turn execution.
- **Boardroom & Crisis Command Centre (`/sessions/:id/boardroom-crisis`):** Deterministic crisis detection triggered by real business metrics (cash burn, fulfilment bottlenecks, burnout), 5 executive stakeholder perspectives, strategy selection, justification, and persisted financial consequences.
- **Finance Control (`/sessions/:id/finance`):** Exact `Decimal` cash balance, revenue, expenses, burn rate, and financial trajectory charts.
- **Marketing Arena (`/sessions/:id/marketing-arena`):** Multi-channel campaign budget allocation with deterministic impressions, conversions, CAC, and ROI.
- **Session Results (`/sessions/:id/results`) & Compare Sessions (`/compare`):** Post-run summaries and side-by-side benchmarking across simulation sessions.

### AI Intelligence & Learning Tools
- **Socratic Business Mentor AI (`/sessions/:id/mentor`):** Grounded coaching separating `Cited Actual Persisted Metrics` from `Educational Assumptions (Non-Authoritative)`, with trade-offs, hints, follow-up questions, and persisted conversation history.
- **6 Specialist AI Advisors (`/sessions/:id/advisors`):** Dedicated Strategy, Finance, Marketing, Operations, HR, and Technology advisors.
- **Concept Connector (`/sessions/:id/connect-the-dots`):** Interactive React Flow knowledge graph connecting core business concepts (`Cash Flow`, `Customer Acquisition`, `Customer Retention`, `Delivery Capacity`, `Marketing ROI`, `Profit`, `Revenue`, etc.) with causal relationship evaluation.
- **Business Frameworks (`/sessions/:id/frameworks`) & Reflections (`/sessions/:id/reflections`):** SWOT, Lean Canvas, Unit Economics workspaces, and rubric-based AI learning evaluation.

### Startup Rush 3D Business Game (`/play/startup-rush`)
- **8 Playable Entrepreneurship Modes:** Startup Rush, Customer Acquisition Sprint, Investor Funding Pitch Run, Cashflow Survival, Compliance Gauntlet, Competitor Pivot Challenge, Timed Business Crisis, and Final Founder Challenge.
- **6 3D Business Districts:** Startup City, Retail & Restaurant District, Technology Park, Financial District, Investor District, and Corporate District.
- **Progression:** Real-time 3D lane switching (`A`/`D`), jumping (`W`/`Space`), sliding (`S`/`Down`), live HUD (`Score`, `Combo`, `Runway Lives`, `Time Left`, `Acquired`), persisted XP, level-ups, district unlocks synced to 3D Startup City, and a real PostgreSQL cohort leaderboard.

### Educator & Classroom Management
- **Classrooms (`/classrooms`):** Create classrooms, share unique join codes (e.g., `VV-XXXXXX`), invite learners, approve or revoke pending memberships, publish scenario assignments, and inspect student submissions.
- **Educator Dashboard (`/educator`):** Real-time PostgreSQL cohort analytics showing approved students, active sessions, decisions executed, assignment submissions, and individual student cash/progress rows.
- **Learning Journeys (`/onboarding`), Progress Journey (`/journey`), Learning Analytics (`/progress`), & Profile (`/profile`):** Guided learning paths, XP/mission progress, Recharts mastery metrics, and learner settings.

---

## 5. Visual Showcase (Live Application Screenshots)

All screenshots below were captured directly from the running VentureVerse application in Microsoft Edge (`1920×1080`, Teal Fusion theme).

### Landing, Authentication & Startup Creation
| Landing Page | Sign In & Authentication |
| :---: | :---: |
| ![Landing Page](docs/screenshots/landing-page.png) | ![Login Page](docs/screenshots/login-page.png) |

| Startup Idea Studio (Live AI Business Model Canvas) | Founder Dashboard |
| :---: | :---: |
| ![Startup Studio](docs/screenshots/startup-studio.png) | ![Founder Dashboard](docs/screenshots/dashboard.png) |

### 3D Corporate Headquarters, Miniature HQ & Startup City
| 3-Floor 3D Corporate Headquarters | Miniature 3D HQ (Architectural Cutaway) |
| :---: | :---: |
| ![3D Corporate HQ](docs/screenshots/3d-headquarters.png) | ![Miniature 3D HQ](docs/screenshots/3d-startup-universe.png) |

| 3D Startup City | HQ Founder Workstation & AI Employee Inbox |
| :---: | :---: |
| ![3D Startup City](docs/screenshots/startup-city.png) | ![AI Employee Inbox](docs/screenshots/hq-founder-workstation.png) |

### Business Simulation, AI Mentor & Concept Connector
| Decision Arena (Live Turn Execution) | Boardroom Crisis Command Centre |
| :---: | :---: |
| ![Decision Arena](docs/screenshots/decision-arena.png) | ![Boardroom Crisis](docs/screenshots/crisis-command-centre.png) |

| Socratic AI Business Mentor (Live Gemini Response) | Concept Connector Knowledge Graph |
| :---: | :---: |
| ![AI Business Mentor](docs/screenshots/ai-business-mentor.png) | ![Concept Connector](docs/screenshots/concept-connector.png) |

### Startup Rush 3D Gameplay, Learning Analytics & Educator Portal
| Startup Rush (8 Modes & 6 3D Districts) | Startup Rush Live 3D Gameplay |
| :---: | :---: |
| ![Startup Rush Selector](docs/screenshots/startup-rush.png) | ![Startup Rush Gameplay](docs/screenshots/startup-rush-gameplay.png) |

| Educator Classroom Management & Submissions | Educator Cohort Analytics Dashboard |
| :---: | :---: |
| ![Classroom Management](docs/screenshots/classrooms-portal.png) | ![Educator Dashboard](docs/screenshots/educator-dashboard.png) |

| Learning Analytics & Mastery | Finance Control Room |
| :---: | :---: |
| ![Learning Analytics](docs/screenshots/learning-analytics.png) | ![Finance Control](docs/screenshots/finance-arena.png) |

---

## 6. System & AI Architecture

### Full-Stack Platform Architecture

```mermaid
flowchart TD
    User["Student / Educator Browser<br/>(React 19 + TypeScript + Three.js + React Flow)"] --> Nginx["Nginx Frontend Container<br/>(Port 8088 -> 8080)"]
    Nginx -->|"Static SPA Assets"| SPA["Vite Production Bundle"]
    Nginx -->|"/api/v1/* Reverse Proxy"| API["FastAPI Backend<br/>(Python 3.12 · Port 8000)"]

    API --> Sim["Deterministic Simulation Engine<br/>(Python Decimal Math)"]
    API --> AI["AI Orchestration Layer<br/>(google-genai SDK)"]
    API --> Auth["Auth & RBAC<br/>(JWT + Refresh + CSRF)"]

    Sim --> PG[("PostgreSQL 18<br/>(Alembic Head: 20261214_0016)")]
    Auth --> PG
    Auth --> Redis[("Redis 7<br/>(Rate Limiting & Cache)")]

    AI -->|"Live Grounded Calls"| Gemini["Google Gemini API"]
    AI -->|"Automatic Fallback on Timeout/Error"| Fallback["Grounded Deterministic<br/>Fallback Coaching"]

    API --> Prom["Prometheus -> Grafana / Alertmanager"]
```

### AI Architecture Principles
- **Strict Separation of Math and AI:** The FastAPI deterministic simulation engine owns all financial state mutations (cash, revenue, expenses, orders, capacity, payroll, crisis cost). AI agents are **read-only** with respect to simulation math.
- **Grounded Context Injection:** Before calling Google Gemini (`google-genai`), the backend loads the startup's actual persisted PostgreSQL metrics and instructs the model to cite real numbers separately from labeled `Educational Assumptions`.
- **Resilience & Honest Attribution:** Every AI response logs its provider model, latency, and token usage (e.g., `gemini-flash-lite-latest`), and automatically falls back to grounded deterministic coaching if Gemini is unreachable or rate-limited — never disguising a fallback as a live Gemini response.

---

## 7. Database Overview

VentureVerse uses **PostgreSQL 18** managed through **SQLAlchemy 2.0** and **Alembic** migrations (current verified head: `20261214_0016`). Core data domains include:
- **Identity & Security:** Users, roles (`learner`, `educator`, `admin`), learner profiles, rotating refresh tokens, and audit logs.
- **Startups & Simulation:** Custom startup profiles, Business Model Canvas drafts, simulation scenarios, game sessions, turn-by-turn decisions, metric snapshots, marketing campaigns, and boardroom crises.
- **3D Company HQ & Gameplay:** Company employees, inbox messages, natural-language decision proposals, delegated employee tasks, 15-stage founder journey progress, project budgets, dynamic company scenarios, and Startup Rush runs/XP/unlocked districts.
- **AI & Learning:** Mentor conversations, specialist advisor threads, concept connections, framework analyses, reflections, and rubric evaluations.
- **Educator & Classrooms:** Classrooms, join codes, student memberships (`pending`/`approved`/`revoked`), published assignments, and student submissions.

For full schema and entity details, see [docs/DATABASE_DOCUMENTATION.md](docs/DATABASE_DOCUMENTATION.md).

---

## 8. Technology Stack

| Layer | Technologies & Verified Versions |
| :--- | :--- |
| **Backend** | Python 3.12, FastAPI (`>=0.115.0`), Uvicorn (`>=0.32.0`), Pydantic (`>=2.9.0`), SQLAlchemy (`>=2.0.36`), Alembic (`>=1.14.0`), `psycopg[binary]` (`>=3.2.0`), PyJWT (`>=2.9.0`), bcrypt (`>=4.2.0`), Redis client (`>=5.2.0`), `google-genai` (`>=1.0.0`), `prometheus-client`, `pytest`, `httpx` |
| **Frontend** | React 19 (`^19.0.0`), TypeScript (`^5.7.3`), Vite (`^6.1.1`), Tailwind CSS (`^4.0.9`), Three.js (`^0.187.0`), React Flow (`@xyflow/react ^12.4.4`), TanStack Query (`^5.66.0`), React Router (`^7.1.5`), Recharts (`^2.15.1`), Lucide React (`^0.475.0`), Vitest (`^3.0.7`), Testing Library, Playwright |
| **Database & Cache** | PostgreSQL 18 (`postgres:18-alpine`), Redis 7 (`redis:7-alpine`) |
| **Infrastructure & Monitoring** | Docker, Docker Compose (`docker-compose.yml`, `docker-compose.dev.yml`, `docker-compose.prod.yml`), Nginx (`nginx:stable-alpine`), Prometheus (`v2.55.1`), Grafana (`11.3.1`), Alertmanager (`v0.28.1`), automated PostgreSQL backup container |

---

## 9. Installation & Running Instructions

### Prerequisites
- **Docker Desktop** (with Docker Compose v2) running on Windows, macOS, or Linux.
- **Git** for cloning the repository.
- *(Optional for local non-Docker development/testing)* **Python 3.12+** and **Node.js 20+ / npm**.

### 1. Clone the Repository
```powershell
git clone https://github.com/Hamsa-R89/VentureVerse.git
cd VentureVerse
```

### 2. Configure Environment Variables (Including Gemini API)
Copy the example environment file and configure your local settings without committing secrets:
```powershell
Copy-Item backend\.env.example backend\.env
```
Open `backend/.env` and set:
- `JWT_SECRET_KEY` (a strong random string of 32+ characters)
- `POSTGRES_PASSWORD` (matching your Compose environment)
- `GEMINI_API_KEY` (your Google AI Studio Gemini API key; if omitted, VentureVerse automatically uses its grounded deterministic fallback)

> **Security Note:** Never commit `.env` files, API keys, passwords, or tokens to Git. `.env` is excluded by `.gitignore`.

### 3. Start the Full Stack with Docker Compose (Windows PowerShell)
```powershell
$env:FRONTEND_HOST_PORT="8088"
$env:CORS_ORIGINS="http://localhost:8088,http://127.0.0.1:8088"

docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d
```
The `migrate` service automatically runs `alembic upgrade head` against PostgreSQL 18 before `backend` becomes healthy.

### 4. Verify Services & Access the Application
```powershell
docker compose -f docker-compose.yml -f docker-compose.dev.yml ps
Invoke-RestMethod http://127.0.0.1:8000/api/v1/health
Invoke-RestMethod http://127.0.0.1:8000/api/v1/ready
```

| Service | Local URL |
| :--- | :--- |
| **VentureVerse Web Application (Docker Nginx)** | `http://127.0.0.1:8088` |
| **FastAPI Backend API** | `http://127.0.0.1:8000` |
| **Health / Readiness Endpoints** | `http://127.0.0.1:8000/api/v1/health` · `/api/v1/ready` |
| **Prometheus / Grafana / Alertmanager** | `http://127.0.0.1:9090` · `http://127.0.0.1:3001` · `http://127.0.0.1:9093` |

Open in Microsoft Edge:
```powershell
Start-Process msedge.exe -ArgumentList "http://127.0.0.1:8088"
```

### 5. Running Database Migrations, Dev Servers, Tests & Build Manually

**Apply Alembic Migrations (if running backend outside Docker):**
```powershell
cd backend
.\.venv\Scripts\alembic.exe upgrade head
```

**Run Backend Dev Server:**
```powershell
cd backend
.\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000 --reload
```

**Run Frontend Dev Server (Vite on port `5173`):**
```powershell
cd frontend
npm install
npm run dev
```

**Run Backend Tests (`pytest`):**
```powershell
cd backend
.\.venv\Scripts\pytest.exe -q
```

**Run Frontend TypeScript Check, Unit/Integration Tests & Production Build:**
```powershell
cd frontend
npx tsc --noEmit
npx vitest run
npm run build
```

### 6. Stop VentureVerse Safely (Preserving Database Data)
```powershell
docker compose -f docker-compose.yml -f docker-compose.dev.yml down
```
> **Important:** Do **not** run `docker compose down -v` unless you intend to permanently erase all PostgreSQL and monitoring volumes.

---

## 10. Testing, Quality & Known Limitations

### Latest Verified Test & Build Results (Executed December 15, 2026)

| Check | Command | Verified Result |
| :--- | :--- | :--- |
| **Backend Test Suite** | `pytest -q` (in `backend/`) | **PASS — 91 passed, 0 failed** (8 Starlette deprecation warnings, 143.13s) |
| **Frontend Test Suite** | `npx vitest run` (in `frontend/`) | **PASS — 7/7 test files, 34/34 tests passed** (18.40s) |
| **TypeScript Type Check** | `npx tsc --noEmit` | **PASS — 0 errors** |
| **Frontend Production Build** | `npm run build` (`tsc -b && vite build`) | **PASS — Built cleanly in 8.30s** |
| **Database Migration State** | `docker exec ventureverse-backend alembic current` | **`20261214_0016 (head)`** |
| **Docker Stack Health** | `docker compose -f docker-compose.yml -f docker-compose.dev.yml ps` | **8/8 containers running & healthy** (Postgres 18, Redis 7, Backend, Frontend, Prometheus, Grafana, Alertmanager, Backup) |

### Known Limitations (Reported Honestly)
- **Local / Staging Deployment:** Verified locally on Windows with Docker Compose (`http://127.0.0.1:8088`). No public cloud production URL is claimed.
- **Three.js Bundle Size Warning:** `vite build` reports `vendor-three` at ~563 kB minified (~140 kB gzipped), which is standard for full Three.js WebGL scenes and already code-split into a separate vendor chunk.
- **External AI Network Dependency:** Live Google Gemini calls require a valid `GEMINI_API_KEY` and outbound HTTPS access; when unavailable or rate-limited, VentureVerse falls back to deterministic grounded coaching and labels the response source transparently.
- **No Separate `creator` Role:** Startup creation is available to `learner` accounts via Startup Idea Studio, while classroom/assignment creation belongs to `educator` accounts.

---

## 11. Security & Data Isolation

- **Password Security:** `bcrypt` hashing with strict password complexity validation on registration and password changes.
- **Token Security:** Short-lived JWT access tokens paired with rotating refresh tokens and CSRF protection.
- **Role-Based Access Control (RBAC):** Backend dependencies enforce role permissions (`learner` vs. `educator` vs. `admin`) and strict per-user / per-classroom ownership checks so learners cannot view another student's sessions or educator dashboards.
- **Rate Limiting:** Redis-backed request rate limiting on authentication and AI endpoints.
- **Input Validation:** Strict Pydantic v2 schemas on backend routes and numeric/domain bounds on simulation inputs.

---

## 12. Educational Impact & Future Scope

### Educational Impact
- **Risk-Free Practical Learning:** Students experience cash burn, pricing elasticity, capacity bottlenecks, hiring trade-offs, and customer satisfaction drops without losing real capital.
- **Cross-Department Systems Thinking:** Learners see firsthand why overspending on marketing without operational capacity degrades fulfilment and retention.
- **Actionable Educator Visibility:** Faculty can run structured cohorts, assign real simulation objectives, review student reflections, and track measurable progress in one dashboard.

### Future Scope
- Multi-player team startups where 3–5 students act as CEO, CFO, CMO, and COO inside the same company.
- Public cloud production deployment with HTTPS and automated CI/CD.
- Expanded industry templates, investor pitch deck export, and LMS (Moodle/Canvas) gradebook integration.
- Adaptive difficulty and voice-assisted AI mentor sessions.

---

## 13. Documentation Index

| Document | Description |
| :--- | :--- |
| [docs/BACKEND_DOCUMENTATION.md](docs/BACKEND_DOCUMENTATION.md) | Backend architecture, API modules, simulation engine, and security |
| [docs/FRONTEND_DOCUMENTATION.md](docs/FRONTEND_DOCUMENTATION.md) | React 19 architecture, 3D Three.js scenes, routing, and state management |
| [docs/DATABASE_DOCUMENTATION.md](docs/DATABASE_DOCUMENTATION.md) | PostgreSQL 18 schema, ER overview, and Alembic migration history |
| [docs/AI_AGENTS_DOCUMENTATION.md](docs/AI_AGENTS_DOCUMENTATION.md) | Gemini integration, Socratic mentor, 6 advisors, fallback & grounding |
| [docs/LIVE_WEBSITE_TEST_REPORT.md](docs/LIVE_WEBSITE_TEST_REPORT.md) | End-to-end live Microsoft Edge playtest and verification results |
| [docs/GITHUB_CODESPACES_SETUP.md](docs/GITHUB_CODESPACES_SETUP.md) | Running VentureVerse inside GitHub Codespaces |

---

## 14. Hackathon, Team & License

- **Hackathon:** **PromptEd 2026 — IIM Bangalore**
- **Repository:** [https://github.com/Hamsa-R89/VentureVerse](https://github.com/Hamsa-R89/VentureVerse)
- **Team / Maintainer:** VentureVerse Team (`Hamsa-R89`)
- **License:** No open-source `LICENSE` file is currently included in this repository. All rights reserved by the project authors unless a license is explicitly added.
