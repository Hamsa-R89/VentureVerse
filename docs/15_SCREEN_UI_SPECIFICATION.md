# VentureVerse — 15-Screen UI Specification & Backend Mapping

| Screen | Route | Component | Backend APIs Connected | Status |
|---|---|---|---|---|
| **01. Landing Page** | `/` | `LandingPage.tsx` | Public interactive 3D Startup City + AI showcase (no fake stats) | **Implemented** |
| **02. Authentication** | `/login`, `/register` | `LoginPage.tsx`, `RegisterPage.tsx` | `POST /auth/login`, `POST /auth/register`, `POST /auth/refresh`, `POST /auth/logout` | **Implemented** |
| **03. Student Onboarding** | `/onboarding` | `OnboardingPage.tsx` | `GET /scenarios/journeys`, `GET /scenarios`, `PATCH /learners/me`, `POST /sessions`, `POST /sessions/{id}/resume` | **Implemented** |
| **04. Student Dashboard** | `/dashboard` | `DashboardPage.tsx` | `GET /learners/me/progress`, `GET /sessions` + clickable 3D miniature campus | **Implemented** |
| **05. Mission Selection** | `/sessions/:sessionId/missions` | `MissionSelectionPage.tsx` | `GET /sessions/{id}/missions`, `POST /sessions/{id}/missions/{mid}/complete` (real backend evidence gate) | **Implemented** |
| **06. Startup Setup** | `/startup-setup` | `StartupSetupPage.tsx` | `GET /scenarios/quickbite-bengaluru`, `POST /sessions` | **Implemented** |
| **07. Interactive Startup Hub** | `/sessions/:sessionId/hub` | `StartupHubPage.tsx` | `GET /sessions/{id}`, `GET /scenarios/{slug}`, `GET /missions`, `GET /decisions` + live-metric 3D QuickBite Office | **Implemented** |
| **08. Marketing Arena** | `/sessions/:sessionId/marketing-arena` | `MarketingArenaPage.tsx` | `GET /marketing/audiences`, `/channels`, `POST /validate-budget`, `POST /campaigns`, **`PATCH /campaigns/{id}` (Edit Draft)**, `POST /launch` | **Implemented** |
| **09. Finance Management** | `/sessions/:sessionId/finance` | `FinanceManagementPage.tsx` | `GET /sessions/{id}/state`, `GET /snapshots`, `POST/GET /frameworks?framework_type=break_even` (honest scope note for future balance-sheet modules) | **Implemented** |
| **10. Boardroom Crisis** | `/sessions/:sessionId/boardroom-crisis` | `BoardroomCrisisPage.tsx` | `POST /crises/sessions/{id}/detect`, `GET /active`, `/history`, `GET /crises/{cid}`, `POST /respond` (5 structured Executive Perspectives) | **Implemented** |
| **11. Decision Arena & AI Mentor** | `/sessions/:sessionId/decision-arena` & `/mentor` | `DecisionArenaPage.tsx`, `BusinessMentorPage.tsx` | `GET /state`, `/snapshots`, `/decisions`, `POST /decisions`, **`POST /ai/sessions/{id}/mentor`** (split workspace + standalone) | **Implemented** |
| **12. Results & Decision Replay** | `/sessions/:sessionId/results` & `/compare` | `SessionResultsPage.tsx`, `CompareSessionsPage.tsx` | `GET /sessions/{id}/result`, `POST /complete`, `POST /replay`, `GET /sessions/compare` | **Implemented** |
| **13. Teacher Dashboard** | `/educator` | `EducatorDashboardPage.tsx` | **Planned Backend Capability** — specification & required RBAC/cohort schema documented honestly (no fake data) | **Planned Spec** |
| **14. Classroom Management** | `/classrooms` | `ClassroomManagementPage.tsx` | **Planned Backend Capability** — specification & required classroom/invitation APIs documented honestly | **Planned Spec** |
| **15. Learning Analytics** | `/progress` | `ProgressDashboardPage.tsx` | `GET /learners/me/progress` (3 dimensions, concept mastery, evaluation trend) | **Implemented** |
| **Additional Preserved Workspaces** | `/connect-the-dots`, `/frameworks`, `/reflections`, `/profile` | `ConnectTheDotsPage`, `FrameworkWorkspacePage`, `ReflectionsPage`, `ProfilePage` | Concept graph + Gemini Concept Connector, SWOT/Segmentation/Break-Even **Create + Edit (`PATCH`)**, 6-field reflections + Gemini Learning Evaluator | **Implemented** |
