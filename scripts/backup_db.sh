#!/usr/bin/env bash
set -euo pipefail

BACKUP_DIR="${BACKUP_DIR:-./backups}"
TIMESTAMP="$(date -u +%Y%m%dT%H%M%SZ)"
TARGET_FILE="${BACKUP_DIR}/pricepilot_${TIMESTAMP}.sql.gz"

mkdir -p "${BACKUP_DIR}"

: "${POSTGRES_HOST:=localhost}"
: "${POSTGRES_PORT:=5432}"
: "${POSTGRES_DB:=pricepilot}"
: "${POSTGRES_USER:=pricepilot}"

echo "Creating compressed PostgreSQL backup at ${TARGET_FILE}..."
pg_dump -h "${POSTGRES_HOST}" -p "${POSTGRES_PORT}" -U "${POSTGRES_USER}" "${POSTGRES_DB}" | gzip > "${TARGET_FILE}"
echo "Backup completed: ${TARGET_FILE}"
