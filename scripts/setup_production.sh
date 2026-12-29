#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${ROOT_DIR}"

echo "[aria] preparing production environment"

for cmd in docker docker-compose python; do
  if ! command -v "${cmd}" >/dev/null 2>&1; then
    echo "[aria] missing dependency: ${cmd}"
    exit 1
  fi
done

mkdir -p data/profiles data/preferences data/history data/outcomes data/artifacts logs

if [[ ! -f ".env" && -f ".env.example" ]]; then
  cp .env.example .env
  echo "[aria] created .env from .env.example"
fi

if [[ ! -f "config/production.yaml" ]]; then
  cp config/development.yaml config/production.yaml
  echo "[aria] created config/production.yaml from development baseline"
fi

echo "[aria] building production images"
docker-compose -f docker-compose.prod.yml build

echo "[aria] starting dependencies"
docker-compose -f docker-compose.prod.yml up -d redpanda redis qdrant

echo "[aria] waiting for dependencies"
sleep 10

echo "[aria] creating kafka topics"
python scripts/init-topics.py || true

echo "[aria] production setup complete"
echo "[aria] start full stack: docker-compose -f docker-compose.prod.yml up -d"
