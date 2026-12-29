"""Background worker that enforces HITL timeout."""

from __future__ import annotations

import argparse
import asyncio
import random
import time
from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import uuid4

from aria.adapters.redis import get_state_store
from aria.config import get_settings
from aria.models.events import EventType
from aria.utils.events import EventEmitter, event_context
from aria.utils.logging import get_logger

logger = get_logger(__name__)

_EVENT_TIMEOUT_WORKER_STARTED = "HITL_TIMEOUT_WORKER_STARTED"
_EVENT_TIMEOUT_LEADER_ELECTED = "HITL_TIMEOUT_WORKER_LEADER_ELECTED"
_EVENT_TIMEOUT_LEADER_LOST = "HITL_TIMEOUT_WORKER_LEADER_LOST"
_EVENT_HITL_EXPIRED = "HITL_EXPIRED"
_EVENT_HITL_EXPIRE_SKIPPED = "HITL_EXPIRE_SKIPPED_ALREADY_RESOLVED"
_EVENT_HITL_EXPIRE_ERROR = "HITL_EXPIRE_ERROR"


@dataclass(slots=True)
class HITLTimeoutWorkerRuntimeConfig:
    enabled_in_api: bool
    dedicated_worker_enabled: bool
    poll_interval_seconds: int
    batch_size: int
    leader_lock_name: str
    leader_lock_ttl_seconds: int
    leader_renew_interval_seconds: int
    leader_renew_consecutive_failures_before_demote: int = 2
    leader_renew_jitter_ratio: float = 0.1
    jitter_ms: int = 250


class HITLTimeoutWorkerService:
    """Run HITL timeout enforcement with leader election and atomic transitions."""

    def __init__(
        self,
        config: HITLTimeoutWorkerRuntimeConfig,
        *,
        run_mode: str,
    ) -> None:
        self._config = config
        self._run_mode = str(run_mode)
        self._task: asyncio.Task[Any] | None = None
        self._stop_event = asyncio.Event()
        self._worker_id = f"{self._run_mode}:{uuid4().hex[:8]}"
        self._leader_owner = f"{self._worker_id}:{uuid4().hex[:8]}"
        self._leader_lock_token = ""
        self._leader_fencing_token = 0
        self._is_leader = False
        self._last_renew_ts = 0.0
        self._next_renew_due_ts = 0.0
        self._leader_renew_consecutive_failures = 0
        self._expired_count = 0
        self._skipped_count = 0
        self._expire_error_count = 0
        self._lock_renew_fail_count = 0
        self._lock_acquire_success_count = 0
        self._lock_acquire_fail_count = 0
        self._cas_conflict_retries = 0
        self._transition_dedup_hits = 0
        self._recovery_sweep_scanned = 0
        self._recovery_sweep_quarantined = 0

    @property
    def task(self) -> asyncio.Task[Any] | None:
        return self._task

    def metrics_snapshot(self) -> dict[str, int]:
        """Return worker counters for observability and tests."""
        return {
            "expired_count": int(self._expired_count),
            "skipped_count": int(self._skipped_count),
            "expire_error_count": int(self._expire_error_count),
            "lock_renew_fail_count": int(self._lock_renew_fail_count),
            "leader_renew_consecutive_failures": int(self._leader_renew_consecutive_failures),
            "lock_acquire_success_count": int(self._lock_acquire_success_count),
            "lock_acquire_fail_count": int(self._lock_acquire_fail_count),
            "cas_conflict_retries": int(self._cas_conflict_retries),
            "transition_dedup_hits": int(self._transition_dedup_hits),
            "recovery_sweep_scanned": int(self._recovery_sweep_scanned),
            "recovery_sweep_quarantined": int(self._recovery_sweep_quarantined),
            "leader_gauge": 1 if self._is_leader else 0,
        }

    def start(self) -> asyncio.Task[Any]:
        """Start timeout worker loop in background."""
        if self._task is not None and not self._task.done():
            return self._task
        self._stop_event.clear()
        self._task = asyncio.create_task(self.run_loop(), name=f"hitl_timeout_worker:{self._run_mode}")
        return self._task

    def stop(self) -> None:
        """Signal worker stop and cancel task."""
        self._stop_event.set()
        if self._task is not None and not self._task.done():
            self._task.cancel()

    async def run_loop(self) -> None:
        """Run timeout worker loop until stopped."""
        self._log_worker_event("info", _EVENT_TIMEOUT_WORKER_STARTED)
        try:
            while not self._stop_event.is_set():
                await self.run_once()
                wait_seconds = float(max(1, int(self._config.poll_interval_seconds)))
                jitter = max(0, int(self._config.jitter_ms)) / 1000.0
                if jitter > 0:
                    wait_seconds += random.uniform(0.0, jitter)
                try:
                    await asyncio.wait_for(self._stop_event.wait(), timeout=wait_seconds)
                except asyncio.TimeoutError:
                    continue
        except asyncio.CancelledError:
            raise
        finally:
            await self._release_leader_if_needed()

    async def run_once(self) -> dict[str, int | bool]:
        """Run one timeout enforcement iteration."""
        store = await get_state_store()
        now_ts = await self._resolve_now_ts(store)
        is_leader = await self._acquire_or_renew_leader(store, now_ts)
        if not is_leader:
            snapshot = self.metrics_snapshot()
            return {
                "leader": False,
                "processed": 0,
                "expired": 0,
                "skipped": 0,
                "lock_renew_fail_count": snapshot["lock_renew_fail_count"],
                "leader_gauge": snapshot["leader_gauge"],
            }

        await self._run_recovery_sweep_if_supported(store=store, now_ts=now_ts)
        due_sessions = await self._load_due_sessions(store, now_ts)
        expired = 0
        skipped = 0
        for session_id in due_sessions:
            try:
                outcome = await self._expire_session(store, session_id=session_id, now_ts=now_ts)
            except Exception as exc:  # noqa: BLE001
                self._expire_error_count += 1
                self._log_worker_event(
                    "error",
                    _EVENT_HITL_EXPIRE_ERROR,
                    session_id=session_id,
                    reason="exception",
                    error=str(exc),
                )
                continue

            changed = bool((outcome or {}).get("changed", False))
            if changed:
                expired += 1
                self._expired_count += 1
                await self._emit_hitl_expired(outcome)
            else:
                reason = str((outcome or {}).get("reason") or "")
                if reason in {"version_mismatch", "stale_fencing"}:
                    self._cas_conflict_retries += 1
                if reason == "transition_duplicate":
                    self._transition_dedup_hits += 1
                skipped += 1
                self._skipped_count += 1
                self._log_worker_event(
                    "info",
                    _EVENT_HITL_EXPIRE_SKIPPED,
                    session_id=str((outcome or {}).get("session_id") or session_id),
                    reason=str((outcome or {}).get("reason") or "already_resolved"),
                    previous_state=str((outcome or {}).get("previous_state") or ""),
                    new_state=str((outcome or {}).get("new_state") or ""),
                    trace_id=str((outcome or {}).get("trace_id") or ""),
                    hitl_request_id=str((outcome or {}).get("request_id") or ""),
                    step_id=str((outcome or {}).get("step_id") or ""),
                    call_id=str((outcome or {}).get("call_id") or ""),
                )

        snapshot = self.metrics_snapshot()
        return {
            "leader": True,
            "processed": len(due_sessions),
            "expired": expired,
            "skipped": skipped,
            "lock_renew_fail_count": snapshot["lock_renew_fail_count"],
            "leader_gauge": snapshot["leader_gauge"],
        }

    async def _resolve_now_ts(self, store: Any) -> float:  # noqa: ANN401
        if hasattr(store, "get_server_time"):
            try:
                return float(await store.get_server_time())
            except Exception as exc:  # noqa: BLE001
                self._log_worker_event(
                    "warning",
                    _EVENT_HITL_EXPIRE_ERROR,
                    reason="server_time_unavailable",
                    error=str(exc),
                )
        return time.time()

    async def _run_recovery_sweep_if_supported(self, *, store: Any, now_ts: float) -> None:  # noqa: ANN401
        if not hasattr(store, "hitl_recovery_sweep"):
            return
        configured_limit = int(getattr(getattr(store, "settings", object()), "recovery_sweep_limit", 0) or 0)
        limit = configured_limit if configured_limit > 0 else max(1, int(self._config.batch_size) * 4)
        try:
            summary = await store.hitl_recovery_sweep(now_ts=now_ts, limit=limit)
        except Exception as exc:  # noqa: BLE001
            self._log_worker_event(
                "warning",
                _EVENT_HITL_EXPIRE_ERROR,
                reason="recovery_sweep_failed",
                error=str(exc),
            )
            return
        scanned = int(summary.get("scanned", 0) or 0)
        quarantined = int(summary.get("quarantined", 0) or 0)
        self._recovery_sweep_scanned += scanned
        self._recovery_sweep_quarantined += quarantined

    async def _acquire_or_renew_leader(self, store: Any, now_ts: float) -> bool:  # noqa: ANN401
        lock_name = str(self._config.leader_lock_name)
        lock_ttl = max(2, int(self._config.leader_lock_ttl_seconds))
        lock_ttl_ms = lock_ttl * 1000

        if self._is_leader:
            if now_ts < self._next_renew_due_ts:
                return True
            renewed = False
            if hasattr(store, "renew_lock"):
                renewed = bool(
                    await store.renew_lock(
                        lock_name,
                        self._leader_owner,
                        lock_ttl,
                        token=self._leader_lock_token or None,
                    ),
                )
            if renewed:
                self._leader_renew_consecutive_failures = 0
                self._last_renew_ts = now_ts
                self._schedule_next_renew(now_ts)
                return True
            self._lock_renew_fail_count += 1
            self._leader_renew_consecutive_failures += 1

            # Verification retry: tolerate transient transport hiccups before demotion.
            verification_renewed = False
            if hasattr(store, "renew_lock"):
                try:
                    verification_renewed = bool(
                        await store.renew_lock(
                            lock_name,
                            self._leader_owner,
                            lock_ttl,
                            token=self._leader_lock_token or None,
                        ),
                    )
                except Exception as exc:  # noqa: BLE001
                    self._log_worker_event(
                        "warning",
                        _EVENT_HITL_EXPIRE_ERROR,
                        reason="leader_renew_verification_failed",
                        error=str(exc),
                    )
                    verification_renewed = False
            if verification_renewed:
                self._leader_renew_consecutive_failures = 0
                self._last_renew_ts = now_ts
                self._schedule_next_renew(now_ts)
                self._log_worker_event("info", _EVENT_TIMEOUT_LEADER_ELECTED, reason="renew_recovered_after_verification")
                return True

            demote_threshold = max(1, int(self._config.leader_renew_consecutive_failures_before_demote))
            if self._leader_renew_consecutive_failures < demote_threshold:
                self._next_renew_due_ts = float(now_ts) + 0.25
                self._log_worker_event(
                    "warning",
                    _EVENT_HITL_EXPIRE_ERROR,
                    reason="leader_renew_failed_transient",
                    consecutive_failures=self._leader_renew_consecutive_failures,
                    demote_threshold=demote_threshold,
                )
                return True

            self._is_leader = False
            self._last_renew_ts = 0.0
            self._next_renew_due_ts = 0.0
            self._leader_lock_token = ""
            self._leader_fencing_token = 0
            self._log_worker_event(
                "warning",
                _EVENT_TIMEOUT_LEADER_LOST,
                reason="renew_failed",
                consecutive_failures=self._leader_renew_consecutive_failures,
                demote_threshold=demote_threshold,
            )
            return False

        acquired = False
        if hasattr(store, "acquire_lock_lease"):
            lease = await store.acquire_lock_lease(
                lock_name,
                self._leader_owner,
                ttl_ms=lock_ttl_ms,
                max_attempts=1,
            )
            acquired = bool(getattr(lease, "acquired", bool(lease)))
            if acquired:
                self._leader_lock_token = str(getattr(lease, "token", "") or "")
                self._leader_fencing_token = int(getattr(lease, "fencing_token", 0) or 0)
        elif hasattr(store, "acquire_lock_with_owner"):
            acquired = bool(await store.acquire_lock_with_owner(lock_name, self._leader_owner, lock_ttl))
            self._leader_lock_token = ""
            self._leader_fencing_token = 0
        elif hasattr(store, "acquire_lock"):
            acquired = bool(await store.acquire_lock(lock_name, lock_ttl))
            self._leader_lock_token = ""
            self._leader_fencing_token = 0

        if acquired:
            self._is_leader = True
            self._last_renew_ts = now_ts
            self._leader_renew_consecutive_failures = 0
            self._schedule_next_renew(now_ts)
            self._lock_acquire_success_count += 1
            self._log_worker_event("info", _EVENT_TIMEOUT_LEADER_ELECTED)
            return True

        self._lock_acquire_fail_count += 1
        return False

    def _schedule_next_renew(self, now_ts: float) -> None:
        configured_interval = max(0.25, float(self._config.leader_renew_interval_seconds))
        safe_window_interval = max(0.25, float(self._config.leader_lock_ttl_seconds) * 0.5)
        # Keep renew within safe window, but permit earlier cadence when configured.
        base_interval = min(configured_interval, safe_window_interval)
        jitter_ratio = max(0.0, float(self._config.leader_renew_jitter_ratio))
        if jitter_ratio > 0:
            jitter_ratio = min(0.25, jitter_ratio)
            base_interval *= random.uniform(1.0 - jitter_ratio, 1.0 + jitter_ratio)
        self._next_renew_due_ts = float(now_ts) + max(0.25, base_interval)

    async def _release_leader_if_needed(self) -> None:
        if not self._is_leader:
            return
        try:
            store = await get_state_store()
            lock_name = str(self._config.leader_lock_name)
            if hasattr(store, "release_lock_with_owner"):
                await store.release_lock_with_owner(
                    lock_name,
                    self._leader_owner,
                    token=self._leader_lock_token or None,
                )
            elif hasattr(store, "release_lock"):
                await store.release_lock(lock_name)
        except Exception as exc:  # noqa: BLE001
            self._log_worker_event("warning", _EVENT_TIMEOUT_LEADER_LOST, reason="release_failed", error=str(exc))
        finally:
            self._is_leader = False
            self._last_renew_ts = 0.0
            self._next_renew_due_ts = 0.0
            self._leader_lock_token = ""
            self._leader_fencing_token = 0

    async def _load_due_sessions(self, store: Any, now_ts: float) -> list[str]:  # noqa: ANN401
        batch_size = max(1, int(self._config.batch_size))
        if hasattr(store, "hitl_pending_due"):
            due = await store.hitl_pending_due(now_ts, limit=batch_size)
            return [str(item) for item in due]

        # Legacy fallback when only set interface exists.
        sessions: list[str] = []
        if hasattr(store, "hitl_pending_smembers"):
            sessions = [str(item) for item in (await store.hitl_pending_smembers())]
        if not sessions:
            return []

        due_sessions: list[str] = []
        for session_id in sessions:
            hitl_state = await store.get_session_state(f"hitl:{session_id}")
            if not isinstance(hitl_state, dict):
                continue
            if str(hitl_state.get("status") or "").strip().lower() != "pending":
                continue
            expires_at = hitl_state.get("expires_at")
            if expires_at is None:
                created_at_str = hitl_state.get("created_at")
                request = hitl_state.get("request") or {}
                timeout_seconds = int(request.get("timeout_seconds") or 300)
                if isinstance(created_at_str, str) and created_at_str:
                    try:
                        created_at = datetime.fromisoformat(created_at_str.replace("Z", "+00:00"))
                        expires_at = created_at.timestamp() + timeout_seconds
                    except (TypeError, ValueError):
                        expires_at = None
            if expires_at is None:
                continue
            if float(expires_at) <= float(now_ts):
                due_sessions.append(session_id)
            if hasattr(store, "hitl_pending_add"):
                try:
                    await store.hitl_pending_add(session_id, expires_at=float(expires_at))
                except TypeError:
                    await store.hitl_pending_add(session_id)
            if len(due_sessions) >= batch_size:
                break
        return due_sessions

    async def _expire_session(self, store: Any, *, session_id: str, now_ts: float) -> dict[str, Any]:  # noqa: ANN401
        if hasattr(store, "hitl_expire_if_pending"):
            transition_id = f"hitl-expire:{session_id}:{int(float(now_ts) * 1000)}"
            try:
                return dict(
                    await store.hitl_expire_if_pending(
                        session_id,
                        now_ts,
                        transition_id=transition_id,
                        fencing_token=self._leader_fencing_token or None,
                    ),
                )
            except TypeError:
                return dict(await store.hitl_expire_if_pending(session_id, now_ts))

        key = f"hitl:{session_id}"
        current = await store.get_session_state(key)
        if not isinstance(current, dict):
            return {
                "changed": False,
                "session_id": session_id,
                "reason": "missing",
                "previous_state": "",
                "new_state": "",
            }
        previous = str(current.get("status") or "")
        if previous != "pending":
            if hasattr(store, "hitl_pending_remove"):
                await store.hitl_pending_remove(session_id)
            request = current.get("request") if isinstance(current.get("request"), dict) else {}
            return {
                "changed": False,
                "session_id": session_id,
                "reason": "already_resolved",
                "previous_state": previous,
                "new_state": previous,
                "trace_id": str(current.get("trace_id") or ""),
                "request_id": str((request or {}).get("request_id") or ""),
                "step_id": str(current.get("step_id") or ""),
                "call_id": str(current.get("call_id") or ""),
            }

        request = current.get("request") if isinstance(current.get("request"), dict) else {}
        current["status"] = "expired"
        current["decision_state"] = "expired"
        current["expired_at"] = float(now_ts)
        current.setdefault("response", {"status": "timeout"})
        await store.set_session_state(key, current)
        if hasattr(store, "hitl_pending_remove"):
            await store.hitl_pending_remove(session_id)
        return {
            "changed": True,
            "session_id": session_id,
            "reason": "expired",
            "previous_state": previous,
            "new_state": "expired",
            "trace_id": str(current.get("trace_id") or ""),
            "request_id": str((request or {}).get("request_id") or ""),
            "step_id": str(current.get("step_id") or ""),
            "call_id": str(current.get("call_id") or ""),
        }

    async def _emit_hitl_expired(self, outcome: dict[str, Any]) -> None:
        session_id = str(outcome.get("session_id") or "")
        if not session_id:
            return
        trace_id = str(outcome.get("trace_id") or "").strip() or None
        request_id = str(outcome.get("request_id") or "")
        step_id = str(outcome.get("step_id") or "")
        call_id = str(outcome.get("call_id") or "")

        payload = {
            "session_id": session_id,
            "request_id": request_id,
            "reason": "timeout",
            "error": "Human response timeout",
            "step_id": step_id or None,
            "call_id": call_id or None,
        }
        metadata = {
            "event_code": _EVENT_HITL_EXPIRED,
            "reason_code": "hitl_timeout",
            "hitl_request_id": request_id,
            "step_id": step_id,
            "call_id": call_id,
            "worker_id": self._worker_id,
            "run_mode": self._run_mode,
        }

        try:
            async with event_context(session_id=session_id, trace_id=trace_id):
                try:
                    await EventEmitter.emit(EventType.HITL_EXPIRED, payload, metadata=metadata)
                except TypeError:
                    # Backward compatibility for legacy tests/mocks without metadata parameter.
                    await EventEmitter.emit(EventType.HITL_EXPIRED, payload)
        except Exception as exc:  # noqa: BLE001
            self._log_worker_event(
                "error",
                _EVENT_HITL_EXPIRE_ERROR,
                session_id=session_id,
                trace_id=trace_id or "",
                hitl_request_id=request_id,
                step_id=step_id,
                call_id=call_id,
                reason="emit_failed",
                error=str(exc),
            )
            return

        self._log_worker_event(
            "info",
            _EVENT_HITL_EXPIRED,
            session_id=session_id,
            trace_id=trace_id or "",
            hitl_request_id=request_id,
            step_id=step_id,
            call_id=call_id,
            reason="timeout",
        )

    def _log_worker_event(self, level: str, event_code: str, **context: Any) -> None:
        payload = {
            "event_code": str(event_code),
            "worker_id": self._worker_id,
            "owner": self._leader_owner,
            "leader_fencing_token": int(self._leader_fencing_token),
            "run_mode": self._run_mode,
        }
        payload.update(self.metrics_snapshot())
        payload.update({k: v for k, v in context.items() if v is not None})
        log_method = getattr(logger, str(level), logger.info)
        log_method("HITL timeout worker event", **payload)


def _build_runtime_config(*, run_mode: str) -> HITLTimeoutWorkerRuntimeConfig:
    settings = get_settings()
    api_settings = settings.api
    worker_cfg = api_settings.hitl_timeout_worker
    dedicated_enabled = bool(worker_cfg.dedicated_worker_enabled)
    leader_lock_ttl_seconds = max(3, int(worker_cfg.leader_lock_ttl_seconds))
    leader_renew_interval_seconds = max(1, int(worker_cfg.leader_renew_interval_seconds))
    env_name = str(getattr(settings, "env", "development") or "development").strip().lower()
    safe_renew_limit = max(1, (leader_lock_ttl_seconds - 1) // 2)
    if leader_renew_interval_seconds > safe_renew_limit:
        reason = "leader_renew_interval_must_be_less_than_half_of_lock_ttl"
        if env_name == "production":
            msg = (
                "Invalid HITL timeout worker config in production: "
                f"leader_renew_interval_seconds={leader_renew_interval_seconds} "
                f"must be <= {safe_renew_limit} when leader_lock_ttl_seconds={leader_lock_ttl_seconds}."
            )
            raise RuntimeError(msg)
        logger.warning(
            "Adjusted unsafe HITL timeout worker timing in non-production",
            event_code=_EVENT_TIMEOUT_WORKER_STARTED,
            reason=reason,
            env=env_name,
            configured_leader_lock_ttl_seconds=leader_lock_ttl_seconds,
            configured_leader_renew_interval_seconds=leader_renew_interval_seconds,
            corrected_leader_renew_interval_seconds=safe_renew_limit,
            run_mode=run_mode,
        )
        leader_renew_interval_seconds = safe_renew_limit

    if str(run_mode) == "dedicated" and not dedicated_enabled:
        logger.warning(
            "Dedicated HITL worker started while config flag is disabled",
            event_code=_EVENT_TIMEOUT_WORKER_STARTED,
            run_mode=run_mode,
            reason="dedicated_worker_disabled_in_config",
        )
    return HITLTimeoutWorkerRuntimeConfig(
        enabled_in_api=bool(worker_cfg.enabled_in_api),
        dedicated_worker_enabled=dedicated_enabled,
        poll_interval_seconds=max(1, int(worker_cfg.poll_interval_seconds)),
        batch_size=max(1, int(worker_cfg.batch_size)),
        leader_lock_name=str(worker_cfg.leader_lock_name or "hitl_timeout_leader_lock"),
        leader_lock_ttl_seconds=leader_lock_ttl_seconds,
        leader_renew_interval_seconds=leader_renew_interval_seconds,
        leader_renew_consecutive_failures_before_demote=max(
            1,
            int(getattr(worker_cfg, "leader_renew_consecutive_failures_before_demote", 2) or 2),
        ),
        leader_renew_jitter_ratio=max(0.0, float(getattr(worker_cfg, "leader_renew_jitter_ratio", 0.1))),
        jitter_ms=max(0, int(worker_cfg.jitter_ms)),
    )


_timeout_service: HITLTimeoutWorkerService | None = None


def start_hitl_timeout_worker(*, run_mode: str = "api") -> asyncio.Task[Any] | None:
    """Start the HITL timeout worker (API mode by default)."""
    global _timeout_service
    config = _build_runtime_config(run_mode=run_mode)
    if str(run_mode) == "api" and not config.enabled_in_api:
        logger.info(
            "HITL timeout worker disabled in API mode",
            event_code=_EVENT_TIMEOUT_WORKER_STARTED,
            run_mode=run_mode,
            reason="disabled_in_api",
        )
        return None

    if _timeout_service is not None and _timeout_service.task is not None and not _timeout_service.task.done():
        return _timeout_service.task

    _timeout_service = HITLTimeoutWorkerService(config, run_mode=run_mode)
    return _timeout_service.start()


def stop_hitl_timeout_worker() -> None:
    """Stop running HITL timeout worker if active."""
    global _timeout_service
    if _timeout_service is None:
        return
    service = _timeout_service
    _timeout_service = None
    service.stop()


def get_hitl_timeout_worker_service() -> HITLTimeoutWorkerService | None:
    """Return current singleton timeout worker service (if started)."""
    return _timeout_service


async def _enforce_expired_hitl(session_id: str) -> None:
    """Compatibility helper for tests: expire one HITL session if pending."""
    config = _build_runtime_config(run_mode="api")
    service = HITLTimeoutWorkerService(config, run_mode="api")
    store = await get_state_store()
    now_ts = await service._resolve_now_ts(store)  # noqa: SLF001
    outcome = await service._expire_session(store, session_id=session_id, now_ts=now_ts)  # noqa: SLF001
    if bool((outcome or {}).get("changed", False)):
        await service._emit_hitl_expired(outcome)  # noqa: SLF001


async def _run_timeout_loop() -> None:
    """Compatibility loop wrapper for legacy tests and call sites."""
    config = _build_runtime_config(run_mode="api")
    service = HITLTimeoutWorkerService(config, run_mode="api")
    await service.run_loop()


async def run_dedicated_worker(*, once: bool = False) -> None:
    """Run timeout worker in dedicated-process mode."""
    config = _build_runtime_config(run_mode="dedicated")
    service = HITLTimeoutWorkerService(config, run_mode="dedicated")
    if once:
        await service.run_once()
        return
    task = service.start()
    try:
        await task
    except asyncio.CancelledError:
        raise


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="ARIA HITL timeout worker")
    parser.add_argument("--mode", choices=["api", "dedicated"], default="dedicated")
    parser.add_argument("--once", action="store_true", help="Run one iteration and exit")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_arg_parser()
    args = parser.parse_args(argv)

    if args.mode == "api":
        logger.warning(
            "API mode CLI is not supported; use --mode dedicated",
            event_code=_EVENT_TIMEOUT_WORKER_STARTED,
            run_mode="api",
            reason="unsupported_cli_mode",
        )
        return 1

    asyncio.run(run_dedicated_worker(once=bool(args.once)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
