from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


def test_redis_key_taxonomy_lint_passes_for_repo() -> None:
    command = [
        sys.executable,
        "scripts/ci/check_redis_key_taxonomy.py",
        "--repo-root",
        ".",
    ]
    completed = subprocess.run(command, check=False, capture_output=True, text=True)
    assert completed.returncode == 0, completed.stdout + completed.stderr
    payload = json.loads(completed.stdout or "{}")
    assert payload.get("pass") is True


def test_redis_taxonomy_contract_file_exists() -> None:
    assert Path("contracts/redis/key_taxonomy.yml").exists()
