"""Trace context validation and sanitization utilities."""

from __future__ import annotations

import re
from typing import Any

from pydantic import BaseModel, Field

_TRACEPARENT_PATTERN = re.compile(
    r"^[0-9a-f]{2}-[0-9a-f]{32}-[0-9a-f]{16}-[0-9a-f]{2}$",
)


class TraceContextModel(BaseModel):
    """W3C trace context model used in envelope payload and Kafka headers."""

    traceparent: str | None = None
    tracestate: str | None = None
    baggage: dict[str, str] = Field(default_factory=dict)


class TraceContextSanitizationResult(BaseModel):
    """Result of trace context sanitization."""

    context: TraceContextModel
    valid_traceparent: bool
    invalid_traceparent: bool
    reasons: list[str] = Field(default_factory=list)


def _normalize_text(value: str | None) -> str | None:
    if value is None:
        return None
    normalized = str(value).strip()
    return normalized or None


def _normalize_baggage(value: dict[str, Any] | None) -> dict[str, str]:
    if not isinstance(value, dict):
        return {}
    output: dict[str, str] = {}
    for key, raw_value in value.items():
        k = _normalize_text(str(key))
        if not k:
            continue
        output[k] = str(raw_value).strip()
    return output


def _parse_baggage_text(value: str | None) -> dict[str, str]:
    raw = _normalize_text(value) or ""
    output: dict[str, str] = {}
    for item in raw.split(","):
        candidate = item.strip()
        if not candidate or "=" not in candidate:
            continue
        key, parsed = candidate.split("=", maxsplit=1)
        k = key.strip()
        if not k:
            continue
        output[k] = parsed.strip()
    return output


def _coerce_trace_context(headers_or_envelope: Any) -> TraceContextModel:  # noqa: ANN401
    if isinstance(headers_or_envelope, TraceContextModel):
        return headers_or_envelope.model_copy(deep=True)

    if isinstance(headers_or_envelope, BaseModel):
        payload = headers_or_envelope.model_dump(mode="json")
    elif isinstance(headers_or_envelope, dict):
        payload = dict(headers_or_envelope)
    elif isinstance(headers_or_envelope, list):
        mapped: dict[str, str] = {}
        for item in headers_or_envelope:
            if not isinstance(item, tuple) or len(item) != 2:
                continue
            key, value = item
            try:
                mapped[str(key).lower()] = value.decode("utf-8")
            except Exception:  # noqa: BLE001
                continue
        payload = {
            "traceparent": mapped.get("traceparent"),
            "tracestate": mapped.get("tracestate"),
            "baggage": _parse_baggage_text(mapped.get("baggage")),
        }
    else:
        payload = {}

    if isinstance(payload.get("trace_context"), dict):
        payload = dict(payload["trace_context"])

    return TraceContextModel(
        traceparent=_normalize_text(payload.get("traceparent")),
        tracestate=_normalize_text(payload.get("tracestate")),
        baggage=_normalize_baggage(payload.get("baggage")),
    )


def _validate_traceparent(traceparent: str) -> tuple[bool, str | None]:
    if not _TRACEPARENT_PATTERN.match(traceparent):
        return False, "traceparent format invalid"

    version, trace_id, parent_id, trace_flags = traceparent.split("-", maxsplit=3)
    if version != "00":
        return False, "traceparent version unsupported"
    if trace_id == "0" * 32:
        return False, "trace-id is all zeros"
    if parent_id == "0" * 16:
        return False, "parent-id is all zeros"
    if len(trace_flags) != 2:
        return False, "trace-flags invalid length"
    return True, None


def validate_and_sanitize(headers_or_envelope: Any) -> TraceContextSanitizationResult:  # noqa: ANN401
    """Validate trace context and sanitize invalid/unsafe fields.

    W3C-aligned hard rule:
    - If `traceparent` is invalid, ignore it and drop `tracestate`.
    - `baggage` is also dropped on invalid traceparent to avoid propagating
      attached context from an untrusted or malformed trace root.
    """

    context = _coerce_trace_context(headers_or_envelope)
    reasons: list[str] = []
    traceparent = _normalize_text(context.traceparent)
    tracestate = _normalize_text(context.tracestate)
    baggage = _normalize_baggage(context.baggage)

    if traceparent is None:
        if tracestate is not None:
            reasons.append("tracestate dropped because traceparent is missing")
            tracestate = None
        return TraceContextSanitizationResult(
            context=TraceContextModel(
                traceparent=None,
                tracestate=tracestate,
                baggage=baggage,
            ),
            valid_traceparent=False,
            invalid_traceparent=False,
            reasons=reasons,
        )

    valid, reason = _validate_traceparent(traceparent)
    if valid:
        return TraceContextSanitizationResult(
            context=TraceContextModel(
                traceparent=traceparent,
                tracestate=tracestate,
                baggage=baggage,
            ),
            valid_traceparent=True,
            invalid_traceparent=False,
            reasons=reasons,
        )

    if reason:
        reasons.append(reason)
    if tracestate is not None:
        reasons.append("tracestate dropped because traceparent is invalid")
    if baggage:
        reasons.append("baggage dropped because traceparent is invalid")
    return TraceContextSanitizationResult(
        context=TraceContextModel(
            traceparent=None,
            tracestate=None,
            baggage={},
        ),
        valid_traceparent=False,
        invalid_traceparent=True,
        reasons=reasons,
    )

