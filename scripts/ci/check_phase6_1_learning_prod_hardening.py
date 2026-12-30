#!/usr/bin/env python3
"""Phase 6.1 production-hardening gate orchestrator for learning lifecycle."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

from aria.config import get_settings
from aria.core.learning_artifacts import ArtifactType
from aria.core.learning_artifacts.backend import build_registry_backend
from aria.core.learning_artifacts.break_glass import evaluate_break_glass
from aria.core.learning_artifacts.governance import protected_learning_environment
from aria.core.learning_artifacts.sandbox_probe import run_sandbox_enforcement_probe
from aria.core.learning_artifacts.signing import resolve_signing_context, signing_uri_denial


def _run(cmd: list[str], repo_root: Path) -> dict[str, Any]:
    proc = subprocess.run(cmd, cwd=repo_root, capture_output=True, text=True, check=False)
    payload: dict[str, Any] = {}
    out = proc.stdout.strip()
    if out.startswith("{"):
        try:
            payload = json.loads(out)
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


def _parse_bool(value: str) -> bool:
    return str(value or "").strip().lower() in {"1", "true", "yes", "on"}


def _check_rollout_attribution(repo_root: Path, events_glob: str) -> tuple[bool, dict[str, Any]]:
    required = {"slice", "trigger_metric", "comparison_window", "contributing_run_ids"}
    missing: list[dict[str, Any]] = []
    scanned = 0
    event_files = sorted(repo_root.glob(events_glob))
    for event_file in event_files:
        for line_no, line in enumerate(event_file.read_text(encoding="utf-8").splitlines(), start=1):
            if not line.strip():
                continue
            scanned += 1
            try:
                payload = json.loads(line)
            except json.JSONDecodeError:
                missing.append({"file": str(event_file), "line": line_no, "reason": "invalid_json"})
                continue
            attribution = payload.get("attribution")
            if not isinstance(attribution, dict):
                missing.append({"file": str(event_file), "line": line_no, "reason": "missing_attribution"})
                continue
            missing_keys = sorted(required - set(attribution.keys()))
            if missing_keys:
                missing.append(
                    {"file": str(event_file), "line": line_no, "reason": "missing_keys", "keys": missing_keys},
                )
    return len(missing) == 0, {
        "events_glob": events_glob,
        "scanned_files": len(event_files),
        "scanned_events": scanned,
        "missing": missing,
    }


def _check_registry_backend_parity() -> tuple[bool, dict[str, Any]]:
    with tempfile.TemporaryDirectory(prefix="phase6_1_registry_") as tmp:
        root = Path(tmp)
        fs_backend = build_registry_backend(mode="filesystem", root_dir=str(root / "fs"))
        mem_backend = build_registry_backend(mode="memory_optimistic", root_dir=str(root / "mem"))
        kwargs = {
            "artifact_type": ArtifactType.POLICY_PATCH,
            "source_run_id": "phase6_1_run",
            "source_step_ids": ["step-1"],
            "created_by": "phase6_1",
            "payload": {"rule_id": "phase6_1", "expected_outcome": "safe", "pass_criteria": "safe"},
        }
        fs_art = fs_backend.create_artifact(**kwargs)
        mem_art = mem_backend.create_artifact(**kwargs)
        ok = fs_art.digest == mem_art.digest
        return ok, {"filesystem_digest": fs_art.digest, "memory_digest": mem_art.digest}


def main() -> int:
    parser = argparse.ArgumentParser(description="Run phase6.1 learning production hardening checks")
    parser.add_argument("--repo-root", default=".")
    parser.add_argument("--rollout-events-glob", default="artifacts/rollouts/*_events.jsonl")
    args = parser.parse_args()

    repo_root = Path(args.repo_root).resolve()
    py = sys.executable
    settings = get_settings()
    checks: list[dict[str, Any]] = []
    failures: list[str] = []
    env_name = str(settings.env or "").strip().lower()

    remote_cfg = settings.tooling_execution.remote_runner
    remote_allowlist_ok = True
    if (
        env_name in {"prod", "production"}
        and remote_cfg.enabled
        and remote_cfg.enforce_allowlist_in_production
        and not remote_cfg.allowed_runner_identities
    ):
        remote_allowlist_ok = False
    checks.append(
        {
            "name": "remote_runner_allowlist_prod_guard",
            "pass": remote_allowlist_ok,
            "payload": {
                "env": env_name,
                "enabled": remote_cfg.enabled,
                "enforce_allowlist_in_production": remote_cfg.enforce_allowlist_in_production,
                "allowlist_count": len(remote_cfg.allowed_runner_identities),
            },
        },
    )
    if not remote_allowlist_ok:
        failures.append("remote_runner_allowlist_prod_guard")

    canary_enabled = settings.learning_artifacts.default_apply_mode in {"auto_flagged_rollout"}
    probe = run_sandbox_enforcement_probe()
    canary_probe_ok = (not canary_enabled) or probe.passed
    checks.append(
        {
            "name": "canary_requires_sandbox_probe",
            "pass": canary_probe_ok,
            "payload": {
                "canary_enabled": canary_enabled,
                "probe_passed": probe.passed,
                "probe_reason": probe.reason_code,
            },
        },
    )
    if not canary_probe_ok:
        failures.append("canary_requires_sandbox_probe")

    enabled, key_ref, secret = resolve_signing_context()
    env_name = str(settings.env or "").strip().lower()
    protected = protected_learning_environment(settings.env)
    signing_cfg = settings.learning_artifacts.signing
    uri_denial = signing_uri_denial(signing_cfg, os.getenv(signing_cfg.signing_key_uri_env, "").strip())
    signing_ok = uri_denial is None
    if protected:
        signing_ok = signing_ok and bool(
            enabled and signing_cfg.enabled and signing_cfg.required_in_production
            and key_ref and secret and not settings.learning_artifacts.auto_apply_in_production
        )
    checks.append(
        {
            "name": "strict_signing_keyref_guard",
            "pass": signing_ok,
            "payload": {
                "enabled": enabled,
                "protected_environment": protected,
                "required_in_production": bool(signing_cfg.required_in_production),
                "uri_valid": uri_denial is None,
                "key_ref_present": bool(key_ref),
                "secret_present": bool(secret),
            },
        },
    )
    if not signing_ok:
        failures.append("strict_signing_keyref_guard")

    break_glass_cfg = settings.learning_artifacts.break_glass
    break_glass_enabled = _parse_bool(__import__("os").environ.get(break_glass_cfg.enabled_flag_env, ""))
    break_glass_ok = True
    break_glass_payload: dict[str, Any] = {
        "enabled": break_glass_enabled,
        "audit_log_path": break_glass_cfg.audit_log_path,
        "evidence_manifest_path": break_glass_cfg.evidence_manifest_path,
    }
    if break_glass_enabled:
        decision = evaluate_break_glass()
        break_glass_ok = decision.active
        break_glass_payload = {
            "enabled": break_glass_enabled,
            "reason_code": decision.reason_code,
            "details": decision.details,
        }
        if break_glass_ok:
            audit_exists = Path(break_glass_cfg.audit_log_path).exists()
            manifest_exists = Path(break_glass_cfg.evidence_manifest_path).exists()
            break_glass_ok = audit_exists and manifest_exists
            break_glass_payload["audit_exists"] = audit_exists
            break_glass_payload["manifest_exists"] = manifest_exists
    checks.append({"name": "break_glass_audit_guard", "pass": break_glass_ok, "payload": break_glass_payload})
    if not break_glass_ok:
        failures.append("break_glass_audit_guard")

    attr_ok, attr_payload = _check_rollout_attribution(repo_root, args.rollout_events_glob)
    checks.append({"name": "rollout_attribution_completeness", "pass": attr_ok, "payload": attr_payload})
    if not attr_ok:
        failures.append("rollout_attribution_completeness")

    threshold_result = _run(
        [py, "scripts/learning/propose_learning_thresholds.py", "--repo-root", "."],
        repo_root,
    )
    checks.append({"name": "threshold_tuning_job", **threshold_result})
    if not threshold_result["pass"]:
        failures.append("threshold_tuning_job")

    soak_result = _run(
        [py, "scripts/learning/run_phase6_1_soak_canary.py", "--repo-root", "."],
        repo_root,
    )
    checks.append({"name": "nightly_soak_canary_job", **soak_result})
    if not soak_result["pass"]:
        failures.append("nightly_soak_canary_job")

    registry_ok, registry_payload = _check_registry_backend_parity()
    checks.append({"name": "registry_backend_digest_parity", "pass": registry_ok, "payload": registry_payload})
    if not registry_ok:
        failures.append("registry_backend_digest_parity")

    pii_scan = _run(
        [py, "scripts/ci/check_no_raw_pii_secrets.py", "--repo-root", "."],
        repo_root,
    )
    checks.append({"name": "no_raw_pii_secrets_guard", **pii_scan})
    if not pii_scan["pass"]:
        failures.append("no_raw_pii_secrets_guard")

    final = {"pass": len(failures) == 0, "failed_checks": failures, "checks": checks}
    print(json.dumps(final, ensure_ascii=False, indent=2))
    return 0 if final["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
