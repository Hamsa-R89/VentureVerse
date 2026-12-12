# VentureVerse — Authentication & Session Security Design

## 1. Overview

VentureVerse Phase 2 implements database-backed student authentication, JWT session management, refresh-token rotation with reuse detection, login rate limiting, and learner profile management on top of PostgreSQL 18, SQLAlchemy 2.x, and FastAPI.

## 2. Architecture & Data Model

Phase 2 reuses the Phase 1 `users` and `learner_profiles` tables and adds one normalized table via Alembic revision `20261212_0002` (`down_revision = 20261212_0001`):

### `auth_sessions`
| Column | Type | Null | Constraints / Notes |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | NO | PK; embedded as `sid` claim in signed access JWTs |
| `user_id` | `UUID` | NO | FK → `users.id` (`ON DELETE CASCADE`), indexed |
| `token_family_id` | `UUID` | NO | Groups rotated refresh tokens into one revocation family |
| `refresh_token_hash` | `VARCHAR(64)` | NO | UNIQUE, indexed, CHECK `length = 64` (SHA-256 hex digest) |
| `expires_at` | `TIMESTAMPTZ` | NO | Refresh token expiration timestamp |
| `revoked_at` | `TIMESTAMPTZ` | YES | Set on logout, rotation, password change, or reuse detection |
| `replaced_by_session_id` | `UUID` | YES | Self-FK → `auth_sessions.id` (`SET NULL`) |
| `user_agent` | `VARCHAR(300)` | YES | Request user-agent metadata |
| `ip_address` | `VARCHAR(64)` | YES | Client IP metadata |
| `created_at` / `updated_at` | `TIMESTAMPTZ` | NO | Audit timestamps |

## 3. Password & Credential Security

- **Email Normalization**: All emails are trimmed and lowercased (`normalize_email`) prior to lookup and persistence. Uniqueness is enforced at both the application layer (`409 Conflict`) and PostgreSQL unique index (`ix_users_email`).
- **Password Strength Policy**: 8–128 characters, requiring at least one uppercase letter, one lowercase letter, one digit, and one special character.
- **Hashing**: `bcrypt` with cost factor 12 and per-password random salts (`app/core/security.py`). Plaintext passwords are never stored or logged.
- **User Enumeration Mitigation**: Unknown emails during login execute a constant-time dummy `bcrypt` verification and return the exact same `401 Unauthorized` message (`"Invalid email or password."`) as an incorrect password.

## 4. JWT Lifecycle & Real Revocation

```mermaid
sequenceDiagram
    participant C as Client
    participant API as FastAPI (/api/v1/auth)
    participant DB as PostgreSQL (users, auth_sessions)

    C->>API: POST /auth/login (email, password)
    API->>DB: Verify bcrypt hash + is_active, create auth_sessions row
    API-->>C: 200 OK (access_token [JWT with sub+sid], refresh_token)

    C->>API: GET /learners/me (Authorization: Bearer access_token)
    API->>API: Verify JWT signature, exp, iss, aud, type=access
    API->>DB: Confirm auth_sessions(sid) is not revoked & not expired & user.is_active
    API-->>C: 200 OK (account + profile)

    C->>API: POST /auth/refresh (refresh_token)
    API->>DB: Lookup SHA-256(refresh_token)
    alt Token already revoked (REUSE DETECTED)
        API->>DB: Revoke ENTIRE token_family_id
        API-->>C: 401 Unauthorized
    else Active token
        API->>DB: Revoke old auth_sessions, insert rotated auth_sessions in same family
        API-->>C: 200 OK (new access_token, new refresh_token)
    end

    C->>API: POST /auth/logout (Bearer access_token)
    API->>DB: Set auth_sessions.revoked_at = NOW()
    API-->>C: 200 OK (access & refresh tokens immediately invalidated)
```

### JWT Claims Enforced
Every access token is signed with `JWT_SECRET_KEY` (`JWT_ALGORITHM`, default `HS256`) and validated for:
- `sub` (User UUID), `sid` (AuthSession UUID), `role`, `type="access"`
- `iss` (`JWT_ISSUER`, default `ventureverse-api`)
- `aud` (`JWT_AUDIENCE`, default `ventureverse-learners`)
- `iat`, `exp` (`JWT_ACCESS_TOKEN_EXPIRE_MINUTES`, default 60 min), `jti`

Because `get_current_auth_context` verifies that `auth_sessions.id == sid` has `revoked_at IS NULL` and `expires_at > NOW()`, **logout and refresh rotation immediately invalidate the previous access token** as well as the refresh token.

## 5. Login Rate Limiting

`app/core/rate_limiter.py` provides a thread-safe sliding-window `LoginRateLimiter` keyed by `(client_ip, normalized_email)` (default: `5` failed attempts per `60` seconds, configurable via `LOGIN_RATE_LIMIT_ATTEMPTS` and `LOGIN_RATE_LIMIT_WINDOW_SECONDS`). Exceeding the limit returns `429 Too Many Requests` with a `Retry-After` header.

> **Production Scaling Note:** In single-instance deployments, the in-memory limiter works out of the box. For multi-worker or multi-instance production deployments, replace the backing store with Redis (already planned in the infrastructure stack).

## 6. Email Verification & Password Reset (Honest Scope Note)

VentureVerse Phase 2 does **not** fake email verification or password-reset flows. Accounts default to `is_verified = false`. Real email verification and password-reset flows require configuring an external transactional email provider (e.g., Resend, Postmark, or Amazon SES) plus signed single-use token tables and delivery templates in a future phase.
