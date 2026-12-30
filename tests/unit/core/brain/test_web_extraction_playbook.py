from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from aria.core.brain.playbooks.web_extraction import run_extract_and_persist_offers
from aria.core.brain.state import create_initial_state


@pytest.mark.asyncio
async def test_web_extraction_respects_runtime_budget(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    state = create_initial_state(
        "sess-extract-budget", "user-extract-budget", "extract offers", "job_apply"
    )
    state["partial_results_jsonl_path"] = str(tmp_path / "offers.jsonl")
    state["automation_mode"] = True
    state["user_preferences"]["extraction_max_seconds"] = 60

    class _Eye:
        async def observe(self, **_kwargs):  # noqa: ANN003
            raise AssertionError(
                "observe should not be called when runtime budget is exhausted at loop start"
            )

    class _Hand:
        async def execute(self, capability, params, context):  # noqa: ANN001
            _ = capability, params, context
            raise AssertionError(
                "hand.execute should not run when extraction loop exits immediately"
            )

    async def _get_eye():  # noqa: ANN202
        return _Eye()

    async def _get_hand():  # noqa: ANN202
        return _Hand()

    events: list[dict] = []

    def _append_learning_event(*, path: Path, payload: dict) -> None:  # noqa: ANN001
        _ = path
        events.append(dict(payload))

    # First call initializes extraction start; second call pushes elapsed over budget.
    monotonic_values = iter([0.0, 600.0])

    def _monotonic() -> float:
        return next(monotonic_values)

    import aria.core.brain.playbooks.web_extraction as playbook_module  # noqa: PLC0415
    import aria.core.eye as eye_module  # noqa: PLC0415
    import aria.core.learning.lessons as lessons_module  # noqa: PLC0415

    monkeypatch.setattr(eye_module, "get_eye", _get_eye)
    monkeypatch.setattr(playbook_module, "get_hand", _get_hand)
    monkeypatch.setattr(lessons_module, "append_learning_event", _append_learning_event)
    monkeypatch.setattr(playbook_module, "time", SimpleNamespace(monotonic=_monotonic))

    async def _capture_failure(*_args, **_kwargs):  # noqa: ANN001
        return None

    result = await run_extract_and_persist_offers(
        state,
        step_id="step_5",
        parse_first_json=lambda _text: {},
        capture_failure_screenshot=_capture_failure,
        learning_log_path=lambda _state: tmp_path / "learning_events.jsonl",
        get_retrieved_lessons=lambda _state: [],
        get_retrieved_lessons_counts=lambda _state: {},
        past_lessons_consulted=lambda _state: [],
        lessons_prompt_block=lambda _state: "",
    )

    assert result["unique_offers"] == 0
    assert any(event.get("type") == "extraction_runtime_budget_reached" for event in events)
