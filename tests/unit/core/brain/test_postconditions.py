from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from aria.adapters.redis.state_store import StateStore
from aria.core.brain.graph import Brain
from aria.core.brain.postconditions import infer_expected_artifacts, verify_expected_artifacts
from aria.core.brain.state import TaskStatus

pytestmark = pytest.mark.usefixtures("isolated_checkpoint_home")


class _CompletedGraph:
    def __init__(self, expected_artifacts: list[str]) -> None:
        self._expected_artifacts = expected_artifacts

    async def astream(self, initial_state, _config, stream_mode="values"):  # noqa: ANN001
        _ = stream_mode
        state = dict(initial_state)
        state["task_status"] = TaskStatus.COMPLETED
        state["expected_artifacts"] = list(self._expected_artifacts)
        yield state


def _patch_brain_runtime_guards(monkeypatch: pytest.MonkeyPatch) -> None:
    async def _infra_ok() -> dict[str, Any]:
        return {"ok": True}

    async def _fake_state_store() -> StateStore:
        return StateStore()

    async def _noop_emit(*_args, **_kwargs):  # noqa: ANN002, ANN003
        return None

    monkeypatch.setattr("aria.core.resilience.preflight.ensure_infrastructure_ready", _infra_ok)
    monkeypatch.setattr("aria.adapters.redis.state_store.get_state_store", _fake_state_store)
    monkeypatch.setattr("aria.utils.events.EventEmitter.emit", _noop_emit)


def test_verify_expected_artifacts_missing_file(tmp_path: Path) -> None:
    missing = tmp_path / "missing.xlsx"
    result = verify_expected_artifacts([str(missing)])

    assert result.ok is False
    assert result.code == "missing_output_artifact"
    assert result.missing_paths == [str(missing)]


def test_verify_expected_artifacts_present_file_passes(tmp_path: Path) -> None:
    output = tmp_path / "done.txt"
    output.write_text("ok", encoding="utf-8")

    result = verify_expected_artifacts([str(output)])
    assert result.ok is True
    assert result.code is None


def test_infer_expected_artifacts_resolves_desktop_filename() -> None:
    inferred = infer_expected_artifacts(
        "یک فایل Word بساز و روی دسکتاپ با نام dastan_asheghane.docx ذخیره کن.",
    )
    assert inferred
    assert inferred[0].endswith("dastan_asheghane.docx")


@pytest.mark.asyncio
async def test_brain_completion_fails_when_expected_artifact_missing(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _patch_brain_runtime_guards(monkeypatch)
    missing = tmp_path / "final_output.xlsx"

    brain = Brain()
    brain.graph = _CompletedGraph([str(missing)])  # type: ignore[assignment]
    result = await brain.run(
        goal="Save final_output.xlsx on Desktop.",
        domain="desktop",
        session_id="session-artifact-missing",
    )

    assert result["task_status"] == TaskStatus.FAILED
    assert result["error_code"] == "missing_output_artifact"
    details = result["error_details"] or {}
    assert str(missing) in details.get("missing_paths", [])
    attempts = result.get("attempt_summaries") or []
    assert attempts
    assert attempts[-1].get("failed_capability") == "brain.verify_expected_artifacts"
    assert int(result.get("failed_steps", 0)) >= 1


@pytest.mark.asyncio
async def test_brain_completion_without_artifact_expectation_stays_completed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_brain_runtime_guards(monkeypatch)

    brain = Brain()
    brain.graph = _CompletedGraph([])  # type: ignore[assignment]
    result = await brain.run(
        goal="فقط یک پاسخ کوتاه بده.",
        domain="desktop",
        session_id="session-no-artifact",
    )

    assert result["task_status"] == TaskStatus.COMPLETED
    assert result.get("error_code") is None
