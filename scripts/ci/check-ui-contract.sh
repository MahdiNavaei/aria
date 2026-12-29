#!/usr/bin/env bash
# Verify UI code respects architecture boundaries.

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "${ROOT_DIR}"

python scripts/ci/check-ui-imports.py "$@"
python scripts/ci/check-ui-execution.py "$@"

echo "[ci] UI contract checks passed"
