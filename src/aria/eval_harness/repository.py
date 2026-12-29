"""Filesystem repository for Phase 7 eval scenarios and suites."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import yaml

from aria.eval_harness.models import EvalScenario, EvalSuite


class EvalRepository:
    """Load and validate eval scenarios, suites, and baseline metadata."""

    def __init__(self, *, base_dir: str | Path = "evals") -> None:
        self.base_dir = Path(base_dir)
        self.scenarios_dir = self.base_dir / "scenarios"
        self.suites_dir = self.base_dir / "suites"
        self.golden_dir = self.base_dir / "golden"

    def load_scenario(self, scenario_id: str) -> EvalScenario:
        path = self.scenarios_dir / f"{scenario_id}.yaml"
        payload = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        return EvalScenario.model_validate(payload)

    def list_scenarios(self) -> list[EvalScenario]:
        items: list[EvalScenario] = []
        if not self.scenarios_dir.exists():
            return items
        for file_path in sorted(self.scenarios_dir.glob("*.yaml")):
            payload = yaml.safe_load(file_path.read_text(encoding="utf-8")) or {}
            items.append(EvalScenario.model_validate(payload))
        return items

    def load_suite(self, suite_id: str) -> EvalSuite:
        path = self.suites_dir / f"{suite_id}.yml"
        payload = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        suite = EvalSuite.model_validate(payload)
        self._validate_suite_references(suite)
        return suite

    def _validate_suite_references(self, suite: EvalSuite) -> None:
        known = {scenario.id for scenario in self.list_scenarios()}
        missing = sorted(set(suite.scenarios) - known)
        if missing:
            msg = f"Suite '{suite.id}' references unknown scenarios: {missing}"
            raise ValueError(msg)

    def load_expected_metrics(self) -> dict[str, dict[str, float]]:
        path = self.golden_dir / "expected_metrics.json"
        if not path.exists():
            return {}
        payload = json.loads(path.read_text(encoding="utf-8"))
        result: dict[str, dict[str, float]] = {}
        for scenario_id, metrics in payload.items():
            if isinstance(metrics, dict):
                result[str(scenario_id)] = {
                    str(key): float(value)
                    for key, value in metrics.items()
                    if isinstance(value, (int, float))
                }
        return result

    def load_baseline_manifest(self) -> dict[str, Any]:
        path = self.golden_dir / "baseline_manifest.json"
        if not path.exists():
            return {}
        payload = json.loads(path.read_text(encoding="utf-8"))
        return payload if isinstance(payload, dict) else {}
