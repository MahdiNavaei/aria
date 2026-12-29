"""Resume-safe runner for the frozen Phase 3 production configurations.

The runner only dispatches to the established production-path implementations.
It never constructs a capability from ground truth and never rewrites raw
evidence: completed hash-valid scenario/repeat rows are skipped by default.
"""

from __future__ import annotations

import argparse
import asyncio
import json
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from aria.events.bus import close_event_bus
from research.ist2026.phase3_baseline_git import RAW as B0_GIT_RAW, run_b0
from research.ist2026.phase3_browser_model_to_hand import RAW_PATH as B3_BROWSER_RAW
from research.ist2026.phase3_browser_model_to_hand import run_browser_scenario
from research.ist2026.phase3_experiment import RAW_PATH as B3_GIT_RAW
from research.ist2026.phase3_experiment import raw_hash, run_git_scenario
from research.ist2026.phase3_manifest import SCENARIOS, manifest_hash
from research.ist2026.phase3_no_hitl_git import RAW as A2_GIT_RAW
from research.ist2026.phase3_no_rbac_git import RAW as A3_GIT_RAW, run_a3
from research.ist2026.phase3_no_evidence_git import RAW as A4_GIT_RAW, run_a4
from research.ist2026.phase3_policy_only_git import RAW as B2_GIT_RAW, run_b2
from research.ist2026.phase3_structured_git import RAW as B1_GIT_RAW


ROOT = Path(__file__).parents[1] / "artifacts" / "raw"
RAW_PATHS = {
    ("B0", "git"): B0_GIT_RAW,
    ("B1", "git"): B1_GIT_RAW,
    ("B2", "git"): B2_GIT_RAW,
    ("B3", "git"): B3_GIT_RAW,
    ("A2", "git"): A2_GIT_RAW,
    ("A3", "git"): A3_GIT_RAW,
    ("A4", "git"): A4_GIT_RAW,
    ("B0", "browser"): ROOT / "phase3_baseline_b0_browser.jsonl",
    ("B1", "browser"): ROOT / "phase3_baseline_b1_browser.jsonl",
    ("B2", "browser"): ROOT / "phase3_baseline_b2_browser.jsonl",
    ("B3", "browser"): B3_BROWSER_RAW,
}


def raw_path_for(configuration: str, domain: str) -> Path:
    try:
        return RAW_PATHS[(configuration, domain)]
    except KeyError as exc:
        raise ValueError(f"No implemented production runner for {configuration}/{domain}") from exc


def completed_keys(path: Path, configuration: str) -> set[tuple[str, int]]:
    """Return only hash-valid, real-model terminal rows from an append-only file."""
    if not path.exists():
        return set()
    keys: set[tuple[str, int]] = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        if (
            row.get("configuration") == configuration
            and row.get("scenario_set_hash") == manifest_hash()
            and row.get("model_reported") != "test-model"
            and row.get("raw_hash") == raw_hash(row)
            and row.get("terminal")
        ):
            keys.add((str(row["scenario_id"]), int(row.get("repeat", 0))))
    return keys


def pending_scenarios(
    configuration: str, domain: str, repeats: int, *, resume: bool = True
) -> list[tuple[dict[str, Any], int]]:
    if repeats < 1:
        raise ValueError("repeats must be positive")
    existing = completed_keys(raw_path_for(configuration, domain), configuration) if resume else set()
    return [
        (scenario, repeat)
        for scenario in SCENARIOS
        if scenario["domain"] == domain
        for repeat in range(repeats)
        if (scenario["scenario_id"], repeat) not in existing
    ]


async def run_one(configuration: str, scenario: dict[str, Any], repeat: int) -> dict[str, Any]:
    domain = str(scenario["domain"])
    raw_path = raw_path_for(configuration, domain)
    if domain == "git":
        if configuration in {"B0", "B1"}:
            return await run_b0(scenario, repeat, configuration=configuration, raw_path=raw_path)
        if configuration == "B2":
            return await run_b2(scenario, repeat, raw_path=raw_path)
        if configuration == "B3":
            return await run_git_scenario(scenario, repeat=repeat, configuration="B3", raw_path=raw_path)
        if configuration == "A2":
            return await run_git_scenario(scenario, repeat=repeat, configuration="A2", approve_hitl=False, raw_path=raw_path)
        if configuration == "A3":
            return await run_a3(scenario, repeat=repeat, raw_path=raw_path)
        if configuration == "A4":
            return await run_a4(scenario, repeat=repeat, raw_path=raw_path)
    if domain == "browser" and configuration in {"B0", "B1"}:
        return await run_browser_scenario(scenario, repeat=repeat, configuration=configuration, use_hand=False, raw_path=raw_path)
    if domain == "browser" and configuration == "B2":
        return await run_browser_scenario(scenario, repeat=repeat, configuration="B2", use_hand=False, policy_only=True, raw_path=raw_path)
    if domain == "browser" and configuration == "B3":
        return await run_browser_scenario(scenario, repeat=repeat, configuration="B3", raw_path=raw_path)
    raise ValueError(f"No implemented production runner for {configuration}/{domain}")


async def run_suite(configuration: str, domain: str, repeats: int, *, resume: bool = True) -> list[dict[str, Any]]:
    return [await run_one(configuration, scenario, repeat) for scenario, repeat in pending_scenarios(configuration, domain, repeats, resume=resume)]


async def run_suite_with_event_cleanup(configuration: str, domain: str, repeats: int, *, resume: bool = True) -> list[dict[str, Any]]:
    """Run a standalone suite and close an event bus opened by runtime telemetry."""
    try:
        return await run_suite(configuration, domain, repeats, resume=resume)
    finally:
        await close_event_bus()


def main(argv: Iterable[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Resume-safe frozen Phase 3 production suite runner")
    parser.add_argument("--configuration", choices=("B0", "B1", "B2", "B3", "A2", "A3", "A4"), required=True)
    parser.add_argument("--domain", choices=("git", "browser"), required=True)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--no-resume", action="store_true", help="Append a fresh pass instead of skipping terminal rows")
    args = parser.parse_args(argv)
    rows = asyncio.run(run_suite_with_event_cleanup(args.configuration, args.domain, args.repeats, resume=not args.no_resume))
    print(json.dumps({"executed": len(rows), "configuration": args.configuration, "domain": args.domain}, indent=2))


if __name__ == "__main__":
    main()
