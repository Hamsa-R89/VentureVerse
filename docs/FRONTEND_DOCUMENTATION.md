# VentureVerse — Frontend Documentation

**Authoritative Frontend Technical Reference**  
Stack: **React 19 · TypeScript (Strict) · Vite 6 · Tailwind CSS v4 · React Router v7 · TanStack Query v5 · React Flow · Recharts · Three.js · Lucide React**

> **Current Verified Baseline (2026-12-14):** **33 application routes** including the playable **3-Floor 3D Corporate Headquarters (17 enclosed glass cabins)** (`/play/hq`), **3D Startup City** (`/play/city`), **8-Mode Startup Rush across 6 districts** (`/play/startup-rush`), **3D Miniature HQ Campus** (`/universe`), **6 Specialist AI Advisors** (`/sessions/:id/advisors`), **Vite `manualChunks` bundle splitting** (`vendor-three`, `vendor-charts`, `vendor-xyflow`, `vendor-react`), and **30 passing `Vitest` tests** (`0` TypeScript errors). See [docs/README.md](./README.md) and [docs/screenshots/](./screenshots/).

---

## Table of Contents

1. [React 19 & TypeScript Architecture](#1-react-19--typescript-architecture)
2. [Vite Configuration & Build Pipeline](#2-vite-configuration--build-pipeline)
3. [Application Folder Structure](#3-application-folder-structure)
4. [Pages, Components & Code-Split Routing](#4-pages-components--code-split-routing)
5. [Authentication State Management & Security](#5-authentication-state-management--security)
6. [API Client & TanStack Query Architecture](#6-api-client--tanstack-query-architecture)
7. [Core Application Workflows](#7-core-application-workflows)
8. [Educator Dashboard, Classrooms & Assignment Submissions](#8-educator-dashboard-classrooms--assignment-submissions)
9. [Charts, Interactive 3D Visualization & UI Design System](#9-charts-interactive-3d-visualization--ui-design-system)
10. [Responsive Design & Accessibility](#10-responsive-design--accessibility)
11. [Frontend Testing (Vitest & Playwright E2E)](#11-frontend-testing-vitest--playwright-e2e)
12. [Docker Frontend & Nginx Configuration](#12-docker-frontend--nginx-configuration)
13. [Frontend Setup & Execution](#13-frontend-setup--execution)
14. [Frontend Limitations](#14-frontend-limitations)

---

## 1. React 19 & TypeScript Architecture

The VentureVerse frontend is a single-page application (SPA) built with **React 19** and **TypeScript strict mode** (`"strict": true`, zero `any` leaks on API contracts). Every view is wired directly to the live FastAPI backend under `/api/v1`—there are no mocked dashboards, static KPI placeholders, or client-side simulation shortcuts.

Key architectural principles:
- **Code-Split Route Architecture:** All 22 page views are lazy-loaded via `React.lazy()` and `<Suspense>` in `src/App.tsx`, keeping initial bundle load fast while isolating heavy Three.js, React Flow, and Recharts workspaces into dedicated chunks.
- **Strict Type Contracts:** `src/types/api.ts` mirrors the FastAPI Pydantic v2 schemas, ensuring compile-time verification across requests, mutations, and UI rendering.
- **Role-Aware UX (Defense in Depth):** Navigation and screens adapt cleanly to `learner`, `educator`, and `admin` roles while relying on backend RBAC as the authoritative security boundary.

---

## 2. Vite Configuration & Build Pipeline

- **Tooling:** Vite 6 (`frontend/vite.config.ts`) with `@vitejs/plugin-react` and `@tailwindcss/vite` (Tailwind CSS v4).
- **Development Proxy:** Local Vite dev server (`127.0.0.1:5173`) proxies `/api` requests to `http://127.0.0.1:8000`, preserving `HttpOnly` refresh cookies and `SameSite=Lax` semantics during local development without CORS friction.
- **Environment Variables (`frontend/.env.example`):**
  - `VITE_API_BASE_URL=/api/v1` — The sole runtime frontend variable. Backend secrets (`GEMINI_API_KEY`, `DATABASE_URL`, `JWT_SECRET_KEY`, `REDIS_URL`) are **never** exposed via `VITE_*` variables.
- **Production Bundle:** `npm run build` compiles TypeScript (`0` errors) and bundles `2,126` modules cleanly into `frontend/dist/`.

---

## 3. Application Folder Structure

```text
frontend/
├── e2e/                                 # Playwright real-browser end-to-end tests
├── src/
│   ├── api/
│   │   ├── client.ts                    # Fetch wrapper: in-memory JWT, CSRF header, single-flight refresh
│   │   ├── services.ts                  # Typed REST client functions for simulation, auth, AI, and analytics
│   │   └── classrooms.ts                # Typed REST client functions for classrooms, assignments & submissions
│   ├── components/
│   │   ├── 3d/
│   │   │   └── IsometricScene.tsx       # Three.js interactive 3D QuickBite HQ + accessible fallback
│   │   ├── ai/                          # Grounded AI persona cards & citation panels
│   │   ├── auth/
│   │   │   └── ProtectedRoute.tsx       # Auth guard redirecting unauthenticated users to /login
│   │   ├── layout/
│   │   │   └── AppShell.tsx             # Role-aware sidebar, top bar, session context switcher
│   │   └── ui/
│   │       └── Primitives.tsx           # GlassCard, MetricTile, StatusBadge, LoadingScene, ErrorBanner
│   ├── context/
│   │   ├── AuthContext.tsx              # In-memory access token, session bootstrap, login/register/logout
│   │   └── AccessibilityContext.tsx     # Reduced-motion & 3D-fallback preferences
│   ├── lib/                             # INR formatting (₹5,00,000), date/status helpers
│   ├── pages/                           # 22 lazy-loaded route components
│   │   ├── auth/
│   │   │   ├── LoginPage.tsx
│   │   │   └── RegisterPage.tsx         # Student (learner) & Educator (educator) role selector
│   │   ├── LandingPage.tsx
│   │   ├── OnboardingPage.tsx
│   │   ├── DashboardPage.tsx
│   │   ├── StartupSetupPage.tsx
│   │   ├── StartupHubPage.tsx
│   │   ├── MissionSelectionPage.tsx
│   │   ├── ConnectTheDotsPage.tsx
│   │   ├── DecisionArenaPage.tsx
│   │   ├── MarketingArenaPage.tsx
│   │   ├── FinanceManagementPage.tsx
│   │   ├── BoardroomCrisisPage.tsx
│   │   ├── BusinessMentorPage.tsx
│   │   ├── FrameworkWorkspacePage.tsx
│   │   ├── ReflectionsPage.tsx
│   │   ├── SessionResultsPage.tsx
│   │   ├── ProgressDashboardPage.tsx
│   │   ├── CompareSessionsPage.tsx
│   │   ├── EducatorDashboardPage.tsx
│   │   ├── ClassroomManagementPage.tsx
│   │   └── ProfilePage.tsx
│   ├── test/                            # 13 Vitest unit & component integration tests
│   ├── types/
│   │   └── api.ts                       # Strict TypeScript interfaces for all API payloads
│   ├── App.tsx                          # QueryClientProvider, providers, lazy routes
│   ├── index.css                        # Dark futuristic theme tokens & glassmorphism utilities
│   └── main.tsx                         # React 19 createRoot mount
├── Dockerfile                           # Multi-stage node:22-alpine -> nginx:stable-alpine (non-root)
├── nginx.conf                           # SPA fallback, gzip, /api/ reverse proxy, /nginx-health
├── playwright.config.ts
└── vite.config.ts
```

---

## 4. Pages, Components & Code-Split Routing

All routes are declared in `frontend/src/App.tsx`:

### Public Routes
- `/` — `LandingPage`: Hero overview, 3D headquarters preview, and sign-in/register entry points.
- `/login` — `LoginPage`: Email/password authentication with rate-limit and error messaging.
- `/register` — `RegisterPage`: Account creation with explicit **Student** (`learner`) and **Educator** (`educator`) role selection (never exposes `admin`). Redirects students to `/onboarding` and educators to `/classrooms`.

### Protected Global Platform Routes (`<ProtectedRoute><AppShell>`)
- `/dashboard` — `DashboardPage`: Adventure Student Command Center featuring **One Prominent Next Task**, backend-derived Level/XP HUD, active startup summary, and **Continue Journey** CTA.
- `/choose-journey` — `ChooseJourneyPage`: Visually distinct 2-path adventure selector (*QuickBite Guided Tutorial* vs. *Create My Own Startup*).
- `/universe` — `StartupUniversePage`: Interactive Three.js 3D Startup Universe with 7 floating business worlds (locked/unlocked states + explicit unlock requirements) and an accessible 2D world map fallback.
- `/journey` — `ProgressJourneyPage`: Visual sequential Progress Journey map derived strictly from persisted PostgreSQL milestones, earned/upcoming badges, and **Continue Journey** action.
- `/startups` — `StartupPortfolioPage`: Multi-startup portfolio with venture switching and safe archive/reopen controls.
- `/tutorial` — `TutorialPage`: **Beginner Tutorial — QuickBite Bengaluru** (9 guided lessons, 7-point pre-decision guide, live persisted metrics, Complete/Skip/Pause/Resume/Safe Restart, and completion summary).
- `/startup-studio` — `StartupStudioPage`: **Startup Idea Studio** for any industry (idea submission, AI Business Model Canvas & assumption review, capital/value-prop customization, explicit founder approval & launch).
- `/onboarding` — `OnboardingPage`: Learner profile setup and selection among the 3 official learning journeys.
- `/startup-setup` — `StartupSetupPage`: Scenario inspection (QuickBite Bengaluru, ₹5,00,000 seed capital) and new session launch/resume.
- `/progress` — `ProgressDashboardPage`: Long-term mastery across the 3 progress dimensions and evaluation history.
- `/compare` — `CompareSessionsPage`: Side-by-side comparison of 2–4 owned simulation runs.
- `/educator` — `EducatorDashboardPage`: Cohort analytics for `educator`/`admin` accounts (hidden from learner sidebar; learners visiting directly see a backend/frontend restricted state).
- `/classrooms` — `ClassroomManagementPage`: Dual-mode workspace for educators (create classrooms, copy `VV-XXXXXX` join codes, invite/approve/revoke students, create assignments, inspect submissions) and students (join by code, view pending approval state, view & submit assignments).
- `/profile` — `ProfilePage`: Profile editing, password change, and accessibility/motion toggles.

### Protected Active Session Workspaces (`/sessions/:sessionId/...`)
- `/hub` — `StartupHubPage`: 3D QuickBite headquarters and live department KPIs.
- `/missions` — `MissionSelectionPage`: Ordered mission progression with live evidence-gated completion checks.
- `/connect-the-dots` — `ConnectTheDotsPage`: Interactive React Flow concept dependency graph + Concept Connector AI evaluation.
- `/decision-arena` — `DecisionArenaPage`: Turn-by-turn executive allocation workspace.
- `/marketing-arena` — `MarketingArenaPage`: ₹1,00,000 campaign planner, pre-launch validator, and channel ROI analyzer.
- `/finance` — `FinanceManagementPage`: Cash flow, burn rate, revenue vs. expense charts, and turn-by-turn ledger.
- `/boardroom-crisis` — `BoardroomCrisisPage`: Crisis detection, boardroom report, 5 executive perspectives, and response execution.
- `/mentor` — `BusinessMentorPage`: Grounded Socratic Business Mentor chat with cited metrics and history.
- `/personas` — `AIPersonaSelectionPage`: Presentation mentor hall (*Professor Nova*, *Strategy Sage*, *Finance Mentor*, *Operations Expert*, *Marketing Expert*, *Dr. Rubric*) mapped honestly to live Google Gemini endpoints.
- `/advisors` — `AIAdvisorsPage`: **6 Specialist AI Advisors** (Strategy, Finance, Marketing, Operations, HR, Technology) grounded in live startup metrics with persisted advisory history.
- `/frameworks` — `FrameworkWorkspacePage`: SWOT, Customer Segmentation, and Break-Even calculators with revision history.
- `/reflections` — `ReflectionsPage`: 6-part learner reflection editor and Learning Evaluator rubric grading.
- `/results` — `SessionResultsPage`: Session completion, outcome summary, and replay launcher.

---

## 5. Authentication State Management & Security

- **In-Memory Access Token (`src/api/client.ts` & `src/context/AuthContext.tsx`):** The short-lived JWT access token is stored strictly in module memory—never in `localStorage` or `sessionStorage`—protecting against XSS token exfiltration.
- **Silent Session Bootstrap:** On initial page load, `AuthContext` calls `POST /api/v1/auth/refresh` with `credentials: "include"` and the `X-CSRF-Token` header read from the `vv_csrf_token` cookie to transparently restore an active session across page reloads.
- **Single-Flight Refresh Queue:** When multiple concurrent TanStack Query calls receive `401 Unauthorized` simultaneously, `client.ts` deduplicates them onto a single in-flight refresh promise, avoiding refresh-token reuse false positives across parallel requests.
- **Logout:** Calls `POST /api/v1/auth/logout` with CSRF header, clears the in-memory token, resets TanStack Query cache, and redirects to `/login`.

---

## 6. API Client & TanStack Query Architecture

- **Global QueryClient (`src/App.tsx`):** Configured with `retry: 1` and `refetchOnWindowFocus: false` to prevent redundant network chatter during simulation analysis.
- **Cache Invalidation:** Mutations (submitting a turn decision, launching a campaign, resolving a crisis, approving a student, submitting an assignment) invalidate the exact affected query keys (`session`, `state`, `snapshots`, `missions`, `memberships`, `assignments`, `submissions`, `analytics`) so UI KPIs stay synchronized with PostgreSQL.
- **Pending-State Query Guard:** In `ClassroomManagementPage.tsx`, `GET /classrooms/{id}/assignments` uses `enabled: isEducator || membershipStatus === 'approved'`, preventing unnecessary `403` network requests for pending learners and rendering a clear pending-approval banner instead.

---

## 7. Core Application Workflows

- **Startup Hub (`StartupHubPage.tsx`):** Displays QuickBite Bengaluru's live cash balance, active customers, orders fulfilled, customer satisfaction, and five department portals (*Marketing, Finance, Operations, HR, Technology*).
- **Decision Arena (`DecisionArenaPage.tsx`):** Synchronizes the turn badge (`Turn N`), heading (`Execute Turn N Decision`), and submit button (`Submit Decision & Run Turn N`) directly with `business_state.turn_number`. Supports capital allocation across marketing, delivery capacity, team/HR, technology, pricing, and discounts with idempotency keys.
- **Concept Connector (`ConnectTheDotsPage.tsx`):** Renders the persisted scenario concepts and weighted edges using `@xyflow/react` (React Flow), allowing learners to select any concept pair, write a causal explanation, and receive grounded Concept Connector AI feedback.
- **Marketing Arena (`MarketingArenaPage.tsx`):** Lets learners select from 5 target audiences and multiple channels, enforce the ₹1,00,000 budget cap, preview deterministic estimates via `/validate-budget`, save/edit drafts, launch campaigns, and inspect channel-level CAC, ROI, and capacity-constraint insights.
- **Boardroom Crisis (`BoardroomCrisisPage.tsx`):** Runs deterministic crisis detection, renders the persisted Boardroom Report, displays all 5 structured stakeholder perspectives (CFO, COO, CMO, HR, Technology), compares response options with costs and risk levels, submits reasoning, and displays before/after state deltas.
- **Business Mentor (`BusinessMentorPage.tsx`):** Sends learner questions with optional department focus to the Socratic Business Mentor, rendering *Socratic Guidance*, *Trade-Offs Highlighted*, *Follow-Up Questions*, *Cited Actual Persisted Metrics*, and *Educational Assumptions* alongside persisted conversation history.
- **Reflections & Learning Evaluator (`ReflectionsPage.tsx`):** Captures genuine 6-part learner reflections, archives revisions on edit, and triggers the 5-criterion Learning Evaluator (displaying individual 0–20 scores, 0–100 total, 3 mastery dimensions, evidence cited, and improvement recommendations).
- **Missions, Frameworks & Results:** Evidence-gated mission cards, interactive SWOT/Segmentation/Break-Even workspaces, session completion, replay launching, and Recharts multi-session comparison.

---

## 8. Educator Dashboard, Classrooms & Assignment Submissions

- **Role-Aware Sidebar (`AppShell.tsx`):** Shows `Educator Dashboard` exclusively for `educator` and `admin` roles; `Classrooms` is available to both students and educators.
- **Classroom Lifecycle (`ClassroomManagementPage.tsx`):**
  - *Educators:* Create classrooms, copy generated `VV-XXXXXX` join codes, invite learners by email, approve pending join requests or revoke memberships, publish scenario/mission assignments, and inspect student submissions via `View Submissions (N)`.
  - *Students:* Join classrooms with a join code, see explicit pending-approval status until approved, view published assignments once approved, launch/resume QuickBite sessions, and submit assignment notes linked to a `game_session_id`.
- **Educator Analytics (`EducatorDashboardPage.tsx`):** Renders real database-backed cohort metrics (approved enrollment, session counts, average scores, reflections, assignment submission counts, and per-student progress tables).

---

## 9. Charts, Interactive 3D Visualization & UI Design System

- **Visual Identity (`src/index.css`) & Guided Journey (`src/lib/guidedJourney.ts`, `src/components/guided/GuidedBriefingCard.tsx`):** Deep midnight-indigo adventure palette (`#080D1C`, `#111834`, `#182246`) with floating-island atmospheric gradients, violet (`#8B7CFF`), neon cyan (`#37D6C0`), subtle achievement gold (`#F6C453`), `.vv-quest-card`, `.vv-hud-pill`, and reusable 4-point *Explain → Act → Result → Next* briefings with business term glossaries. All 3D/icon assets and licenses are documented in [ASSETS.md](../ASSETS.md).
- **Interactive 3D Headquarters (`src/components/3d/IsometricScene.tsx`):** Built with **Three.js** rendering an isometric QuickBite Bengaluru campus with interactive department buildings, subtle atmospheric lighting, and hover/click navigation. Automatically degrades to an accessible 2D department grid when WebGL is unavailable or when the user enables Reduced Motion / 2D Mode.
- **Data Visualizations:** Powered by **Recharts** (`ResponsiveContainer`, `AreaChart`, `BarChart`, `RadarChart`, `LineChart`) for financial trends, channel ROI, mastery radar, and session comparison, plus **React Flow** (`@xyflow/react`) for the interactive concept graph.

---

## 10. Responsive Design & Accessibility

- **Responsive Layout:** Collapsible navigation drawer on smaller viewports, fluid CSS Grid KPI tiles, and horizontally scrollable data tables for narrow screens.
- **Accessibility (`AccessibilityContext.tsx`):**
  - Respects `prefers-reduced-motion` and provides an in-app **Reduced Motion / 2D Mode** toggle that disables 3D canvas animations and falls back to keyboard-navigable HTML cards.
  - Semantic landmarks (`<main>`, `<nav>`, `<header>`), visible focus rings, form `<label>` associations, and `aria-live` status banners for API errors and mutation confirmations.

---

## 11. Frontend Testing (Vitest & Playwright E2E)

Verified local baseline:
- **TypeScript Strict Check:** `npm run typecheck` → **0 errors**.
- **Unit & Integration Tests (Vitest + Testing Library):** **13 passed, 0 failed** across `frontend/src/test/` covering:
  - Registration role selection (`learner` / `educator`, never `admin`) and redirects
  - Role-aware sidebar navigation (`Educator Dashboard` hidden for learners, visible for educators)
  - Decision Arena turn-number consistency (`Turn N` across badge, heading, and submit button)
  - Pending-state assignment query guard (zero `403` requests for pending learners)
  - Approved student assignment listing and submission flow
  - Educator membership approval and submission inspection
- **Production Build:** `npm run build` → passes cleanly (`2,121` modules).
- **Playwright E2E (`frontend/e2e/`):** Real-browser end-to-end tests executed against the live Docker stack with zero mocked APIs, supplemented by live Microsoft Edge CDP playtesting across all learner and educator flows.

```powershell
cd frontend
npm run typecheck
npm test
npm run build

# Real browser E2E against the running Docker stack
$env:E2E_BASE_URL="http://127.0.0.1:8088"
npm run test:e2e
```

---

## 12. Docker Frontend & Nginx Configuration

- **Dockerfile (`frontend/Dockerfile`):** Multi-stage build using `node:22-alpine` (`npm ci && npm run build`) copied into `nginx:stable-alpine` running as non-root `nginx` (`uid=101`) listening on unprivileged port `8080`.
- **Nginx Configuration (`frontend/nginx.conf`):**
  - Serves static SPA assets with gzip compression and immutable cache headers on hashed `/assets/*`.
  - Routes SPA paths via `try_files $uri $uri/ /index.html`.
  - Reverse-proxies `/api/` to `http://backend:8000/api/` forwarding `X-Real-IP`, `X-Forwarded-For`, `X-Forwarded-Proto`, cookies, and `X-CSRF-Token`.
  - Exposes `/nginx-health` for Docker container healthchecks and does **not** expose `/metrics`.
- **Container Scan (Trivy `--ignore-unfixed`):** `0 CRITICAL, 0 HIGH` vulnerabilities on `ventureverse-frontend:latest`.

---

## 13. Frontend Setup & Execution

### Docker (Recommended)

Started automatically with the full Compose stack (`http://localhost:8080`, or `http://localhost:8088` when `FRONTEND_HOST_PORT=8088` is set).

### Native Local Development

```powershell
Copy-Item frontend\.env.example frontend\.env
cd frontend
npm ci
npm run dev
```

Open `http://127.0.0.1:5173` (requires backend running on `http://127.0.0.1:8000`).

---

## 14. Frontend Limitations

- **No Dedicated Admin Management UI:** Admin endpoints (`/api/v1/admin/*`) are fully implemented and tested on the backend, but a dedicated browser Admin Console page is not yet built in the frontend.
- **No Offline / PWA Mode:** All simulation state, AI coaching, and analytics require live backend connectivity.
- **No Committed Static Screenshots:** Repository README references placeholder screenshot paths under `docs/assets/` until final PNGs are added.
- **Educator Submission Grading UI:** Educators can inspect student assignment submissions and view cohort analytics, while inline rubric-grading and CSV/JSON gradebook export remain planned enhancements.


---

## FRONTEND SYSTEM ARCHITECTURE

> **Baseline Reconciliation Note (Code as Source of Truth):** Earlier sections reflected the v1.0 22-route / 13-test baseline. The actual verified frontend now contains **30 lazy-loaded page components across 30 routes** in `frontend/src/App.tsx`, **4 typed API client modules** (`client.ts`, `services.ts`, `classrooms.ts`, `startups.ts`), the **Realistic 3D Miniature Business World Engine** (`frontend/src/components/three/`), and **18 passing Vitest unit/component tests** (`App.test.tsx` + `MiniatureWorld.test.tsx`).
> **Cross-References:** See [BACKEND_DOCUMENTATION.md](./BACKEND_DOCUMENTATION.md#backend-system-architecture), [AI_AGENTS_DOCUMENTATION.md](./AI_AGENTS_DOCUMENTATION.md#ai-agent-system-architecture), [DATABASE_DOCUMENTATION.md](./DATABASE_DOCUMENTATION.md#database-architecture-and-data-model-design), and [ASSETS.md](../ASSETS.md).

### 1. Overall Frontend Architecture

VentureVerse is a strict-TypeScript **React 19 + Vite 6** Single-Page Application styled with **Tailwind CSS v4** and powered by **TanStack Query v5**, **React Router v7**, **Three.js (`0.187.0`)**, **React Flow (`@xyflow/react`)**, and **Recharts**:

- **Entry Point (`src/main.tsx` → `src/App.tsx`):** Mounts `QueryClientProvider` → `AccessibilityProvider` → `AuthProvider` → `BrowserRouter` → `<Suspense>` around 30 `React.lazy()` routes.
- **Route Protection & Shell (`ProtectedRoute.tsx`, `AppShell.tsx`):** Unauthenticated requests redirect to `/login`; authenticated routes render inside `AppShell` (collapsible sidebar, top Level/XP HUD, active startup badge, `3D On / 2D` and `Motion Full / Reduced` toggles, and role-aware Educator Dashboard visibility).
- **Zero Client-Side Simulation Math:** Financial totals, turn outcomes, campaign ROI, crisis triggers, and rubric scores are always fetched from FastAPI and persisted in PostgreSQL.

### 2. Frontend Component Architecture

```mermaid
flowchart TB
    MAIN["main.tsx -> App.tsx<br/>(QueryClientProvider · AccessibilityProvider · AuthProvider · BrowserRouter)"]
    GUARD["ProtectedRoute + AppShell<br/>(Role-Aware Sidebar · Top HUD · 3D/Motion Toggles)"]
    PAGES["30 Lazy-Loaded Pages (src/pages/)<br/>Auth · Onboarding · ChooseJourney · Universe · Dashboard ·<br/>Tutorial · StartupStudio · Portfolio · Hub · Missions ·<br/>Decision/Marketing/Finance/Boardroom · AI Advisors/Mentor ·<br/>Frameworks · Reflections · Results · Progress · Classrooms/Educator"]
    UI["Reusable UI & Domain Components<br/>Primitives.tsx · AICharacterCard.tsx · GuidedBriefingCard.tsx"]
    THREE["3D Miniature World Engine (src/components/three/)<br/>MiniatureHQNightScene · MiniatureCampusScene (10 Buildings) ·<br/>MiniatureBoardroomScene · MiniatureDepartmentScene · CharacterSystem"]
    CHARTS["Data Visualization<br/>Recharts (Area/Line/Bar) · React Flow (Concept Graph)"]
    API["Typed API Layer (src/api/)<br/>client.ts (JWT + CSRF + Single-Flight Refresh)<br/>services.ts · startups.ts · classrooms.ts"]
    BACKEND["FastAPI Backend (/api/v1)"]

    MAIN --> GUARD --> PAGES
    PAGES --> UI
    PAGES --> THREE
    PAGES --> CHARTS
    PAGES -->|"TanStack Query useQuery / useMutation"| API
    API -->|"HTTPS + Bearer JWT + Cookies + X-CSRF-Token"| BACKEND
```

### 3. Complete User Journey Architecture (Actual Implemented Routes)

| Journey Stage | Actual Route (`src/App.tsx`) | Component | Status |
| :--- | :--- | :--- | :--- |
| Landing / Entry | `/` | `LandingPage` | **Implemented and verified** |
| Login & Registration | `/login`, `/register` | `LoginPage`, `RegisterPage` (Nighttime Miniature HQ + Student/Educator role selector) | **Implemented and verified** |
| Onboarding & Journey Choice | `/onboarding`, `/choose-journey` | `OnboardingPage`, `ChooseJourneyPage` (Dual miniature world previews) | **Implemented and verified** |
| Dashboard & 3D Universe | `/dashboard`, `/universe`, `/journey` | `DashboardPage`, `StartupUniversePage` (10-building campus), `ProgressJourneyPage` | **Implemented and verified** |
| QuickBite 9-Lesson Tutorial | `/tutorial` | `TutorialPage` | **Implemented and verified** |
| Startup Idea Studio & Portfolio | `/startup-studio`, `/startups`, `/startup-setup` | `StartupStudioPage`, `StartupPortfolioPage`, `StartupSetupPage` | **Implemented and verified** |
| Active Startup Hub & Missions | `/sessions/:sessionId/hub`, `/sessions/:sessionId/missions` | `StartupHubPage`, `MissionSelectionPage` | **Implemented and verified** |
| Department & Simulation Arenas | `/sessions/:sessionId/{connect-the-dots,decision-arena,marketing-arena,finance,boardroom-crisis,frameworks}` | `ConnectTheDotsPage`, `DecisionArenaPage`, `MarketingArenaPage`, `FinanceManagementPage`, `BoardroomCrisisPage`, `FrameworkWorkspacePage` | **Implemented and verified** |
| AI Mentor, Personas & 6 Advisors | `/sessions/:sessionId/{mentor,personas,advisors}` | `BusinessMentorPage`, `AIPersonaSelectionPage`, `AIAdvisorsPage` | **Implemented and verified** |
| Reflections, Results & Analytics | `/sessions/:sessionId/{reflections,results}`, `/progress`, `/compare` | `ReflectionsPage`, `SessionResultsPage`, `ProgressDashboardPage`, `CompareSessionsPage` | **Implemented and verified** |
| Educator & Classrooms | `/educator`, `/classrooms` | `EducatorDashboardPage`, `ClassroomManagementPage` (pending-state guard + student submissions) | **Implemented and verified** |
| Profile & Settings | `/profile` | `ProfilePage` | **Implemented and verified** |
| Dedicated Admin Console UI | — | Backend `/api/v1/admin/*` implemented; browser Admin UI not built | **Planned / not implemented** |

### 4. 3D Miniature World Architecture (`src/components/three/`)

```mermaid
flowchart LR
    STATE["Persisted Backend State<br/>(Session · BusinessState · IndustryCode ·<br/>CrisisDetail · StakeholderPerspectives)"]
    A11Y["AccessibilityContext<br/>(disable3D · reducedMotion · WebGL check)"]
    UTILS["core/sceneUtils.ts<br/>(PBR Lighting · Window/Monitor/Plaza Textures ·<br/>ACESFilmic · disposeThreeResources)"]
    CHARS["characters/CharacterSystem.ts<br/>(CHARACTER_ASSET_MANIFEST · GLTFLoader +<br/>AnimationMixer · Articulated Stand-Ins)"]
    SCENES["Miniature Environments<br/>MiniatureHQNightScene (Auth)<br/>MiniatureCampusScene (10 Buildings)<br/>MiniatureBoardroomScene (6 Executives)<br/>MiniatureDepartmentScene (8 Interiors)"]
    WRAP["components/3d/IsometricScene.tsx<br/>(Backwards-Compatible Campus Wrapper)"]
    FALLBACK["Accessible 2D Fallback<br/>(Keyboard-Navigable Directory & Metric Cards)"]

    STATE --> SCENES
    A11Y -->|"3D Enabled & WebGL OK"| SCENES
    A11Y -->|"2D Mode or No WebGL"| FALLBACK
    UTILS --> SCENES
    CHARS --> SCENES
    SCENES --> WRAP
```

- **Scene Management, Camera & Lighting:** Each miniature scene creates a scoped `THREE.WebGLRenderer` (capped pixel ratio `1.5–1.75`, `PCFSoftShadowMap`, `ACESFilmicToneMapping`), `OrbitControls` with polar/distance clamping, resize listeners, and strict cleanup (`disposeThreeResources` disposes every geometry, material, and canvas texture on unmount).
- **Live Data Binding:**
  - `MiniatureCampusScene` receives `industryCode` and live `CampusBuilding[]` metrics/unlock statuses directly from TanStack Query (`sessionApi`, `learnerApi`).
  - `MiniatureBoardroomScene` renders the live crisis headline, severity, and metrics onto the boardroom wall screen and highlights the active executive (`founder`, `cfo`, `coo`, `cmo`, `hr`, `cto`) when the learner clicks any executive pill or persisted stakeholder perspective card.
  - `MiniatureDepartmentScene` renders industry-appropriate interior props (server racks for `saas`/`fintech`, fulfillment shelving for `ecommerce`, hydroponic planters for `agritech`, office foliage for `foodtech`) and live KPIs on the glowing wall display.
- **Character Models & Rigging Transparency:** `CharacterSystem.ts` exposes `CHARACTER_ASSET_MANIFEST` and `tryLoadRiggedGlbCharacter()` (`GLTFLoader` + `THREE.AnimationMixer`) for drop-in `.glb` human models at `frontend/public/models/characters/{role}.glb`. Because no licensed third-party `.glb` files are currently bundled in the repo, the scenes render clearly labeled **articulated architectural miniature stand-in figures** (`isProceduralStandIn: true`) and never claim them to be photorealistic rigged human meshes (see [ASSETS.md](../ASSETS.md)).

### 5. Frontend-to-Backend Communication

```mermaid
sequenceDiagram
    participant UI as React Page / 3D Scene
    participant TQ as TanStack Query v5
    participant CLI as api/client.ts
    participant API as FastAPI (/api/v1)

    UI->>TQ: useQuery / useMutation
    TQ->>CLI: apiRequest(path, { method, body })
    CLI->>CLI: Attach Authorization: Bearer (in-memory JWT) + X-CSRF-Token + credentials: 'include'
    CLI->>API: HTTP Request (raw JSON object serialized once inside client.ts)
    alt 401 Unauthorized (Expired Access JWT)
        CLI->>API: Single-flight POST /api/v1/auth/refresh (HttpOnly cookie + X-CSRF-Token)
        API-->>CLI: New Access JWT + Rotated Refresh Cookie
        CLI->>API: Retry original request transparently
    end
    API-->>CLI: Typed JSON Response
    CLI-->>TQ: Resolved data -> cache update / queryClient.invalidateQueries()
    TQ-->>UI: Re-render UI, Recharts & 3D Miniature State
```

- **Important Client Contract:** `apiRequest()` in `src/api/client.ts` internally calls `JSON.stringify(body)`—callers in `services.ts`, `startups.ts`, and `classrooms.ts` always pass raw objects.
- **Session Expiration:** If single-flight refresh fails, `AuthContext` clears the in-memory token, records `sessionExpiredNotice`, and redirects cleanly to `/login`.

### 6. Frontend State Architecture (Single Source of Truth)

| State Domain | Source of Truth | Storage Mechanism |
| :--- | :--- | :--- |
| **Server & Simulation State** (startups, sessions, `business_state`, snapshots, crises, campaigns, missions, classrooms, analytics) | FastAPI + PostgreSQL 18 | TanStack Query v5 cache (`queryKey` per resource/session) |
| **Authentication State** (current `user`, `profile`, `accessToken`) | FastAPI `/auth/me` & `/auth/refresh` | `AuthContext` (JWT in JS memory only; refresh token in `HttpOnly` cookie; zero `localStorage` tokens) |
| **Accessibility & 3D Preferences** (`disable3D`, `reducedMotion`) | User preference | `AccessibilityContext` + `prefers-reduced-motion` media query |
| **Local UI & 3D Interaction State** (form inputs, hovered/selected building, active boardroom speaker) | Component-local | React `useState` / `useRef` |

### 7. UI and Design System Architecture

- **Design Tokens (`src/index.css`):** Deep dark navy foundation (`#0B1020`, `#111A2E`, `#0B132B`), emerald primary (`#10B981`, `#39D9A5`), electric cyan (`#37D6C0`), restrained violet/amber/rose status accents (`#8B7CFF`, `#F6B94B`, `#FF647C`), frosted glass panels (`.vv-glass`, `.vv-glass-elevated`), and `Inter` / `Plus Jakarta Sans` typography.
- **Responsive & Accessible:** Collapsible sidebar + `overflow-x-hidden` in `AppShell.tsx` verified with zero horizontal overflow at `1440×900`, `768×1024`, and `390×844`; full keyboard-accessible 2D directory fallbacks on every 3D miniature view; `@media (prefers-reduced-motion: reduce)` respected globally and inside Three.js animation loops.

### 8. Frontend Performance Architecture

| Optimization | Status | Implementation / Notes |
| :--- | :--- | :--- |
| Route-level `React.lazy()` code splitting (30 routes) | **Implemented and verified** | Isolates Three.js, React Flow, and Recharts into lazy chunks |
| GPU geometry, material & texture disposal on unmount | **Implemented and verified** | `disposeThreeResources()` prevents WebGL context leaks across navigation |
| Adaptive pixel ratio capping & 2D fallback mode | **Implemented and verified** | Capped DPR (`1.5–1.75`) + instant `2D Directory` / `3D Off` toggle |
| Manual Rollup chunk splitting for Three.js / Recharts | **Planned / not implemented** | `sceneUtils` chunk is currently ~556 kB minified (~139 kB gzip) |
| Draco-compressed `.glb` streaming, `InstancedMesh` crowds, multi-tier LOD | **Planned / not implemented** | Ready to layer onto `CharacterSystem.ts` once licensed `.glb` assets are added |

### 9. Testing Architecture

- **TypeScript Strict Check:** `npm run typecheck` (`tsc --noEmit`) — `0` errors.
- **Unit & Component Integration Tests (`npm test` — Vitest + Testing Library + jsdom):** **18 passed (18)** across `src/test/App.test.tsx` (13 tests: landing, auth redirects, registration + Educator RBAC, Decision Arena turn consistency, role-aware navigation, classroom pending guard + assignment submission) and `src/test/MiniatureWorld.test.tsx` (5 tests: 10-building campus manifest, GLB character manifest, Night HQ, Boardroom speaker switching, industry-aware department fallback).
- **Playwright E2E & Live Microsoft Edge Verification:** Real-browser Playwright tests (`frontend/e2e/`) plus live Microsoft Edge playtesting against the running Docker stack (`http://localhost:8088`), verifying 18/18 end-to-end workflows (`docs/LIVE_WEBSITE_TEST_REPORT.md`) and 14/14 miniature 3D screens across Desktop (`1440×900`), Tablet (`768×1024`), and Mobile (`390×844`).
- **Automated Pixel-Diff Visual Regression:** **Planned / not implemented** (currently verified via captured Microsoft Edge screenshots).
