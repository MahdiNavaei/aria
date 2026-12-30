#!/usr/bin/env python3
"""Phase 6 learning artifacts governance/security gate orchestrator."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

from aria.config import get_settings
from aria.core.hand.remote_runner import validate_remote_runner_policy
from aria.core.learning_artifacts.governance import protected_learning_environment
from aria.core.learning_artifacts.promotion import LearningPromotionService
from aria.core.learning_artifacts.sandbox_probe import run_sandbox_enforcement_probe
from aria.core.learning_artifacts.signing import signing_uri_denial


def _run(cmd: list[str], repo_root: Path) -> dict[str, Any]:
    proc = subprocess.run(cmd, cwd=repo_root, capture_output=True, text=True, check=False)
    payload: dict[str, Any] = {}
    stdout = proc.stdout.strip()
    if stdout.startswith("{"):
        try:
            payload = json.loads(stdout)
        except json.JSONDecodeError:
            payload = {}
    return {
        "command": " ".join(cmd),
        "returncode": proc.returncode,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
        "payload": payload,
        "pass": proc.returncode == 0 and bool(payload.get("pass", proc.returncode == 0)),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Check phase6 learning gates")
    parser.add_argument("--repo-root", default=".")
    parser.add_argument("--allow-missing-signing-config", action="store_true")
    args = parser.parse_args()

    repo_root = Path(args.repo_root).resolve()
    py = sys.executable
    checks: list[dict[str, Any]] = []
    failures: list[str] = []

    def _parse_bool(value: str) -> bool:
        return str(value or "").strip().lower() in {"1", "true", "yes", "on"}

    script_checks = [
        ("auto_apply_defaults", [py, "scripts/ci/check_learning_auto_apply_defaults.py", "--repo-root", "."]),
        ("retention_policy", [py, "scripts/ci/check_learning_retention_policy.py", "--repo-root", "."]),
        ("promotion_contracts", [py, "scripts/ci/check_learning_promotion_contracts.py", "--repo-root", "."]),
        ("phase5_security_base", [py, "scripts/ci/check_phase5_tooling_gates.py", "--repo-root", ".", "--allow-missing-signing-config"]),
    ]
    for name, cmd in script_checks:
        result = _run(cmd, repo_root)
        checks.append({"name": name, **result})
        if not result["pass"]:
            failures.append(name)

    service = LearningPromotionService()
    sandbox_guard = service.validate_sandbox_runtime()
    sandbox_pass = bool(sandbox_guard.allowed)
    checks.append(
        {
            "name": "sandbox_runtime_validation",
            "pass": sandbox_pass,
            "payload": {
                "pass": sandbox_pass,
                "reason_code": sandbox_guard.reason_code,
                "details": sandbox_guard.details,
            },
        },
    )
    if not sandbox_pass:
        failures.append("sandbox_runtime_validation")

    retention_ok = True
    retention_error = ""
    try:
        _ = service.load_retention_policy()
    except Exception as exc:  # noqa: BLE001
        retention_ok = False
        retention_error = str(exc)
    checks.append(
        {
            "name": "retention_policy_runtime_load",
            "pass": retention_ok,
            "payload": {"pass": retention_ok, "error": retention_error},
        },
    )
    if not retention_ok:
        failures.append("retention_policy_runtime_load")

    current_settings = get_settings()
    settings = current_settings.learning_artifacts
    protected = protected_learning_environment(current_settings.env)
    signing_required = protected or bool(settings.signing.enabled and settings.signing.required_in_production)
    key_ref = settings.signing.signing_key_ref_env
    secret_ref = settings.signing.signing_secret_env
    key_present = bool(__import__("os").environ.get(key_ref, "").strip())
    secret_present = bool(__import__("os").environ.get(secret_ref, "").strip())
    waiver = bool(args.allow_missing_signing_config) and not protected
    uri_valid = signing_uri_denial(settings.signing, os.getenv(settings.signing.signing_key_uri_env, "").strip()) is None
    signing_pass = uri_valid and (not protected or bool(settings.signing.enabled and settings.signing.required_in_production))
    if signing_required and not (key_present and secret_present):
        signing_pass = signing_pass and waiver
    checks.append(
        {
            "name": "learning_signing_config",
            "pass": signing_pass,
            "payload": {
                "required": signing_required,
                "key_ref_env": key_ref,
                "secret_env": secret_ref,
                "key_present": key_present,
                "secret_present": secret_present,
                "protected_environment": protected,
                "uri_valid": uri_valid,
                "waived": waiver,
            },
        },
    )
    if not signing_pass:
        failures.append("learning_signing_config")

    remote_policy = validate_remote_runner_policy()
    checks.append(
        {
            "name": "remote_runner_policy",
            "pass": bool(remote_policy.allowed),
            "payload": {
                "pass": bool(remote_policy.allowed),
                "reason_code": remote_policy.reason_code,
                "details": remote_policy.details,
            },
        },
    )
    if not remote_policy.allowed:
        failures.append("remote_runner_policy")

    sandbox_probe = run_sandbox_enforcement_probe()
    checks.append(
        {
            "name": "sandbox_enforcement_probe",
            "pass": bool(sandbox_probe.passed),
            "payload": {
                "pass": bool(sandbox_probe.passed),
                "reason_code": sandbox_probe.reason_code,
                "details": sandbox_probe.details,
            },
        },
    )
    if not sandbox_probe.passed:
        failures.append("sandbox_enforcement_probe")

    break_glass_cfg = settings.break_glass
    break_glass_enabled = _parse_bool(__import__("os").environ.get(break_glass_cfg.enabled_flag_env, ""))
    break_glass_drill = _parse_bool(__import__("os").environ.get(break_glass_cfg.ci_drill_flag_env, ""))
    break_glass_audit_exists = False
    break_glass_manifest_exists = False
    break_glass_audit_path = Path(break_glass_cfg.audit_log_path)
    break_glass_manifest_path = Path(break_glass_cfg.evidence_manifest_path)
    if break_glass_audit_path.exists():
        break_glass_audit_exists = bool(break_glass_audit_path.read_text(encoding="utf-8").strip())
    if break_glass_manifest_path.exists():
        break_glass_manifest_exists = bool(break_glass_manifest_path.read_text(encoding="utf-8").strip())
    break_glass_pass = True
    break_glass_reason = "break_glass_not_enabled"
    if break_glass_enabled:
        break_glass_reason = "break_glass_enabled_with_audit"
        if _parse_bool(__import__("os").environ.get("CI", "")) and not break_glass_drill:
            break_glass_pass = False
            break_glass_reason = "break_glass_enabled_in_ci_without_drill_flag"
        elif not break_glass_audit_exists:
            break_glass_pass = False
            break_glass_reason = "break_glass_enabled_without_audit_evidence"
        elif not break_glass_manifest_exists:
            break_glass_pass = False
            break_glass_reason = "break_glass_enabled_without_manifest_evidence"
    checks.append(
        {
            "name": "break_glass_audit_trail",
            "pass": break_glass_pass,
            "payload": {
                "pass": break_glass_pass,
                "reason_code": break_glass_reason,
                "enabled": break_glass_enabled,
                "drill": break_glass_drill,
                "audit_log_path": str(break_glass_audit_path),
                "audit_exists": break_glass_audit_exists,
                "manifest_path": str(break_glass_manifest_path),
                "manifest_exists": break_glass_manifest_exists,
            },
        },
    )
    if not break_glass_pass:
        failures.append("break_glass_audit_trail")

    final = {"pass": len(failures) == 0, "failed_checks": failures, "checks": checks}
    print(json.dumps(final, ensure_ascii=False, indent=2))
    return 0 if final["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
