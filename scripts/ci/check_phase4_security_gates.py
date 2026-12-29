#!/usr/bin/env python3
"""Phase4 security wall gate orchestrator."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from typing import Any


def _run(command: list[str], *, cwd: Path) -> dict[str, Any]:
    proc = subprocess.run(command, cwd=cwd, capture_output=True, text=True, check=False)
    payload: dict[str, Any]
    try:
        payload = json.loads(proc.stdout.strip() or "{}")
    except Exception:
        payload = {"raw_stdout": proc.stdout.strip()}
    return {
        "command": " ".join(command),
        "returncode": proc.returncode,
        "stdout": proc.stdout.strip(),
        "stderr": proc.stderr.strip(),
        "payload": payload,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Phase4 security wall checks")
    parser.add_argument("--repo-root", default=".")
    parser.add_argument("--allow-missing-signing-config", action="store_true")
    args = parser.parse_args()

    repo_root = Path(args.repo_root).resolve()
    checks: list[dict[str, Any]] = []

    vendor = _run(
        [sys.executable, "scripts/ci/check_vendor_pinning.py", "--repo-root", "."],
        cwd=repo_root,
    )
    checks.append({"name": "vendor_pinning", **vendor})

    pii_scan = _run(
        [sys.executable, "scripts/ci/check_no_raw_pii_secrets.py", "--repo-root", "."],
        cwd=repo_root,
    )
    checks.append({"name": "pii_secret_scan", **pii_scan})

    sbom = _run(
        [sys.executable, "scripts/generate_sbom.py", "--repo-root", ".", "--out", "outputs/security/sbom.json"],
        cwd=repo_root,
    )
    checks.append({"name": "sbom", **sbom})

    builder_id = os.getenv("ARIA_PROVENANCE_BUILDER_ID", "").strip() or "aria.phase4.local"
    provenance = _run(
        [
            sys.executable,
            "scripts/generate_provenance.py",
            "--repo-root",
            ".",
            "--out",
            "outputs/security/provenance.json",
            "--builder-id",
            builder_id,
        ],
        cwd=repo_root,
    )
    checks.append({"name": "provenance", **provenance})

    signing_key = os.getenv("ARIA_SIGNING_KEY_REF", "").strip()
    signing_check = {
        "name": "signing_config",
        "pass": bool(signing_key),
        "details": {
            "required_env": "ARIA_SIGNING_KEY_REF",
            "configured": bool(signing_key),
        },
    }
    if args.allow_missing_signing_config:
        signing_check["pass"] = True
        signing_check["details"]["waived"] = True
    checks.append(signing_check)

    failed_checks = [
        c["name"]
        for c in checks
        if (
            ("returncode" in c and int(c["returncode"]) != 0)
            or ("pass" in c and c["pass"] is False)
        )
    ]

    payload = {
        "pass": len(failed_checks) == 0,
        "failed_checks": failed_checks,
        "checks": checks,
        "strict_signing": not args.allow_missing_signing_config,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if payload["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

