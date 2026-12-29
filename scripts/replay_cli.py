#!/usr/bin/env python3
"""Replay DLQ events with dry-run/shadow/apply safety modes."""

from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path
from typing import Any
from uuid import uuid4

from aria.adapters.redis.state_store import get_state_store
from aria.core.events.envelope_contract import validate_envelope
from aria.core.reliability.backpressure import BucketConfig, TokenBucketLimiter
from aria.core.reliability.metrics import replay_rate_total
from aria.models.events import EventEnvelope


IRREVERSIBLE_CAPABILITY_TOKENS = (
    "web.click",
    "desktop.click",
    "desktop.type",
    "desktop.hotkey",
    "cursor.run_command",
)


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _extract_original_event(payload: dict[str, Any]) -> dict[str, Any]:
    if "original_event" in payload and isinstance(payload["original_event"], dict):
        return payload["original_event"]
    nested = payload.get("payload")
    if isinstance(nested, dict) and isinstance(nested.get("original_event"), dict):
        return nested["original_event"]
    return payload


def _is_irreversible(envelope: EventEnvelope) -> bool:
    payload = envelope.payload if isinstance(envelope.payload, dict) else {}
    capability = str(payload.get("capability_id") or payload.get("capability") or "").strip().lower()
    if capability and any(token == capability for token in IRREVERSIBLE_CAPABILITY_TOKENS):
        return True
    return envelope.event_type.value.startswith("hand.execution")


async def _ledger_status(idempotency_key: str) -> dict[str, Any]:
    store = await get_state_store()
    key = f"effect:replay:{idempotency_key}"
    payload = await store.idempotency_get(key)
    return payload if isinstance(payload, dict) else {}


def _annotate_replay(
    envelope: EventEnvelope,
    *,
    replay_batch_id: str,
    mode: str,
) -> EventEnvelope:
    updated = envelope.model_copy(deep=True)
    metadata = dict(updated.metadata or {})
    metadata.update(
        {
            "replay": True,
            "replay_mode": mode,
            "replay_batch_id": replay_batch_id,
        },
    )
    updated.metadata = metadata
    return updated


async def _apply_replay(
    *,
    envelope: EventEnvelope,
    target_topic: str,
    replay_batch_id: str,
) -> dict[str, Any]:
    from aria.adapters.kafka.event_bus import get_event_bus  # noqa: PLC0415

    replay_event = _annotate_replay(envelope, replay_batch_id=replay_batch_id, mode="apply")
    bus = await get_event_bus()
    await bus.publish_to_topic(target_topic, replay_event)
    return {
        "mode": "apply",
        "target_topic": target_topic,
        "event_id": replay_event.event_id,
        "operation_id": replay_event.operation_id,
        "action_id": replay_event.action_id,
        "idempotency_key": replay_event.idempotency_key,
    }


async def _shadow_replay(*, envelope: EventEnvelope, replay_batch_id: str) -> dict[str, Any]:
    replay_event = _annotate_replay(envelope, replay_batch_id=replay_batch_id, mode="shadow")
    return {
        "mode": "shadow",
        "simulated": True,
        "event_id": replay_event.event_id,
        "operation_id": replay_event.operation_id,
        "action_id": replay_event.action_id,
        "idempotency_key": replay_event.idempotency_key,
    }


async def _dry_run(*, envelope: EventEnvelope, replay_batch_id: str) -> dict[str, Any]:
    replay_event = _annotate_replay(envelope, replay_batch_id=replay_batch_id, mode="dry-run")
    validation = validate_envelope(
        replay_event,
        strict_mode=True,
        allow_legacy_envelope=False,
    )
    ledger = await _ledger_status(str(replay_event.idempotency_key))
    return {
        "mode": "dry-run",
        "valid": validation.valid,
        "errors": validation.errors,
        "warnings": validation.warnings,
        "event_id": replay_event.event_id,
        "operation_id": replay_event.operation_id,
        "action_id": replay_event.action_id,
        "idempotency_key": replay_event.idempotency_key,
        "effect_ledger": ledger,
    }


async def _replay_trace(*, trace_id: str) -> dict[str, Any]:
    from aria.replay import get_replay_engine  # noqa: PLC0415

    engine = get_replay_engine()
    result = await engine.replay(trace_id)
    return {"mode": "trace_replay", "trace_id": trace_id, "status": result.status.value}


def main() -> int:
    parser = argparse.ArgumentParser(description="Replay DLQ events safely")
    parser.add_argument("--dlq-event-file", type=Path, help="Path to JSON containing DLQ event payload")
    parser.add_argument("--target-topic", type=str, help="Target Kafka topic for replay")
    parser.add_argument("--trace-id", type=str, help="Trace id for replay engine mode")
    parser.add_argument(
        "--mode",
        choices=("dry-run", "shadow", "apply"),
        default="dry-run",
        help="Replay mode",
    )
    parser.add_argument("--max-events", type=int, default=1, help="Maximum events allowed in one replay batch")
    parser.add_argument(
        "--allow-irreversible",
        action="store_true",
        help="Allow apply replay of irreversible actions",
    )
    parser.add_argument(
        "--confirm",
        action="store_true",
        help="Required safety gate for apply mode and trace replay mode",
    )
    args = parser.parse_args()

    if args.trace_id:
        if not args.confirm:
            print(json.dumps({"pass": False, "error": "confirmation_required"}, ensure_ascii=False, indent=2))
            replay_rate_total.labels(mode="trace", status="blocked").inc()
            return 2
        result = asyncio.run(_replay_trace(trace_id=args.trace_id))
        replay_rate_total.labels(mode="trace", status="ok").inc()
        print(json.dumps({"pass": True, "result": result}, ensure_ascii=False, indent=2))
        return 0

    if not args.dlq_event_file or not args.target_topic:
        print(
            json.dumps(
                {
                    "pass": False,
                    "error": "invalid_arguments",
                    "hint": "Use --dlq-event-file <path> --target-topic <topic> [--mode dry-run|shadow|apply]",
                },
                ensure_ascii=False,
                indent=2,
            ),
        )
        return 1

    if not args.dlq_event_file.exists():
        print(
            json.dumps({"pass": False, "error": f"file_not_found:{args.dlq_event_file}"}, ensure_ascii=False, indent=2),
        )
        return 1

    if max(1, int(args.max_events)) < 1:
        print(json.dumps({"pass": False, "error": "max_events_invalid"}, ensure_ascii=False, indent=2))
        return 1
    if max(1, int(args.max_events)) > 100:
        print(json.dumps({"pass": False, "error": "max_events_exceeded"}, ensure_ascii=False, indent=2))
        return 1

    raw = _load_json(args.dlq_event_file)
    original = _extract_original_event(raw)
    envelope = EventEnvelope.model_validate(original)
    replay_batch_id = f"replay-{uuid4().hex}"

    limiter = TokenBucketLimiter(BucketConfig(rate_per_second=2.0, burst=2.0))
    tenant = str((envelope.metadata or {}).get("tenant_id") or envelope.session_id)
    rate = asyncio.run(limiter.consume(tenant, cost=1.0))
    if not rate.allowed:
        print(
            json.dumps(
                {
                    "pass": False,
                    "error": "tenant_rate_limited",
                    "retry_after_seconds": rate.retry_after_seconds,
                },
                ensure_ascii=False,
                indent=2,
            ),
        )
        replay_rate_total.labels(mode=args.mode, status="rate_limited").inc()
        return 1

    if args.mode == "apply":
        if not args.confirm:
            print(json.dumps({"pass": False, "error": "confirmation_required"}, ensure_ascii=False, indent=2))
            replay_rate_total.labels(mode="apply", status="blocked").inc()
            return 2
        if _is_irreversible(envelope) and not args.allow_irreversible:
            print(
                json.dumps(
                    {
                        "pass": False,
                        "error": "irreversible_action_denied",
                        "hint": "Use --allow-irreversible with --confirm when explicitly approved",
                    },
                    ensure_ascii=False,
                    indent=2,
                ),
            )
            replay_rate_total.labels(mode="apply", status="blocked_irreversible").inc()
            return 1
        result = asyncio.run(
            _apply_replay(
                envelope=envelope,
                target_topic=args.target_topic,
                replay_batch_id=replay_batch_id,
            ),
        )
        replay_rate_total.labels(mode="apply", status="ok").inc()
        print(json.dumps({"pass": True, "result": result}, ensure_ascii=False, indent=2))
        return 0

    if args.mode == "shadow":
        result = asyncio.run(_shadow_replay(envelope=envelope, replay_batch_id=replay_batch_id))
        replay_rate_total.labels(mode="shadow", status="ok").inc()
        print(json.dumps({"pass": True, "result": result}, ensure_ascii=False, indent=2))
        return 0

    result = asyncio.run(_dry_run(envelope=envelope, replay_batch_id=replay_batch_id))
    replay_rate_total.labels(mode="dry-run", status="ok" if result.get("valid") else "invalid").inc()
    print(json.dumps({"pass": bool(result.get("valid", False)), "result": result}, ensure_ascii=False, indent=2))
    return 0 if result.get("valid") else 1


if __name__ == "__main__":
    raise SystemExit(main())

