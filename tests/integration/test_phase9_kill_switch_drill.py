from __future__ import annotations

import json
import re
import subprocess
import sys


def test_phase9_kill_switch_drill_passes() -> None:
    proc = subprocess.run(
        [sys.executable, "scripts/drills/run_kill_switch_drill.py", "--repo-root", "."],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    match = re.search(r"(\{\s*\"pass\"[\s\S]*\})\s*$", proc.stdout)
    assert match, proc.stdout
    payload = json.loads(match.group(1))
    assert payload["pass"] is True
    names = {item.get("name") for item in payload.get("checks", [])}
    assert "kill_switch_quarantine_new_runs" in names
    assert "kill_switch_disable_hand_execution" in names
    assert "kill_switch_force_safe_mode_confirm" in names
    assert "kill_switch_disable_teacher_judge" in names
    assert "kill_switch_disable_learning_apply" in names
