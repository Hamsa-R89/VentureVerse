# VentureVerse — Vercel Hackathon Deployment

This deployment configuration is isolated on the `deployment/vercel-hackathon` branch. It does not change the existing Docker/Nginx setup on `main`.

## Architecture

Vercel Services deploys the existing Vite frontend and FastAPI backend as two services under one public deployment URL:

- `/` and frontend routes → Vite frontend
- `/api` and `/api/*` → FastAPI backend

The API keeps its existing `/api/v1` route prefix, so the frontend's current `VITE_API_BASE_URL=/api/v1` remains same-origin.

## External services required

Vercel does not provide the PostgreSQL and Redis databases used by this application. Create hosted PostgreSQL and Redis instances and add their connection strings as Vercel environment variables.

Configure these backend variables in Vercel (Production and Preview as appropriate):

- `ENVIRONMENT=production`
- `DEBUG=false`
- `DATABASE_URL` — hosted PostgreSQL connection string (TLS-enabled; use the provider's pooled connection string if recommended).
- `REDIS_URL` — hosted Redis TLS connection string.
- `RATE_LIMIT_BACKEND=redis`
- `JWT_SECRET_KEY` — unique random secret, at least 32 characters.
- `GEMINI_API_KEY` — Gemini API key.
- `DB_POOL_SIZE=1`
- `DB_MAX_OVERFLOW=0`
- `METRICS_ENABLED=false`

Optional settings such as `GEMINI_MODEL`, `SENTRY_DSN`, and token budgets can be configured as needed. Do not put secrets in frontend variables (Vite variables are public).

## Database migration — required before first use

The backend does not automatically run Alembic migrations at serverless startup. Before testing the deployed app, run the repository's Alembic migrations once against the hosted PostgreSQL database from a trusted local environment:

```powershell
cd backend
$env:DATABASE_URL = "YOUR_HOSTED_POSTGRESQL_URL"
python -m alembic upgrade head
```

Use the exact hosted database URL configured in Vercel. Do not commit it or paste it into source files, screenshots, or chat. Verify the migration completes successfully before allowing users to register.

## Important compatibility checks

This is a deployment configuration, not a claim that the app has already been deployed or validated on Vercel. Before using the URL with judges, verify:

1. Vercel Services is available for the account and both services build successfully.
2. `/api/v1/health` returns a healthy response and `/api/v1/ready` confirms PostgreSQL connectivity.
3. Registration, login, refresh-cookie/CSRF flow, logout, and a persisted startup session work.
4. Gemini-backed endpoints work within the function duration limits.
5. Redis-backed rate limiting works and remains available.

The API uses request-scoped database sessions and process-local app state. Serverless instances can be created or recycled independently, so persistent state must remain in PostgreSQL/Redis, not in process memory. Do not use the in-memory rate limiter for the public deployment.

## Rollback

The production Docker deployment and `main` branch remain unchanged. If this Vercel experiment fails, disconnect or delete only the Vercel project; continue using the existing Docker deployment.
