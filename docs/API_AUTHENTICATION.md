# VentureVerse — Authentication & Learner Management API Reference

Base prefix: `/api/v1`  
Error envelope (all 4xx/5xx responses):
```json
{
  "error": {
    "code": "authentication_error",
    "message": "Invalid email or password."
  }
}
```

---

## 1. Authentication Endpoints

### `POST /api/v1/auth/register`
Creates a new student account, learner profile, and initial authenticated session atomically.

- **Auth:** Public
- **Request Body:**
  ```json
  {
    "full_name": "Aarav Sharma",
    "email": "aarav@quickbite.edu",
    "password": "QuickBite!2026"
  }
  ```
- **Responses:**
  - `201 Created`: Returns `{ "user": {...}, "profile": {...}, "tokens": { "access_token", "refresh_token", "token_type": "bearer", "expires_in" } }`.
  - `409 Conflict`: Email already registered.
  - `422 Unprocessable Content`: Invalid email, short name, or weak password.

---

### `POST /api/v1/auth/login`
Authenticates an existing student and issues signed JWT access + refresh tokens.

- **Auth:** Public (Rate-limited)
- **Request Body:**
  ```json
  {
    "email": "aarav@quickbite.edu",
    "password": "QuickBite!2026"
  }
  ```
- **Responses:**
  - `200 OK`: Returns `{ "user": {...}, "tokens": {...} }`.
  - `401 Unauthorized`: Invalid email or password (identical non-revealing message).
  - `403 Forbidden`: Account is inactive or disabled.
  - `429 Too Many Requests`: Rate limit exceeded (includes `Retry-After` header).

---

### `GET /api/v1/auth/me`
Returns the authenticated user's account identity (without `password_hash`).

- **Auth:** `Authorization: Bearer <access_token>`
- **Responses:**
  - `200 OK`: `AuthUserResponse`
  - `401 Unauthorized`: Missing, expired, invalid, or revoked token.
  - `403 Forbidden`: Account disabled.

---

### `POST /api/v1/auth/refresh`
Rotates a valid refresh token into a new access + refresh token pair.

- **Auth:** Public (requires valid refresh token)
- **Request Body:**
  ```json
  {
    "refresh_token": "<opaque-refresh-token>"
  }
  ```
- **Responses:**
  - `200 OK`: `TokenResponse` (previous session is revoked).
  - `401 Unauthorized`: Invalid, expired, or reused refresh token (reuse revokes the entire token family).
  - `403 Forbidden`: Account disabled.

---

### `POST /api/v1/auth/logout`
Revokes the active authentication session (and optional matching refresh token).

- **Auth:** `Authorization: Bearer <access_token>`
- **Request Body (optional):**
  ```json
  {
    "refresh_token": "<opaque-refresh-token>"
  }
  ```
- **Responses:**
  - `200 OK`: `{ "message": "Logged out successfully." }`
  - `401 Unauthorized`: Missing or invalid token.

---

## 2. Learner Management Endpoints

All learner endpoints are strictly scoped to the authenticated user's `user_id` derived from the verified JWT. Cross-user access is structurally prevented.

### `GET /api/v1/learners/me`
Returns `{ "account": AuthUserResponse, "profile": LearnerProfileResponse }`.

- **Auth:** `Authorization: Bearer <access_token>`
- **Responses:** `200 OK`, `401 Unauthorized`, `404 Not Found`.

---

### `PATCH /api/v1/learners/me`
Updates editable learner profile fields (`full_name`, `institution`, `academic_level`, `experience_level`, `learning_goals`, `preferred_language`, `metadata_json`). Extra/restricted fields (e.g., `role`, `is_active`, `highest_score`) are rejected (`extra="forbid"`).

- **Auth:** `Authorization: Bearer <access_token>`
- **Request Body (all fields optional):**
  ```json
  {
    "full_name": "Aarav S.",
    "institution": "IIM Bengaluru",
    "academic_level": "mba",
    "experience_level": "intermediate",
    "learning_goals": "Master unit economics and growth strategy.",
    "preferred_language": "en"
  }
  ```
- **Responses:** `200 OK` (`LearnerMeResponse`), `401 Unauthorized`, `422 Unprocessable Content`.

---

### `POST /api/v1/learners/me/change-password`
Verifies the current password, updates the stored `bcrypt` hash, and revokes all *other* active sessions for the user.

- **Auth:** `Authorization: Bearer <access_token>`
- **Request Body:**
  ```json
  {
    "current_password": "QuickBite!2026",
    "new_password": "VentureVerse#2027"
  }
  ```
- **Responses:**
  - `200 OK`: `{ "message": "Password updated successfully." }`
  - `401 Unauthorized`: Current password incorrect or new password matches current password.
  - `422 Unprocessable Content`: New password fails strength policy.
