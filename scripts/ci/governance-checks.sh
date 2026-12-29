#!/usr/bin/env bash
# Run governance-focused tests.

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "${ROOT_DIR}"

echo "[ci] running governance tests"
python -m pytest tests/governance -v
echo "[ci] governance tests passed"
