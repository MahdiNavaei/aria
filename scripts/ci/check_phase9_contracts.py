#!/usr/bin/env python3
"""Phase9 UI/API contract gate."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import yaml


REQUIRED_FILES = [
    "contracts/ui_api/openapi.phase9.yaml",
    "contracts/ui_api/golden_path_consumer_contract.json",
    "docs/engineering/ui_api_contract_testing.md",
]

REQUIRED_PATHS = {
    "/api/tasks/": {"post"},
    "/api/tasks/{task_id}": {"get"},
    "/api/tasks/{task_id}/share": {"get"},
    "/api/integrations/states": {"get"},
}


def _read_json(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        msg = f"Expected object in {path}"
        raise ValueError(msg)
    return payload


def main() -> int:
    parser = argparse.ArgumentParser(description="Check Phase9 UI/API contracts")
    parser.add_argument("--repo-root", default=".")
    parser.add_argument("--out", default="evidence/phase9/contracts_gate_result.json")
    args = parser.parse_args()

    repo_root = Path(args.repo_root).resolve()
    errors: list[str] = []
    checks: list[dict[str, Any]] = []

    missing = [path for path in REQUIRED_FILES if not (repo_root / path).exists()]
    checks.append({"name": "required_files", "pass": len(missing) == 0, "missing": missing})
    if missing:
        errors.extend(f"missing_required_file:{item}" for item in missing)

    openapi_path = repo_root / "contracts/ui_api/openapi.phase9.yaml"
    contract_path = repo_root / "contracts/ui_api/golden_path_consumer_contract.json"
    tasks_route_path = repo_root / "src/aria/api/routes/tasks.py"
    integrations_route_path = repo_root / "src/aria/api/routes/integrations.py"

    if openapi_path.exists():
        try:
            openapi = yaml.safe_load(openapi_path.read_text(encoding="utf-8")) or {}
        except yaml.YAMLError as exc:
            openapi = {}
            errors.append(f"openapi_yaml_invalid:{exc}")
        paths = openapi.get("paths", {}) if isinstance(openapi, dict) else {}
        if not isinstance(paths, dict):
            paths = {}
        for path_name, methods in REQUIRED_PATHS.items():
            defined = paths.get(path_name, {})
            method_names = {
                key.lower()
                for key, value in (defined.items() if isinstance(defined, dict) else [])
                if isinstance(value, dict)
            }
            has_methods = methods.issubset(method_names)
            checks.append(
                {
                    "name": f"openapi_path:{path_name}",
                    "pass": has_methods,
                    "expected_methods": sorted(methods),
                    "actual_methods": sorted(method_names),
                },
            )
            if not has_methods:
                errors.append(f"openapi_missing_path_or_methods:{path_name}")

    if contract_path.exists():
        payload = _read_json(contract_path)
        required_endpoints = payload.get("required_endpoints")
        valid = isinstance(required_endpoints, list) and len(required_endpoints) >= len(REQUIRED_PATHS)
        checks.append({"name": "consumer_contract_required_endpoints", "pass": valid})
        if not valid:
            errors.append("consumer_contract_required_endpoints_invalid")

    if tasks_route_path.exists():
        text = tasks_route_path.read_text(encoding="utf-8")
        required_tokens = ["/{task_id}/share", "golden_path_journey_id"]
        missing_tokens = [token for token in required_tokens if token not in text]
        checks.append(
            {"name": "tasks_route_contract_tokens", "pass": len(missing_tokens) == 0, "missing_tokens": missing_tokens},
        )
        if missing_tokens:
            errors.extend(f"tasks_route_missing_token:{token}" for token in missing_tokens)

    if integrations_route_path.exists():
        text = integrations_route_path.read_text(encoding="utf-8")
        required_tokens = ["/integrations/states", "IntegrationStateRecord"]
        missing_tokens = [token for token in required_tokens if token not in text]
        checks.append(
            {
                "name": "integrations_route_contract_tokens",
                "pass": len(missing_tokens) == 0,
                "missing_tokens": missing_tokens,
            },
        )
        if missing_tokens:
            errors.extend(f"integrations_route_missing_token:{token}" for token in missing_tokens)

    final = {"pass": len(errors) == 0, "errors": errors, "checks": checks}
    print(json.dumps(final, ensure_ascii=False, indent=2))
    out_path = (repo_root / args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(final, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0 if final["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
