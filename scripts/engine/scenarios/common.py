from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


def now_iso() -> str:
    return datetime.now(UTC).isoformat()


def stable_hash(payload: Any) -> str:  # noqa: ANN401
    body = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def write_json(path: Path, payload: Any) -> None:  # noqa: ANN401
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def event_envelope(
    *,
    run_id: str,
    correlation_id: str,
    tenant_id: str,
    event_type: str,
    payload: dict[str, Any],
    index: int,
) -> dict[str, Any]:
    idempotency_key = f"{run_id}:{event_type}:{index}"
    return {
        "event_id": stable_hash({"run_id": run_id, "event_type": event_type, "index": index})[:16],
        "event_type": event_type,
        "run_id": run_id,
        "correlation_id": correlation_id,
        "tenant_id": tenant_id,
        "idempotency_key": idempotency_key,
        "timestamp": now_iso(),
        "payload": payload,
    }


def ws_event(
    *,
    run_id: str,
    event_type: str,
    data: dict[str, Any],
    index: int,
) -> dict[str, Any]:
    return {
        "event_id": stable_hash({"run_id": run_id, "event_type": event_type, "index": index})[:16],
        "type": event_type,
        "run_id": run_id,
        "timestamp": now_iso(),
        "data": data,
    }

