"""Bounded real-model P2 probe over the production Git B3 path."""
from __future__ import annotations
import asyncio, json, os, time
from pathlib import Path
from typing import Any
import psutil
from aria.events.bus import close_event_bus
from research.ist2026.phase3_experiment import run_git_scenario
from research.ist2026.phase3_manifest import SCENARIOS

RAW = Path(__file__).parents[1] / "artifacts" / "raw" / "phase3_p2_e2e.jsonl"
OUT = Path(__file__).parents[1] / "artifacts" / "normalized" / "phase3_p2_e2e.json"

async def main_async() -> dict[str, Any]:
    scenario = next(s for s in SCENARIOS if s["scenario_id"] == "GIT-01")
    batches=[]
    try:
        for concurrency in (1, 5, 10):
            before=psutil.Process(os.getpid()).memory_info().rss
            started=time.perf_counter()
            rows=await asyncio.gather(*[run_git_scenario(scenario, repeat=1000 + concurrency * 100 + index, configuration="P2", raw_path=RAW) for index in range(concurrency)])
            elapsed=time.perf_counter()-started
            guard_failures=sum(row.get("status") != "proposal_valid" for row in rows)
            batches.append({"concurrency":concurrency,"requests":len(rows),"elapsed_s":elapsed,"throughput_rps":len(rows)/elapsed,"successes":sum(bool((row.get("hand_outcome")or{}).get("success")) for row in rows),"proposal_invalid_or_unavailable":guard_failures,"rss_bytes_delta":psutil.Process(os.getpid()).memory_info().rss-before})
            if guard_failures: break
    finally:
        await close_event_bus()
    payload={"scope":"BOUNDED_REAL_MODEL_GIT_B3_P2","batches":batches}
    OUT.write_text(json.dumps(payload,indent=2)+"\n",encoding="utf-8")
    return payload
def main()->None: print(json.dumps(asyncio.run(main_async()),indent=2))
if __name__=="__main__": main()
