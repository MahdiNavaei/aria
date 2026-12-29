#!/usr/bin/env python3
"""Validate Phase10 internal tools: permission simulator, perf lab, health badge."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


from aria.api.main import app
from internal_test_auth import authenticated_local_client
from aria.core.config import get_feature_flag_manager


def _set_flag(name: str, enabled: bool) -> None:
    get_feature_flag_manager().set_flag(name, enabled=enabled, rollout_percent=100)


def _write(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate phase10 internal dev tools")
    parser.add_argument("--repo-root", default=".")
    parser.add_argument("--out-dir", default="evidence/phase10")
    args = parser.parse_args()

    repo_root = Path(args.repo_root).resolve()
    out_dir = (repo_root / args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    checks: list[dict[str, Any]] = []
    errors: list[str] = []

    for flag in (
        "PHASE10_PERMISSION_SIMULATOR_ENABLED",
        "PHASE10_PERF_LAB_ENABLED",
        "PHASE10_GOLDEN_PATH_HEALTH_BADGE_ENABLED",
    ):
        _set_flag(flag, True)

    with authenticated_local_client(app, admin=True) as client:
        perm_resp = client.post(
            "/api/integrations/mcp/simulate-state",
            json={
                "state": "revoked",
                "reason_code": "phase10_simulated_revoked",
                "missing_scopes": ["mcp:read"],
                "granted_scopes": [],
                "reauth_required": True,
            },
        )
        perm_body = perm_resp.json() if perm_resp.content else {}
        perm_pass = perm_resp.status_code == 200 and perm_body.get("state") == "revoked"
        checks.append({"name": "permission_simulator", "pass": perm_pass, "status": perm_resp.status_code, "body": perm_body})
        if not perm_pass:
            errors.append("permission_simulator_failed")

        perf_resp = client.get("/api/dev/perf-lab/run-detail", params={"events": 2000, "include_deferred": False})
        perf_body = perf_resp.json() if perf_resp.content else {}
        perf_pass = perf_resp.status_code == 200 and "essential" in perf_body and "deferred" not in perf_body
        checks.append({"name": "perf_lab", "pass": perf_pass, "status": perf_resp.status_code})
        if not perf_pass:
            errors.append("perf_lab_failed")

        badge_resp = client.get("/api/dev/golden-path-health")
        badge_body = badge_resp.json() if badge_resp.content else {}
        badge_pass = badge_resp.status_code == 200 and badge_body.get("status") in {"green", "degraded"}
        checks.append({"name": "golden_path_health_badge", "pass": badge_pass, "status": badge_resp.status_code, "body": badge_body})
        if not badge_pass:
            errors.append("golden_path_health_badge_failed")

    _write(out_dir / "D9_permission_simulator_e2e.log", checks[0])
    _write(
        out_dir / "D9_perf_lab_metrics.json",
        {
            "pass": checks[1]["pass"],
            "event_count": 2000,
            "lazy_sections": perf_body.get("lazy_sections", {}),
            "cache": perf_body.get("cache", {}),
            "summary": perf_body.get("essential", {}).get("summary", {}),
        },
    )
    _write(out_dir / "D9_health_badge_snapshot.json", checks[2]["body"] if checks[2]["pass"] else {"error": "badge_failed"})

    result = {"pass": len(errors) == 0, "errors": errors, "checks": checks}
    _write(out_dir / "D9_internal_tools_validation.json", result)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
