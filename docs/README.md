# VentureVerse Documentation Index

Welcome to the technical documentation for **VentureVerse** — an AI-powered 3D startup creation, entrepreneurship learning, and deterministic business simulation platform.

## Core Technical Guides

| Document | Scope & Contents |
| :--- | :--- |
| [Root README](../README.md) | Product overview, live Microsoft Edge visual showcase (28 screenshots), architecture diagram, Windows/Docker setup, testing, security, limitations, and roadmap |
| [Backend Documentation](./BACKEND_DOCUMENTATION.md) | FastAPI application architecture, 16 domain routers (**104 OpenAPI paths**), deterministic `Decimal` simulation engine, company life & 8-mode game services, JWT/CSRF/RBAC security, Redis rate limiting, and `pytest` suite (**87 tests**) |
| [Frontend Documentation](./FRONTEND_DOCUMENTATION.md) | React 19 + TypeScript strict SPA, **33 routes**, Three.js 3D engines (3-Floor 17-Cabin Corporate HQ, 3D Startup City, 8-Mode Startup Rush, Miniature Campus), TanStack Query v5, Recharts, React Flow, and `Vitest` suite (**30 tests**) |
| [Database Documentation](./DATABASE_DOCUMENTATION.md) | PostgreSQL 18 schema (**50 application tables** + `alembic_version`), ER architecture, constraints, indexes, and all **15 Alembic migrations** (`20261212_0001` through `20261214_0015`) |
| [AI Agents Documentation](./AI_AGENTS_DOCUMENTATION.md) | Google Gemini (`google-genai`) structured-output architecture, Socratic Business Mentor, 6 Specialist Advisors, Concept Connector, Learning Evaluator, HQ AI Manager messaging, circuit breaker, budgets, and deterministic fallback |

## Setup, Verification & Operations

| Document | Scope & Contents |
| :--- | :--- |
| [GitHub Codespaces Setup](./GITHUB_CODESPACES_SETUP.md) | Running the complete containerized VentureVerse stack inside GitHub Codespaces |
| [Live Website Test Report](./LIVE_WEBSITE_TEST_REPORT.md) | Evidence-based Microsoft Edge end-to-end verification findings |
| [Changelog](../CHANGELOG.md) | Milestone history across backend, frontend, 3D gameplay, AI, and operations |
| [3D Assets Guide](../ASSETS.md) | Procedural 3D architecture notes and `.glb` avatar integration contract |

## Current Verified Baseline

- **Backend API:** `104` OpenAPI paths under `/api/v1` (`http://127.0.0.1:8000`)
- **Database:** PostgreSQL 18 — `50` application tables, Alembic head `20261214_0015`
- **Frontend:** React 19 + Vite 6 + Three.js (`http://localhost:5173` dev / `http://localhost:8088` Docker Nginx)
- **Automated Tests:** `87` backend `pytest` passing + `30` frontend `Vitest` passing + `0` TypeScript errors
- **Screenshots:** Genuine `1920×1080` Microsoft Edge captures stored in [docs/screenshots/](./screenshots/)
