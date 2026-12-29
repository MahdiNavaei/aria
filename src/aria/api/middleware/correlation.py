"""Correlation ID middleware for request tracing."""

from __future__ import annotations

from contextvars import ContextVar
from typing import Any, Callable
from uuid import uuid4

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from aria.utils.logging import get_logger

logger = get_logger(__name__)

# Context variables for correlation ------------------------------------------
trace_id_var: ContextVar[str] = ContextVar("trace_id", default="")
session_id_var: ContextVar[str] = ContextVar("session_id", default="")
request_id_var: ContextVar[str] = ContextVar("request_id", default="")

# Header names
_TRACE_ID_HEADER = "X-Trace-ID"
_SESSION_ID_HEADER = "X-Session-ID"
_REQUEST_ID_HEADER = "X-Request-ID"


class CorrelationMiddleware(BaseHTTPMiddleware):
    """Extract or generate correlation IDs for every request.

    Reads ``X-Trace-ID``, ``X-Session-ID``, ``X-Request-ID`` from the
    incoming request headers (generating missing IDs), makes them available
    via context variables, and adds them to the response headers.
    """

    async def dispatch(self, request: Request, call_next: Callable[..., Any]) -> Response:
        trace_id = request.headers.get(_TRACE_ID_HEADER) or str(uuid4())
        session_id = request.headers.get(_SESSION_ID_HEADER) or ""
        request_id = request.headers.get(_REQUEST_ID_HEADER) or str(uuid4())

        trace_token = trace_id_var.set(trace_id)
        session_token = session_id_var.set(session_id)
        request_token = request_id_var.set(request_id)

        # Expose IDs on request.state for route handlers
        request.state.trace_id = trace_id
        request.state.session_id = session_id
        request.state.request_id = request_id

        try:
            logger.info(
                "Request started",
                method=request.method,
                path=request.url.path,
                trace_id=trace_id,
                request_id=request_id,
            )

            response: Response = await call_next(request)

            response.headers[_TRACE_ID_HEADER] = trace_id
            response.headers[_REQUEST_ID_HEADER] = request_id
            if session_id:
                response.headers[_SESSION_ID_HEADER] = session_id

            logger.info(
                "Request completed",
                method=request.method,
                path=request.url.path,
                status_code=response.status_code,
                trace_id=trace_id,
            )
            return response
        finally:
            trace_id_var.reset(trace_token)
            session_id_var.reset(session_token)
            request_id_var.reset(request_token)


# ---------------------------------------------------------------------------
# Public helpers
# ---------------------------------------------------------------------------


def get_trace_id() -> str:
    """Return the current trace ID from context."""
    return trace_id_var.get()


def get_session_id() -> str:
    """Return the current session ID from context."""
    return session_id_var.get()


def get_request_id() -> str:
    """Return the current request ID from context."""
    return request_id_var.get()


def get_correlation_ids() -> dict[str, str]:
    """Return all correlation IDs as a dict."""
    return {
        "trace_id": trace_id_var.get(),
        "session_id": session_id_var.get(),
        "request_id": request_id_var.get(),
    }
