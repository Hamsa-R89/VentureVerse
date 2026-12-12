# VentureVerse Backend

FastAPI + SQLAlchemy 2.x + Alembic + PostgreSQL (Supabase) backend for **VentureVerse**, an AI-powered business simulation and experiential learning platform.

## 1. Prerequisites

- Python 3.12+
- PostgreSQL 15+ (local installation or Docker) or a Supabase PostgreSQL project

## 2. Environment Setup

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` with your local PostgreSQL or Supabase credentials. Never commit `.env` to Git (`.gitignore` excludes it automatically).

## 3. Database Setup

### Option A: Local PostgreSQL (Development & Testing)

Create a local database (and optional test database):

```sql
CREATE DATABASE ventureverse;
CREATE DATABASE ventureverse_test;
```

Set `DATABASE_URL` in `backend/.env`:

```env
DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/ventureverse
TEST_DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/ventureverse_test
```

### Option B: Supabase PostgreSQL (Hosted)

In your Supabase project dashboard (**Project Settings → Database → Connection string**):

- **For Alembic migrations (Direct Connection, port 5432)**:
  ```env
  DATABASE_URL=postgresql+psycopg://postgres:<YOUR_DB_PASSWORD>@db.<YOUR_PROJECT_REF>.supabase.co:5432/postgres?sslmode=require
  ```
- **For Production API traffic (Transaction Pooler, port 6543)**:
  ```env
  DATABASE_URL=postgresql+psycopg://postgres.<YOUR_PROJECT_REF>:<YOUR_DB_PASSWORD>@aws-0-<REGION>.pooler.supabase.com:6543/postgres?sslmode=require
  ```

> **Note:** URLs starting with `postgres://` or `postgresql://` are automatically normalized to `postgresql+psycopg://`. When port `6543` is used, prepared statements are automatically disabled for PgBouncer compatibility. Never point `TEST_DATABASE_URL` at a production Supabase database.

## 4. Alembic Migrations

Run all Alembic commands from the `backend/` directory:

```powershell
# Inspect current head revision
alembic heads

# Preview PostgreSQL DDL without connecting to a database
alembic upgrade head --sql

# Apply all migrations to the configured DATABASE_URL
alembic upgrade head

# Check current database revision
alembic current

# Roll back one revision (use with care)
alembic downgrade -1

# Generate a new migration after editing app/models/*
alembic revision --autogenerate -m "describe your change"
```

## 5. Running the Application

From `backend/`:

```powershell
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Available endpoints (Phase 1):

- `GET /` — Service metadata and endpoint discovery
- `GET /api/v1/health` — Process liveness check (`200 OK` whenever the server is running)
- `GET /api/v1/ready` — Readiness check (`200 OK` only when PostgreSQL `SELECT 1` succeeds; `503 Service Unavailable` otherwise)
- `GET /docs` — Swagger UI OpenAPI documentation
- `GET /redoc` — ReDoc OpenAPI documentation

## 6. Running Automated Tests

From `backend/`:

```powershell
# Run the full unit, API, model, and migration test suite
pytest -vv -o faulthandler_timeout=60
```

To also run the optional live PostgreSQL integration test against a local test database:

```powershell
$env:TEST_DATABASE_URL="postgresql+psycopg://postgres:postgres@localhost:5432/ventureverse_test"
pytest -vv -o faulthandler_timeout=60
```

## 7. Architecture & Design Docs

- [Backend Architecture](../docs/BACKEND_ARCHITECTURE.md)
- [Database Design](../docs/DATABASE_DESIGN.md)
- [Database Relationships & ERD](../docs/DATABASE_RELATIONSHIPS.md)
- [Phase 1 Report](../docs/PHASE_1_REPORT.md)
