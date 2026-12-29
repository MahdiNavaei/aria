#!/usr/bin/env bash
# Detect accidental governance/safety bypass markers in committed code.

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "${ROOT_DIR}"

python scripts/ci/check_forbidden_strings.py
