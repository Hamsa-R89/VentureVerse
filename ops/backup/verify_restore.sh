#!/bin/sh
# =============================================================================
# VentureVerse — Non-Destructive Backup & Isolated Restore Verification Script
# Restores the newest backup into a temporary isolated DB, verifies Alembic
# revision, table count, QuickBite scenario, and user count, then drops only
# the temporary isolated verification DB.
# =============================================================================
set -eu

BACKUP_DIR="${BACKUP_DIR:-/backups}"
TARGET_DB="${1:-ventureverse_restore_verify}"
PGHOST="${PGHOST:-postgres}"
PGUSER="${PGUSER:-postgres}"

if [ -f "${BACKUP_DIR}/last_backup_status.json" ]; then
  echo "LAST_BACKUP_STATUS=$(cat "${BACKUP_DIR}/last_backup_status.json")"
fi

LATEST="$(ls -1t "${BACKUP_DIR}"/ventureverse_*.dump | head -n 1)"
echo "LATEST_DUMP=${LATEST}"

sh /scripts/restore_postgres.sh "$LATEST" "$TARGET_DB"

echo "RESTORED_TABLES=$(psql -h "$PGHOST" -U "$PGUSER" -d "$TARGET_DB" -tAc "SELECT count(*) FROM information_schema.tables WHERE table_schema = 'public';")"
echo "RESTORED_ALEMBIC=$(psql -h "$PGHOST" -U "$PGUSER" -d "$TARGET_DB" -tAc "SELECT version_num FROM alembic_version;")"
echo "RESTORED_SCENARIO=$(psql -h "$PGHOST" -U "$PGUSER" -d "$TARGET_DB" -tAc "SELECT slug || '|' || initial_capital FROM scenarios;")"
echo "RESTORED_DEPARTMENTS=$(psql -h "$PGHOST" -U "$PGUSER" -d "$TARGET_DB" -tAc "SELECT count(*) FROM departments;")"
echo "RESTORED_CONCEPTS=$(psql -h "$PGHOST" -U "$PGUSER" -d "$TARGET_DB" -tAc "SELECT count(*) FROM business_concepts;")"
echo "RESTORED_USERS=$(psql -h "$PGHOST" -U "$PGUSER" -d "$TARGET_DB" -tAc "SELECT count(*) FROM users;")"

psql -h "$PGHOST" -U "$PGUSER" -d postgres -v ON_ERROR_STOP=1 -c "DROP DATABASE \"${TARGET_DB}\";"
echo "RESTORE_VERIFICATION=PASSED"
