# VentureVerse — Remaining Work Inventory

**Audit Date:** 2026-12-13  
Every missing feature, partial implementation, unverified area, and technical debt item discovered during the code audit, ordered by severity and dependency.

---

## 1. Critical & High-Priority Remaining Work (Pre-Production Blockers)

| ID | Category | Item | Severity | Current State | Dependencies |
|---|---|---|---|---|---|
| **RW-01** | Security | Migrate refresh tokens from `localStorage` to `HttpOnly; Secure; SameSite=Lax` cookies (and add CSRF protection) | **High** | Tokens stored in `localStorage` (`frontend/src/api/client.ts`) | Reverse proxy / HTTPS |
| **RW-02** | Scalability / Security | Replace in-memory `LoginRateLimiter` with Redis-backed distributed rate limiter for auth and AI endpoints | **High** | In-memory `dict[str, deque]` (`backend/app/core/rate_limiter.py`) | Redis service |
| **RW-03** | DevOps | Create production `Dockerfile`s (backend & frontend), `docker-compose.yml`, Nginx/reverse-proxy config, and `.github/workflows` CI pipeline | **High** | Completely missing | None |
| **RW-04** | Reliability / Concurrency | Add `SELECT ... FOR UPDATE` row locking on `BusinessState` in `session_service.submit_decision`, `marketing_service.launch_campaign`, and `crisis_service.respond_to_crisis` | **High** | Only `mission_service.py` uses `with_for_update()` | None |
| **RW-05** | QA / Verification | Add automated Playwright browser E2E test suite covering the full 20-step student journey and run it in CI | **High** | Automated Chrome run blocked by local `DevToolsActivePort`; no Playwright suite exists | Running backend + frontend |
| **RW-06** | Cost Control / AI | Add daily per-user & global Gemini token/cost budget caps + alert thresholds | **High** | Only per-minute request limit (`20/min`) exists | Redis or DB quota table |

---

## 2. Medium-Priority Remaining Work (Feature Completeness & Quality)

| ID | Category | Item | Severity | Current State | Dependencies |
|---|---|---|---|---|---|
| **RW-07** | Frontend UX | Wire "Edit Draft" button in `MarketingArenaPage.tsx` to existing `PATCH /api/v1/marketing/campaigns/{id}` | **Medium** | Backend endpoint & `marketingApi.updateDraft` exist; UI card only shows "Launch" | None |
| **RW-08** | Frontend UX | Wire "Edit Analysis" button + revision history viewer in `FrameworkWorkspacePage.tsx` to existing `PATCH /api/v1/frameworks/{id}` | **Medium** | Backend endpoint & `frameworkApi.update` exist; UI only supports Create | None |
| **RW-09** | Testing | Expand frontend Vitest suite from 5 tests to cover all core workspaces (`ConnectTheDotsPage`, `DecisionArenaPage`, `MarketingArenaPage`, `BoardroomCrisisPage`, `FrameworkWorkspacePage`, `ReflectionsPage`, `CompareSessionsPage`, refresh-token rotation) | **Medium** | Only 5 isolated tests in `frontend/src/test/App.test.tsx` | None |
| **RW-10** | Security | Tighten CORS `allow_methods`/`allow_headers`, add security headers middleware (CSP, HSTS, X-Frame-Options, X-Content-Type-Options), and disable `/docs` in production | **Medium** | Wildcard methods/headers in `backend/app/main.py` | None |
| **RW-11** | Auth Lifecycle | Implement real email verification and password reset flow backed by a transactional email provider (Resend/Postmark/SES) | **Medium** | `users.is_verified` exists; no delivery or reset endpoints | Email provider credentials |
| **RW-12** | Observability | Integrate structured JSON logging, request correlation IDs, Sentry error tracking, and Prometheus/OpenTelemetry metrics | **Medium** | Basic `logging.py` exists; no correlation IDs or APM | Hosting environment |
| **RW-13** | AI Resilience | Catch `httpx.ConnectError` / `httpx.TimeoutException` in `GeminiProvider.generate_structured` retry loop | **Medium** | Currently falls through to non-retryable `except Exception` | None |

---

## 3. Low-Priority & Post-Launch Commercial Features

| ID | Category | Item | Severity | Current State | Dependencies |
|---|---|---|---|---|---|
| **RW-14** | Performance | Add `React.lazy()` route-level code splitting in `frontend/src/App.tsx` to reduce initial JS bundle (`1,058 kB` → `<350 kB`) | **Low** | Single eager Vite chunk | None |
| **RW-15** | Code Quality | Add `ruff` (backend) and `eslint` + `prettier` (frontend) configurations and enforce them in CI | **Low** | No linter configs present | RW-03 |
| **RW-16** | Product Scope | Build Educator / Admin portal (cohort rosters, student progress export, rubric audit, scenario authoring) | **Low** | `users.role` enum exists; no endpoints or UI | Auth RBAC guards |
| **RW-17** | Database Ops | Implement automated `pg_dump` / Supabase PITR backup verification runbook and restore drill | **Low** | No backup scripts or runbooks | Production DB |
| **RW-18** | Deprecation Cleanup | Update `HTTP_422_UNPROCESSABLE_ENTITY` → `HTTP_422_UNPROCESSABLE_CONTENT` in `tests/test_auth_and_learners.py` and consider upgrading Recharts v2 → v3 | **Low** | 8 deprecation warnings in pytest; 1 npm deprecation warning | None |
