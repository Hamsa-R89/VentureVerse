# VentureVerse — Verified Test & Validation Results

**Audit Execution Date:** 2026-12-13  
All commands below were actually executed during this audit without modifying any application source code.

---

## 1. Execution Summary

| Check | Command | Passed | Failed | Skipped | Errors | Status |
|---|---|---:|---:|---:|---:|---|
| Alembic Migration State | `alembic current` & `alembic heads` | 2 | 0 | 0 | 0 | **PASS** (`20261212_0008 (head)`) |
| Backend Test Suite (PostgreSQL 18 + Live Gemini) | `python -m pytest -vv -o faulthandler_timeout=60` | **65** | 0 | 0 | 0 | **PASS** (`57.23s`) |
| Backend Static Type Check | `npx --yes pyright` | — | 0 | — | 0 | **PASS** (`0 errors, 0 warnings`) |
| Frontend TypeScript Strict Check | `npm run typecheck` (`tsc --noEmit`) | — | 0 | — | 0 | **PASS** (`0 errors`) |
| Frontend Production Build | `npm run build` (`tsc -b && vite build`) | — | 0 | — | 0 | **PASS** (`2106 modules`) |
| Frontend Unit/Integration Tests | `npm test` (`vitest run`) | **5** | 0 | 0 | 0 | **PASS** |
| Frontend Prod Dependency Audit | `npm audit --omit=dev` | — | 0 | — | 0 | **PASS** (`0 vulnerabilities`) |
| Python Linter (`ruff`) | Not configured / not installed | — | — | — | — | **NOT EXECUTED** |
| Frontend Linter (`eslint`) | Not configured / not installed | — | — | — | — | **NOT EXECUTED** |
| Docker Build / Compose Validation | No Dockerfiles present | — | — | — | — | **NOT EXECUTED** |
| Automated Browser E2E (Chrome DevTools / Playwright) | Chrome `DevToolsActivePort` ENOENT; no Playwright suite | — | — | — | — | **BLOCKED / MISSING** |

---

## 2. Backend Pytest Breakdown (65 Passed, 0 Failed, 0 Skipped)

- `tests/test_ai_intelligence.py` — **8 passed** (including `test_live_gemini_provider_structured_call` against live Google Gemini `gemini-flash-lite-latest`, schema `additionalProperties` regression tests, wire-to-domain conversion tests, ownership/read-only state guarantee, rate limiting, and PostgreSQL 18 persistence).
- `tests/test_app_endpoints.py` — **8 passed** (root, OpenAPI, health, readiness 200/503, CORS, exception handling).
- `tests/test_auth_and_learners.py` — **13 passed** (register, duplicate/invalid email, 5 weak-password cases, login, rate limiting, JWT lifecycle, refresh rotation & reuse detection, profile/password change, PostgreSQL 18 full lifecycle).
- `tests/test_boardroom_crisis.py` — **4 passed** (all 6 crisis categories, real gameplay trigger, insufficient funds rollback, PostgreSQL 18 full lifecycle).
- `tests/test_config.py` — **5 passed** (URL normalization, CORS parsing, secret redaction, production JWT guard, empty URL rejection).
- `tests/test_database_and_models.py` — **7 passed** (29 tables registered, PK/timestamps, zero float financial columns, rollback, domain graph, check constraints, live PostgreSQL 18 connection).
- `tests/test_frameworks_and_journeys.py` — **1 passed** (3 journeys, SWOT, Customer Segmentation, deterministic Break-Even `960` orders, revision history, ownership `403`).
- `tests/test_learning_analytics.py` — **4 passed** (strict 4-condition mastery gate, reflections + evaluation versioning + mission progression, replay & comparison security/Decimal math, PostgreSQL 18 full lifecycle).
- `tests/test_marketing_arena.py` — **4 passed** (catalog & budget validation, draft/edit/launch/idempotency/ownership, delivery capacity constraint & insufficient cash, PostgreSQL 18 full lifecycle).
- `tests/test_migrations.py` — **3 passed** (single linear head `20261212_0008`, offline PostgreSQL DDL, online upgrade/downgrade).
- `tests/test_scenarios_and_simulation.py` — **8 passed** (revenue/expense/cash formulas, delivery & team capacity constraints, invalid/insufficient funds, scenario/concept APIs, session lifecycle/replay, PostgreSQL 18 full workflow).

---

## 3. Coverage Limitations

1. **Frontend Workspace Unit Tests:** Only 5 tests exist in `frontend/src/test/App.test.tsx`; the 8 core interactive simulation pages (`ConnectTheDotsPage`, `DecisionArenaPage`, `MarketingArenaPage`, `BoardroomCrisisPage`, `BusinessMentorPage`, `FrameworkWorkspacePage`, `ReflectionsPage`, `CompareSessionsPage`) lack dedicated Vitest tests.
2. **Real Browser E2E:** No Playwright test suite is committed in the repo, and local Chrome remote debugging was unavailable during the Phase 9 audit.
3. **Load / Concurrency Testing:** No Locust/k6 load tests or concurrent multi-request `BusinessState` race tests have been executed.
