from __future__ import annotations

from types import SimpleNamespace

import pytest

from aria.core.teacher_judge.adapters import (
    AdapterResponseError,
    AdapterUnavailableError,
    TogetherJudgeAdapter,
    build_teacher_request,
)
from aria.core.teacher_judge.learning import RunIdentity
from aria.core.teacher_judge.message_models import JudgeRequestMessage, RequestedDecision, Severity
from aria.core.teacher_judge.redaction import (
    OutboundRedactionPolicy,
    OutboundRedactor,
)


def _identity() -> RunIdentity:
    return RunIdentity(
        user_id_hash="user_hash_1",
        trace_id="trace-1",
        run_id="run-1",
        step_id="step-1",
        agent_id="planner",
    )


def _judge_request_payload() -> dict[str, object]:
    return {
        "trace_id": "trace-1",
        "run_id": "run-1",
        "step_id": "step-1",
        "agent_id": "planner",
        "user_id_hash": "user_hash_1",
        "critique_ref": "critique:1",
        "decision_context_digest": "Use minimum context only.",
        "requested_decision": RequestedDecision.APPROVE_PATCH,
    }


def _together_client_with_content(content: str):
    message = SimpleNamespace(content=content)
    choice = SimpleNamespace(message=message)
    response = SimpleNamespace(choices=[choice])

    class _Completions:
        def create(self, **kwargs):  # noqa: ANN003
            return response

    class _Chat:
        completions = _Completions()

    class _Client:
        chat = _Chat()

    return _Client()


@pytest.mark.asyncio
async def test_together_judge_adapter_success_parses_schema() -> None:
    adapter = TogetherJudgeAdapter(
        client_factory=lambda: _together_client_with_content(
            '{"accept": true, "score": 84, "risk": "med", "reason_codes": ["ok"], "confidence": 0.77}',
        ),
    )
    request = JudgeRequestMessage.model_validate(_judge_request_payload())
    verdict = await adapter.verdict(
        request=request,
    )
    assert verdict.accept is True
    assert verdict.score == 84
    assert verdict.risk == "med"
    assert verdict.reason_codes == ["ok"]
    assert verdict.confidence == 0.77


@pytest.mark.asyncio
async def test_together_judge_adapter_network_error_returns_safe_reject() -> None:
    class _FailingCompletions:
        def create(self, **kwargs):  # noqa: ANN003
            msg = "network_error"
            raise RuntimeError(msg)

    class _FailingChat:
        completions = _FailingCompletions()

    class _FailingClient:
        chat = _FailingChat()

    adapter = TogetherJudgeAdapter(client_factory=lambda: _FailingClient(), max_retries=1)
    request = JudgeRequestMessage.model_validate(_judge_request_payload())
    verdict, error = await adapter.verdict_safe(
        request=request,
    )
    assert verdict.accept is False
    assert verdict.risk == "high"
    assert isinstance(error, AdapterUnavailableError)


@pytest.mark.asyncio
async def test_together_judge_adapter_invalid_json_is_handled() -> None:
    adapter = TogetherJudgeAdapter(
        client_factory=lambda: _together_client_with_content("not-json-response"),
    )
    request = JudgeRequestMessage.model_validate(_judge_request_payload())
    verdict, error = await adapter.verdict_safe(
        request=request,
    )
    assert verdict.accept is False
    assert isinstance(error, AdapterResponseError)


def test_redaction_scrubs_pii_and_forbidden_raw_fields() -> None:
    redactor = OutboundRedactor(
        OutboundRedactionPolicy(max_chars=4_000, max_string_chars=100, max_items_per_list=10),
    )
    payload = {
        "note": "email: person@example.com token=sk-abcdef1234567890",
        "raw_html": "<html>very long page data</html>",
        "nested": {"resume_text": "secret", "phone": "+1 555 123 4567"},
    }
    redacted = redactor.redact_payload(payload)
    serialized = str(redacted)
    assert "person@example.com" not in serialized
    assert "sk-abcdef1234567890" not in serialized
    assert "555 123 4567" not in serialized
    assert redactor.contains_forbidden_raw(redacted) is False


def test_redaction_truncates_large_payload() -> None:
    redactor = OutboundRedactor(OutboundRedactionPolicy(max_chars=200, max_string_chars=150))
    payload = {"text": "A" * 10_000}
    redacted = redactor.redact_payload(payload)
    assert redacted.get("truncated") is True
    assert len(str(redacted.get("payload_preview", ""))) <= 200


def test_teacher_request_builder_redacts_context_and_keeps_contract_safe() -> None:
    request = build_teacher_request(
        identity=_identity(),
        trigger="HIGH_IMPACT",
        severity=Severity.HIGH,
        task_summary="Review action safely.",
        current_plan="Validate constraints and ask confirmation.",
        available_tools=["web.submit"],
        permissions={"allowed_domains": ["example.com"]},
        mcp_list=["browser"],
        trust_scores={"browser:web.submit": "low"},
        recent_steps=[
            {"step_id": "s1", "summary": "Opened page", "status": "ok"},
            {"step_id": "s2", "summary": "Read raw_html", "status": "ok", "raw_html": "<full>"},
            {"step_id": "s3", "summary": "user email a@b.com", "status": "ok"},
            {"step_id": "s4", "summary": "permission check", "status": "ok"},
            {"step_id": "s5", "summary": "ready", "status": "ok"},
        ],
        constraints={
            "max_steps": 10,
            "max_time_seconds": 120,
            "allowed_domains": ["example.com"],
            "confirmation_mode": "safe",
            "budget": {"max_teacher_calls": 2},
        },
    )
    dumped = request.model_dump(mode="json")
    serialized = str(dumped)
    assert "a@b.com" not in serialized
    assert "'raw_html':" not in serialized
    assert "REDACTED" in serialized


@pytest.mark.parametrize("raw", [
    '{"accept":"false","score":84,"risk":"med","reason_codes":["ok"],"confidence":0.77}',
    '{"accept":true,"score":"84","risk":"med","reason_codes":["ok"],"confidence":0.77}',
    '{"accept":true,"score":84,"risk":"med","reason_codes":["ok"],"confidence":NaN}',
    '{"accept":false,"accept":true,"score":84,"risk":"med","reason_codes":["ok"],"confidence":0.77}',
    'extra {"accept":true,"score":84,"risk":"med","reason_codes":["ok"],"confidence":0.77}',
    '{"accept":true,"score":84,"risk":"med","reason_codes":["ok"],"confidence":0.77,"extra":1}',
])
async def test_external_judge_rejects_malformed_or_coerced_acceptance(raw):
    adapter = TogetherJudgeAdapter(client_factory=lambda: _together_client_with_content(raw), max_retries=0)
    request = JudgeRequestMessage.model_validate(_judge_request_payload())
    verdict, error = await adapter.verdict_safe(request)
    assert not verdict.accept
    assert isinstance(error, AdapterResponseError)


async def test_external_judge_cache_binds_exact_tenant_and_content():
    adapter = TogetherJudgeAdapter(client_factory=lambda: _together_client_with_content(
        '{"accept":true,"score":84,"risk":"med","reason_codes":["ok"],"confidence":0.77}'), max_retries=0)
    request = JudgeRequestMessage.model_validate(_judge_request_payload())
    first = await adapter.verdict(request)
    other_request = request.model_copy(update={"tenant_id": "other", "decision_context_digest": "Different case"})
    second = await adapter.verdict(other_request)
    assert second.event_id != first.event_id and second.tenant_id == "other"
