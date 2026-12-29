from __future__ import annotations

import json
import logging
import os
import time
from pathlib import Path
from typing import Any

import pytest

pytestmark = [pytest.mark.e2e, pytest.mark.slow]


def _truthy_env(name: str) -> bool:
    return str(os.getenv(name, "")).strip().lower() in {"1", "true", "yes", "on"}


def _status_text(value: Any) -> str:
    return str(getattr(value, "value", value) or "").strip().lower()


def _configure_debug_logging(*, log_dir: Path) -> Path:
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / f"digikala_e2e_{int(time.time())}.log"

    handler = logging.FileHandler(log_path, encoding="utf-8")
    handler.setLevel(logging.DEBUG)
    logging.getLogger().addHandler(handler)
    return log_path


def test_digikala_real_world_core_pipeline(monkeypatch: pytest.MonkeyPatch) -> None:
    """Real-world (online) E2E that exercises Brain+Eye+Hand+Tools+Learning.

    Notes:
    - Skipped by default: set RUN_DIGIKALA_E2E=1 to run locally.
    - Forces headed browser for visibility: BROWSER_HEADLESS=false.
    - Test logic is intentionally minimal: it calls the core runtime and validates artifacts.
    """
    if not _truthy_env("RUN_DIGIKALA_E2E"):
        pytest.skip("Set RUN_DIGIKALA_E2E=1 to run this real-world Digikala E2E test.")

    # Ensure settings pick up env overrides (pytest loads .env.test early).
    monkeypatch.setenv("PYTHONIOENCODING", "utf-8")
    monkeypatch.setenv("ARIA_ENV", os.getenv("ARIA_ENV", "development"))
    monkeypatch.setenv("ARIA_LOG_LEVEL", os.getenv("ARIA_LOG_LEVEL", "DEBUG"))
    monkeypatch.setenv("BROWSER_HEADLESS", "false")
    monkeypatch.setenv("BROWSER_SLOW_MO", os.getenv("BROWSER_SLOW_MO", "150"))

    from aria.config.settings import get_settings

    get_settings.cache_clear()

    from aria.utils.logging import configure_logging, ensure_utf8_stdio

    ensure_utf8_stdio()
    configure_logging("development")

    debug_log = _configure_debug_logging(log_dir=Path("reports") / "e2e_digikala")

    # Reuse the exact scenario prompt without modifying scenario code.
    from scripts.e2e.run_windows_real_world_scenarios import DIGIKALA_SCENARIO_EXACT_GOAL

    from aria.core.brain.graph import get_brain

    started = time.time()
    final_state = get_brain().run(
        goal=DIGIKALA_SCENARIO_EXACT_GOAL,
        automation_mode=True,
        user_preferences={"auto_approve": True},
    )
    elapsed_s = round(time.time() - started, 2)

    status = _status_text(final_state.get("task_status"))
    error = str(final_state.get("error") or "").strip()

    run_output_dir = Path(str(final_state.get("run_output_dir") or "")).resolve()
    learning_events_path = Path(str(final_state.get("learning_events_path") or "")).resolve()
    jsonl_path = Path(str(final_state.get("partial_results_jsonl_path") or "")).resolve()
    excel_path = Path(str(final_state.get("excel_absolute_path") or "")).resolve()

    diag = {
        "elapsed_seconds": elapsed_s,
        "status": status,
        "error": error,
        "debug_log_path": str(debug_log),
        "run_output_dir": str(run_output_dir) if str(run_output_dir) else "",
        "learning_events_path": str(learning_events_path) if str(learning_events_path) else "",
        "partial_results_jsonl_path": str(jsonl_path) if str(jsonl_path) else "",
        "excel_absolute_path": str(excel_path) if str(excel_path) else "",
        "excel_sha256": str(final_state.get("excel_sha256") or ""),
        "infra_health_status": final_state.get("infra_health_status"),
        "domain_extraction_result": final_state.get("domain_extraction_result"),
        "plan_attempts": int(final_state.get("plan_attempts", 0) or 0),
        "total_steps_executed": int(final_state.get("total_steps_executed", 0) or 0),
        "human_interventions": int(final_state.get("human_interventions", 0) or 0),
    }
    print(json.dumps(diag, ensure_ascii=False, indent=2))

    # Hard assertions: this test is meant to validate that the full pipeline completes.
    assert status == "completed", f"Brain did not complete (status={status}, error={error})."
    assert run_output_dir.is_dir(), "Missing run output dir in final state."
    assert (run_output_dir / "scenario2_result.json").exists(), "Missing scenario2_result.json in run output dir."
    assert learning_events_path.exists(), "Missing agent_learning_events.jsonl path in final state."

    # Core artifacts.
    assert jsonl_path.exists(), "Missing crash-safe partial JSONL file."
    assert excel_path.exists(), "Missing Excel output path."
    assert excel_path.name == "digikala_s25_ultra_sellers.xlsx", "Unexpected Excel filename."

    # Validate required Excel schema.
    import pandas as pd

    df = pd.read_excel(excel_path)
    expected_cols = [
        "seller_name",
        "price",
        "has_discount",
        "original_price",
        "discounted_price",
        "discount_percentage",
    ]
    assert list(df.columns) == expected_cols, f"Unexpected Excel columns: {list(df.columns)}"
