# VentureVerse — Phase 2 Report: Authentication & Learner Management

**Date:** 2026-12-12  
**Scope:** Phase 2 (Student Registration, Login, Signed JWT + Session Revocation, Refresh Token Rotation with Reuse Detection, Login Rate Limiting, Learner Profile Management, PostgreSQL 18 Verification, Automated Tests, Documentation)

---

## 1. Features Implemented

- **Student Registration (`POST /api/v1/auth/register`)**: Email normalization (trim + lowercase), Pydantic `EmailStr` validation, password strength policy (8–128 chars, upper/lower/digit/special), `bcrypt` hashing (cost 12), atomic creation of `users` + `learner_profiles` + `auth_sessions`, safe `409 Conflict` duplicate handling.
- **Student Login (`POST /api/v1/auth/login`)**: Case-insensitive email lookup, constant-time `bcrypt` verification (with dummy hash check on unknown emails), generic non-revealing `401` errors, `403 Forbidden` for disabled accounts, sliding-window login rate limiting (`429 Too Many Requests` + `Retry-After`).
- **Signed JWT & Real Session Revocation (`GET /api/v1/auth/me`, `POST /api/v1/auth/logout`)**: Signed JWT access tokens (`sub`, `sid`, `role`, `type="access"`, `iss`, `aud`, `iat`, `exp`, `jti`) backed by `auth_sessions`. Logout revokes `auth_sessions.revoked_at`, immediately invalidating both the access token and refresh token for that session.
- **Refresh Token Rotation & Reuse Detection (`POST /api/v1/auth/refresh`)**: Opaque refresh tokens stored only as SHA-256 hex digests. Rotation issues a fresh pair and revokes the old row; replaying a previously rotated token revokes the entire `token_family_id`.
- **Learner Profile & Password Management (`GET /api/v1/learners/me`, `PATCH /api/v1/learners/me`, `POST /api/v1/learners/me/change-password`)**: Strictly scoped to the authenticated user's JWT `user_id`, rejecting mass-assignment of restricted fields (`extra="forbid"`). Password changes verify the current password, store a new `bcrypt` hash, and revoke all other active sessions.

## 2. Database Changes & Alembic Migration

- Added `AuthSession` model (`app/models/auth.py`) and `User.auth_sessions` relationship (`app/models/user.py`).
- Added new Alembic migration `20261212_0002` (`backend/alembic/versions/20261212_0002_add_auth_sessions.py`, `down_revision = "20261212_0001"`). Phase 1 migration `20261212_0001` was preserved untouched.
- Applied `alembic upgrade head` against local PostgreSQL 18 (`ventureverse`); `alembic current` and `alembic heads` both report `20261212_0002 (head)`.
- Confirmed 19 public tables in `ventureverse` (all 17 Phase 1 tables + `auth_sessions` + `alembic_version`).

## 3. Automated Test Results (`pytest -vv -o faulthandler_timeout=60`)

- **Total:** 37 tests
- **Passed:** 37 (23 Phase 1 regression tests + 14 Phase 2 tests, including live PostgreSQL 18 end-to-end auth & learner lifecycle on `ventureverse_test`)
- **Failed:** 0
- **Skipped:** 0
- **Errors:** 0
- **Duration:** 15.44s

## 4. Live PostgreSQL 18 HTTP Verification

Started `uvicorn app.main:app --host 127.0.0.1 --port 8000` connected to `ventureverse` and verified live HTTP responses:
- `GET /api/v1/ready` → `200 OK` (`status="ready"`)
- `POST /api/v1/auth/register` → `201 Created`
- `GET /api/v1/auth/me` → `200 OK`
- `PATCH /api/v1/learners/me` → `200 OK` (`institution="IIM Bengaluru"`)
- `POST /api/v1/auth/refresh` → `200 OK`
- `POST /api/v1/auth/logout` → `200 OK`
- `GET /api/v1/auth/me` (after logout) → `401 Unauthorized`
- Verification user cleaned up from `ventureverse`.

## 5. Outstanding Limitations (Honest Scope Notes)

- **Email Verification & Password Reset**: Accounts default to `is_verified = false`. Real email verification and forgot-password flows require an external transactional email provider (e.g., Resend, Postmark, or SES) and are intentionally not mocked.
- **Distributed Rate Limiting**: The current sliding-window `LoginRateLimiter` is in-memory and thread-safe for single-instance deployments; multi-instance production deployments should back it with Redis.
