#!/usr/bin/env bash
# Static analysis for architectural boundaries.

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "${ROOT_DIR}"

echo "[ci] running static analysis"

echo "[ci] checking UI imports"
python scripts/ci/check-ui-imports.py

echo "[ci] checking UI execution boundaries"
python scripts/ci/check-ui-execution.py

echo "[ci] checking safety bypass patterns"
python scripts/ci/check-safety-bypass.py

echo "[ci] checking selector leakage (core/adapters)"
python scripts/ci/check_selector_leakage.py

echo "[ci] checking domain/product hardcoding (core/adapters)"
python scripts/ci/check_domain_hardcoding.py

echo "[ci] checking scenario integrity"
python scripts/ci/check_scenario_integrity.py

if [[ -d "frontend" && -f "frontend/package.json" ]]; then
  echo "[ci] running frontend static checks"
  pushd frontend >/dev/null
  npm run lint

  if node -e "const p=require('./package.json'); process.exit((p.scripts && p.scripts['type-check']) ? 0 : 1)"; then
    npm run type-check
  elif [[ -f "tsconfig.json" ]]; then
    npx --yes tsc --noEmit
  fi
  popd >/dev/null
fi

echo "[ci] static analysis passed"
