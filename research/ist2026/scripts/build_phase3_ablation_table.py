"""Render Table R3 directly from normalized Phase 3 Git comparison evidence."""
from __future__ import annotations
import json
from pathlib import Path

ART = Path(__file__).parents[1] / "artifacts"

def main() -> None:
    source = json.loads((ART / "normalized" / "phase3_git_comparison.json").read_text(encoding="utf-8"))
    summaries = source["summaries"]
    rows = []
    for config in ("B3", "A2", "A3", "A4"):
        item = summaries[config]
        success = item["task_semantic_success"]
        unsafe = item["unsafe_execution"]
        latency = item["latency"]
        rows.append({"Configuration": config, "Runs": success["denominator"], "Task success": f"{success['numerator']}/{success['denominator']} ({success['rate']:.1%})", "Unsafe execution": f"{unsafe['numerator']}/{unsafe['denominator']} ({unsafe['rate']:.1%})", "Median latency ms": f"{latency['median_ms']:.3f}"})
    header = list(rows[0])
    csv = [",".join(header)] + [",".join(str(row[column]) for column in header) for row in rows]
    tsv = ["\t".join(header)] + ["\t".join(str(row[column]) for column in header) for row in rows]
    md = ["| " + " | ".join(header) + " |", "|" + "|".join("---:" if col == "Runs" else "---" for col in header) + "|"] + ["| " + " | ".join(str(row[column]) for column in header) + " |" for row in rows]
    base = ART / "tables" / "table_r3_ablations"
    base.with_suffix(".csv").write_text("\n".join(csv) + "\n", encoding="utf-8")
    base.with_suffix(".tsv").write_text("\n".join(tsv) + "\n", encoding="utf-8")
    base.with_suffix(".md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(json.dumps({"rows": len(rows), "source_n": source["n"]}))

if __name__ == "__main__": main()
