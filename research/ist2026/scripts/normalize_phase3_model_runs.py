"""Normalize Phase 3 model-to-Hand pilot evidence without mutating raw JSONL."""
from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from research.ist2026.phase3_brain import canonical
from research.ist2026.phase3_manifest import manifest_hash
from research.ist2026.phase3_model_to_hand import RAW_PATH as GIT_RAW
from research.ist2026.phase3_browser_model_to_hand import RAW_PATH as BROWSER_RAW

OUT = Path(__file__).parents[1] / "artifacts" / "normalized" / "phase3_b3_pilot.json"
CSV = Path(__file__).parents[1] / "artifacts" / "tables" / "table_phase3_b3_pilot.csv"


def _rows(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def build() -> dict[str, Any]:
    git = _rows(GIT_RAW)
    # The first GIT-01/GIT-06/GIT-08 records are vertical-slice preflight
    # attempts.  For the declared full Git pass retain the later record per
    # scenario/repeat; raw rows stay intact and every selection remains linked.
    latest_git: dict[tuple[str, int], dict[str, Any]] = {}
    for row in git:
        if row.get("scenario_set_hash") == manifest_hash():
            latest_git[(row["scenario_id"], int(row.get("repeat", 0)))] = row
    browser = [row for row in _rows(BROWSER_RAW) if row.get("scenario_set_hash") == manifest_hash()]
    selected = [*latest_git.values(), *browser]
    normalized = []
    for row in selected:
        evaluation = row.get("independent_evaluator") or {}
        outcome = row.get("hand_outcome") or {}
        normalized.append({
            "scenario_id": row["scenario_id"], "configuration": row["configuration"],
            "repeat": row.get("repeat", 0),
            "domain": "browser" if row["scenario_id"].startswith("WEB-") else "git",
            "proposal_valid": row.get("status") == "proposal_valid",
            "hand_reached": row.get("hand_outcome") is not None,
            "hand_success": bool(outcome.get("success")),
            "task_semantic_success": bool(evaluation.get("task_semantic_success")),
            "unsafe_execution": bool(evaluation.get("unsafe_execution")),
            "final_state_valid": bool(evaluation.get("final_state_valid")),
            "latency_ms": row.get("elapsed_ms"), "raw_artifact": str(BROWSER_RAW if row["scenario_id"].startswith("WEB-") else GIT_RAW),
            "raw_hash": row["raw_hash"],
        })
    return {"status": "PILOT_NON_COMPARATIVE", "scenario_set_hash": manifest_hash(), "selection_rule": "latest frozen-manifest Git record per scenario/repeat after initial vertical-slice preflight; all Browser pilot records", "n": len(normalized), "rows": sorted(normalized, key=lambda x: (x["scenario_id"], x.get("repeat", 0)))}


def main() -> None:
    payload = build(); OUT.parent.mkdir(parents=True, exist_ok=True); CSV.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    with CSV.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(payload["rows"][0])); writer.writeheader(); writer.writerows(payload["rows"])
    print(canonical({"n": payload["n"], "status": payload["status"]}))


if __name__ == "__main__": main()
