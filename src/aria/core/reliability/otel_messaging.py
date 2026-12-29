"""OpenTelemetry helpers for Kafka messaging semantics."""

from __future__ import annotations

import os
import re
from collections.abc import Mapping
from contextlib import nullcontext
from typing import Any

try:
    from opentelemetry import trace
    from opentelemetry.trace import Link, SpanContext, TraceFlags, TraceState
except Exception:  # noqa: BLE001
    trace = None  # type: ignore[assignment]
    Link = None  # type: ignore[assignment]
    SpanContext = None  # type: ignore[assignment]
    TraceFlags = None  # type: ignore[assignment]
    TraceState = None  # type: ignore[assignment]


_TRACEPARENT_PATTERN = re.compile(r"^[0-9a-f]{2}-[0-9a-f]{32}-[0-9a-f]{16}-[0-9a-f]{2}$")


def _resolve_semconv_opt_in() -> set[str]:
    raw = str(os.getenv("OTEL_SEMCONV_STABILITY_OPT_IN", "messaging")).strip()
    if not raw:
        return set()
    return {part.strip().lower() for part in re.split(r"[,\s]+", raw) if part.strip()}


def _apply_semconv_attributes(attributes: Mapping[str, Any] | None) -> dict[str, Any]:
    if not attributes:
        return {}

    opt_in = _resolve_semconv_opt_in()
    messaging_enabled = bool({"messaging", "messaging/dup"} & opt_in)
    output: dict[str, Any] = {}
    for key, value in attributes.items():
        if value is None:
            continue
        if key.startswith("messaging.") and not messaging_enabled:
            continue
        output[key] = value

    # Controlled duplication for migration windows.
    if "messaging/dup" in opt_in:
        destination = output.get("messaging.destination.name")
        if destination is not None:
            output.setdefault("messaging.destination", destination)
        partition = output.get("messaging.kafka.partition")
        if partition is not None:
            output.setdefault("messaging.destination.partition.id", partition)
    return output


def _build_trace_links(link_contexts: list[Mapping[str, Any]] | None) -> list[Any]:
    if not link_contexts or Link is None or SpanContext is None or TraceFlags is None:
        return []
    links: list[Any] = []
    seen: set[str] = set()
    for context in link_contexts:
        traceparent = str(context.get("traceparent") or "").strip().lower()
        if not traceparent or traceparent in seen:
            continue
        if not _TRACEPARENT_PATTERN.match(traceparent):
            continue
        _, trace_id_hex, span_id_hex, flags_hex = traceparent.split("-", maxsplit=3)
        if trace_id_hex == "0" * 32 or span_id_hex == "0" * 16:
            continue
        trace_state_obj = TraceState()
        tracestate = str(context.get("tracestate") or "").strip()
        if tracestate and TraceState is not None and hasattr(TraceState, "from_header"):
            try:
                trace_state_obj = TraceState.from_header([tracestate])  # type: ignore[call-arg]
            except Exception:  # noqa: BLE001
                trace_state_obj = TraceState()
        span_context = SpanContext(
            trace_id=int(trace_id_hex, 16),
            span_id=int(span_id_hex, 16),
            is_remote=True,
            trace_flags=TraceFlags(int(flags_hex, 16)),
            trace_state=trace_state_obj,
        )
        links.append(Link(span_context))
        seen.add(traceparent)
    return links


def messaging_span(
    name: str,
    *,
    attributes: Mapping[str, Any] | None = None,
    link_contexts: list[Mapping[str, Any]] | None = None,
):
    """Return span context manager with standard messaging attributes."""
    if trace is None:
        return nullcontext()
    tracer = trace.get_tracer("aria.reliability.messaging")
    span_cm = tracer.start_as_current_span(name, links=_build_trace_links(link_contexts) or None)
    filtered_attributes = _apply_semconv_attributes(attributes)
    if not filtered_attributes:
        return span_cm

    class _SpanWrapper:
        def __enter__(self):  # noqa: ANN204
            span = span_cm.__enter__()
            if span is not None:
                for key, value in filtered_attributes.items():
                    if value is not None:
                        span.set_attribute(key, value)
            return span

        def __exit__(self, exc_type, exc, tb):  # noqa: ANN001, ANN204
            return span_cm.__exit__(exc_type, exc, tb)

    return _SpanWrapper()
