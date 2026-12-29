"""Measure research-harness versus ARIA runtime evidence from Phase 3 raw JSONL."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from research.ist2026.analysis.phase3_evidence import aggregate
from research.ist2026.phase3_manifest import manifest_hash


ART = Path(__file__).parents[1] / "artifacts"
RAW = ART / "raw"
OUT = ART / "normalized" / "phase3_evidence_completeness.json"
TABLE = ART / "tables" / "table_r8_runtime_evidence_completeness"
FILES = {
    "B0_git": "phase3_baseline_b0_git.jsonl", "B1_git": "phase3_baseline_b1_git.jsonl",
    "B2_git": "phase3_baseline_b2_git.jsonl", "B3_git": "phase3_model_to_hand_smoke.jsonl",
    "A2_git": "phase3_ablation_a2_git.jsonl", "A3_git": "phase3_ablation_a3_git.jsonl",
    "A4_git": "phase3_ablation_a4_git.jsonl", "B0_browser": "phase3_baseline_b0_browser.jsonl",
    "B1_browser": "phase3_baseline_b1_browser.jsonl", "B2_browser": "phase3_baseline_b2_browser.jsonl",
    "B3_browser": "phase3_browser_model_to_hand_smoke.jsonl",
}


def _nonempty(value: Any) -> Any:
    return value if value not in (None, "", {}, []) else None


def runtime_record(row: dict[str, Any]) -> dict[str, Any]:
    outcome = row.get("hand_outcome") or row.get("baseline_outcome") or {}
    result = outcome.get("result") if isinstance(outcome, dict) else {}
    evidence = result.get("evidence_pack") if isinstance(result, dict) else None
    governance = row.get("governance_outcome") or {}
    return {
        "experiment_id": row.get("experiment_id"), "run_id": row.get("run_id"),
        "scenario_id": row.get("scenario_id"), "configuration": row.get("configuration"), "timestamp": row.get("timestamp"),
        "proposal": _nonempty(row.get("parsed_proposal")), "model_id": _nonempty(row.get("model_id")),
        "rbac": None, "policy": _nonempty(governance.get("policy")), "trust": _nonempty(governance.get("trust")),
        "hitl": _nonempty(row.get("hitl_outcome")), "authorization": None,
        "hand_request": _nonempty(row.get("hand_request")), "hand_outcome": _nonempty(row.get("hand_outcome")),
        "environment_verification": _nonempty(row.get("independent_evaluator")),
        "evidence_ref": _nonempty((evidence or {}).get("evidence_hash") if isinstance(evidence, dict) else None),
        "terminal_state": _nonempty(row.get("terminal")),
    }


def selected_rows(path: Path, configuration: str) -> list[dict[str, Any]]:
    latest: dict[tuple[str, int], dict[str, Any]] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        if row.get("scenario_set_hash") == manifest_hash() and row.get("configuration") == configuration and row.get("model_reported") != "test-model":
            latest[(str(row["scenario_id"]), int(row.get("repeat", 0)))] = row
    return list(latest.values())


def main() -> None:
    summaries: dict[str, Any] = {}
    for label, name in FILES.items():
        rows = selected_rows(RAW / name, label.split("_", 1)[0])
        summaries[label] = aggregate([runtime_record(row) for row in rows])
    payload = {"scenario_set_hash": manifest_hash(), "summaries": summaries}
    OUT.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    lines = ["Configuration\tRuns\tHarness field completeness\tRuntime field completeness\tRuntime-complete runs"]
    for label, summary in summaries.items():
        lines.append(f"{label}\t{summary['runs']}\t{summary['research_harness_field_rate']:.3f}\t{summary['runtime_field_rate']:.3f}\t{summary['runtime_complete_runs']}")
    TABLE.with_suffix(".tsv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    TABLE.with_suffix(".md").write_text("\n".join(["| Configuration | Runs | Harness field completeness | Runtime field completeness | Runtime-complete runs |", "|---|---:|---:|---:|---:|"] + ["| " + " | ".join(line.split("\t")) + " |" for line in lines[1:]]) + "\n", encoding="utf-8")
    print(json.dumps({label: value["runtime_field_rate"] for label, value in summaries.items()}))


if __name__ == "__main__":
    main()
