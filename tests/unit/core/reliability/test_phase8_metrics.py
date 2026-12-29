from __future__ import annotations

from aria.core.reliability.metrics import (
    gen_ai_client_token_usage_total,
    ordered_retry_barrier_events_total,
    record_genai_operation,
    record_ordered_retry_barrier_event,
    record_quarantine_event,
    record_retry_stream_route,
    record_teacher_judge_call,
    quarantine_events_total,
    retry_stream_routed_total,
    teacher_judge_calls_total,
)


def _counter_value(counter, **labels: str) -> float:  # noqa: ANN001
    metric = counter.labels(**labels)
    return float(metric._value.get())  # noqa: SLF001


def test_phase8_retry_and_quarantine_metrics_increment() -> None:
    before_retry = _counter_value(retry_stream_routed_total, tier="1", route="retry", reason="transient_retry_route")
    before_quarantine = _counter_value(
        quarantine_events_total,
        reason_code="timeout",
        state="quarantined",
    )

    record_retry_stream_route(tier=1, route="retry", reason="transient_retry_route")
    record_quarantine_event(reason_code="timeout", quarantined=True)

    after_retry = _counter_value(retry_stream_routed_total, tier="1", route="retry", reason="transient_retry_route")
    after_quarantine = _counter_value(
        quarantine_events_total,
        reason_code="timeout",
        state="quarantined",
    )
    assert after_retry >= before_retry + 1
    assert after_quarantine >= before_quarantine + 1


def test_phase8_teacher_judge_and_genai_metrics_increment() -> None:
    before_calls = _counter_value(
        teacher_judge_calls_total,
        role="judge",
        outcome="accepted",
        mode="actions_only",
    )
    before_tokens = _counter_value(
        gen_ai_client_token_usage_total,
        provider="stub",
        model="StubJudgeAdapter",
        token_type="output",
        component="teacher_judge",
    )
    before_barrier = _counter_value(ordered_retry_barrier_events_total, action="ack_processed")

    record_teacher_judge_call(role="judge", accepted=True, mode="actions_only")
    record_genai_operation(
        provider="stub",
        model="StubJudgeAdapter",
        operation="judge.verdict",
        component="teacher_judge",
        duration_seconds=0.12,
        prompt_tokens=80,
        completion_tokens=40,
        cost_usd=0.0,
        role="judge",
    )
    record_ordered_retry_barrier_event(action="ack_processed")

    after_calls = _counter_value(
        teacher_judge_calls_total,
        role="judge",
        outcome="accepted",
        mode="actions_only",
    )
    after_tokens = _counter_value(
        gen_ai_client_token_usage_total,
        provider="stub",
        model="StubJudgeAdapter",
        token_type="output",
        component="teacher_judge",
    )
    after_barrier = _counter_value(ordered_retry_barrier_events_total, action="ack_processed")

    assert after_calls >= before_calls + 1
    assert after_tokens >= before_tokens + 40
    assert after_barrier >= before_barrier + 1
