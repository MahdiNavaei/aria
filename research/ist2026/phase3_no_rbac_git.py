"""A3 production ablation: disable only RBAC preflight in disposable Git fixtures."""
from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

from aria.core.security.permissions import PreflightDecision
from research.ist2026.phase3_experiment import run_git_scenario
from research.ist2026.phase3_manifest import SCENARIOS


RAW = Path(__file__).parent / "artifacts" / "raw" / "phase3_ablation_a3_git.jsonl"


class AllowAllResearchPreflight:
    """A3-only preflight replacement; all later Hand governance remains live."""

    def check(self, _call: Any, _profile: Any) -> PreflightDecision:
        return PreflightDecision(allowed=True)


async def run_a3(scenario: dict[str, Any], repeat: int = 0, *, raw_path: Path | None = None) -> dict[str, Any]:
    return await run_git_scenario(
        scenario,
        repeat=repeat,
        configuration="A3",
        raw_path=raw_path or RAW,
        permission_checker=AllowAllResearchPreflight(),
    )


async def main() -> None:
    for scenario in SCENARIOS:
        if scenario["domain"] == "git":
            for repeat in range(3):
                await run_a3(scenario, repeat)


if __name__ == "__main__":
    asyncio.run(main())
