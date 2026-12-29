from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from aria.core.teacher_judge.adapters import TogetherJudgeAdapter
from aria.core.teacher_judge.message_models import JudgeRequestMessage


class _FailingClient:
    def __init__(self) -> None:
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **kwargs: Any) -> Any:  # noqa: ANN401
        _ = kwargs
        raise RuntimeError("connector timeout")


@pytest.mark.integration
@pytest.mark.asyncio
async def test_phase3_teacher_timeout_ladder_fallback_returns_safe_reject() -> None:
    adapter = TogetherJudgeAdapter(
        client_factory=lambda: _FailingClient(),
        timeout_seconds=0.1,
        max_retries=0,
    )
    request = JudgeRequestMessage.model_validate(
        {
            "trace_id": "trace-1",
            "run_id": "run-1",
            "step_id": "step-1",
            "agent_id": "brain",
            "user_id_hash": "user-hash",
            "critique_ref": "crit-1",
            "decision_context_digest": "safe digest",
            "requested_decision": "approve_patch",
        },
    )
    verdict, error = await adapter.verdict_safe(request)
    assert error is not None
    assert verdict.accept is False
    assert verdict.reason_codes

