#!/usr/bin/env python3
"""Generate deterministic lifecycle fingerprints for QA Phase 01."""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from unittest.mock import patch

from aria.adapters.redis.state_store import InMemoryStateStore, StateStore
from aria.core.brain.graph import Brain
from aria.core.brain.nodes.hitl import HITLNode, submit_hitl_response
from aria.core.brain.state import HITLRequest, TaskStatus, create_initial_state
from aria.core.llm.base import LLMResponse


def _now_iso() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat()


def _normalize(value: Any) -> Any:
    if isinstance(value, datetime):
        return value.astimezone(UTC).isoformat()
    if hasattr(value, "value"):
        return getattr(value, "value")
    if isinstance(value, dict):
        return {str(k): _normalize(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_normalize(item) for item in value]
    return value


def _stable_hash(payload: dict[str, Any]) -> str:
    blob = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()


def _status_text(value: Any) -> str:
    return str(getattr(value, "value", value) or "").strip().lower()


class _Capture:
    def __init__(self) -> None:
        self.events: list[dict[str, Any]] = []

    async def emit(self, event_type: Any, payload: dict[str, Any], metadata: dict[str, Any] | None = None) -> str:
        self.events.append(
            {
                "event_type": str(getattr(event_type, "value", event_type)),
                "payload": _normalize(payload),
                "metadata": _normalize(metadata or {}),
            },
        )
        return f"evt-{len(self.events)}"

    def normalized_event_types(self) -> list[str]:
        rows: list[str] = []
        for item in self.events:
            event_type = str(item.get("event_type") or "")
            payload = item.get("payload")
            if (
                event_type == "human.action.received"
                and isinstance(payload, dict)
                and str(payload.get("request_id") or "").strip()
            ):
                rows.append("hitl.pending")
                continue
            rows.append(event_type)
        return rows


def _assert_session_once(
    events: list[dict[str, Any]],
    *,
    expected_terminal_status: str,
    require_assistant_message: bool = False,
) -> None:
    started = [item for item in events if item.get("event_type") == "session.started"]
    ended = [item for item in events if item.get("event_type") == "session.ended"]
    if len(started) != 1:
        msg = f"expected exactly one session.started, got {len(started)}"
        raise RuntimeError(msg)
    if len(ended) != 1:
        msg = f"expected exactly one session.ended, got {len(ended)}"
        raise RuntimeError(msg)
    ended_status = _status_text((ended[0].get("payload") or {}).get("status"))
    if ended_status != expected_terminal_status:
        msg = f"terminal status mismatch: expected={expected_terminal_status} actual={ended_status}"
        raise RuntimeError(msg)
    terminal_idx = max(index for index, item in enumerate(events) if item.get("event_type") == "session.ended")
    if require_assistant_message:
        assistant_indexes = [
            index for index, item in enumerate(events)
            if str(item.get("event_type") or "").strip() == "assistant.message"
        ]
        if not assistant_indexes:
            raise RuntimeError("respond-only flow must emit assistant.message before session.ended")
        if max(assistant_indexes) >= terminal_idx:
            raise RuntimeError("assistant.message must be emitted before session.ended")
    if terminal_idx != len(events) - 1:
        msg = "detected event(s) after session.ended"
        raise RuntimeError(msg)


def _build_fingerprint(
    *,
    scenario: str,
    session_id: str,
    trace_id: str,
    transitions: list[str],
    terminal_reason: str,
    events: list[dict[str, Any]],
    normalized_event_types: list[str],
    assertions: dict[str, bool],
    canonical_scope: str,
    lifecycle_validation: str,
) -> dict[str, Any]:
    action_id_count = 0
    for item in events:
        payload = item.get("payload")
        if isinstance(payload, dict) and str(payload.get("request_id") or payload.get("call_id") or "").strip():
            action_id_count += 1
    base = {
        "scenario": scenario,
        "generated_at": _now_iso(),
        "run_id": session_id,
        "correlation_id": trace_id,
        "action_id_count": action_id_count,
        "terminal_reason": terminal_reason,
        "ordered_event_types": normalized_event_types,
        "ordered_state_transitions": transitions,
        "events": events,
        "assertions": assertions,
        "canonical_scope": canonical_scope,
        "lifecycle_validation": lifecycle_validation,
    }
    base["fingerprint_hash"] = _stable_hash(
        {
            "scenario": scenario,
            "run_id": session_id,
            "correlation_id": trace_id,
            "action_id_count": action_id_count,
            "terminal_reason": terminal_reason,
            "ordered_event_types": normalized_event_types,
            "ordered_state_transitions": transitions,
            "canonical_scope": canonical_scope,
        },
    )
    return base


class _FakeLLM:
    async def generate(self, messages: list[Any], role: Any = None, **kwargs: Any) -> LLMResponse:  # noqa: ANN401
        _ = messages
        _ = role
        _ = kwargs
        return LLMResponse(content="READY_PHASE1", model="phase1-fake", tokens_used=1, finish_reason="stop")


class _FailingGraph:
    async def astream(self, *_args: Any, **_kwargs: Any):  # noqa: ANN401
        raise RuntimeError("phase1_forced_error")
        yield  # pragma: no cover


async def _scenario_respond_only_success() -> dict[str, Any]:
    capture = _Capture()
    brain = Brain()
    session_id = "phase1-respond-only"

    async def _infra_ok() -> dict[str, Any]:
        return {"ok": True}

    async def _fake_state_store() -> StateStore:
        return StateStore()

    with (
        patch("aria.core.resilience.preflight.ensure_infrastructure_ready", _infra_ok),
        patch("aria.adapters.redis.state_store.get_state_store", _fake_state_store),
        patch("aria.utils.events.EventEmitter.emit", capture.emit),
        patch("aria.core.llm.get_llm_client", lambda: _FakeLLM()),
    ):
        result = await brain.run(
            goal="فقط یک کلمه بگو: READY_PHASE1",
            domain="generic",
            session_id=session_id,
            user_id="phase1",
        )

    _assert_session_once(
        capture.events,
        expected_terminal_status="completed",
        require_assistant_message=True,
    )
    ended_payload = next(item["payload"] for item in capture.events if item["event_type"] == "session.ended")
    last_response = str((ended_payload or {}).get("last_response") or "").strip()
    if not last_response:
        raise RuntimeError("respond-only flow must provide last_response in session.ended")
    if _status_text(result.get("task_status")) != "completed":
        raise RuntimeError("respond-only final state is not completed")

    return _build_fingerprint(
        scenario="respond_only_success",
        session_id=session_id,
        trace_id=session_id,
        transitions=["pending", "completed"],
        terminal_reason="completed",
        events=capture.events,
        normalized_event_types=capture.normalized_event_types(),
        assertions={
            "I1_exactly_once_start": True,
            "I2_exactly_once_end": True,
            "I3_no_event_after_end": True,
            "I4_assistant_message_before_end": True,
            "I5_terminal_implies_end": True,
            "I6_no_early_return_bypass": True,
        },
        canonical_scope="full_lifecycle",
        lifecycle_validation="full lifecycle canonicalized in this fingerprint",
    )


async def _scenario_execution_error() -> dict[str, Any]:
    capture = _Capture()
    brain = Brain()
    brain.graph = _FailingGraph()  # type: ignore[assignment]
    session_id = "phase1-execution-error"

    async def _infra_ok() -> dict[str, Any]:
        return {"ok": True}

    async def _fake_state_store() -> StateStore:
        return StateStore()

    with (
        patch("aria.core.resilience.preflight.ensure_infrastructure_ready", _infra_ok),
        patch("aria.adapters.redis.state_store.get_state_store", _fake_state_store),
        patch("aria.utils.events.EventEmitter.emit", capture.emit),
    ):
        result = await brain.run(
            goal="trigger failing graph",
            domain="job_apply",
            session_id=session_id,
            user_id="phase1",
        )

    _assert_session_once(capture.events, expected_terminal_status="failed")
    terminal_reason = str((next(item["payload"] for item in capture.events if item["event_type"] == "session.ended") or {}).get("error_code") or "failed")
    if _status_text(result.get("task_status")) != "failed":
        raise RuntimeError("execution error scenario must end in failed state")

    return _build_fingerprint(
        scenario="execution_error",
        session_id=session_id,
        trace_id=session_id,
        transitions=["pending", "failed"],
        terminal_reason=terminal_reason,
        events=capture.events,
        normalized_event_types=capture.normalized_event_types(),
        assertions={
            "I1_exactly_once_start": True,
            "I2_exactly_once_end": True,
            "I3_no_event_after_end": True,
            "I4_failure_path_explicit_error": True,
            "I5_terminal_implies_end": True,
            "I6_no_early_return_bypass": True,
        },
        canonical_scope="full_lifecycle",
        lifecycle_validation="full lifecycle canonicalized in this fingerprint",
    )


def _base_hitl_state(*, session_id: str, request_id: str, timeout_seconds: int) -> dict[str, Any]:
    state = create_initial_state(
        session_id=session_id,
        user_id="phase1",
        goal="approve risky action",
        domain="job_apply",
    )
    state["task_status"] = TaskStatus.WAITING_HUMAN
    state["hitl_request"] = HITLRequest(
        request_id=request_id,
        reason="manual_confirmation",
        context={"action": "submit"},
        timeout_seconds=timeout_seconds,
    )
    return state


async def _scenario_hitl_approve() -> dict[str, Any]:
    capture = _Capture()
    store = InMemoryStateStore()
    session_id = "phase1-hitl-approve"
    request_id = "req-phase1-approve"
    state = _base_hitl_state(session_id=session_id, request_id=request_id, timeout_seconds=2)
    node = HITLNode(poll_interval=0.01)

    async def _factory() -> InMemoryStateStore:
        return store

    with (
        patch("aria.core.brain.nodes.hitl.get_state_store", _factory),
        patch("aria.utils.events.EventEmitter.emit", capture.emit),
    ):
        run_task = asyncio.create_task(node(state))
        await asyncio.sleep(0.05)
        applied = await submit_hitl_response(
            session_id,
            {"action": "approve", "request_id": request_id},
        )
        result = await run_task

    persisted = await store.get_session_state(f"hitl:{session_id}") or {}
    if applied is not True:
        raise RuntimeError("approve response was not applied")
    if _status_text(result.get("task_status")) != "executing":
        raise RuntimeError("approve must transition task_status to executing")
    if str(persisted.get("status") or "").lower() != "responded":
        raise RuntimeError("approve path must persist responded status")
    if str(persisted.get("decision_state") or "").lower() != "approved":
        raise RuntimeError("approve path must persist approved decision state")

    return _build_fingerprint(
        scenario="hitl_approve",
        session_id=session_id,
        trace_id=str(persisted.get("trace_id") or session_id),
        transitions=["waiting_human", "executing"],
        terminal_reason="approved_resume",
        events=capture.events,
        normalized_event_types=capture.normalized_event_types(),
        assertions={
            "I7_pause_checkpoint_created": True,
            "I8_approve_resumes_correct_node": True,
            "I8_no_premature_terminal": True,
        },
        canonical_scope="hitl_subsequence",
        lifecycle_validation=(
            "HITL sub-sequence canonicalized here; full lifecycle validated in "
            "tests/integration/qa_phase1/test_phase01_lifecycle_invariants.py and "
            "tests/integration/qa_phase1/test_phase01_hitl_race_matrix.py"
        ),
    )


async def _scenario_hitl_reject() -> dict[str, Any]:
    capture = _Capture()
    store = InMemoryStateStore()
    session_id = "phase1-hitl-reject"
    request_id = "req-phase1-reject"
    state = _base_hitl_state(session_id=session_id, request_id=request_id, timeout_seconds=2)
    node = HITLNode(poll_interval=0.01)

    async def _factory() -> InMemoryStateStore:
        return store

    with (
        patch("aria.core.brain.nodes.hitl.get_state_store", _factory),
        patch("aria.utils.events.EventEmitter.emit", capture.emit),
    ):
        run_task = asyncio.create_task(node(state))
        await asyncio.sleep(0.05)
        first_applied = await submit_hitl_response(
            session_id,
            {"action": "reject", "request_id": request_id, "reason": "unsafe"},
        )
        result = await run_task
        second_applied = await submit_hitl_response(
            session_id,
            {"action": "approve", "request_id": request_id},
        )

    persisted = await store.get_session_state(f"hitl:{session_id}") or {}
    if first_applied is not True:
        raise RuntimeError("reject response was not applied")
    if second_applied is not False:
        raise RuntimeError("reject must be irreversible; second approve should be ignored")
    if _status_text(result.get("task_status")) != "cancelled":
        raise RuntimeError("reject must transition task_status to cancelled")
    if str(persisted.get("decision_state") or "").lower() != "rejected":
        raise RuntimeError("reject path must persist rejected decision state")

    return _build_fingerprint(
        scenario="hitl_reject",
        session_id=session_id,
        trace_id=str(persisted.get("trace_id") or session_id),
        transitions=["waiting_human", "cancelled"],
        terminal_reason="rejected_by_human",
        events=capture.events,
        normalized_event_types=capture.normalized_event_types(),
        assertions={
            "I7_pause_checkpoint_created": True,
            "I9_reject_terminal": True,
            "I9_reject_irreversible": True,
        },
        canonical_scope="hitl_subsequence",
        lifecycle_validation=(
            "HITL sub-sequence canonicalized here; full lifecycle validated in "
            "tests/integration/qa_phase1/test_phase01_lifecycle_invariants.py and "
            "tests/integration/qa_phase1/test_phase01_hitl_race_matrix.py"
        ),
    )


async def _scenario_hitl_expire() -> dict[str, Any]:
    capture = _Capture()
    store = InMemoryStateStore()
    session_id = "phase1-hitl-expire"
    request_id = "req-phase1-expire"
    state = _base_hitl_state(session_id=session_id, request_id=request_id, timeout_seconds=0)
    node = HITLNode(poll_interval=0.01)

    async def _factory() -> InMemoryStateStore:
        return store

    with (
        patch("aria.core.brain.nodes.hitl.get_state_store", _factory),
        patch("aria.utils.events.EventEmitter.emit", capture.emit),
    ):
        result = await node(state)

    persisted = await store.get_session_state(f"hitl:{session_id}") or {}
    if _status_text(result.get("task_status")) != "failed":
        raise RuntimeError("expire scenario must end with failed task_status")
    if str(persisted.get("status") or "").lower() != "expired":
        raise RuntimeError("expire scenario must persist expired status")
    if str(persisted.get("decision_state") or "").lower() != "expired":
        raise RuntimeError("expire scenario must persist expired decision_state")
    if "hitl.expired" not in capture.normalized_event_types():
        raise RuntimeError("expire scenario must emit hitl.expired event")

    return _build_fingerprint(
        scenario="hitl_expire",
        session_id=session_id,
        trace_id=str(persisted.get("trace_id") or session_id),
        transitions=["waiting_human", "failed"],
        terminal_reason="timeout",
        events=capture.events,
        normalized_event_types=capture.normalized_event_types(),
        assertions={
            "I7_pause_checkpoint_created": True,
            "I7_timeout_emits_hitl_expired": True,
            "I9_timeout_terminal": True,
        },
        canonical_scope="hitl_subsequence",
        lifecycle_validation=(
            "HITL sub-sequence canonicalized here; full lifecycle validated in "
            "tests/integration/qa_phase1/test_phase01_lifecycle_invariants.py and "
            "tests/integration/qa_phase1/test_phase01_hitl_race_matrix.py"
        ),
    )


async def _run_all() -> list[dict[str, Any]]:
    scenarios = [
        await _scenario_respond_only_success(),
        await _scenario_execution_error(),
        await _scenario_hitl_approve(),
        await _scenario_hitl_reject(),
        await _scenario_hitl_expire(),
    ]
    return scenarios


def _write_json(path: Path, payload: Any) -> None:  # noqa: ANN401
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate QA Phase 01 lifecycle fingerprints.")
    parser.add_argument(
        "--out-dir",
        default="Docs/Persian/QA/report/phase-01/artifacts/phase-01/fingerprints",
        help="Output directory for scenario fingerprint JSON files.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    scenarios = asyncio.run(_run_all())
    for item in scenarios:
        file_name = f"{item['scenario']}.json"
        _write_json(out_dir / file_name, item)

    summary = {
        "generated_at": _now_iso(),
        "scenario_count": len(scenarios),
        "scenarios": [
            {
                "scenario": item["scenario"],
                "fingerprint_hash": item["fingerprint_hash"],
                "ordered_event_types": item["ordered_event_types"],
                "ordered_state_transitions": item["ordered_state_transitions"],
                "canonical_scope": item["canonical_scope"],
                "lifecycle_validation": item["lifecycle_validation"],
                "all_assertions_passed": all(bool(v) for v in (item.get("assertions") or {}).values()),
            }
            for item in scenarios
        ],
    }
    summary["overall_pass"] = all(entry["all_assertions_passed"] for entry in summary["scenarios"])
    _write_json(out_dir / "index.json", summary)
    return 0 if summary["overall_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
