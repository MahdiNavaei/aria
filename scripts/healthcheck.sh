#!/usr/bin/env bash
set -euo pipefail

API_URL="${API_URL:-http://localhost:8000}"

echo "[aria] healthcheck: ${API_URL}"

if curl -sf "${API_URL}/health/" >/dev/null; then
  echo "[ok] api /health"
else
  echo "[fail] api /health"
  exit 1
fi

if curl -sf "${API_URL}/health/ready" >/dev/null; then
  echo "[ok] api /health/ready"
else
  echo "[fail] api /health/ready"
  exit 1
fi

if curl -sf "${API_URL}/metrics" >/dev/null; then
  echo "[ok] api /metrics"
else
  echo "[fail] api /metrics"
  exit 1
fi

if command -v redis-cli >/dev/null 2>&1; then
  if redis-cli ping >/dev/null 2>&1; then
    echo "[ok] redis"
  else
    echo "[warn] redis-cli available but ping failed"
  fi
else
  echo "[warn] redis-cli not found; skipping redis ping"
fi

echo "[aria] healthcheck passed"
