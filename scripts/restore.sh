#!/usr/bin/env bash
# Restaure une sauvegarde PostgreSQL.
# Usage : ./scripts/restore.sh backups/db_2026-01-01_0200.sql.gz
set -euo pipefail

cd "$(dirname "$0")/.."

set -a
# shellcheck disable=SC1091
source .env
set +a

FILE="${1:-}"
if [[ -z "${FILE}" || ! -f "${FILE}" ]]; then
  echo "Usage : $0 backups/db_AAAA-MM-JJ_HHMM.sql.gz" >&2
  exit 1
fi

echo "[restore] restauration de ${FILE}"
gunzip -c "${FILE}" | docker compose exec -T db psql -U "${POSTGRES_USER}" -d "${POSTGRES_DB}"

echo "[restore] terminé"
