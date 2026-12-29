from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


def test_dlq_stats_groups_by_fingerprint_reason_class(tmp_path: Path) -> None:
    repo_root = Path(__file__).resolve().parents[3]
    script = repo_root / "scripts" / "dlq_stats.py"
    events = [
        {
            "payload": {
                "failure": {
                    "error_fingerprint": "fp-1",
                    "reason_code": "timeout",
                    "failure_class": "TIMEOUT",
                },
            },
            "metadata": {},
        },
        {
            "payload": {
                "failure": {
                    "error_fingerprint": "fp-1",
                    "reason_code": "timeout",
                    "failure_class": "TIMEOUT",
                },
            },
            "metadata": {},
        },
        {
            "payload": {
                "failure": {
                    "error_fingerprint": "fp-2",
                    "reason_code": "invalid_envelope",
                    "failure_class": "VALIDATION",
                },
            },
            "metadata": {},
        },
    ]
    path = tmp_path / "dlq.jsonl"
    path.write_text("\n".join(json.dumps(item, ensure_ascii=False) for item in events), encoding="utf-8")
    out = tmp_path / "triage.json"

    proc = subprocess.run(
        [sys.executable, str(script), "--input", str(path), "--out", str(out)],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0
    summary = json.loads(out.read_text(encoding="utf-8"))
    assert summary["records"] == 3
    assert summary["groups"] == 2
    assert summary["top"][0]["fingerprint"] == "fp-1"
    assert summary["top"][0]["count"] == 2
