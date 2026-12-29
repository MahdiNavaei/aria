"""Default latency budget configurations."""

from __future__ import annotations

from pathlib import Path
from typing import Any

DEFAULT_BUDGETS: dict[str, dict[str, Any]] = {
    "default": {
        "task_budget_ms": 60_000,
        "default_step_budget_ms": 5_000,
        "eye_budget_ms": 3_000,
        "hand_budget_ms": 2_000,
        "brain_budget_ms": 5_000,
        "capabilities": {
            "eye.analyze": 3_000,
            "eye.screenshot": 1_000,
            "web.navigate": 5_000,
            "web.click": 500,
            "web.fill": 1_000,
            "desktop.click": 500,
            "desktop.type": 2_000,
        },
    },
    "job_apply": {
        "task_budget_ms": 120_000,
        "default_step_budget_ms": 8_000,
        "eye_budget_ms": 4_000,
        "hand_budget_ms": 3_000,
        "brain_budget_ms": 8_000,
        "capabilities": {
            "job.fill_form": 15_000,
            "job.upload_resume": 10_000,
            "job.answer_question": 10_000,
        },
    },
    "desktop": {
        "task_budget_ms": 30_000,
        "default_step_budget_ms": 3_000,
        "eye_budget_ms": 2_000,
        "hand_budget_ms": 1_000,
        "capabilities": {
            "desktop.window.find": 2_000,
            "desktop.ui.click_element": 500,
            "desktop.ui.type_in_element": 1_500,
        },
    },
}


def load_budget_config(config_path: str | None = None) -> dict[str, dict[str, Any]]:
    """Load budget config from a YAML file, falling back to defaults."""
    if config_path is None:
        return DEFAULT_BUDGETS

    try:
        import yaml  # noqa: PLC0415

        path = Path(config_path)
        if not path.exists():
            return DEFAULT_BUDGETS
        custom: dict[str, Any] = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        merged = dict(DEFAULT_BUDGETS)
        merged.update(custom)
        return merged
    except Exception:  # noqa: BLE001
        return DEFAULT_BUDGETS
