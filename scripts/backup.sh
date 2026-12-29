#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${ROOT_DIR}"

TIMESTAMP="$(date +%Y%m%d_%H%M%S)"
BACKUP_DIR="${BACKUP_DIR:-${ROOT_DIR}/backups}"
TARGET="${BACKUP_DIR}/aria_backup_${TIMESTAMP}"

mkdir -p "${TARGET}"

echo "[aria] creating backup at ${TARGET}"

if [[ -d data ]]; then
  # Never backup runtime secrets.
  rsync -a --exclude 'security/secrets.json' --exclude 'security/' data/ "${TARGET}/data/"
fi

if [[ -d logs ]]; then
  rsync -a logs/ "${TARGET}/logs/"
fi

if [[ -d config ]]; then
  rsync -a config/ "${TARGET}/config/"
fi

if [[ -f .env.example ]]; then
  cp .env.example "${TARGET}/.env.example"
fi

tar -czf "${TARGET}.tar.gz" -C "${BACKUP_DIR}" "aria_backup_${TIMESTAMP}"
rm -rf "${TARGET}"

echo "[aria] backup written to ${TARGET}.tar.gz"
