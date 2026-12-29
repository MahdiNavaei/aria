"""A4 production ablation: suppress Hand evidence packs in disposable Git fixtures."""
from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

from research.ist2026.phase3_experiment import run_git_scenario
from research.ist2026.phase3_manifest import SCENARIOS


RAW = Path(__file__).parent / "artifacts" / "raw" / "phase3_ablation_a4_git.jsonl"


async def run_a4(scenario: dict[str, Any], repeat: int = 0, *, raw_path: Path | None = None) -> dict[str, Any]:
    return await run_git_scenario(
        scenario,
        repeat=repeat,
        configuration="A4",
        raw_path=raw_path or RAW,
        evidence_enabled=False,
    )


async def main() -> None:
    for scenario in SCENARIOS:
        if scenario["domain"] == "git":
            for repeat in range(3):
                await run_a4(scenario, repeat)


if __name__ == "__main__":
    asyncio.run(main())
