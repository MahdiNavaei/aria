#!/usr/bin/env bash
# Prevent committing hard-coded trace identifiers in application code.

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "${ROOT_DIR}"

python scripts/ci/check_trace_ids.py "$@"
