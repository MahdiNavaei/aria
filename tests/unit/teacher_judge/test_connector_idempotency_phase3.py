from __future__ import annotations

from types import SimpleNamespace
from typing import Any

from aria.core.teacher_judge.adapters import StubJudgeAdapter, StubTeacherAdapter, TogetherJudgeAdapter
from aria.core.teacher_judge.message_models import JudgeRequestMessage, TeacherRequestMessage


def _teacher_request() -> TeacherRequestMessage:
    return TeacherRequestMessage.model_validate(
        {
            "schema_version": "1.0",
            "trace_id": "trace-1",
            "run_id": "run-1",
            "step_id": "step-1",
            "agent_id": "agent-1",
            "user_id_hash": "user-hash",
            "trigger": "HIGH_IMPACT",
            "severity": "HIGH",
            "task_summary": "Check high impact action.",
            "current_plan": "Validate then ask user.",
            "tool_context": {
                "available_tools": ["web.click"],
                "permissions": {"mode": "safe"},
                "mcp_list": ["browser"],
                "trust_scores": {"web.click": "low"},
            },
            "recent_steps_digest": [
                {"step_id": "s1", "summary": "a", "status": "ok"},
                {"step_id": "s2", "summary": "b", "status": "ok"},
                {"step_id": "s3", "summary": "c", "status": "ok"},
                {"step_id": "s4", "summary": "d", "status": "ok"},
                {"step_id": "s5", "summary": "e", "status": "ok"},
            ],
            "constraints": {
                "max_steps": 10,
                "max_time_seconds": 120,
                "allowed_domains": ["example.com"],
                "confirmation_mode": "safe",
                "budget": {},
            },
            "expected_output_format": "TeacherCritiqueMessage:v1",
            "idempotency_key": "tj-idmp-1",
        },
    )


def _judge_request() -> JudgeRequestMessage:
    return JudgeRequestMessage.model_validate(
        {
            "schema_version": "1.0",
            "trace_id": "trace-1",
            "run_id": "run-1",
            "step_id": "step-1",
            "agent_id": "agent-1",
            "user_id_hash": "user-hash",
            "critique_ref": "crit-1",
            "decision_context_digest": "safe context",
            "requested_decision": "approve_patch",
            "idempotency_key": "tj-idmp-2",
        },
    )


async def test_phase3_stub_teacher_idempotent_emission() -> None:
    adapter = StubTeacherAdapter()
    request = _teacher_request()
    first = await adapter.critique(request)
    second = await adapter.critique(request)
    assert first.event_id == second.event_id
    assert first.policy_rule_candidate == second.policy_rule_candidate


async def test_phase3_stub_judge_idempotent_emission() -> None:
    adapter = StubJudgeAdapter()
    request = _judge_request()
    first, _ = await adapter.verdict_safe(request)
    second, _ = await adapter.verdict_safe(request)
    assert first.event_id == second.event_id
    assert first.reason_codes == second.reason_codes


async def test_phase3_real_judge_adapter_uses_cache_for_same_idempotency_key() -> None:
    class _Client:
        def __init__(self) -> None:
            self.calls = 0
            self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

        def _create(self, **kwargs: Any) -> Any:  # noqa: ANN401
            self.calls += 1
            _ = kwargs
            content = (
                '{"accept": true, "score": 91, "risk": "low", '
                '"reason_codes": ["approved"], "confidence": 0.91}'
            )
            return SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content=content))],
            )

    client = _Client()
    adapter = TogetherJudgeAdapter(client_factory=lambda: client, max_retries=0)
    request = _judge_request()
    first = await adapter.verdict(request)
    second = await adapter.verdict(request)
    assert first.event_id == second.event_id
    assert client.calls == 1

