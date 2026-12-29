"""Clustered descriptive analysis for the non-comparative Phase 3 B3 pilot."""
from __future__ import annotations

import csv
import json
from pathlib import Path

from research.ist2026.analysis.phase3_statistics import clustered_rate_ci, latency_summary

ROOT = Path(__file__).parents[1] / "artifacts"
SOURCE = ROOT / "normalized" / "phase3_b3_pilot.json"
OUT = ROOT / "normalized" / "phase3_b3_pilot_statistics.json"
TABLE = ROOT / "tables" / "table_phase3_b3_pilot_statistics.csv"


def main() -> None:
    source = json.loads(SOURCE.read_text(encoding="utf-8")); rows = source["rows"]
    groups = {"all": rows, **{domain: [row for row in rows if row["domain"] == domain] for domain in sorted({r["domain"] for r in rows})}}
    result = {"status": "PILOT_NON_COMPARATIVE", "source": str(SOURCE), "scenario_set_hash": source["scenario_set_hash"], "groups": {}}
    flat = []
    for name, group in groups.items():
        measures = {key: clustered_rate_ci(group, key) for key in ("proposal_valid", "hand_reached", "hand_success", "task_semantic_success", "unsafe_execution", "final_state_valid")}
        result["groups"][name] = {"measures": measures, "latency": latency_summary(group)}
        for key, value in measures.items(): flat.append({"group": name, "measure": key, **value})
    OUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    with TABLE.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(flat[0])); writer.writeheader(); writer.writerows(flat)
    print(json.dumps({"groups": list(groups), "n": len(rows)}))


if __name__ == "__main__": main()
