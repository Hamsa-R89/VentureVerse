#!/bin/sh
# =============================================================================
# VentureVerse — Isolated PostgreSQL Restore Script (pg_restore)
# Restores a custom-format dump ONLY into an isolated target database.
# =============================================================================
set -eu

if [ "$#" -lt 2 ]; then
  echo "Usage: $0 <backup_dump_file> <isolated_target_db>" >&2
  exit 2
fi

BACKUP_FILE="$1"
TARGET_DB="$2"
PGHOST="${PGHOST:-postgres}"
PGPORT="${PGPORT:-5432}"
PGUSER="${PGUSER:-postgres}"

if [ ! -f "$BACKUP_FILE" ]; then
  echo "[restore] ERROR: Backup file not found: $BACKUP_FILE" >&2
  exit 1
fi

if [ "$TARGET_DB" = "ventureverse" ] && [ "${ALLOW_PRIMARY_RESTORE:-false}" != "true" ]; then
  echo "[restore] REFUSED: Target database is primary 'ventureverse'. Use an isolated database name for restore testing." >&2
  exit 1
fi

echo "[restore] Creating isolated target database '${TARGET_DB}' on ${PGHOST}:${PGPORT}..."
psql --host="$PGHOST" --port="$PGPORT" --username="$PGUSER" --dbname="postgres" -v ON_ERROR_STOP=1 \
  -c "DROP DATABASE IF EXISTS \"${TARGET_DB}\";" \
  -c "CREATE DATABASE \"${TARGET_DB}\";"

echo "[restore] Restoring '${BACKUP_FILE}' into '${TARGET_DB}'..."
pg_restore \
  --host="$PGHOST" \
  --port="$PGPORT" \
  --username="$PGUSER" \
  --dbname="$TARGET_DB" \
  --no-owner \
  --no-privileges \
  --exit-on-error \
  "$BACKUP_FILE"

echo "[restore] Restore completed cleanly into '${TARGET_DB}'."
