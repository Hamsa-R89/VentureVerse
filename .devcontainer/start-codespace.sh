#!/usr/bin/env bash
# =============================================================================
# VentureVerse — GitHub Codespaces Bootstrap & Startup Script
# Safely generates ephemeral dev-only credentials (never committed to Git),
# preserves existing data/volumes on restart, starts the 5 core services,
# runs Alembic migrations, and verifies readiness.
# =============================================================================
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

echo "[VentureVerse Codespaces] Waiting for Docker daemon..."
for i in $(seq 1 30); do
  if docker info >/dev/null 2>&1; then
    break
  fi
  sleep 2
done

if ! docker info >/dev/null 2>&1; then
  echo "[VentureVerse Codespaces] ERROR: Docker daemon is not available." >&2
  exit 1
fi

# Generate safe random hex helper (dev-only, ephemeral to this Codespace)
gen_secret() {
  python3 -c "import secrets; print(secrets.token_hex(32))" 2>/dev/null || openssl rand -hex 32
}

# 1. Bootstrap root .env for Docker Compose DB/Redis passwords (only if missing)
if [ ! -f ".env" ]; then
  PG_PASS="$(gen_secret | cut -c1-24)"
  RD_PASS="$(gen_secret | cut -c1-24)"
  cat > .env <<EOF
# Ephemeral GitHub Codespaces dev-only credentials (gitignored, never commit)
POSTGRES_DB=ventureverse
POSTGRES_USER=postgres
POSTGRES_PASSWORD=${PG_PASS}
REDIS_PASSWORD=${RD_PASS}
FRONTEND_HOST_PORT=8080
EOF
  chmod 600 .env
  echo "[VentureVerse Codespaces] Generated ephemeral development .env."
fi

# 2. Bootstrap backend/.env from backend/.env.example (only if missing)
if [ ! -f "backend/.env" ]; then
  cp backend/.env.example backend/.env
  JWT_SECRET="$(gen_secret)"
  sed -i "s|^JWT_SECRET_KEY=.*|JWT_SECRET_KEY=${JWT_SECRET}|" backend/.env
  sed -i "s|^RATE_LIMIT_BACKEND=.*|RATE_LIMIT_BACKEND=redis|" backend/.env
  chmod 600 backend/.env
  echo "[VentureVerse Codespaces] Initialized backend/.env with random dev JWT_SECRET_KEY."
fi

# 3. Inject optional GitHub Codespaces User Secret GEMINI_API_KEY without printing it
if [ -n "${GEMINI_API_KEY:-}" ]; then
  if grep -q "^GEMINI_API_KEY=" backend/.env; then
    sed -i "s|^GEMINI_API_KEY=.*|GEMINI_API_KEY=${GEMINI_API_KEY}|" backend/.env
  else
    printf '\nGEMINI_API_KEY=%s\n' "${GEMINI_API_KEY}" >> backend/.env
  fi
  echo "[VentureVerse Codespaces] Configured GEMINI_API_KEY from Codespaces secret."
else
  echo "[VentureVerse Codespaces] GEMINI_API_KEY not set — deterministic simulation works fully; add a Codespaces secret to enable live Gemini AI."
fi

# 4. Bootstrap frontend/.env (non-secret only)
if [ ! -f "frontend/.env" ]; then
  cp frontend/.env.example frontend/.env
fi

# 5. Compute Codespaces HTTPS origin for CORS & Secure cookies
if [ -n "${CODESPACE_NAME:-}" ]; then
  PORT_DOMAIN="${GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN:-app.github.dev}"
  APP_URL="https://${CODESPACE_NAME}-8080.${PORT_DOMAIN}"
  export CORS_ORIGINS="${APP_URL},http://localhost:8080,http://127.0.0.1:8080"
  export AUTH_COOKIE_SECURE="true"
else
  APP_URL="http://localhost:8080"
  export CORS_ORIGINS="http://localhost:8080,http://127.0.0.1:8080"
  export AUTH_COOKIE_SECURE="false"
fi

echo "[VentureVerse Codespaces] Starting PostgreSQL 18, Redis 7, Alembic migrate, FastAPI backend, and Nginx frontend..."
docker compose -f docker-compose.yml -f docker-compose.codespaces.yml \
  up -d --build postgres redis migrate backend frontend

echo "[VentureVerse Codespaces] Waiting for backend readiness (/api/v1/ready) and frontend (/nginx-health)..."
READY=0
for i in $(seq 1 40); do
  if curl -fsS http://127.0.0.1:8080/api/v1/ready >/dev/null 2>&1 && \
     curl -fsS http://127.0.0.1:8080/nginx-health >/dev/null 2>&1; then
    READY=1
    break
  fi
  sleep 2
done

if [ "$READY" -ne 1 ]; then
  echo "[VentureVerse Codespaces] WARNING: Services are still starting. Check: docker compose -f docker-compose.yml -f docker-compose.codespaces.yml logs"
  exit 1
fi

echo "================================================================="
echo " VentureVerse is READY in GitHub Codespaces!"
echo " Open App URL : ${APP_URL}"
echo " Health Check : ${APP_URL}/api/v1/health"
echo " Ready Check  : ${APP_URL}/api/v1/ready"
echo "================================================================="
