from __future__ import annotations

import json
import os
import subprocess
import sys


def _run_gate(
    *,
    env: dict[str, str] | None = None,
    rollout_events_glob: str = "artifacts/rollouts/*_events.jsonl",
) -> tuple[int, dict]:
    proc = subprocess.run(
        [
            sys.executable,
            "scripts/ci/check_phase6_1_learning_prod_hardening.py",
            "--repo-root",
            ".",
            "--rollout-events-glob",
            rollout_events_glob,
        ],
        capture_output=True,
        text=True,
        check=False,
        env=env,
    )
    payload = json.loads(proc.stdout)
    return proc.returncode, payload


def test_phase6_1_learning_hardening_gate_passes_in_default_mode() -> None:
    rc, payload = _run_gate(rollout_events_glob="outputs/master_pipeline_evidence/nonexistent_events_*.jsonl")
    assert rc == 0
    assert payload["pass"] is True


def test_phase6_1_learning_hardening_gate_fails_closed_for_prod_allowlist_gap() -> None:
    env = dict(os.environ)
    env.update(
        {
            "ARIA_ENV": "production",
            "TOOLING_REMOTE_RUNNER_ENABLED": "1",
            "TOOLING_REMOTE_RUNNER_ENFORCE_ALLOWLIST_IN_PRODUCTION": "1",
            "TOOLING_REMOTE_RUNNER_ALLOWED_IDENTITIES": "",
        },
    )
    rc, payload = _run_gate(env=env)
    assert rc == 1
    assert "remote_runner_allowlist_prod_guard" in payload["failed_checks"]


def test_phase6_1_gate_rejects_prod_alias_with_disabled_required_flag():
    env = dict(os.environ)
    env.update({
        "ARIA_ENV": "prod",
        "LEARNING_ARTIFACTS_SIGNING_REQUIRED_IN_PRODUCTION": "0",
        "ARIA_SIGNING_KEY_REF": "fixture-reference",
        "ARIA_LEARNING_SIGNING_SECRET": "fixture-material-only",
        "ARIA_LEARNING_SIGNING_KEY_URI": "",
    })
    rc, payload = _run_gate(env=env, rollout_events_glob="outputs/nonexistent_events_*.jsonl")
    check = next(c for c in payload["checks"] if c["name"] == "strict_signing_keyref_guard")
    assert rc == 1
    assert check["pass"] is False
    assert check["payload"]["protected_environment"] is True
    assert check["payload"]["required_in_production"] is False
    assert "fixture-material-only" not in repr(check)
