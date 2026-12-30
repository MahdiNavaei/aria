"""Local API key authentication and principal ownership checks."""

from __future__ import annotations

import hmac
import re
from dataclasses import dataclass

from fastapi import HTTPException, Request, status


_PRINCIPAL_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.@-]{0,63}$")


@dataclass(frozen=True, slots=True)
class Principal:
    """Authenticated ARIA principal bound to one locally configured API key."""

    user_id: str


def authenticate_api_token(token: str | None, token_subjects: dict[str, str]) -> Principal | None:
    """Resolve a bearer/API key to a configured principal without trusting caller IDs."""
    candidate = str(token or "")
    if not candidate:
        return None
    for user_id, expected in token_subjects.items():
        configured = str(expected or "")
        if (
            _PRINCIPAL_ID.fullmatch(str(user_id))
            and len(configured) >= 32
            and hmac.compare_digest(candidate, configured)
        ):
            return Principal(user_id=str(user_id))
    return None


def principal_owns_resource(principal_id: str, owner_id: str | None) -> bool:
    """Return whether a stored resource is owned by the authenticated principal."""
    return bool(principal_id and owner_id and hmac.compare_digest(principal_id, owner_id))


def hitl_approval_binding_valid(
    action: str,
    request_id: str | None,
    pending_request_id: str | None,
    pending_status: str | None,
) -> bool:
    """Require an exact request ID for an approval on a still-pending HITL request."""
    if str(action or "").strip().lower() != "approve":
        return True
    incoming = str(request_id or "").strip()
    expected = str(pending_request_id or "").strip()
    return bool(
        str(pending_status or "").strip().lower() == "pending"
        and incoming
        and expected
        and hmac.compare_digest(incoming, expected)
    )


def extract_api_token(
    *,
    api_key_header: str | None = None,
    authorization_header: str | None = None,
    subprotocols: list[str] | tuple[str, ...] = (),
) -> str:
    """Read credentials from supported headers or the browser WS subprotocol."""
    api_key = str(api_key_header or "").strip()
    if api_key:
        return api_key
    authorization = str(authorization_header or "").strip()
    scheme, separator, credential = authorization.partition(" ")
    if separator and scheme.lower() == "bearer" and credential.strip():
        return credential.strip()
    for protocol in subprotocols:
        value = str(protocol)
        if value.startswith("aria-auth."):
            return value.removeprefix("aria-auth.")
    return ""


def _request_token(request: Request) -> str:
    """Read credentials only from supported headers, never from a URL."""
    return extract_api_token(
        api_key_header=request.headers.get("x-api-key"),
        authorization_header=request.headers.get("authorization"),
    )


async def require_principal(request: Request) -> Principal:
    """Authenticate an HTTP request and enforce ownership on task/user path IDs."""
    from aria.config import get_settings  # noqa: PLC0415

    auth = get_settings().api.auth
    principal = authenticate_api_token(_request_token(request), dict(auth.tokens or {}))
    if principal is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="authentication_required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    requested_user = str(request.path_params.get("user_id") or "").strip()
    if requested_user and not principal_owns_resource(principal.user_id, requested_user):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="resource_not_found")

    task_id = str(request.path_params.get("task_id") or "").strip()
    if task_id:
        try:
            from aria.adapters.redis import get_state_store  # noqa: PLC0415

            store = await get_state_store()
            state = await store.get_session_state(task_id)
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="ownership_check_unavailable",
            ) from exc
        owner_id = str((state or {}).get("owner_id") or (state or {}).get("user_id") or "").strip()
        if not state or not principal_owns_resource(principal.user_id, owner_id):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="resource_not_found")

    request.state.principal = principal
    return principal


def principal_is_admin(principal: Principal) -> bool:
    """Return whether the configured principal holds global administrator access."""
    from aria.config import get_settings  # noqa: PLC0415

    return principal.user_id in set(get_settings().api.auth.admin_principals or [])


async def require_admin_principal(request: Request) -> Principal:
    """Require an authenticated principal explicitly configured for global administration."""
    principal = getattr(request.state, "principal", None)
    if not isinstance(principal, Principal):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="authentication_required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not principal_is_admin(principal):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="administrator_permission_required")
    return principal


def websocket_response_subprotocol(subprotocols: list[str] | tuple[str, ...]) -> str | None:
    """Select only a neutral protocol token; never echo the auth credential."""
    if "aria-v1" in subprotocols:
        return "aria-v1"
    return None
