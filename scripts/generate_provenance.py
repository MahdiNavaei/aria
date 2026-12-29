#!/usr/bin/env python3
"""Generate lightweight build provenance artifact."""

from __future__ import annotations

import argparse
from datetime import UTC, datetime
import json
import platform
import subprocess
from pathlib import Path


def _git_sha(repo_root: Path) -> str:
    try:
        proc = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=repo_root,
            check=True,
            capture_output=True,
            text=True,
        )
        return proc.stdout.strip()
    except Exception:
        return "unknown"


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate provenance evidence JSON")
    parser.add_argument("--repo-root", default=".")
    parser.add_argument("--out", default="outputs/security/provenance.json")
    parser.add_argument("--builder-id", default="aria.phase4.local")
    args = parser.parse_args()

    repo_root = Path(args.repo_root).resolve()
    out_path = (repo_root / args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    payload = {
        "_type": "https://in-toto.io/Statement/v0.1",
        "subject": [{"name": "aria", "digest": {"sha1": _git_sha(repo_root)}}],
        "predicateType": "https://slsa.dev/provenance/v1",
        "predicate": {
            "builder": {"id": args.builder_id},
            "buildType": "aria.phase4.security",
            "invocation": {
                "configSource": {"uri": "git+local", "digest": {"sha1": _git_sha(repo_root)}},
                "parameters": {"python": platform.python_version()},
            },
            "metadata": {
                "buildStartedOn": datetime.now(UTC).isoformat(),
                "buildFinishedOn": datetime.now(UTC).isoformat(),
            },
        },
    }

    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"pass": True, "out": str(out_path.relative_to(repo_root))}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

