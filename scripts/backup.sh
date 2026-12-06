#!/usr/bin/env bash
# Sauvegarde PostgreSQL -> archive compressée -> S3 (si configuré)
# Usage : ./scripts/backup.sh
set -euo pipefail

cd "$(dirname "$0")/.."

set -a
# shellcheck disable=SC1091
source .env
set +a

STAMP="$(date +%F_%H%M)"
mkdir -p backups
OUT="backups/db_${STAMP}.sql.gz"

echo "[backup] dump PostgreSQL -> ${OUT}"
docker compose exec -T db pg_dump -U "${POSTGRES_USER}" "${POSTGRES_DB}" | gzip > "${OUT}"

if [[ -n "${S3_BUCKET:-}" ]]; then
  echo "[backup] upload -> s3://${S3_BUCKET}/backups/"
  aws s3 cp "${OUT}" "s3://${S3_BUCKET}/backups/$(basename "${OUT}")"
else
  echo "[backup] S3_BUCKET vide : sauvegarde locale uniquement"
fi

# Rotation : conserve 7 jours de sauvegardes locales
find backups -name 'db_*.sql.gz' -mtime +7 -delete

echo "[backup] terminé"
