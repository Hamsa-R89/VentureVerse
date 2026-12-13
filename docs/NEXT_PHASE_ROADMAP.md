# VentureVerse — Next-Phase Commercial Roadmap

**Audit Date:** 2026-12-13  
Ordered execution plan to take VentureVerse from a working local full-stack platform to a hardened, commercial-ready educational SaaS product.

---

## Phase 10 — Security, Concurrency & AI Cost Hardening (P0 — Required Before Any Public Pilot)

- **Objectives:** Eliminate all High/Medium security and concurrency risks.
- **Tasks:**
  1. Move refresh tokens to `HttpOnly; Secure; SameSite=Lax` cookies with CSRF double-submit or origin verification; keep short-lived access tokens in memory.
  2. Replace in-memory `LoginRateLimiter` with Redis-backed distributed rate limiting for auth and AI endpoints.
  3. Add per-user daily and global Gemini token/cost caps in `GeminiProvider` + retry handling for `httpx.ConnectError`/`TimeoutException`.
  4. Add `SELECT ... FOR UPDATE` row locking on `BusinessState` in `session_service.py`, `marketing_service.py`, and `crisis_service.py`.
  5. Restrict CORS `allow_methods`/`allow_headers`, add security headers middleware (CSP, HSTS, X-Frame-Options, X-Content-Type-Options), and disable `/docs` in production.
- **Acceptance Criteria:** Multi-worker Uvicorn runs enforce shared rate limits; concurrent decision submissions never double-deduct cash; no JWTs stored in `localStorage`.
- **Required Tests:** Concurrent race test on `BusinessState`, Redis rate-limit test, cookie refresh + CSRF test, Gemini token quota cap test.

---

## Phase 11 — Frontend UX Polish, Code Splitting & Comprehensive QA (P1)

- **Objectives:** Close remaining minor UI wiring gaps, optimize bundle size, and achieve strong frontend + browser E2E test coverage.
- **Tasks:**
  1. Add "Edit Draft" flow in `MarketingArenaPage.tsx` wired to `PATCH /api/v1/marketing/campaigns/{id}`.
  2. Add "Edit Analysis" + revision history viewer in `FrameworkWorkspacePage.tsx` wired to `PATCH /api/v1/frameworks/{id}`.
  3. Add `React.lazy()` + `Suspense` route-level code splitting in `frontend/src/App.tsx` (target initial JS chunk < 350 kB).
  4. Expand Vitest suite to cover all 8 simulation workspaces, token refresh rotation, and error/empty states (target ≥ 30 frontend tests).
  5. Add Playwright E2E test suite covering the complete 20-step student journey against PostgreSQL 18.
  6. Configure `ruff` (backend) and `eslint` + `prettier` (frontend).
- **Acceptance Criteria:** Playwright E2E passes headless in CI; all 15 routes have automated tests; initial bundle < 350 kB; zero lint errors.

---

## Phase 12 — Containerization, CI/CD & Production Operations (P1)

- **Objectives:** Make deployment reproducible, observable, and recoverable.
- **Tasks:**
  1. Author multi-stage `backend/Dockerfile`, `frontend/Dockerfile` (Nginx SPA + TLS headers), and root `docker-compose.yml` (FastAPI, PostgreSQL 18, Redis, Nginx).
  2. Add `.github/workflows/ci.yml` running backend `pytest` + `pyright` + `ruff`, frontend `tsc` + `vitest` + `vite build` + `eslint`, and Playwright E2E.
  3. Add request correlation ID middleware, Sentry error tracking, and Prometheus/OpenTelemetry metrics.
  4. Document and test automated PostgreSQL backup & restore drill (Supabase PITR / `pg_dump` restore).
- **Acceptance Criteria:** `docker compose up --build` starts the full stack cleanly; CI blocks merges on any failure; restore drill verified.

---

## Phase 13 — Commercial Auth Lifecycle & Educator Portal (P2)

- **Objectives:** Support real university cohorts and instructor oversight.
- **Tasks:**
  1. Integrate transactional email provider for email verification (`users.is_verified`) and password reset flows.
  2. Implement role-based Educator/Admin APIs (`require_role("educator", "admin")`): cohort creation, student progress overview, rubric evaluation audit, CSV/JSON grade export.
  3. Build Educator Dashboard UI in React.
- **Acceptance Criteria:** Educators can create a cohort, view anonymized/cohort mastery analytics, and export rubric scores without accessing other cohorts' data.
