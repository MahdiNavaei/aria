"""Prometheus metrics for reliability semantics and ops readiness."""

from __future__ import annotations

from prometheus_client import Counter, Gauge, Histogram


duplicate_dedup_hits = Counter(
    "aria_reliability_duplicate_dedup_hits_total",
    "Duplicate messages prevented by idempotency guard",
    ["operation"],
)

idempotency_inprogress_age_seconds = Gauge(
    "aria_reliability_idempotency_inprogress_age_seconds",
    "Observed age of in-progress idempotency reservation",
    ["operation"],
)

dlq_rate_total = Counter(
    "aria_reliability_dlq_rate_total",
    "Messages routed to DLQ",
    ["failure_class", "reason_code"],
)

replay_rate_total = Counter(
    "aria_reliability_replay_rate_total",
    "Replay operations by mode",
    ["mode", "status"],
)

breaker_open_total = Counter(
    "aria_reliability_breaker_open_total",
    "Circuit open fail-fast occurrences",
    ["dependency"],
)

breaker_open_seconds = Gauge(
    "aria_reliability_breaker_open_seconds",
    "Configured open window seconds for dependency circuit",
    ["dependency"],
)

bulkhead_queue_depth = Gauge(
    "aria_reliability_bulkhead_queue_depth",
    "Bulkhead queue depth by pool",
    ["pool"],
)

bulkhead_rejections_total = Counter(
    "aria_reliability_bulkhead_rejections_total",
    "Bulkhead request rejections by pool",
    ["pool"],
)

breaker_state_changes_total = Counter(
    "aria_reliability_breaker_state_changes_total",
    "Circuit breaker state transitions",
    ["dependency", "from_state", "to_state"],
)

breaker_open_duration_seconds = Histogram(
    "aria_reliability_breaker_open_duration_seconds",
    "Observed breaker open duration before recovery attempts",
    ["dependency"],
    buckets=(0.5, 1, 2, 5, 10, 30, 60, 120, 300),
)

breaker_failure_rate = Gauge(
    "aria_reliability_breaker_failure_rate",
    "Approximate breaker failure rate per dependency",
    ["dependency"],
)

pause_resume_events_total = Counter(
    "aria_reliability_pause_resume_events_total",
    "Consumer pause/resume events under backpressure",
    ["action"],
)

retry_stream_routed_total = Counter(
    "aria_reliability_retry_stream_routed_total",
    "Retry stream routing decisions by tier and route",
    ["tier", "route", "reason"],
)

ordered_retry_barrier_events_total = Counter(
    "aria_reliability_ordered_retry_barrier_events_total",
    "Ordered retry barrier events",
    ["action"],
)

quarantine_events_total = Counter(
    "aria_reliability_quarantine_events_total",
    "Run quarantine decisions by reason code",
    ["reason_code", "state"],
)

teacher_judge_calls_total = Counter(
    "aria_teacher_judge_calls_total",
    "Teacher/Judge invocation count",
    ["role", "outcome", "mode"],
)

teacher_judge_cost_usd_total = Counter(
    "aria_teacher_judge_cost_usd_total",
    "Teacher/Judge estimated cost in USD",
    ["role", "provider", "model"],
)

# OTel GenAI alignment (semantic mapping):
# - gen_ai.client.operation.duration -> aria_gen_ai_client_operation_duration_seconds
# - gen_ai.client.token.usage      -> aria_gen_ai_client_token_usage_total
gen_ai_client_operation_duration_seconds = Histogram(
    "aria_gen_ai_client_operation_duration_seconds",
    "GenAI client operation duration in seconds",
    ["provider", "model", "operation", "component"],
    buckets=(0.05, 0.1, 0.25, 0.5, 1, 2, 5, 10, 20, 30, 60),
)

gen_ai_client_token_usage_total = Counter(
    "aria_gen_ai_client_token_usage_total",
    "GenAI token usage totals",
    ["provider", "model", "token_type", "component"],
)


def record_retry_stream_route(*, tier: int, route: str, reason: str) -> None:
    """Record one retry stream routing decision."""

    retry_stream_routed_total.labels(
        tier=str(max(0, int(tier))),
        route=str(route),
        reason=str(reason),
    ).inc()


def record_ordered_retry_barrier_event(*, action: str) -> None:
    """Record ordered-retry barrier event."""

    ordered_retry_barrier_events_total.labels(action=str(action)).inc()


def record_quarantine_event(*, reason_code: str, quarantined: bool) -> None:
    """Record quarantine decision outcome."""

    quarantine_events_total.labels(
        reason_code=str(reason_code),
        state="quarantined" if quarantined else "failure_recorded",
    ).inc()


def record_teacher_judge_call(*, role: str, accepted: bool | None, mode: str) -> None:
    """Record one teacher/judge call for run-level observability."""

    outcome = "unknown"
    if accepted is True:
        outcome = "accepted"
    elif accepted is False:
        outcome = "rejected"
    teacher_judge_calls_total.labels(role=str(role), outcome=outcome, mode=str(mode)).inc()


def record_genai_operation(
    *,
    provider: str,
    model: str,
    operation: str,
    component: str,
    duration_seconds: float,
    prompt_tokens: int = 0,
    completion_tokens: int = 0,
    cost_usd: float = 0.0,
    role: str | None = None,
) -> None:
    """Record OTel-aligned GenAI duration/token/cost telemetry."""

    safe_provider = str(provider or "unknown")
    safe_model = str(model or "unknown")
    safe_operation = str(operation or "unknown")
    safe_component = str(component or "unknown")
    gen_ai_client_operation_duration_seconds.labels(
        provider=safe_provider,
        model=safe_model,
        operation=safe_operation,
        component=safe_component,
    ).observe(max(0.0, float(duration_seconds)))
    gen_ai_client_token_usage_total.labels(
        provider=safe_provider,
        model=safe_model,
        token_type="input",
        component=safe_component,
    ).inc(max(0, int(prompt_tokens)))
    gen_ai_client_token_usage_total.labels(
        provider=safe_provider,
        model=safe_model,
        token_type="output",
        component=safe_component,
    ).inc(max(0, int(completion_tokens)))
    if cost_usd > 0 and role:
        teacher_judge_cost_usd_total.labels(
            role=str(role),
            provider=safe_provider,
            model=safe_model,
        ).inc(float(cost_usd))
