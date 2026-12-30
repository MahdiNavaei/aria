"""WebSocket server for ARIA UI."""

from __future__ import annotations

import asyncio
import contextlib
import hashlib
import json
import time
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from fastapi import FastAPI, WebSocket, WebSocketDisconnect

from aria.adapters.redis import get_state_store
from aria.api.auth import (
    extract_api_token,
    hitl_approval_binding_valid,
    websocket_response_subprotocol,
)
from aria.api.task_history import record_task_history_state
from aria.api.task_runtime import (
    ensure_task_dependencies,
    execute_prepared_task,
    map_status_for_ws_ui,
    prepare_task_execution,
    resolve_task_domain,
    task_result_state_fields,
)
from aria.api.websocket.screenshot_stream import get_screenshot_streamer
from aria.config import get_settings
from aria.core.brain import get_brain
from aria.core.brain.nodes.hitl import submit_hitl_response
from aria.core.mcp.task_bootstrap import ensure_mcp_ready_for_task
from aria.events.bus import close_event_bus, get_event_bus
from aria.models.events import EventEnvelope, EventType
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class ConnectionManager:
    """Manage WebSocket connections and subscriptions."""

    def __init__(self, max_connections: int = 100) -> None:
        """Initialize connection manager with a maximum connection limit."""
        self._max_connections = max_connections
        self.active_connections: dict[WebSocket, str] = {}
        self._trace_ids: dict[WebSocket, str] = {}
        self._request_ids: dict[WebSocket, str] = {}
        self._tenant_ids: dict[WebSocket, str] = {}
        self._subscriptions: dict[WebSocket, set[str]] = {}
        self._last_pong_ts: dict[WebSocket, float] = {}
        self._last_event_type: dict[WebSocket, str] = {}
        self._lock = asyncio.Lock()

    async def connect(
        self,
        websocket: WebSocket,
        session_id: str,
        *,
        trace_id: str,
        request_id: str,
        tenant_id: str,
        subprotocol: str | None = None,
    ) -> bool:
        """Accept and register a websocket connection."""
        # The previous socket can be gone while its task is still active.
        # A caller-selected connection ID is not a transferable ownership token.
        active_task = await _active_task_for_connection(session_id)
        if active_task and not await _session_owned_by(active_task, tenant_id):
            await websocket.close(code=4403, reason="ws_tenant_session_mismatch")
            return False
        async with self._lock:
            if len(self.active_connections) >= self._max_connections:
                await websocket.close(code=1001)
                return False

            for conn, conn_session in self.active_connections.items():
                if conn_session != session_id:
                    continue
                if str(self._tenant_ids.get(conn) or "") != str(tenant_id or ""):
                    await websocket.close(code=4403, reason="ws_tenant_session_mismatch")
                    return False

            await websocket.accept(subprotocol=subprotocol)
            self.active_connections[websocket] = session_id
            self._trace_ids[websocket] = trace_id
            self._request_ids[websocket] = request_id
            self._tenant_ids[websocket] = str(tenant_id or "")
            self._subscriptions[websocket] = set()
            self._last_pong_ts[websocket] = time.monotonic()
            self._last_event_type[websocket] = "connected"

        logger.info(
            "ws_connect",
            session_id=session_id,
            session_hash=_session_hash(session_id),
            run_id=session_id,
            trace_id=trace_id,
            request_id=request_id,
            tenant_id=str(tenant_id or ""),
        )
        return True

    def disconnect(self, websocket: WebSocket, *, reason: str = "disconnect") -> None:
        """Remove a websocket connection."""
        session_id = self.active_connections.pop(websocket, None)
        trace_id = self._trace_ids.pop(websocket, None)
        request_id = self._request_ids.pop(websocket, None)
        tenant_id = self._tenant_ids.pop(websocket, None)
        self._subscriptions.pop(websocket, None)
        self._last_pong_ts.pop(websocket, None)
        last_event_type = self._last_event_type.pop(websocket, None)
        if session_id:
            logger.info(
                "ws_disconnect",
                session_id=session_id,
                session_hash=_session_hash(session_id),
                run_id=session_id,
                trace_id=trace_id or session_id,
                request_id=request_id,
                tenant_id=tenant_id,
                reason=reason,
                last_event_type=last_event_type,
            )

    async def subscribe(self, websocket: WebSocket, topics: list[str]) -> None:
        """Subscribe a websocket to topics."""
        if websocket not in self._subscriptions:
            self._subscriptions[websocket] = set()
        self._subscriptions[websocket].update(topics)

    def tenant_for(self, websocket: WebSocket) -> str | None:
        """Return tenant id for one websocket connection."""
        value = str(self._tenant_ids.get(websocket) or "").strip()
        return value or None

    def mark_pong(self, websocket: WebSocket) -> None:
        """Update last pong timestamp for one connection."""
        self._last_pong_ts[websocket] = time.monotonic()

    def pong_age_seconds(self, websocket: WebSocket) -> float | None:
        """Return seconds since last pong for one connection."""
        ts = self._last_pong_ts.get(websocket)
        if ts is None:
            return None
        return max(0.0, time.monotonic() - ts)

    async def broadcast(self, message: dict[str, Any]) -> None:
        """Broadcast a task event only to its authenticated owner."""
        task_id = str(message.get("session_id") or "").strip()
        if not task_id:
            return

        disconnected: list[WebSocket] = []
        for connection in list(self.active_connections.keys()):
            principal_id = str(self._tenant_ids.get(connection) or "").strip()
            if not principal_id or not await _session_owned_by(task_id, principal_id):
                continue
            sent = await self._safe_send(connection, message)
            if not sent:
                disconnected.append(connection)

        for connection in disconnected:
            self.disconnect(connection, reason="send_failed")

    async def send_to_session(self, session_id: str, message: dict[str, Any]) -> None:
        """Send task messages only to connections authenticated as that task's owner."""
        message_type = str(message.get("type") or "")
        if message_type not in {"connected", "ping", "pong"}:
            task_id = str(message.get("session_id") or session_id).strip()
            if not task_id:
                return
            disconnected: list[WebSocket] = []
            for connection, conn_session in list(self.active_connections.items()):
                if conn_session != session_id:
                    continue
                principal_id = str(self._tenant_ids.get(connection) or "").strip()
                if not principal_id or not await _session_owned_by(task_id, principal_id):
                    continue
                sent = await self._safe_send(connection, message)
                if not sent:
                    disconnected.append(connection)
            for connection in disconnected:
                self.disconnect(connection, reason="send_failed")
            return

        disconnected = []
        for connection, conn_session in list(self.active_connections.items()):
            if conn_session != session_id:
                continue
            sent = await self._safe_send(connection, message)
            if not sent:
                disconnected.append(connection)
        for connection in disconnected:
            self.disconnect(connection, reason="send_failed")

    async def send_to_subscribers(self, topic: str, message: dict[str, Any]) -> None:
        """Send a topic event only to sockets owned by the event's principal."""
        session_id = str(message.get("session_id") or "").strip()
        if not session_id:
            return
        disconnected: list[WebSocket] = []
        for connection, topics in list(self._subscriptions.items()):
            if topic not in topics and "*" not in topics:
                continue
            principal_id = str(self._tenant_ids.get(connection) or "").strip()
            if not principal_id or not await _session_owned_by(session_id, principal_id):
                continue
            sent = await self._safe_send(connection, message)
            if not sent:
                disconnected.append(connection)

        for connection in disconnected:
            self.disconnect(connection, reason="send_failed")

    async def send_ping(self, websocket: WebSocket, session_id: str) -> bool:
        """Send application-level ping to one websocket."""
        return await self._safe_send(
            websocket,
            {
                "type": "ping",
                "session_id": session_id,
                "timestamp": _now_iso(),
            },
        )

    async def _safe_send(self, websocket: WebSocket, message: dict[str, Any]) -> bool:
        """Send one websocket message defensively without crashing loop."""
        if websocket not in self.active_connections:
            return False
        prepared = _prepare_ws_message(message, max_bytes=_MAX_WS_MESSAGE_BYTES)
        try:
            await websocket.send_json(prepared)
            event_type = str(prepared.get("type") or "unknown")
            self._last_event_type[websocket] = event_type
            return True
        except (RuntimeError, WebSocketDisconnect, ConnectionResetError):
            self.disconnect(websocket, reason="send_failed")
            return False
        except Exception as exc:  # noqa: BLE001
            session_id = self.active_connections.get(websocket)
            trace_id = self._trace_ids.get(websocket)
            request_id = self._request_ids.get(websocket)
            logger.warning(
                "ws_error",
                session_id=session_id,
                session_hash=_session_hash(session_id),
                run_id=session_id,
                trace_id=trace_id or session_id,
                request_id=request_id,
                error=str(exc),
                last_event_type=self._last_event_type.get(websocket),
            )
            return True


settings = get_settings().api.websocket
manager = ConnectionManager(max_connections=settings.max_connections)

async def _session_owned_by(session_id: str, principal_id: str) -> bool:
    """Fail closed when a task/session has no stored owner or state is unavailable."""
    if not session_id or not principal_id:
        return False
    try:
        store = await get_state_store()
        state = await store.get_session_state(session_id)
    except Exception as exc:  # noqa: BLE001
        logger.warning("WebSocket ownership lookup failed", error=str(exc))
        return False
    owner_id = str((state or {}).get("owner_id") or (state or {}).get("user_id") or "").strip()
    return bool(state and owner_id and owner_id == principal_id)

_MAX_WS_MESSAGE_BYTES = 256_000
_EXECUTOR_START_TIMEOUT_SECONDS = 15
_HEARTBEAT_TIMEOUT_SECONDS = max(int(settings.ping_interval) * 2, 15)
_HEARTBEAT_INTERVAL_SECONDS = max(int(settings.ping_interval), 1)
# Global flag for event consumer
_event_consumer_task: asyncio.Task[None] | None = None
_topic_consumer_tasks: list[asyncio.Task[None]] = []
_session_lifecycle: dict[str, dict[str, Any]] = {}
_session_lifecycle_lock = asyncio.Lock()
_connection_active_tasks: dict[str, str] = {}
_task_connection_sessions: dict[str, str] = {}
_task_session_lock = asyncio.Lock()


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


def _session_hash(session_id: str | None) -> str:
    value = str(session_id or "")
    if not value:
        return "unknown"
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:12]


def _new_task_id() -> str:
    return uuid4().hex


async def _register_connection_task(connection_session_id: str, task_id: str) -> None:
    async with _task_session_lock:
        _connection_active_tasks[connection_session_id] = task_id
        _task_connection_sessions[task_id] = connection_session_id


async def _active_task_for_connection(connection_session_id: str) -> str | None:
    async with _task_session_lock:
        return _connection_active_tasks.get(connection_session_id)


async def _connection_for_task(task_id: str) -> str | None:
    async with _task_session_lock:
        return _task_connection_sessions.get(task_id)


def _resolve_ws_correlation_ids(
    websocket: WebSocket,
    *,
    session_id_hint: str | None = None,
    tenant_id_hint: str | None = None,
) -> tuple[str, str, str]:
    """Resolve session/trace/request IDs from headers/query params with safe defaults."""
    header_trace = str(websocket.headers.get("x-trace-id") or "").strip()
    header_session = str(websocket.headers.get("x-session-id") or "").strip()
    header_request = str(websocket.headers.get("x-request-id") or "").strip()

    query_trace = str(websocket.query_params.get("trace_id") or "").strip()
    query_session = str(websocket.query_params.get("session_id") or "").strip()
    query_request = str(websocket.query_params.get("request_id") or "").strip()

    fallback_session_id = str(uuid4())
    if (
        bool(getattr(settings, "enforce_tenant_isolation", False))
        and str(tenant_id_hint or "").strip()
        and not (header_session or query_session or str(session_id_hint or "").strip())
    ):
        fallback_session_id = f"{str(tenant_id_hint).strip()}:{fallback_session_id}"
    session_id = header_session or query_session or str(session_id_hint or "").strip() or fallback_session_id
    trace_id = header_trace or query_trace or str(uuid4())
    request_id = header_request or query_request or str(uuid4())
    return session_id, trace_id, request_id


def _websocket_token(websocket: WebSocket) -> str:
    """Read an API key from a header or browser subprotocol, never a URL."""
    return extract_api_token(
        api_key_header=websocket.headers.get("x-api-key"),
        authorization_header=websocket.headers.get("authorization"),
        subprotocols=websocket.scope.get("subprotocols", []),
    )


def _resolve_ws_tenant_id(websocket: WebSocket) -> str:
    """Resolve tenant identity only from the authenticated API key."""
    from aria.api.auth import authenticate_api_token  # noqa: PLC0415

    principal = authenticate_api_token(
        _websocket_token(websocket),
        dict(get_settings().api.auth.tokens or {}),
    )
    return principal.user_id if principal is not None else ""


def _authorize_ws_connection(websocket: WebSocket) -> tuple[bool, str | None]:
    """Require an API key mapped to a configured principal for every socket."""
    if not _resolve_ws_tenant_id(websocket):
        return False, "ws_auth_required"
    return True, None


def _authorize_tenant_session_binding(
    *,
    session_id: str,
    tenant_id: str,
) -> tuple[bool, str | None]:
    """Optional tenant/session binding guard for websocket routes."""
    if not bool(getattr(settings, "enforce_tenant_isolation", False)):
        return True, None

    tenant = str(tenant_id or "").strip()
    if not tenant:
        return False, "ws_tenant_missing"

    expected_prefix = f"{tenant}:"
    if not str(session_id or "").startswith(expected_prefix):
        return False, "ws_tenant_session_mismatch"

    return True, None


def _prepare_ws_message(message: dict[str, Any], *, max_bytes: int) -> dict[str, Any]:
    """Prepare outbound websocket message safely for serialization/size limits."""
    try:
        serialized = json.dumps(message, ensure_ascii=False, default=str)
    except Exception:  # noqa: BLE001
        digest = hashlib.sha256(repr(message).encode("utf-8")).hexdigest()
        return {
            "type": "error",
            "message": "ws_message_serialization_failed",
            "payload_digest": digest,
        }

    if len(serialized.encode("utf-8")) <= max_bytes:
        return message

    digest = hashlib.sha256(serialized.encode("utf-8")).hexdigest()
    data = message.get("data") if isinstance(message.get("data"), dict) else {}
    return {
        "type": str(message.get("type") or "event"),
        "event_type": str(message.get("event_type") or ""),
        "session_id": str(message.get("session_id") or ""),
        "timestamp": str(message.get("timestamp") or _now_iso()),
        "data": {
            "truncated": True,
            "reason": "ws_message_too_large",
            "size_bytes": len(serialized.encode("utf-8")),
            "payload_digest": digest,
            "payload_keys": list(data.keys())[:10],
        },
    }


def _new_lifecycle_snapshot() -> dict[str, Any]:
    return {
        "phase": "idle",
        "ui_status": "idle",
        "started": False,
        "terminal": False,
        "error_code": None,
    }


def _reduce_lifecycle_snapshot(
    current: dict[str, Any] | None,
    *,
    incoming_status: str,
    start_ack: bool = False,
) -> dict[str, Any]:
    """Reduce lifecycle transitions while tolerating out-of-order events."""
    snapshot = dict(current or _new_lifecycle_snapshot())
    incoming = str(incoming_status or "").strip().lower()

    if snapshot.get("terminal"):
        if incoming == "failed" and snapshot.get("phase") == "completed":
            snapshot["phase"] = "failed"
            snapshot["ui_status"] = "failed"
            snapshot["error_code"] = "terminal_failed_after_completed"
        return snapshot

    if incoming in {"submitted", "queued"}:
        snapshot["phase"] = "submitted"
        snapshot["ui_status"] = "running"
        return snapshot

    if start_ack or incoming == "running":
        snapshot["phase"] = "running"
        snapshot["ui_status"] = "running"
        snapshot["started"] = True
        return snapshot

    if incoming == "completed":
        if not snapshot.get("started"):
            snapshot["phase"] = "failed"
            snapshot["ui_status"] = "failed"
            snapshot["error_code"] = "terminal_without_start_ack"
        else:
            snapshot["phase"] = "completed"
            snapshot["ui_status"] = "completed"
        snapshot["terminal"] = True
        return snapshot

    if incoming == "failed":
        snapshot["phase"] = "failed"
        snapshot["ui_status"] = "failed"
        snapshot["terminal"] = True
        return snapshot

    if incoming in {"cancelled", "stopped"}:
        snapshot["phase"] = "cancelled"
        snapshot["ui_status"] = "cancelled"
        snapshot["terminal"] = True
        return snapshot

    if incoming == "idle":
        snapshot["phase"] = "failed"
        snapshot["ui_status"] = "failed"
        snapshot["terminal"] = True
        snapshot["error_code"] = "ended_idle_without_failure"
        return snapshot

    return snapshot


async def _reset_session_lifecycle(session_id: str) -> None:
    async with _session_lifecycle_lock:
        _session_lifecycle.pop(session_id, None)


async def _set_session_error_code(session_id: str, error_code: str | None) -> dict[str, Any]:
    async with _session_lifecycle_lock:
        snapshot = dict(_session_lifecycle.get(session_id) or _new_lifecycle_snapshot())
        snapshot["error_code"] = str(error_code) if error_code else None
        _session_lifecycle[session_id] = snapshot
    return snapshot


async def _session_status_message(session_id: str) -> dict[str, Any] | None:
    async with _session_lifecycle_lock:
        snapshot = dict(_session_lifecycle.get(session_id) or {})
    if not snapshot:
        return None
    return {
        "type": "status",
        "session_id": session_id,
        "data": {
            "status": snapshot.get("ui_status", "idle"),
            "phase": snapshot.get("phase", "idle"),
            "error_code": snapshot.get("error_code"),
            "recovered": True,
        },
    }


async def _transition_session_lifecycle(
    session_id: str,
    *,
    incoming_status: str,
    start_ack: bool = False,
) -> dict[str, Any]:
    async with _session_lifecycle_lock:
        current = _session_lifecycle.get(session_id)
        snapshot = _reduce_lifecycle_snapshot(
            current,
            incoming_status=incoming_status,
            start_ack=start_ack,
        )
        _session_lifecycle[session_id] = snapshot
    return snapshot


async def _map_event_to_ws_message(event: EventEnvelope) -> dict[str, Any]:
    """Map one EventEnvelope to a websocket message shape."""
    ws_message: dict[str, Any] = {
        "type": "event",
        "event_type": event.event_type.value,
        "event_id": event.event_id,
        "event_key": event.event_key or event.event_id,
        "session_id": event.session_id,
        "timestamp": event.produced_at.isoformat(),
        "data": event.payload,
    }

    if event.event_type == EventType.EYE_PERCEPTION_COMPLETED:
        image = event.payload.get("image_base64")
        if image:
            ws_message["type"] = "screenshot"
            ws_message["data"] = {
                "image": image,
                "page_info": {
                    "url": event.payload.get("url"),
                    "title": event.payload.get("title"),
                },
            }
    elif event.event_type == EventType.HUMAN_ACTION_RECEIVED:
        payload = event.payload or {}
        if payload.get("request_id"):
            ws_message["type"] = "hitl.pending_created"
            ws_message["data"] = {
                "request_id": payload.get("request_id"),
                "reason": payload.get("reason", "unknown"),
                "context": payload.get("context", {}),
                "options": payload.get("options"),
                "timeout": payload.get("timeout_seconds") or 60,
                "user_explanation": payload.get("user_explanation"),
                "action_summary": payload.get("action_summary"),
                "risk_description": payload.get("risk_description"),
                "if_approved": payload.get("if_approved"),
                "if_rejected": payload.get("if_rejected"),
                "severity": "medium",
                "task_id": event.session_id,
                "risk_level": payload.get("risk_level", "medium"),
                "valid_actions": payload.get("valid_actions") or ["approve", "reject", "retry"],
            }
        elif payload.get("action_type") == "hitl_request":
            ws_message["type"] = "hitl_request"
    elif event.event_type == EventType.BRAIN_STEP_COMPLETED:
        ws_message["type"] = "step"
    elif event.event_type == EventType.HITL_EXPIRED:
        ws_message["type"] = "hitl.expired"
        ws_message["data"] = {
            "session_id": event.session_id,
            "reason": event.payload.get("reason", "timeout"),
            "error": event.payload.get("error"),
        }
    elif event.event_type == EventType.ASSISTANT_MESSAGE:
        message_text = str(
            event.payload.get("message")
            or event.payload.get("content")
            or event.payload.get("text")
            or "",
        ).strip()
        ws_message["type"] = "assistant.message"
        ws_message["data"] = {
            "message": message_text,
            "run_id": event.payload.get("run_id"),
            "domain": event.payload.get("domain"),
            "source": event.payload.get("source"),
        }
    elif event.event_type in (
        EventType.SESSION_STARTED,
        EventType.SESSION_ENDED,
    ):
        ws_message["type"] = "status"
        payload_status = _map_task_status_for_ui(event.payload.get("status"))
        lifecycle = await _transition_session_lifecycle(
            event.session_id,
            incoming_status=("running" if event.event_type == EventType.SESSION_STARTED else payload_status),
            start_ack=(event.event_type == EventType.SESSION_STARTED),
        )
        ws_message["data"] = {
            "status": lifecycle["ui_status"],
            "phase": lifecycle["phase"],
            "start_ack": bool(event.event_type == EventType.SESSION_STARTED),
            "error_code": lifecycle.get("error_code"),
            "run_id": event.payload.get("run_id"),
            "last_response": event.payload.get("last_response"),
        }

    return ws_message


def _spawn_background_task(coro: Any, *, name: str) -> asyncio.Task[None]:  # noqa: ANN401
    """Create a background task and log uncaught exceptions."""
    task: asyncio.Task[None] = asyncio.create_task(coro)

    def _on_done(done_task: asyncio.Task[None]) -> None:
        with contextlib.suppress(asyncio.CancelledError):
            exc = done_task.exception()
            if exc is not None:
                logger.exception("Background task failed", task_name=name, error=str(exc))

    task.add_done_callback(_on_done)
    return task


async def _event_consumer_loop() -> None:
    """Background task that consumes Kafka events and forwards to WebSocket clients.

    Subscribes to relevant topics and broadcasts events to connected clients.
    """
    logger.info("Starting WebSocket event consumer loop")

    # Topics to consume from
    topics = [
        "aria.brain.events",
        "aria.hand.events",
        "aria.eye.events",
        "aria.session.events",
        "aria.hitl.events",
    ]

    bus = None
    local_consumer_tasks: list[asyncio.Task[None]] = []

    try:
        bus = await get_event_bus()

        async def handle_event(event: EventEnvelope) -> None:
            """Handle incoming Kafka event and forward to WebSocket clients."""
            try:
                ws_message = await _map_event_to_ws_message(event)

                # Send to session-specific clients first. Task events are keyed by
                # fresh run IDs; route them to the originating WebSocket session.
                if event.session_id:
                    target_session_id = await _connection_for_task(event.session_id)
                    await manager.send_to_session(target_session_id or event.session_id, ws_message)
                # Events without a persisted task session have no proven owner and
                # are deliberately not delivered to authenticated user sockets.

                # Also send to topic subscribers, with per-principal ownership checks.
                topic = f"aria.{event.event_type.value.split('.')[0]}.events"
                await manager.send_to_subscribers(topic, ws_message)

            except Exception as exc:  # noqa: BLE001
                logger.debug("Failed to forward event to WebSocket", error=str(exc))

        # Subscribe to topics and process events
        for topic in topics:
            try:
                # Subscribe returns an async generator
                task = _spawn_background_task(
                    _consume_topic(bus, topic, handle_event),
                    name=f"ws_consume_topic:{topic}",
                )
                local_consumer_tasks.append(task)
            except Exception as exc:  # noqa: BLE001
                logger.warning("Failed to subscribe to topic", topic=topic, error=str(exc))

        _topic_consumer_tasks.extend(local_consumer_tasks)

        # Keep running
        while True:
            await asyncio.sleep(1)

    except asyncio.CancelledError:
        raise
    except Exception as exc:
        logger.error("Event consumer loop error", error=str(exc))
    finally:
        for task in local_consumer_tasks:
            task.cancel()
        if local_consumer_tasks:
            await asyncio.gather(*local_consumer_tasks, return_exceptions=True)
        for task in local_consumer_tasks:
            if task in _topic_consumer_tasks:
                _topic_consumer_tasks.remove(task)

        if bus is not None:
            try:
                await close_event_bus()
            except Exception as exc:  # noqa: BLE001
                logger.debug("Failed to disconnect event bus", error=str(exc))


async def _consume_topic(
    bus: Any,  # noqa: ANN401
    topic: str,
    handler: Any,  # noqa: ANN401
) -> None:
    """Consume events from a single topic."""
    try:
        await bus.subscribe([topic], handler)
    except Exception as exc:  # noqa: BLE001
        logger.debug("Topic consumption stopped", topic=topic, error=str(exc))


async def _handle_client_message(
    websocket: WebSocket,
    session_id: str,
    message: dict[str, Any],
    trace_id: str | None = None,
) -> None:
    msg_type = message.get("type", "")
    payload = _extract_payload(message)

    if msg_type == "subscribe":
        topics = message.get("topics") or payload.get("topics") or ["*"]
        normalized_topics = [str(item).strip() for item in topics if str(item).strip()]
        if bool(getattr(settings, "enforce_tenant_isolation", False)):
            tenant_id = str(manager.tenant_for(websocket) or "").strip()
            if "*" in normalized_topics:
                await websocket.send_json({"type": "error", "message": "tenant_wildcard_forbidden"})
                return
            allowed_prefix = f"tenant:{tenant_id}:"
            allowed_session_topic = f"session:{session_id}"
            for topic in normalized_topics:
                if topic == allowed_session_topic:
                    continue
                if topic.startswith(allowed_prefix):
                    continue
                await websocket.send_json({"type": "error", "message": "tenant_topic_forbidden", "topic": topic})
                return
        await manager.subscribe(websocket, normalized_topics)
        await websocket.send_json({"type": "subscribed", "topics": list(normalized_topics)})
        return

    if msg_type == "ping":
        manager.mark_pong(websocket)
        await websocket.send_json({"type": "pong"})
        return

    if msg_type == "pong":
        manager.mark_pong(websocket)
        return

    if msg_type == "command":
        command_name = str(payload.get("command", ""))
        try:
            await _handle_command(session_id, payload, principal_id=manager.tenant_for(websocket))
            await websocket.send_json({"type": "ack", "command": command_name})
        except Exception as exc:  # noqa: BLE001
            logger.exception("WebSocket command failed", session_id=session_id, command=command_name)
            await websocket.send_json(
                {
                    "type": "error",
                    "message": "command_failed",
                    "command": command_name,
                    "detail": str(exc),
                },
            )
        return

    if msg_type == "hitl_response":
        response = payload.get("response") if isinstance(payload.get("response"), dict) else payload
        try:
            response_task_id = ""
            if isinstance(response, dict):
                response_task_id = str(response.get("task_id") or response.get("run_id") or "").strip()
            task_id = response_task_id or await _active_task_for_connection(session_id) or session_id
            principal_id = str(manager.tenant_for(websocket) or "")
            if not isinstance(response, dict) or not principal_id or not await _session_owned_by(task_id, principal_id):
                await websocket.send_json(
                    {"type": "error", "message": "task_not_owned_by_authenticated_principal"},
                )
                return
            store = await get_state_store()
            hitl_state = await store.get_session_state(f"hitl:{task_id}") or {}
            pending_request = hitl_state.get("request") if isinstance(hitl_state.get("request"), dict) else {}
            if str(pending_request.get("reason") or "") == "job_application_draft_review":
                await websocket.send_json({"type": "error", "message": "job_draft_use_review_endpoint"})
                return
            if str(response.get("action") or "").strip().lower() == "approve" and not hitl_approval_binding_valid(
                str(response.get("action") or ""),
                str(response.get("request_id") or ""),
                str(pending_request.get("request_id") or ""),
                str(hitl_state.get("status") or ""),
            ):
                await websocket.send_json(
                    {"type": "error", "message": "approval_request_binding_required"},
                )
                return
            applied = await submit_hitl_response(task_id, response, principal_id=principal_id)
            await websocket.send_json(
                {
                    "type": "ack",
                    "action": "hitl_response",
                    "status": ("accepted" if applied else "ignored"),
                    "task_id": task_id,
                },
            )
        except Exception as exc:  # noqa: BLE001
            logger.exception("HITL response failed", session_id=session_id)
            await websocket.send_json(
                {
                    "type": "error",
                    "message": "hitl_response_failed",
                    "detail": str(exc),
                },
            )
        return

    if msg_type in {"chat", "click", "type", "human_action"}:
        action_type = msg_type
        action_payload = payload
        if msg_type == "human_action":
            hinted = payload.get("action") or payload.get("action_type")
            if hinted in {"chat", "click", "type"}:
                action_type = str(hinted)
                action_payload = {k: v for k, v in payload.items() if k not in {"action", "action_type"}}
            else:
                await websocket.send_json({"type": "error", "message": "unsupported_human_action"})
                return

        try:
            principal_id = str(manager.tenant_for(websocket) or "")
            task_id = await _active_task_for_connection(session_id)
            if not principal_id or not task_id or not await _session_owned_by(task_id, principal_id):
                await websocket.send_json(
                    {"type": "error", "message": "active_owned_task_required"},
                )
                return
            if trace_id is None:
                await _emit_human_action(task_id, action_type, action_payload)
            else:
                await _emit_human_action(
                    task_id,
                    action_type,
                    action_payload,
                    trace_id=trace_id,
                )
            await websocket.send_json({"type": "ack", "action": action_type})
        except Exception as exc:  # noqa: BLE001
            logger.exception("Human action emit failed", session_id=session_id, action=action_type)
            await websocket.send_json(
                {
                    "type": "error",
                    "message": "human_action_failed",
                    "action": action_type,
                    "detail": str(exc),
                },
            )
        return

    await websocket.send_json({"type": "error", "message": "unknown_message"})


async def _handle_command(
    session_id: str,
    payload: dict[str, Any],
    *,
    principal_id: str | None,
) -> None:
    command = payload.get("command")
    nested_payload = payload.get("payload")
    if isinstance(nested_payload, dict):
        merged_payload = dict(nested_payload)
        if command:
            merged_payload["command"] = command
        payload = merged_payload
        command = payload.get("command")

    if not command:
        raise ValueError("Missing command")

    if command == "start":
        goal = payload.get("goal")
        if not goal:
            raise ValueError("Missing goal")
        if not principal_id:
            raise ValueError("authenticated_principal_required")
        user_id = principal_id
        domain = await _resolve_domain(goal, payload.get("domain"))
        task_id = _new_task_id()
        user_preferences = (
            dict(payload.get("user_preferences"))
            if isinstance(payload.get("user_preferences"), dict)
            else None
        )
        initial_state = {
            "task_id": task_id,
            "session_id": task_id,
            "connection_session_id": session_id,
            "status": "running",
            "goal": goal,
            "domain": domain,
            "user_id": user_id,
            "owner_id": user_id,
        }
        await _persist_initial_owned_ws_task(task_id, initial_state)
        await _register_connection_task(session_id, task_id)
        await _set_control_flag(task_id, "start")
        await _ensure_domain_dependencies(domain, user_preferences=user_preferences)
        _spawn_background_task(
            _run_brain_session(
                goal=goal,
                domain=domain,
                session_id=task_id,
                connection_session_id=session_id,
                user_id=user_id,
                user_preferences=user_preferences,
                dependencies_ready=True,
            ),
            name=f"brain_run:{task_id}",
        )

        # Start screenshot streaming
        try:
            streamer = get_screenshot_streamer()
            await streamer.start(task_id)
        except Exception as exc:  # noqa: BLE001
            logger.debug("Failed to start screenshot streaming", error=str(exc))
        return

    if command == "stop":
        task_id = str(payload.get("task_id") or payload.get("run_id") or "").strip()
        task_id = task_id or await _active_task_for_connection(session_id) or session_id
        if not principal_id or not await _session_owned_by(task_id, principal_id):
            raise ValueError("task_not_owned_by_authenticated_principal")
        await _set_control_flag(task_id, command)
        # Stop screenshot streaming
        try:
            streamer = get_screenshot_streamer()
            await streamer.stop(task_id)
        except Exception as exc:  # noqa: BLE001
            logger.debug("Failed to stop screenshot streaming", error=str(exc))
        return

    if command in {"pause", "resume"}:
        task_id = str(payload.get("task_id") or payload.get("run_id") or "").strip()
        task_id = task_id or await _active_task_for_connection(session_id) or session_id
        if not principal_id or not await _session_owned_by(task_id, principal_id):
            raise ValueError("task_not_owned_by_authenticated_principal")
        await _set_control_flag(task_id, command)
        return

    raise ValueError(f"Unsupported command: {command}")


async def _ensure_domain_dependencies(
    domain: str,
    *,
    user_preferences: dict[str, Any] | None = None,
) -> None:
    """Ensure required domain dependencies are ready before task start."""
    dependency = await ensure_task_dependencies(
        domain=domain,
        user_preferences=user_preferences,
        ensure_mcp_ready_for_task_fn=ensure_mcp_ready_for_task,
    )
    if not dependency.ok:
        raise ValueError(dependency.error or "task_dependency_failed")


def _extract_payload(message: dict[str, Any]) -> dict[str, Any]:
    payload = message.get("data")
    if isinstance(payload, dict):
        return payload
    return {k: v for k, v in message.items() if k != "type"}


def _map_task_status_for_ui(status: Any) -> str:  # noqa: ANN401
    """Map brain task statuses to UI statuses expected by frontend store."""
    return map_status_for_ws_ui(status)


async def _run_brain_session(
    goal: str,
    domain: str,
    session_id: str,
    *,
    connection_session_id: str | None = None,
    user_id: str = "default",
    user_preferences: dict[str, Any] | None = None,
    dependencies_ready: bool = True,
) -> None:
    """Run one brain session and mirror status updates to WebSocket clients."""
    target_session_id = connection_session_id or session_id
    state_context = {
        "task_id": session_id,
        "session_id": session_id,
        "connection_session_id": target_session_id,
        "goal": goal,
        "domain": domain,
        "user_id": user_id,
        "owner_id": user_id,
    }
    await _reset_session_lifecycle(session_id)
    submitted = await _transition_session_lifecycle(session_id, incoming_status="submitted")
    await _update_status_flag(session_id, str(submitted.get("ui_status", "running")), state_updates=state_context)
    await manager.send_to_session(
        target_session_id,
        {
            "type": "status",
            "session_id": session_id,
            "data": {
                "status": submitted["ui_status"],
                "phase": submitted["phase"],
                "task_id": session_id,
                "run_id": session_id,
                "connection_session_id": target_session_id,
                "goal": goal,
                "domain": domain,
            },
        },
    )

    try:
        preparation = await prepare_task_execution(
            domain=domain,
            user_preferences=user_preferences,
            ensure_mcp_ready_for_task_fn=ensure_mcp_ready_for_task,
            get_brain_fn=get_brain,
            get_brain_timeout_seconds=_EXECUTOR_START_TIMEOUT_SECONDS,
            dependencies_ready=dependencies_ready,
        )
        if not preparation.ready:
            failed = await _transition_session_lifecycle(session_id, incoming_status="failed")
            failed = await _set_session_error_code(session_id, preparation.error_code)
            await _update_status_flag(session_id, str(failed.get("ui_status", "failed")), state_updates=state_context)
            await manager.send_to_session(
                target_session_id,
                {
                    "type": "status",
                    "session_id": session_id,
                    "data": {
                        "status": failed["ui_status"],
                        "phase": failed["phase"],
                        "task_id": session_id,
                        "run_id": session_id,
                        "connection_session_id": target_session_id,
                        "error_code": failed.get("error_code"),
                    },
                },
            )
            await manager.send_to_session(
                target_session_id,
                {
                    "type": "error",
                    "session_id": session_id,
                    "message": preparation.error_code or "task_preparation_failed",
                    "detail": preparation.error or "Task preparation failed.",
                },
            )
            return

        running = await _transition_session_lifecycle(
            session_id,
            incoming_status="running",
            start_ack=True,
        )
        await _update_status_flag(session_id, str(running.get("ui_status", "running")), state_updates=state_context)
        await manager.send_to_session(
            target_session_id,
            {
                "type": "status",
                "session_id": session_id,
                "data": {
                    "status": running["ui_status"],
                    "phase": running["phase"],
                    "start_ack": True,
                    "task_id": session_id,
                    "run_id": session_id,
                    "connection_session_id": target_session_id,
                    "goal": goal,
                    "domain": domain,
                },
            },
        )
        await manager.send_to_session(
            target_session_id,
            {
                "type": "step",
                "session_id": session_id,
                "data": {
                    "task_id": session_id,
                    "connection_session_id": target_session_id,
                    "step_id": "executor.accepted",
                    "status": "running",
                    "message": "Executor accepted task.",
                },
            },
        )

        outcome = await execute_prepared_task(
            preparation=preparation,
            goal=goal,
            domain=domain,
            session_id=session_id,
            user_id=user_id,
        )
        final_status = _map_task_status_for_ui(outcome.status)
        lifecycle = await _transition_session_lifecycle(session_id, incoming_status=final_status)
        if outcome.error_code:
            lifecycle = await _set_session_error_code(session_id, outcome.error_code)
        result_fields = task_result_state_fields(outcome.final_state)
        result_fields.update(state_context)
        await _update_status_flag(
            session_id,
            str(lifecycle.get("ui_status", final_status)),
            state_updates=result_fields,
        )
        await manager.send_to_session(
            target_session_id,
            {
                "type": "status",
                "session_id": session_id,
                "data": {
                    "status": lifecycle["ui_status"],
                    "phase": lifecycle["phase"],
                    "task_id": session_id,
                    "connection_session_id": target_session_id,
                    "error": outcome.error,
                    "error_code": outcome.error_code,
                    "run_id": session_id,
                    "last_response": outcome.final_state.get("last_response"),
                    "result": result_fields.get("result"),
                    "evidence_bundle_ref": result_fields.get("evidence_bundle_ref"),
                },
            },
        )
        if lifecycle.get("ui_status") == "failed" and outcome.error_code:
            await manager.send_to_session(
                target_session_id,
                {
                    "type": "error",
                    "session_id": session_id,
                    "message": outcome.error_code,
                    "detail": outcome.error or "Task execution failed.",
                },
            )
    except Exception as exc:  # noqa: BLE001
        logger.exception("Brain session failed", session_id=session_id, error=str(exc))
        failed = await _transition_session_lifecycle(session_id, incoming_status="failed")
        failed = await _set_session_error_code(session_id, "brain_run_failed")
        await _update_status_flag(session_id, str(failed.get("ui_status", "failed")), state_updates=state_context)
        await manager.send_to_session(
            target_session_id,
            {
                "type": "status",
                "session_id": session_id,
                "data": {
                    "status": failed["ui_status"],
                    "phase": failed["phase"],
                    "task_id": session_id,
                    "run_id": session_id,
                    "connection_session_id": target_session_id,
                    "error_code": failed.get("error_code"),
                },
            },
        )
        await manager.send_to_session(
            target_session_id,
            {
                "type": "error",
                "session_id": session_id,
                "message": "brain_run_failed",
                "detail": str(exc),
            },
        )
    finally:
        # Avoid orphan screenshot loops when a run ends early (e.g. planner failure).
        try:
            streamer = get_screenshot_streamer()
            await streamer.stop(session_id)
        except Exception as stream_exc:  # noqa: BLE001
            logger.debug("Failed to stop screenshot streaming after run", error=str(stream_exc))


async def _persist_initial_owned_ws_task(task_id: str, state: dict[str, Any]) -> None:
    """Fail closed before scheduling an unowned or unverifiable WebSocket task."""
    try:
        store = await asyncio.wait_for(get_state_store(), timeout=12.0)
        await asyncio.wait_for(store.set_session_state(task_id, state), timeout=5.0)
        persisted = await asyncio.wait_for(store.get_session_state(task_id), timeout=5.0)
        if not persisted or persisted.get("owner_id") != state.get("owner_id"):
            raise RuntimeError("initial_owner_state_unverified")
    except Exception as exc:
        raise RuntimeError("task_ownership_store_unavailable") from exc

    try:
        await record_task_history_state(store, task_id, persisted)
    except Exception:
        logger.warning("Initial WebSocket task history index unavailable", session_id=task_id)
        await record_task_history_state(None, task_id, persisted)


async def _set_control_flag(session_id: str, action: str) -> None:
    store = None
    try:
        store = await asyncio.wait_for(get_state_store(), timeout=0.5)
    except Exception as exc:  # noqa: BLE001
        logger.debug("State store unavailable", error=str(exc))
        return

    try:
        if action == "start":
            await store.set_flag(f"pause:{session_id}", value=False)
            await store.set_flag(f"stop:{session_id}", value=False)
        elif action == "pause":
            await store.set_flag(f"pause:{session_id}", value=True)
        elif action == "resume":
            await store.set_flag(f"pause:{session_id}", value=False)
        elif action == "stop":
            await store.set_flag(f"stop:{session_id}", value=True)
    except Exception as exc:  # noqa: BLE001
        logger.debug("Failed to set control flag", session_id=session_id, action=action, error=str(exc))


async def _update_status_flag(
    session_id: str,
    status: str,
    *,
    state_updates: dict[str, Any] | None = None,
) -> None:
    store = None
    try:
        store = await asyncio.wait_for(get_state_store(), timeout=0.5)
    except Exception as exc:  # noqa: BLE001
        logger.debug("State store unavailable", error=str(exc))
        return

    try:
        current = await store.get_session_state(session_id) or {}
        current.update({"status": status})
        if state_updates:
            current.update(state_updates)
        await store.set_session_state(session_id, current)
        await record_task_history_state(store, session_id, current)
    except Exception as exc:  # noqa: BLE001
        logger.debug("Failed to update status flag", session_id=session_id, status=status, error=str(exc))


async def _emit_human_action(
    session_id: str,
    action_type: str,
    payload: dict[str, Any],
    trace_id: str | None = None,
) -> None:
    event_payload: dict[str, Any] = {"action_type": action_type}

    if action_type == "click":
        coords = {
            "x": payload.get("x"),
            "y": payload.get("y"),
        }
        event_payload["coordinates"] = coords
        if payload.get("semantic_label"):
            event_payload["semantic_label"] = payload.get("semantic_label")
    elif action_type == "type":
        event_payload["text"] = payload.get("text")
        if payload.get("target_ref"):
            event_payload["semantic_label"] = payload.get("target_ref")
    else:
        event_payload["metadata"] = payload

    event = EventEnvelope(
        event_type=EventType.HUMAN_ACTION_RECEIVED,
        session_id=session_id,
        trace_id=str(trace_id or session_id),
        payload=event_payload,
    )

    try:
        bus = await get_event_bus()
        await bus.publish(event)
    except Exception as exc:  # noqa: BLE001
        logger.debug("Failed to publish human action", error=str(exc))


async def _resolve_domain(goal: str, requested_domain: Any) -> str:  # noqa: ANN401
    """Resolve execution domain from payload; supports automatic routing."""
    return await resolve_task_domain(str(goal or ""), str(requested_domain or ""))


async def _websocket_loop(
    websocket: WebSocket,
    session_id: str,
    *,
    trace_id: str,
    request_id: str,
    tenant_id: str,
) -> None:
    connected = await manager.connect(
        websocket,
        session_id,
        trace_id=trace_id,
        request_id=request_id,
        tenant_id=tenant_id,
        subprotocol=websocket_response_subprotocol(
            list(websocket.scope.get("subprotocols", [])),
        ),
    )
    if not connected:
        return

    stop_heartbeat = asyncio.Event()
    heartbeat_task = _spawn_background_task(
        _heartbeat_loop(websocket, session_id, trace_id, request_id, stop_heartbeat),
        name=f"ws_heartbeat:{session_id}",
    )

    await manager.send_to_session(
        session_id,
        {
            "type": "connected",
            "session_id": session_id,
            "ready": True,
            "ws_heartbeat_seconds": _HEARTBEAT_INTERVAL_SECONDS,
        },
    )
    active_task = await _active_task_for_connection(session_id)
    if active_task and await _session_owned_by(active_task, tenant_id):
        snapshot = await _session_status_message(active_task)
        if snapshot is not None:
            snapshot["data"].update(
                {"task_id": active_task, "run_id": active_task, "connection_session_id": session_id},
            )
            await manager.send_to_session(session_id, snapshot)

    try:
        while True:
            raw = await websocket.receive_text()
            manager.mark_pong(websocket)
            message = _parse_message(raw)
            await _handle_client_message(websocket, session_id, message, trace_id=trace_id)
    except WebSocketDisconnect:
        manager.disconnect(websocket, reason="client_disconnect")
    except Exception as exc:
        logger.exception(
            "ws_error",
            session_id=session_id,
            session_hash=_session_hash(session_id),
            run_id=session_id,
            trace_id=trace_id,
            request_id=request_id,
            error=str(exc),
        )
        manager.disconnect(websocket, reason="server_error")
    finally:
        stop_heartbeat.set()
        heartbeat_task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await heartbeat_task


async def _heartbeat_loop(
    websocket: WebSocket,
    session_id: str,
    trace_id: str,
    request_id: str,
    stop_event: asyncio.Event,
) -> None:
    """Maintain websocket heartbeat and close stale connections."""
    while not stop_event.is_set():
        await asyncio.sleep(_HEARTBEAT_INTERVAL_SECONDS)
        if stop_event.is_set():
            break

        pong_age = manager.pong_age_seconds(websocket)
        if pong_age is not None and pong_age > _HEARTBEAT_TIMEOUT_SECONDS:
            logger.warning(
                "ws_disconnect",
                session_id=session_id,
                session_hash=_session_hash(session_id),
                run_id=session_id,
                trace_id=trace_id,
                request_id=request_id,
                reason="heartbeat_timeout",
                pong_age_seconds=round(pong_age, 2),
            )
            with contextlib.suppress(Exception):
                await websocket.close(code=1011, reason="heartbeat_timeout")
            break

        sent = await manager.send_ping(websocket, session_id)
        if not sent:
            break


def _parse_message(raw: str) -> dict[str, Any]:
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {"type": "invalid", "raw": raw}


@asynccontextmanager
async def _ws_lifespan(application: FastAPI) -> Any:  # noqa: ANN401, ARG001
    """Lifespan handler for the WebSocket sub-application."""
    global _event_consumer_task  # noqa: PLW0603

    # Startup
    try:
        _event_consumer_task = _spawn_background_task(
            _event_consumer_loop(),
            name="ws_event_consumer",
        )
        logger.info("WebSocket event consumer started")
    except Exception as exc:  # noqa: BLE001
        logger.warning("Failed to start event consumer", error=str(exc))

    yield

    # Shutdown
    for task in list(_topic_consumer_tasks):
        task.cancel()
    if _topic_consumer_tasks:
        await asyncio.gather(*_topic_consumer_tasks, return_exceptions=True)
    _topic_consumer_tasks.clear()

    if _event_consumer_task:
        _event_consumer_task.cancel()
        try:
            await _event_consumer_task
        except asyncio.CancelledError:
            logger.debug("WebSocket event consumer task cancelled")
        _event_consumer_task = None
        logger.info("WebSocket event consumer stopped")

    await close_event_bus()


app = FastAPI(title="ARIA WebSocket API", lifespan=_ws_lifespan)


@app.websocket("/")
async def websocket_root(websocket: WebSocket) -> None:
    """WebSocket endpoint for mounted app (/ws)."""
    tenant_id = _resolve_ws_tenant_id(websocket)
    session_id, trace_id, request_id = _resolve_ws_correlation_ids(websocket, tenant_id_hint=tenant_id)
    allowed, reason = _authorize_ws_connection(websocket)
    if not allowed:
        logger.warning(
            "ws_disconnect",
            session_id=session_id,
            session_hash=_session_hash(session_id),
            run_id=session_id,
            trace_id=trace_id,
            request_id=request_id,
            reason=reason or "ws_auth_failed",
        )
        await websocket.close(code=4401, reason=reason or "ws_auth_failed")
        return
    tenant_allowed, tenant_reason = _authorize_tenant_session_binding(
        session_id=session_id,
        tenant_id=tenant_id,
    )
    if not tenant_allowed:
        logger.warning(
            "ws_disconnect",
            session_id=session_id,
            session_hash=_session_hash(session_id),
            run_id=session_id,
            trace_id=trace_id,
            request_id=request_id,
            tenant_id=tenant_id,
            reason=tenant_reason or "ws_tenant_auth_failed",
        )
        await websocket.close(code=4403, reason=tenant_reason or "ws_tenant_auth_failed")
        return
    await _websocket_loop(
        websocket,
        session_id,
        trace_id=trace_id,
        request_id=request_id,
        tenant_id=tenant_id,
    )


@app.websocket("/ws")
async def websocket_alias(websocket: WebSocket) -> None:
    """Alias endpoint for direct websocket use."""
    tenant_id = _resolve_ws_tenant_id(websocket)
    session_id, trace_id, request_id = _resolve_ws_correlation_ids(websocket, tenant_id_hint=tenant_id)
    allowed, reason = _authorize_ws_connection(websocket)
    if not allowed:
        logger.warning(
            "ws_disconnect",
            session_id=session_id,
            session_hash=_session_hash(session_id),
            run_id=session_id,
            trace_id=trace_id,
            request_id=request_id,
            reason=reason or "ws_auth_failed",
        )
        await websocket.close(code=4401, reason=reason or "ws_auth_failed")
        return
    tenant_allowed, tenant_reason = _authorize_tenant_session_binding(
        session_id=session_id,
        tenant_id=tenant_id,
    )
    if not tenant_allowed:
        logger.warning(
            "ws_disconnect",
            session_id=session_id,
            session_hash=_session_hash(session_id),
            run_id=session_id,
            trace_id=trace_id,
            request_id=request_id,
            tenant_id=tenant_id,
            reason=tenant_reason or "ws_tenant_auth_failed",
        )
        await websocket.close(code=4403, reason=tenant_reason or "ws_tenant_auth_failed")
        return
    await _websocket_loop(
        websocket,
        session_id,
        trace_id=trace_id,
        request_id=request_id,
        tenant_id=tenant_id,
    )


@app.websocket("/session/{session_id}")
async def websocket_session(websocket: WebSocket, session_id: str) -> None:
    """WebSocket endpoint with explicit session id."""
    tenant_id = _resolve_ws_tenant_id(websocket)
    resolved_session, trace_id, request_id = _resolve_ws_correlation_ids(
        websocket,
        session_id_hint=session_id,
        tenant_id_hint=tenant_id,
    )
    allowed, reason = _authorize_ws_connection(websocket)
    if not allowed:
        logger.warning(
            "ws_disconnect",
            session_id=resolved_session,
            session_hash=_session_hash(resolved_session),
            run_id=resolved_session,
            trace_id=trace_id,
            request_id=request_id,
            reason=reason or "ws_auth_failed",
        )
        await websocket.close(code=4401, reason=reason or "ws_auth_failed")
        return
    tenant_allowed, tenant_reason = _authorize_tenant_session_binding(
        session_id=resolved_session,
        tenant_id=tenant_id,
    )
    if not tenant_allowed:
        logger.warning(
            "ws_disconnect",
            session_id=resolved_session,
            session_hash=_session_hash(resolved_session),
            run_id=resolved_session,
            trace_id=trace_id,
            request_id=request_id,
            tenant_id=tenant_id,
            reason=tenant_reason or "ws_tenant_auth_failed",
        )
        await websocket.close(code=4403, reason=tenant_reason or "ws_tenant_auth_failed")
        return
    await _websocket_loop(
        websocket,
        resolved_session,
        trace_id=trace_id,
        request_id=request_id,
        tenant_id=tenant_id,
    )
