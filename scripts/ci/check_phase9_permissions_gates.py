#!/usr/bin/env python3
"""Phase9 permissions UX and scope-governance gate."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


REQUIRED_FILES = [
    "Docs/product/permissions_ux.md",
    "Docs/product/integration_states.md",
    "contracts/ui_api/permissions_scope_map.json",
    "src/aria/api/routes/integrations.py",
]


def _read_json(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        msg = f"Expected object in {path}"
        raise ValueError(msg)
    return payload


def main() -> int:
    parser = argparse.ArgumentParser(description="Check Phase9 permissions UX readiness")
    parser.add_argument("--repo-root", default=".")
    parser.add_argument("--out", default="evidence/phase9/permissions_gate_result.json")
    args = parser.parse_args()

    repo_root = Path(args.repo_root).resolve()
    errors: list[str] = []
    checks: list[dict[str, Any]] = []

    missing = [path for path in REQUIRED_FILES if not (repo_root / path).exists()]
    checks.append({"name": "required_files", "pass": len(missing) == 0, "missing": missing})
    if missing:
        errors.extend(f"missing_required_file:{item}" for item in missing)

    permissions_doc = (repo_root / "Docs/product/permissions_ux.md")
    integration_doc = (repo_root / "Docs/product/integration_states.md")
    route_path = (repo_root / "src/aria/api/routes/integrations.py")
    scope_map_path = (repo_root / "contracts/ui_api/permissions_scope_map.json")

    if permissions_doc.exists():
        text = permissions_doc.read_text(encoding="utf-8")
        required_tokens = [
            "Least privilege",
            "Incremental scopes",
            "Why we need this permission",
            "Reauth",
            "Revoke",
            "no-store",
        ]
        missing_tokens = [token for token in required_tokens if token not in text]
        checks.append(
            {
                "name": "permissions_doc_tokens",
                "pass": len(missing_tokens) == 0,
                "missing_tokens": missing_tokens,
            },
        )
        if missing_tokens:
            errors.extend(f"permissions_doc_missing_token:{token}" for token in missing_tokens)

    if integration_doc.exists():
        text = integration_doc.read_text(encoding="utf-8")
        required_states = ["connected", "limited", "expired", "revoked", "error"]
        missing_states = [state for state in required_states if f"`{state}`" not in text and state not in text]
        checks.append(
            {
                "name": "integration_states_tokens",
                "pass": len(missing_states) == 0,
                "missing_states": missing_states,
            },
        )
        if missing_states:
            errors.extend(f"integration_states_missing:{state}" for state in missing_states)

    if scope_map_path.exists():
        scope_map = _read_json(scope_map_path)
        integrations = scope_map.get("integrations")
        has_integrations = isinstance(integrations, dict) and len(integrations) > 0
        checks.append({"name": "scope_map_integrations", "pass": has_integrations})
        if not has_integrations:
            errors.append("scope_map_missing_integrations")
        else:
            for integration_id, payload in integrations.items():
                if not isinstance(payload, dict):
                    errors.append(f"scope_map_invalid_payload:{integration_id}")
                    continue
                base_scopes = payload.get("base_scopes")
                has_base = isinstance(base_scopes, list) and len(base_scopes) > 0
                checks.append(
                    {
                        "name": f"scope_map_base_scopes:{integration_id}",
                        "pass": has_base,
                        "base_scopes": base_scopes,
                    },
                )
                if not has_base:
                    errors.append(f"scope_map_missing_base_scopes:{integration_id}")

    if route_path.exists():
        route_text = route_path.read_text(encoding="utf-8")
        required_route_tokens = [
            "/integrations/states",
            "/integrations/{integration_id}/connect",
            "/integrations/{integration_id}/reauth",
            "/integrations/{integration_id}/revoke",
            "Cache-Control",
            "integration.permission_revoked",
        ]
        missing_route_tokens = [token for token in required_route_tokens if token not in route_text]
        checks.append(
            {
                "name": "integration_route_tokens",
                "pass": len(missing_route_tokens) == 0,
                "missing_tokens": missing_route_tokens,
            },
        )
        if missing_route_tokens:
            errors.extend(f"integration_route_missing_token:{token}" for token in missing_route_tokens)

    final = {"pass": len(errors) == 0, "errors": errors, "checks": checks}
    print(json.dumps(final, ensure_ascii=False, indent=2))
    out_path = (repo_root / args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(final, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0 if final["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
