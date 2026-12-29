"""Trace manifest utilities for eval runs."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from aria.eval_harness.models import EvalRunReport


def build_trace_manifest(report: EvalRunReport) -> dict[str, Any]:
    """Create a scenario->run->trace map for one run report."""

    scenarios = [
        {
            "scenario_id": item.scenario_id,
            "run_id": item.run_id,
            "trace_id": item.trace_id,
            "passed": item.passed,
        }
        for item in report.results
    ]
    return {
        "run_id": report.run_id,
        "suite": report.suite,
        "subset": report.subset,
        "generated_at": report.completed_at.isoformat(),
        "scenario_count": len(scenarios),
        "scenarios": scenarios,
    }


def write_trace_manifest(*, report: EvalRunReport, path: str | Path) -> str:
    """Write run trace manifest and return absolute path."""

    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = build_trace_manifest(report)
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return str(target.resolve())
