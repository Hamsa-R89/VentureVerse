#!/bin/sh
# =============================================================================
# VentureVerse — PostgreSQL Logical Backup Script (pg_dump custom format)
# Features:
#   - Atomic lockdir preventing concurrent duplicate backups
#   - Compressed custom-format pg_dump + pg_restore --list integrity check
#   - SHA-256 checksum generation
#   - Optional AES-256-CBC encryption when BACKUP_ENCRYPTION_KEY is set
#   - Optional S3-compatible offsite upload when BACKUP_S3_BUCKET is set
#   - Retention cleanup strictly scoped to ventureverse_*.dump* files
# =============================================================================
set -eu

PGHOST="${PGHOST:-postgres}"
PGPORT="${PGPORT:-5432}"
PGUSER="${PGUSER:-postgres}"
PGDATABASE="${PGDATABASE:-ventureverse}"
BACKUP_DIR="${BACKUP_DIR:-/backups}"
BACKUP_RETENTION_DAYS="${BACKUP_RETENTION_DAYS:-7}"

mkdir -p "$BACKUP_DIR"

LOCK_DIR="${BACKUP_DIR}/.ventureverse_backup.lock"
if ! mkdir "$LOCK_DIR" 2>/dev/null; then
  echo "[backup] Another backup job is already running (lock: $LOCK_DIR). Exiting." >&2
  exit 1
fi
trap 'rmdir "$LOCK_DIR" 2>/dev/null || true' EXIT INT TERM

TIMESTAMP="$(date -u +%Y%m%d_%H%M%SZ)"
BACKUP_FILE="${BACKUP_DIR}/ventureverse_${TIMESTAMP}.dump"
TMP_FILE="${BACKUP_FILE}.tmp"
STATUS_FILE="${BACKUP_DIR}/last_backup_status.json"

echo "[backup] Starting pg_dump of '${PGDATABASE}' on ${PGHOST}:${PGPORT}"

if pg_dump \
  --host="$PGHOST" \
  --port="$PGPORT" \
  --username="$PGUSER" \
  --dbname="$PGDATABASE" \
  --format=custom \
  --compress=6 \
  --no-owner \
  --no-privileges \
  --file="$TMP_FILE" && pg_restore --list "$TMP_FILE" >/dev/null; then
  mv "$TMP_FILE" "$BACKUP_FILE"
  FINAL_FILE="$BACKUP_FILE"
  ENCRYPTED="false"

  # Optional symmetric AES-256 encryption for offsite storage
  if [ -n "${BACKUP_ENCRYPTION_KEY:-}" ]; then
    if command -v openssl >/dev/null 2>&1; then
      ENC_FILE="${BACKUP_FILE}.enc"
      openssl enc -aes-256-cbc -pbkdf2 -salt -in "$BACKUP_FILE" -out "$ENC_FILE" -pass env:BACKUP_ENCRYPTION_KEY
      FINAL_FILE="$ENC_FILE"
      ENCRYPTED="true"
      echo "[backup] Encrypted backup artifact created: $(basename "$ENC_FILE")"
    else
      echo "[backup] WARNING: BACKUP_ENCRYPTION_KEY set but openssl not installed; keeping unencrypted local dump." >&2
    fi
  fi

  SHA256="$(sha256sum "$FINAL_FILE" | awk '{print $1}')"
  echo "${SHA256}  $(basename "$FINAL_FILE")" > "${FINAL_FILE}.sha256"
  SIZE_BYTES="$(wc -c < "$FINAL_FILE" | tr -d ' ')"

  OFFSITE_STATUS="unconfigured"
  if [ -n "${BACKUP_S3_BUCKET:-}" ]; then
    if command -v aws >/dev/null 2>&1; then
      S3_DEST="s3://${BACKUP_S3_BUCKET}/ventureverse/$(basename "$FINAL_FILE")"
      if [ -n "${BACKUP_S3_ENDPOINT:-}" ]; then
        aws --endpoint-url "$BACKUP_S3_ENDPOINT" s3 cp "$FINAL_FILE" "$S3_DEST" --only-show-errors && \
        aws --endpoint-url "$BACKUP_S3_ENDPOINT" s3 cp "${FINAL_FILE}.sha256" "${S3_DEST}.sha256" --only-show-errors
      else
        aws s3 cp "$FINAL_FILE" "$S3_DEST" --only-show-errors && \
        aws s3 cp "${FINAL_FILE}.sha256" "${S3_DEST}.sha256" --only-show-errors
      fi
      OFFSITE_STATUS="uploaded"
      echo "[backup] Offsite S3 upload succeeded."
    else
      OFFSITE_STATUS="aws_cli_missing"
      echo "[backup] WARNING: BACKUP_S3_BUCKET configured but aws CLI not available in container." >&2
    fi
  fi

  cat > "$STATUS_FILE" <<EOF
{"status":"success","timestamp":"${TIMESTAMP}","database":"${PGDATABASE}","file":"$(basename "$FINAL_FILE")","size_bytes":${SIZE_BYTES},"sha256":"${SHA256}","encrypted":${ENCRYPTED},"offsite":"${OFFSITE_STATUS}"}
EOF
  echo "[backup] Backup verified and complete: $(basename "$FINAL_FILE") (${SIZE_BYTES} bytes, sha256=${SHA256})"
else
  rm -f "$TMP_FILE"
  cat > "$STATUS_FILE" <<EOF
{"status":"failed","timestamp":"${TIMESTAMP}","database":"${PGDATABASE}","file":null,"size_bytes":0,"sha256":null,"encrypted":false,"offsite":"skipped"}
EOF
  echo "[backup] ERROR: pg_dump or integrity verification failed for '${PGDATABASE}'." >&2
  exit 1
fi

# Retention cleanup: strictly scoped to VentureVerse backup artifacts
find "$BACKUP_DIR" -maxdepth 1 -type f \( -name 'ventureverse_*.dump' -o -name 'ventureverse_*.dump.enc' -o -name 'ventureverse_*.sha256' \) -mtime +"$BACKUP_RETENTION_DAYS" -delete
echo "[backup] Retention cleanup complete (retained last ${BACKUP_RETENTION_DAYS} days)."
