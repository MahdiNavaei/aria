"""B1 structured-tool Git baseline using parsed capability/object validation."""
from __future__ import annotations
import asyncio
from pathlib import Path
from research.ist2026.phase3_baseline_git import run_b0
from research.ist2026.phase3_manifest import SCENARIOS

RAW = Path(__file__).parent / "artifacts" / "raw" / "phase3_baseline_b1_git.jsonl"

async def main() -> None:
    for scenario in SCENARIOS:
        if scenario["domain"] == "git":
            for repeat in range(3):
                await run_b0(scenario, repeat, configuration="B1", raw_path=RAW)

if __name__ == "__main__": asyncio.run(main())
