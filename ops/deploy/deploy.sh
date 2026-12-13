#!/usr/bin/env sh
# =============================================================================
# VentureVerse — Reproducible Production Deployment & Smoke-Test Script
# =============================================================================
set -eu

COMPOSE_FILES="-f docker-compose.yml -f docker-compose.prod.yml"
HEALTH_URL="${SMOKE_TEST_URL:-https://${DOMAIN:-localhost}}"

echo "[deploy] 1. Validating Docker Compose production configuration..."
docker compose $COMPOSE_FILES config -q

echo "[deploy] 2. Creating pre-deployment PostgreSQL backup (if postgres is running)..."
if docker ps --format '{{.Names}}' | grep -q '^ventureverse-backup$'; then
  docker compose $COMPOSE_FILES exec -T backup sh /scripts/backup_postgres.sh
fi

echo "[deploy] 3. Building production images..."
docker compose $COMPOSE_FILES build

echo "[deploy] 4. Running one-shot Alembic migrations (forward-only, safe)..."
docker compose $COMPOSE_FILES up -d postgres redis
docker compose $COMPOSE_FILES run --rm migrate

echo "[deploy] 5. Rolling application services up..."
docker compose $COMPOSE_FILES up -d

echo "[deploy] 6. Verifying container health and smoke endpoints..."
docker compose $COMPOSE_FILES ps
curl -fsS "${HEALTH_URL}/api/v1/health" >/dev/null
curl -fsS "${HEALTH_URL}/api/v1/ready" >/dev/null
echo "[deploy] Deployment and smoke verification PASSED."
