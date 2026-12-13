#!/bin/sh
# =============================================================================
# VentureVerse — Lightweight Scheduled PostgreSQL Backup Loop
# Runs backup_postgres.sh on a configurable interval without extra orchestration.
# =============================================================================
set -eu

INTERVAL="${BACKUP_INTERVAL_SECONDS:-86400}"
echo "[backup-scheduler] Initialized (interval=${INTERVAL}s, retention=${BACKUP_RETENTION_DAYS:-7}d)"

while true; do
  sh /scripts/backup_postgres.sh || echo "[backup-scheduler] WARNING: Scheduled backup failed; will retry next cycle." >&2
  sleep "$INTERVAL"
done
