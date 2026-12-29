"""ARIA MCP Client for dynamic tool discovery and invocation."""

from __future__ import annotations

import asyncio
import inspect
import json
import typing
from contextlib import AsyncExitStack
from dataclasses import dataclass
from datetime import UTC, datetime
from importlib import import_module
from time import perf_counter
from typing import Any, cast

from aria.config import get_settings
from aria.core.events.baggage_policy import apply_boundary_policy_to_payload
from aria.core.mcp.endpoint import MCPResolveError, MCPResolvedEndpoint, resolve_mcp_endpoint
from aria.routing import Intent, get_router
from aria.utils.logging import get_logger

logger = get_logger(__name__)

_MCP_ERROR_HINTS = {
    "MCP_PORT_CLOSED": "Start MCP server and retry.",
    "MCP_COMMAND_NOT_FOUND": "Install Node.js or set ARIA_MCP_ENDPOINT to a valid command.",
    "MCP_SCRIPT_MISSING": "Create tools/cursor-mcp-server.js or provide ARIA_MCP_ENDPOINT.",
    "MCP_ENDPOINT_INVALID": "Use stdio://<command> or http://<host>:<port> for ARIA_MCP_ENDPOINT.",
    "MCP_HANDSHAKE_FAILED": "MCP handshake failed. Verify protocol/version compatibility.",
    "MCP_AUTH_FAILED": "MCP authentication failed. Verify credentials/permissions.",
    "MCP_TIMEOUT": "MCP connection timed out. Retry shortly and inspect server load.",
}

_MCP_TOOL_ERROR_HINTS = {
    "MCP_TOOL_TIMEOUT": "Tool call timed out. Retry with a lighter action or increase MCP timeout budget.",
    "MCP_TOOL_NAVIGATION_FAILED": "Navigation failed. Verify URL/reachability and browser permissions.",
    "MCP_TOOL_SCREENSHOT_FAILED": "Screenshot failed. Ensure a page is open and screenshot parameters are valid.",
    "MCP_TOOL_PROTOCOL_ERROR": "MCP tool protocol error. Reconnect MCP and retry.",
}


class MCPToolError(RuntimeError):
    """Typed MCP tool invocation error with deterministic code and context."""

    def __init__(
        self,
        *,
        code: str,
        message: str,
        tool_name: str,
        phase: str,
        timeout_ms: int | None = None,
        elapsed_ms: int | None = None,
        hint: str | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.tool_name = tool_name
        self.phase = phase
        self.timeout_ms = timeout_ms
        self.elapsed_ms = elapsed_ms
        self.hint = hint


@dataclass(slots=True)
class _MCPRuntime:
    """Active runtime for a connected MCP server."""

    session: Any
    stack: AsyncExitStack | None = None

    async def aclose(self) -> None:
        if self.stack is not None:
            try:
                await self.stack.aclose()
                return
            except RuntimeError as exc:
                # anyio task groups can only be closed from their owner task.
                # Repeated /connect calls can attempt cross-task close; fallback
                # to session.close() and avoid surfacing a 500 to callers.
                if "different task than it was entered in" not in str(exc):
                    raise
                logger.warning(
                    "MCP runtime stack close skipped due cross-task cancellation scope",
                    error=str(exc),
                )
            except Exception as exc:  # noqa: BLE001
                logger.warning("MCP runtime stack close failed", error=str(exc))
        close = getattr(self.session, "close", None)
        if close is None:
            return
        result = close()
        if inspect.isawaitable(result):
            await result


class ARIAMCPClient:
    """MCP client with dynamic discovery and optional ETAC validation."""

    def __init__(
        self,
        *,
        project_root: Any | None = None,  # noqa: ANN401
        env: dict[str, str] | None = None,
    ) -> None:
        """Initialize empty MCP session/tool registries."""
        self._runtimes: dict[str, _MCPRuntime] = {}
        self.sessions: dict[str, Any] = {}
        self.tools: dict[str, dict[str, Any]] = {}
        self._connection_locks: dict[str, asyncio.Lock] = {}
        self._server_endpoints: dict[str, str] = {}
        self._etac_router = get_router()
        self._project_root = project_root
        self._env = env
        self._last_check_timestamp = datetime.now(UTC).isoformat()
        self._last_error_code: str | None = "MCP_PORT_CLOSED"
        self._last_error_message: str | None = "No MCP session connected."
        self._last_command: list[str] | None = None
        self._configured_endpoint = "stdio://cursor-mcp-server"
        self._last_endpoint = "stdio://cursor-mcp-server"
        self._last_transport = "stdio"
        self._start_command_hint = "node tools/cursor-mcp-server.js"
        self._last_tool_failure: dict[str, Any] | None = None
        mcp_settings = get_settings().mcp
        self._connect_timeout_seconds = self._resolve_connect_timeout_seconds(mcp_settings)
        self._tool_timeout_ms = max(int(mcp_settings.tool_timeout_ms), 1)
        self._nav_timeout_ms = max(int(mcp_settings.nav_timeout_ms), 1)
        self._screenshot_timeout_ms = max(int(mcp_settings.screenshot_timeout_ms), 1)
        self._seed_resolution_defaults()

    async def connect(
        self,
        server_name: str,
        command: list[str] | None = None,
        endpoint: str | None = None,
    ) -> bool:
        """Connect to one MCP server and discover tools."""
        self._last_check_timestamp = datetime.now(UTC).isoformat()
        async with self._server_lock(server_name):
            try:
                resolved = resolve_mcp_endpoint(
                    endpoint=endpoint,
                    command=command,
                    env=self._env,
                    project_root=self._project_root,
                    settings=get_settings(),
                )
            except MCPResolveError as exc:
                logger.warning(
                    "MCP endpoint resolution failed",
                    server=server_name,
                    error_code=exc.code,
                    error=str(exc),
                )
                self._record_health_error(
                    code=exc.code,
                    message=str(exc),
                )
                self._start_command_hint = exc.hint
                return False

            self._apply_resolved_endpoint(resolved)

            current_runtime = self._runtimes.get(server_name)
            current_endpoint = self._server_endpoints.get(server_name)
            if current_runtime is not None and server_name in self.sessions:
                if current_endpoint == resolved.endpoint:
                    logger.info(
                        "MCP server already connected; skipping reconnect",
                        server=server_name,
                    )
                    self._clear_health_error()
                    return True
                await self._disconnect_locked(server_name)

            try:
                runtime = await asyncio.wait_for(
                    self._create_runtime(resolved),
                    timeout=self._connect_timeout_seconds,
                )
                self._runtimes[server_name] = runtime
                self.sessions[server_name] = runtime.session
                self._server_endpoints[server_name] = resolved.endpoint

                tools_response = runtime.session.list_tools()
                if inspect.isawaitable(tools_response):
                    tools_response = await tools_response

                discovered = self._extract_tools(tools_response)
                for tool in discovered:
                    tool_name = str(tool.get("name", "")).strip()
                    if not tool_name:
                        continue
                    self.tools[f"{server_name}.{tool_name}"] = {
                        "server": server_name,
                        "name": tool_name,
                        "schema": tool.get("schema"),
                        "description": tool.get("description"),
                    }

                logger.info(
                    "Connected to MCP server",
                    server=server_name,
                    tools=len(discovered),
                )
                self._clear_health_error()
            except Exception as exc:
                logger.exception("MCP connection failed", server=server_name, error=str(exc))
                self._record_health_error(
                    code=self._classify_connect_error(exc),
                    message=str(exc),
                )
                await self._disconnect_locked(server_name)
                return False
            else:
                return True

    async def call_tool(
        self,
        tool_name: str,
        arguments: dict[str, Any],
        *,
        intent: Intent | None = None,
        validate_with_etac: bool = False,
        run_id: str | None = None,
        step_id: str | None = None,
        trace_id: str | None = None,
    ) -> Any:  # noqa: ANN401
        """Call a discovered MCP tool."""
        server_name, local_name = self._resolve_tool(tool_name)
        session = self.sessions.get(server_name)
        if session is None:
            msg = f"Not connected to server: {server_name}"
            raise ValueError(msg)

        if validate_with_etac and intent is not None:
            decision = await self._etac_router.route(intent)
            if not decision.success:
                msg = f"ETAC rejected intent for tool call: {tool_name}"
                raise PermissionError(msg)
        resolved_run_id = run_id or self._extract_context_value(arguments, "run_id")
        resolved_step_id = step_id or self._extract_context_value(arguments, "step_id")
        resolved_trace_id = trace_id or self._extract_context_value(arguments, "trace_id")
        timeout_ms = self._resolve_tool_timeout_ms(local_name)
        prepared_arguments = self._prepare_tool_arguments(
            local_name=local_name,
            arguments=arguments,
            timeout_ms=timeout_ms,
        )
        prepared_arguments, _ = apply_boundary_policy_to_payload(
            prepared_arguments,
            boundary_name="mcp_connector",
        )
        args_size = len(json.dumps(prepared_arguments, default=str))
        redacted_flags = self._collect_redacted_flags(prepared_arguments)

        logger.info(
            "mcp_tool_call_start",
            tool_name=tool_name,
            method=local_name,
            run_id=resolved_run_id,
            step_id=resolved_step_id,
            trace_id=resolved_trace_id,
            timeout_budget_ms=timeout_ms,
            args_size=args_size,
            redacted_flags=redacted_flags,
        )
        started = perf_counter()

        try:
            raw_result = await asyncio.wait_for(
                self._invoke_tool_call(session, local_name, prepared_arguments),
                timeout=max(timeout_ms, 1) / 1000,
            )
        except asyncio.TimeoutError as exc:
            elapsed_ms = int((perf_counter() - started) * 1000)
            error = MCPToolError(
                code="MCP_TOOL_TIMEOUT",
                message=f"MCP tool timeout after {elapsed_ms}ms: {tool_name}",
                tool_name=tool_name,
                phase="invoke",
                timeout_ms=timeout_ms,
                elapsed_ms=elapsed_ms,
                hint=_MCP_TOOL_ERROR_HINTS["MCP_TOOL_TIMEOUT"],
            )
            self._record_tool_failure(
                error=error,
                run_id=resolved_run_id,
                step_id=resolved_step_id,
                trace_id=resolved_trace_id,
            )
            logger.warning(
                "mcp_tool_call_error",
                tool_name=tool_name,
                method=local_name,
                run_id=resolved_run_id,
                step_id=resolved_step_id,
                trace_id=resolved_trace_id,
                timeout_budget_ms=timeout_ms,
                elapsed_ms=elapsed_ms,
                args_size=args_size,
                error_code=error.code,
                error=str(error),
                phase=error.phase,
            )
            raise error from exc
        except MCPToolError as exc:
            elapsed_ms = int((perf_counter() - started) * 1000)
            self._record_tool_failure(
                error=exc,
                run_id=resolved_run_id,
                step_id=resolved_step_id,
                trace_id=resolved_trace_id,
            )
            logger.warning(
                "mcp_tool_call_error",
                tool_name=tool_name,
                method=local_name,
                run_id=resolved_run_id,
                step_id=resolved_step_id,
                trace_id=resolved_trace_id,
                timeout_budget_ms=timeout_ms,
                elapsed_ms=elapsed_ms,
                args_size=args_size,
                error_code=exc.code,
                error=str(exc),
                phase=exc.phase,
            )
            raise
        except Exception as exc:
            elapsed_ms = int((perf_counter() - started) * 1000)
            code = self._classify_tool_error(local_name, exc)
            error = MCPToolError(
                code=code,
                message=f"MCP tool call failed ({tool_name}): {exc}",
                tool_name=tool_name,
                phase="invoke",
                timeout_ms=timeout_ms,
                elapsed_ms=elapsed_ms,
                hint=_MCP_TOOL_ERROR_HINTS.get(code, _MCP_TOOL_ERROR_HINTS["MCP_TOOL_PROTOCOL_ERROR"]),
            )
            self._record_tool_failure(
                error=error,
                run_id=resolved_run_id,
                step_id=resolved_step_id,
                trace_id=resolved_trace_id,
            )
            logger.warning(
                "mcp_tool_call_error",
                tool_name=tool_name,
                method=local_name,
                run_id=resolved_run_id,
                step_id=resolved_step_id,
                trace_id=resolved_trace_id,
                timeout_budget_ms=timeout_ms,
                elapsed_ms=elapsed_ms,
                args_size=args_size,
                error_code=error.code,
                error=str(exc),
                phase=error.phase,
            )
            raise error from exc

        normalized = self._normalize_tool_result(raw_result)
        elapsed_ms = int((perf_counter() - started) * 1000)
        logger.info(
            "mcp_tool_call_end",
            tool_name=tool_name,
            method=local_name,
            run_id=resolved_run_id,
            step_id=resolved_step_id,
            trace_id=resolved_trace_id,
            timeout_budget_ms=timeout_ms,
            elapsed_ms=elapsed_ms,
            args_size=args_size,
        )
        return normalized

    async def disconnect(self, server_name: str) -> None:
        """Disconnect one MCP server and remove discovered tools."""
        self._last_check_timestamp = datetime.now(UTC).isoformat()
        async with self._server_lock(server_name):
            await self._disconnect_locked(server_name)
        if not self.sessions:
            self._record_health_error(
                code=self._last_error_code or "MCP_PORT_CLOSED",
                message=self._last_error_message or "No MCP session connected.",
            )

    async def _disconnect_locked(self, server_name: str) -> None:
        """Disconnect one server while holding its per-server lock."""
        runtime = self._runtimes.pop(server_name, None)
        self.sessions.pop(server_name, None)
        self._server_endpoints.pop(server_name, None)

        stale_tool_names = [
            name for name, meta in self.tools.items() if meta.get("server") == server_name
        ]
        for tool_name in stale_tool_names:
            self.tools.pop(tool_name, None)

        if runtime is not None:
            try:
                await runtime.aclose()
            except Exception as exc:  # noqa: BLE001
                logger.warning(
                    "MCP runtime close failed",
                    server=server_name,
                    error=str(exc),
                )

    async def disconnect_all(self) -> None:
        """Disconnect from all MCP servers."""
        for server_name in list(self._runtimes.keys()):
            await self.disconnect(server_name)

    def _server_lock(self, server_name: str) -> asyncio.Lock:
        key = str(server_name or "default")
        lock = self._connection_locks.get(key)
        if lock is None:
            lock = asyncio.Lock()
            self._connection_locks[key] = lock
        return lock

    def get_available_tools(self) -> list[str]:
        """Return fully-qualified discovered tools."""
        return sorted(self.tools.keys())

    def get_tool_schema(self, tool_name: str) -> dict[str, Any] | None:
        """Return the tool input schema when available."""
        if tool_name in self.tools:
            schema = self.tools[tool_name].get("schema")
            return schema if isinstance(schema, dict) else None
        matches = [
            meta for full_name, meta in self.tools.items()
            if full_name.endswith(f".{tool_name}") or meta.get("name") == tool_name
        ]
        if len(matches) == 1:
            schema = matches[0].get("schema")
            return schema if isinstance(schema, dict) else None
        return None

    def get_health_snapshot(self) -> dict[str, Any]:
        """Return typed MCP health diagnostics for API/UI."""
        status = "connected" if self.sessions else "disconnected"
        code = self._last_error_code
        message = self._last_error_message
        if not self.sessions:
            dependency_error = self._probe_dependency_error()
            if dependency_error and (not code or code == "MCP_PORT_CLOSED"):
                code = "MCP_PORT_CLOSED"
                message = dependency_error
        if not self.sessions and code in {"MCP_HANDSHAKE_FAILED", "MCP_AUTH_FAILED", "MCP_TIMEOUT"}:
            status = "degraded"

        resolved_endpoint = self._last_endpoint or self._resolve_endpoint_hint()
        configured_endpoint = self._configured_endpoint or "stdio://cursor-mcp-server"
        retry_hint = _MCP_ERROR_HINTS.get(code or "", _MCP_ERROR_HINTS["MCP_PORT_CLOSED"])
        return {
            "status": status,
            "last_check_timestamp": self._last_check_timestamp,
            "last_error_code": code,
            "last_error_message": message,
            "endpoint": resolved_endpoint,
            "resolved_endpoint": resolved_endpoint,
            "configured_endpoint": configured_endpoint,
            "retry_hint": retry_hint,
            "start_command_hint": self._start_command_hint,
            "transport": self._last_transport,
            "last_mcp_tool_failure": self._last_tool_failure,
        }

    def _resolve_endpoint_hint(self) -> str:
        if self._last_command:
            return f"stdio://{' '.join(self._last_command)}"
        return "stdio://cursor-mcp-server"

    def _seed_resolution_defaults(self) -> None:
        """Pre-resolve endpoint so status diagnostics are actionable before first connect."""
        try:
            resolved = resolve_mcp_endpoint(
                env=self._env,
                project_root=self._project_root,
                settings=get_settings(),
            )
        except MCPResolveError as exc:
            self._record_health_error(code=exc.code, message=str(exc))
            self._start_command_hint = exc.hint
            return
        self._apply_resolved_endpoint(resolved)

    def _apply_resolved_endpoint(self, resolved: MCPResolvedEndpoint) -> None:
        self._configured_endpoint = resolved.configured_endpoint
        self._last_transport = resolved.transport
        self._last_endpoint = resolved.endpoint
        self._last_command = list(resolved.command) if resolved.command else None
        self._start_command_hint = resolved.start_command_hint

    @staticmethod
    def _resolve_connect_timeout_seconds(mcp_settings: Any) -> float:  # noqa: ANN401
        timeout_ms = getattr(mcp_settings, "connect_timeout_ms", None)
        if timeout_ms is not None:
            try:
                return max(float(timeout_ms) / 1000, 0.1)
            except (TypeError, ValueError):
                pass
        timeout_seconds = getattr(mcp_settings, "connect_timeout_seconds", 10.0)
        try:
            return max(float(timeout_seconds), 0.1)
        except (TypeError, ValueError):
            return 10.0

    @staticmethod
    def _extract_context_value(arguments: dict[str, Any], key: str) -> str | None:
        value = arguments.get(key)
        if value is None:
            return None
        return str(value)

    def _resolve_tool_timeout_ms(self, local_name: str) -> int:
        normalized = str(local_name).strip().lower()
        if "navigate" in normalized:
            return self._nav_timeout_ms
        if "screenshot" in normalized:
            return self._screenshot_timeout_ms
        return self._tool_timeout_ms

    @staticmethod
    def _collect_redacted_flags(arguments: dict[str, Any]) -> dict[str, bool]:
        keys = {str(key).lower() for key in arguments.keys()}
        sensitive_tokens = ("token", "secret", "password", "api_key", "authorization", "cookie")
        return {
            "contains_sensitive_keys": any(any(token in key for token in sensitive_tokens) for key in keys),
            "has_large_payload": len(json.dumps(arguments, default=str)) > 4096,
        }

    @staticmethod
    def _prepare_tool_arguments(
        *,
        local_name: str,
        arguments: dict[str, Any],
        timeout_ms: int,
    ) -> dict[str, Any]:
        prepared = dict(arguments)
        normalized = str(local_name).strip().lower()
        if "navigate" in normalized:
            existing = prepared.get("timeout")
            prepared["timeout"] = ARIAMCPClient._bounded_timeout(existing, timeout_ms)
        elif "screenshot" in normalized:
            existing = prepared.get("timeout")
            prepared["timeout"] = ARIAMCPClient._bounded_timeout(existing, timeout_ms)
        return prepared

    @staticmethod
    def _bounded_timeout(value: Any, fallback_ms: int) -> int:  # noqa: ANN401
        try:
            if value is None:
                return int(fallback_ms)
            return max(min(int(value), int(fallback_ms)), 1)
        except (TypeError, ValueError):
            return int(fallback_ms)

    @staticmethod
    async def _invoke_tool_call(session: Any, local_name: str, arguments: dict[str, Any]) -> Any:  # noqa: ANN401
        try:
            result = session.call_tool(local_name, arguments)
        except TypeError:
            result = session.call_tool(local_name, arguments=arguments)
        if inspect.isawaitable(result):
            return await result
        return result

    @staticmethod
    def _classify_tool_error(local_name: str, exc: Exception) -> str:
        name = str(local_name).strip().lower()
        message = str(exc).lower()
        if "timeout" in message:
            return "MCP_TOOL_TIMEOUT"
        if "navigate" in name or "navigation" in message:
            return "MCP_TOOL_NAVIGATION_FAILED"
        if "screenshot" in name or "screenshot" in message:
            return "MCP_TOOL_SCREENSHOT_FAILED"
        return "MCP_TOOL_PROTOCOL_ERROR"

    def _record_tool_failure(
        self,
        *,
        error: MCPToolError,
        run_id: str | None,
        step_id: str | None,
        trace_id: str | None,
    ) -> None:
        self._last_tool_failure = {
            "tool_name": error.tool_name,
            "error_code": error.code,
            "error_message": str(error)[:240],
            "phase": error.phase,
            "elapsed_ms": error.elapsed_ms,
            "timeout_ms": error.timeout_ms,
            "timestamp": datetime.now(UTC).isoformat(),
            "hint": error.hint or _MCP_TOOL_ERROR_HINTS.get(error.code),
            "run_id": run_id,
            "step_id": step_id,
            "trace_id": trace_id,
        }

    def _record_health_error(self, *, code: str, message: str | None) -> None:
        self._last_check_timestamp = datetime.now(UTC).isoformat()
        self._last_error_code = str(code or "MCP_PORT_CLOSED")
        sanitized = str(message or "MCP connection is unavailable.").strip()
        self._last_error_message = sanitized[:240]

    def _clear_health_error(self) -> None:
        self._last_check_timestamp = datetime.now(UTC).isoformat()
        self._last_error_code = None
        self._last_error_message = None

    @staticmethod
    def _classify_connect_error(exc: Exception) -> str:
        if isinstance(exc, FileNotFoundError):
            return "MCP_COMMAND_NOT_FOUND"
        if isinstance(exc, TimeoutError):
            return "MCP_TIMEOUT"

        message = str(exc).lower()
        if any(token in message for token in ("no such file", "not found", "cannot find")):
            if ".js" in message or "script" in message:
                return "MCP_SCRIPT_MISSING"
            return "MCP_COMMAND_NOT_FOUND"
        if any(
            token in message
            for token in (
                "connection refused",
                "actively refused",
                "all connection attempts failed",
                "failed to establish a new connection",
            )
        ):
            return "MCP_PORT_CLOSED"
        if "timeout" in message:
            return "MCP_TIMEOUT"
        if any(token in message for token in ("auth", "unauthorized", "forbidden", "token", "credential")):
            return "MCP_AUTH_FAILED"
        if any(token in message for token in ("handshake", "protocol", "initialize", "init")):
            return "MCP_HANDSHAKE_FAILED"
        return "MCP_PORT_CLOSED"

    @staticmethod
    def _probe_dependency_error() -> str | None:
        try:
            import_module("mcp")
        except Exception as exc:  # noqa: BLE001
            return f"MCP package unavailable: {exc}"
        return None

    async def _create_runtime(self, resolved: MCPResolvedEndpoint) -> _MCPRuntime:
        if resolved.transport == "http":
            if not resolved.url:
                msg = "MCP HTTP endpoint is missing URL."
                raise RuntimeError(msg)
            return await _create_http_runtime(resolved.url)
        if not resolved.command:
            msg = "MCP stdio endpoint is missing command."
            raise RuntimeError(msg)
        return await _create_stdio_runtime(resolved.command)

    @staticmethod
    def _extract_tools(raw_response: object) -> list[dict[str, Any]]:
        tools = getattr(raw_response, "tools", raw_response)
        if tools is None:
            return []
        if isinstance(tools, dict):
            tools = list(tools.values())
        if not isinstance(tools, list):
            try:
                tools = list(cast("typing.Iterable[Any]", tools))
            except TypeError:
                return []

        discovered: list[dict[str, Any]] = []
        for tool in tools:
            if isinstance(tool, dict):
                discovered.append({
                    "name": tool.get("name"),
                    "schema": tool.get("inputSchema") or tool.get("schema"),
                    "description": tool.get("description"),
                })
                continue
            discovered.append({
                "name": getattr(tool, "name", None),
                "schema": getattr(tool, "inputSchema", None),
                "description": getattr(tool, "description", None),
            })
        return discovered

    @staticmethod
    def _normalize_tool_result(result: Any) -> Any:  # noqa: ANN401
        if hasattr(result, "structuredContent"):
            structured = result.structuredContent
            if structured is not None:
                return ARIAMCPClient._to_serializable(structured)
        if hasattr(result, "content"):
            content = result.content
            if content is not None:
                normalized = ARIAMCPClient._to_serializable(content)
                parsed = ARIAMCPClient._extract_json_text_payload(normalized)
                return parsed if parsed is not None else normalized
        return ARIAMCPClient._to_serializable(result)

    @staticmethod
    def _to_serializable(value: Any) -> Any:  # noqa: ANN401
        if isinstance(value, dict):
            return {str(key): ARIAMCPClient._to_serializable(item) for key, item in value.items()}
        if isinstance(value, (list, tuple, set)):
            return [ARIAMCPClient._to_serializable(item) for item in value]

        model_dump = getattr(value, "model_dump", None)
        if callable(model_dump):
            try:
                return ARIAMCPClient._to_serializable(model_dump())
            except Exception as exc:  # noqa: BLE001
                logger.debug(
                    "Failed to serialize MCP payload via model_dump",
                    value_type=type(value).__name__,
                    error=str(exc),
                )

        dict_dump = getattr(value, "dict", None)
        if callable(dict_dump):
            try:
                return ARIAMCPClient._to_serializable(dict_dump())
            except Exception as exc:  # noqa: BLE001
                logger.debug(
                    "Failed to serialize MCP payload via dict()",
                    value_type=type(value).__name__,
                    error=str(exc),
                )

        raw_state = getattr(value, "__dict__", None)
        if isinstance(raw_state, dict):
            return {
                key: ARIAMCPClient._to_serializable(item)
                for key, item in raw_state.items()
                if not key.startswith("_")
            }
        return value

    @staticmethod
    def _extract_json_text_payload(content: Any) -> Any | None:  # noqa: ANN401
        if not (isinstance(content, list) and len(content) == 1):
            return None
        item = content[0]
        if not isinstance(item, dict):
            return None
        if item.get("type") != "text":
            return None
        text = item.get("text")
        if not isinstance(text, str):
            return None
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return None

    def _resolve_tool(self, tool_name: str) -> tuple[str, str]:
        if "." in tool_name:
            server_name, local_name = tool_name.split(".", 1)
            if server_name in self.sessions:
                return server_name, local_name
            if tool_name in self.tools:
                return self.tools[tool_name]["server"], self.tools[tool_name]["name"]

        if tool_name in self.tools:
            meta = self.tools[tool_name]
            return str(meta["server"]), str(meta["name"])

        matches = [
            meta for full_name, meta in self.tools.items()
            if full_name.endswith(f".{tool_name}") or meta.get("name") == tool_name
        ]
        if not matches:
            msg = f"Unknown MCP tool: {tool_name}"
            raise ValueError(msg)
        if len(matches) > 1:
            msg = f"Ambiguous tool name, use server-qualified name: {tool_name}"
            raise ValueError(msg)
        return str(matches[0]["server"]), str(matches[0]["name"])


async def _create_stdio_runtime(command: list[str]) -> _MCPRuntime:
    if not command:
        msg = "MCP command cannot be empty"
        raise ValueError(msg)

    try:
        mcp_module = import_module("mcp")
        stdio_module = import_module("mcp.client.stdio")
    except Exception as exc:
        msg = f"MCP dependency is unavailable: {exc}"
        raise RuntimeError(msg) from exc

    client_session_cls = getattr(mcp_module, "ClientSession", None)
    server_params_cls = getattr(mcp_module, "StdioServerParameters", None)
    stdio_client = getattr(stdio_module, "stdio_client", None)
    if client_session_cls is None or server_params_cls is None or stdio_client is None:
        msg = "MCP package does not expose expected stdio client APIs"
        raise RuntimeError(msg)

    params = server_params_cls(
        command=command[0],
        args=command[1:] if len(command) > 1 else [],
    )

    stack = AsyncExitStack()
    read_stream, write_stream = await stack.enter_async_context(stdio_client(params))
    session = await stack.enter_async_context(client_session_cls(read_stream, write_stream))
    await _initialize_session(session)
    return _MCPRuntime(session=session, stack=stack)


async def _create_http_runtime(url: str) -> _MCPRuntime:
    try:
        mcp_module = import_module("mcp")
        streamable_http_module = import_module("mcp.client.streamable_http")
    except Exception as exc:
        msg = f"MCP HTTP dependency is unavailable: {exc}"
        raise RuntimeError(msg) from exc

    client_session_cls = getattr(mcp_module, "ClientSession", None)
    streamable_http_client = (
        getattr(streamable_http_module, "streamable_http_client", None)
        or getattr(streamable_http_module, "streamablehttp_client", None)
    )
    if client_session_cls is None or streamable_http_client is None:
        msg = "MCP package does not expose expected HTTP client APIs"
        raise RuntimeError(msg)

    stack = AsyncExitStack()
    streams = await stack.enter_async_context(streamable_http_client(url))
    if not isinstance(streams, tuple) or len(streams) < 2:
        msg = "MCP HTTP client did not provide read/write streams"
        raise RuntimeError(msg)
    read_stream, write_stream = streams[0], streams[1]
    session = await stack.enter_async_context(client_session_cls(read_stream, write_stream))
    await _initialize_session(session)
    return _MCPRuntime(session=session, stack=stack)


async def _initialize_session(session: Any) -> None:  # noqa: ANN401
    initialize = getattr(session, "initialize", None)
    if initialize is None:
        return
    init_result = initialize()
    if inspect.isawaitable(init_result):
        await init_result


_mcp_client: ARIAMCPClient | None = None


def get_mcp_client() -> ARIAMCPClient:
    """Return singleton MCP client."""
    global _mcp_client  # noqa: PLW0603
    if _mcp_client is None:
        _mcp_client = ARIAMCPClient()
    return _mcp_client
