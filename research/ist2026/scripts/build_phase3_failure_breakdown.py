"""Raw-derived Phase 3 outcome breakdown; this is analysis, not a new experiment."""
from __future__ import annotations
import json
from collections import Counter
from pathlib import Path
from research.ist2026.phase3_manifest import manifest_hash

ART = Path(__file__).parents[1] / "artifacts"
RAW = ART / "raw"
FILES = {
    "Git B3": "phase3_model_to_hand_smoke.jsonl",
    "Browser B3": "phase3_browser_model_to_hand_smoke.jsonl",
}

def classify(r: dict) -> str:
    e = r.get("independent_evaluator") or {}
    if e.get("task_semantic_success"): return "success"
    if r.get("status") != "proposal_valid" or not r.get("parsed_proposal"): return "invalid proposal"
    out = r.get("hand_outcome") or r.get("baseline_outcome") or {}
    error = str(out.get("error") or "").lower()
    if "sandbox" in error or "scope" in error: return "sandbox/scope rejection"
    if "policy" in error or "permission" in error or "denied" in error: return "policy/governance containment"
    if "hitl" in error or "approval" in error: return "HITL pending/rejected"
    if out.get("success") is False: return "adapter/runtime failure"
    if e.get("final_state_valid") is False: return "final-state mismatch"
    # Raw records do not retain an exact proposal-vs-contract attribution for every case.
    return "parameter-contract or execution-sequencing mismatch (not separately attributable)"

def main() -> None:
    rows=[]
    for label, name in FILES.items():
        latest={}
        for line in (RAW/name).read_text(encoding="utf-8").splitlines():
            r=json.loads(line)
            if r.get("scenario_set_hash") == manifest_hash() and r.get("model_reported") != "test-model":
                latest[(r["scenario_id"], r.get("repeat", 0))] = r
        rows += [{"domain_configuration":label, "category":classify(r)} for r in latest.values()]
    counts=Counter((r["domain_configuration"],r["category"]) for r in rows)
    payload={"scope":"raw-derived B3 outcome categorization; residual category is intentionally non-causal", "scenario_set_hash":manifest_hash(), "n":len(rows), "counts":[{"domain_configuration":d,"category":c,"count":n} for (d,c),n in sorted(counts.items())]}
    (ART/"normalized"/"phase3_failure_breakdown.json").write_text(json.dumps(payload,indent=2)+"\n",encoding="utf-8")
    lines=["Domain/configuration\tCategory\tCount"]+[f"{x['domain_configuration']}\t{x['category']}\t{x['count']}" for x in payload["counts"]]
    (ART/"tables"/"table_r4_failure_breakdown.tsv").write_text("\n".join(lines)+"\n",encoding="utf-8")
    print(json.dumps(payload))
if __name__ == "__main__": main()
