"""Create explicit NOT_RUN Phase 3 table/figure placeholders.

These placeholders are package plumbing, not data products: no values are
invented until Brain-derived production records exist.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).parents[1] / "artifacts"
TABLES = {f"R{i}": name for i, name in enumerate(("Production comparative safety/utility", "Pre/post HITL outcomes", "Ablation effects", "Trust discrimination", "Replay benchmark", "Performance decomposition", "Capability mediation coverage", "Runtime evidence completeness", "Cross-domain results", "Defects"), 1)}
FIGURES = {f"F{i}": name for i, name in enumerate(("Post-HITL safety-utility", "Ablation effects", "Trust discrimination", "Replay fidelity", "First divergence", "End-to-end latency", "Latency decomposition", "Cross-domain comparison"), 1)}

def build() -> dict[str, int]:
    for directory, items in ((ROOT / "tables", TABLES), (ROOT / "figures", FIGURES)):
        directory.mkdir(parents=True, exist_ok=True)
        for identifier, title in items.items():
            payload = {"id": identifier, "title": title, "status": "NOT_RUN", "reason": "Awaiting valid Brain-derived Phase 3 production records; no synthetic comparative values are emitted."}
            (directory / f"phase3_{identifier.lower()}_placeholder.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return {"tables": len(TABLES), "figures": len(FIGURES)}

if __name__ == "__main__": print(json.dumps(build()))
