"""Integration permission state routes for Phase9 UX flows."""

from __future__ import annotations

from datetime import UTC, datetime
import json
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel, Field

from aria.config import get_settings
from aria.core.config import is_feature_enabled
from aria.core.security import get_security_audit_log

router = APIRouter()
audit_log = get_security_audit_log()
_SIMULATOR_ALLOWED_STATES = {"connected", "limited", "expired", "revoked", "error"}


class IntegrationConnectRequest(BaseModel):
    """Connect/reauth payload with incremental scope context."""

    granted_scopes: list[str] = Field(default_factory=list)
    requested_feature: str | None = None


class IntegrationStateRecord(BaseModel):
    """Canonical integration state record returned to UI."""

    integration_id: str
    state: str
    reason_code: str
    missing_scopes: list[str] = Field(default_factory=list)
    granted_scopes: list[str] = Field(default_factory=list)
    reauth_required: bool
    updated_at: str
    why_this_permission: dict[str, str] = Field(default_factory=dict)


class IntegrationSimulateRequest(BaseModel):
    """Dev/staging payload for permission simulator state transitions."""

    state: str = Field(default="connected")
    reason_code: str = Field(default="simulated_state")
    missing_scopes: list[str] = Field(default_factory=list)
    granted_scopes: list[str] = Field(default_factory=list)
    reauth_required: bool = False
    why_this_permission: dict[str, str] = Field(default_factory=dict)


_INTEGRATION_STATES: dict[str, IntegrationStateRecord] = {}
_SCOPE_MAP_CACHE: dict[str, Any] | None = None


def _utc_now_iso() -> str:
    return datetime.now(UTC).isoformat()


def _no_store_headers(response: Response) -> None:
    response.headers["Cache-Control"] = "no-store, no-cache, max-age=0"
    response.headers["Pragma"] = "no-cache"


def _load_scope_map() -> dict[str, Any]:
    global _SCOPE_MAP_CACHE  # noqa: PLW0603
    if _SCOPE_MAP_CACHE is not None:
        return _SCOPE_MAP_CACHE

    path = Path("contracts") / "ui_api" / "permissions_scope_map.json"
    if not path.exists():
        _SCOPE_MAP_CACHE = {"integrations": {}}
        return _SCOPE_MAP_CACHE
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        _SCOPE_MAP_CACHE = {"integrations": {}}
        return _SCOPE_MAP_CACHE
    if not isinstance(payload, dict):
        payload = {"integrations": {}}
    payload.setdefault("integrations", {})
    _SCOPE_MAP_CACHE = payload
    return payload


def _scope_details(integration_id: str, requested_feature: str | None) -> tuple[list[str], dict[str, str]]:
    mapping = _load_scope_map().get("integrations", {})
    integration = mapping.get(integration_id) if isinstance(mapping, dict) else None
    if not isinstance(integration, dict):
        return ([], {})

    required = list(integration.get("base_scopes") or [])
    incremental = integration.get("incremental_scopes")
    if (
        requested_feature
        and isinstance(incremental, dict)
        and isinstance(incremental.get(requested_feature), list)
    ):
        required.extend(str(item) for item in incremental.get(requested_feature, []))

    why = {
        str(scope): f"Required for {integration_id}:{requested_feature or 'base'} capability"
        for scope in required
    }
    return (sorted({str(item) for item in required if str(item).strip()}), why)


def _build_state(
    *,
    integration_id: str,
    granted_scopes: list[str],
    requested_feature: str | None,
) -> IntegrationStateRecord:
    required_scopes, why = _scope_details(integration_id, requested_feature)
    granted = sorted({str(item) for item in granted_scopes if str(item).strip()})
    missing = [scope for scope in required_scopes if scope not in granted]
    state = "connected" if not missing else "limited"
    reason_code = "all_required_scopes_granted" if not missing else "partial_grant_missing_scopes"
    return IntegrationStateRecord(
        integration_id=integration_id,
        state=state,
        reason_code=reason_code,
        missing_scopes=missing,
        granted_scopes=granted,
        reauth_required=bool(missing),
        updated_at=_utc_now_iso(),
        why_this_permission=why,
    )


def _upsert_state(
    *,
    integration_id: str,
    state: str,
    reason_code: str,
    missing_scopes: list[str] | None = None,
    granted_scopes: list[str] | None = None,
    reauth_required: bool = False,
    why_this_permission: dict[str, str] | None = None,
) -> IntegrationStateRecord:
    record = IntegrationStateRecord(
        integration_id=integration_id,
        state=state,
        reason_code=reason_code,
        missing_scopes=list(missing_scopes or []),
        granted_scopes=list(granted_scopes or []),
        reauth_required=reauth_required,
        updated_at=_utc_now_iso(),
        why_this_permission=dict(why_this_permission or {}),
    )
    _INTEGRATION_STATES[integration_id] = record
    return record


def simulate_integration_state(
    *,
    integration_id: str,
    state: str,
    reason_code: str = "simulated_state",
    missing_scopes: list[str] | None = None,
    granted_scopes: list[str] | None = None,
    reauth_required: bool | None = None,
    why_this_permission: dict[str, str] | None = None,
) -> IntegrationStateRecord:
    """Public helper used by dev tools/tests to simulate integration states."""
    normalized_state = str(state or "").strip().lower()
    if normalized_state not in _SIMULATOR_ALLOWED_STATES:
        msg = f"unsupported_simulated_state:{normalized_state}"
        raise ValueError(msg)
    return _upsert_state(
        integration_id=integration_id,
        state=normalized_state,
        reason_code=str(reason_code or "simulated_state"),
        missing_scopes=list(missing_scopes or []),
        granted_scopes=list(granted_scopes or []),
        reauth_required=(
            bool(reauth_required)
            if reauth_required is not None
            else normalized_state in {"limited", "expired", "revoked", "error"}
        ),
        why_this_permission=dict(why_this_permission or {}),
    )


def _ensure_permission_simulator_enabled() -> None:
    env_name = str(get_settings().env or "").strip().lower()
    if env_name in {"prod", "production"}:
        raise HTTPException(status_code=403, detail="permission_simulator_disabled_in_production")
    if not is_feature_enabled("PHASE10_PERMISSION_SIMULATOR_ENABLED"):
        raise HTTPException(status_code=403, detail="permission_simulator_disabled_by_flag")


@router.get("/integrations/states")
async def list_integration_states() -> dict[str, list[dict[str, Any]]]:
    """Return integration state matrix used by Phase9 permissions UX."""
    if not _INTEGRATION_STATES:
        default = _upsert_state(
            integration_id="mcp",
            state="limited",
            reason_code="not_connected",
            missing_scopes=["mcp:read"],
            granted_scopes=[],
            reauth_required=True,
            why_this_permission={"mcp:read": "Required to list available MCP tools safely."},
        )
        return {"integrations": [default.model_dump(mode="json")]}
    rows = [row.model_dump(mode="json") for row in _INTEGRATION_STATES.values()]
    rows.sort(key=lambda item: str(item.get("integration_id") or ""))
    return {"integrations": rows}


@router.post("/integrations/{integration_id}/connect")
async def connect_integration(
    integration_id: str,
    payload: IntegrationConnectRequest,
    response: Response,
) -> dict[str, Any]:
    """Set connected/limited state based on incremental granted scopes."""
    _no_store_headers(response)
    record = _build_state(
        integration_id=integration_id,
        granted_scopes=payload.granted_scopes,
        requested_feature=payload.requested_feature,
    )
    _INTEGRATION_STATES[integration_id] = record
    audit_log.log(
        "integration.permission_connected",
        actor="api.integrations.connect",
        resource=integration_id,
        outcome=record.state,
        details={
            "reason_code": record.reason_code,
            "missing_scopes": record.missing_scopes,
            "granted_scopes": record.granted_scopes,
            "requested_feature": payload.requested_feature,
        },
    )
    return record.model_dump(mode="json")


@router.post("/integrations/{integration_id}/simulate-state")
async def simulate_integration_state_endpoint(
    integration_id: str,
    payload: IntegrationSimulateRequest,
    response: Response,
) -> dict[str, Any]:
    """Dev/staging permission simulator endpoint for deterministic QA flows."""
    _ensure_permission_simulator_enabled()
    _no_store_headers(response)
    try:
        record = simulate_integration_state(
            integration_id=integration_id,
            state=payload.state,
            reason_code=payload.reason_code,
            missing_scopes=payload.missing_scopes,
            granted_scopes=payload.granted_scopes,
            reauth_required=payload.reauth_required,
            why_this_permission=payload.why_this_permission,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    audit_log.log(
        "integration.permission_simulated",
        actor="api.integrations.simulate_state",
        resource=integration_id,
        outcome=record.state,
        details={
            "reason_code": record.reason_code,
            "missing_scopes": record.missing_scopes,
            "granted_scopes": record.granted_scopes,
        },
    )
    return record.model_dump(mode="json")


@router.post("/integrations/{integration_id}/reauth")
async def reauth_integration(
    integration_id: str,
    payload: IntegrationConnectRequest,
    response: Response,
) -> dict[str, Any]:
    """Re-authenticate integration and recompute connected/limited state."""
    _no_store_headers(response)
    if integration_id not in _INTEGRATION_STATES:
        raise HTTPException(status_code=404, detail="integration_not_found")
    record = _build_state(
        integration_id=integration_id,
        granted_scopes=payload.granted_scopes,
        requested_feature=payload.requested_feature,
    )
    _INTEGRATION_STATES[integration_id] = record
    audit_log.log(
        "integration.permission_reauth",
        actor="api.integrations.reauth",
        resource=integration_id,
        outcome=record.state,
        details={
            "reason_code": record.reason_code,
            "missing_scopes": record.missing_scopes,
            "granted_scopes": record.granted_scopes,
            "requested_feature": payload.requested_feature,
        },
    )
    return record.model_dump(mode="json")


@router.post("/integrations/{integration_id}/expire")
async def expire_integration(integration_id: str) -> dict[str, Any]:
    """Mark one integration as expired (token/session expired)."""
    if integration_id not in _INTEGRATION_STATES:
        raise HTTPException(status_code=404, detail="integration_not_found")
    current = _INTEGRATION_STATES[integration_id]
    record = _upsert_state(
        integration_id=integration_id,
        state="expired",
        reason_code="token_expired",
        missing_scopes=list(current.missing_scopes),
        granted_scopes=list(current.granted_scopes),
        reauth_required=True,
        why_this_permission=dict(current.why_this_permission),
    )
    audit_log.log(
        "integration.permission_expired",
        actor="api.integrations.expire",
        resource=integration_id,
        outcome="expired",
    )
    return record.model_dump(mode="json")


@router.post("/integrations/{integration_id}/revoke")
async def revoke_integration(integration_id: str) -> dict[str, Any]:
    """Revoke integration and clear granted scopes."""
    current = _INTEGRATION_STATES.get(integration_id)
    missing = list(current.missing_scopes) if current is not None else []
    why = dict(current.why_this_permission) if current is not None else {}
    record = _upsert_state(
        integration_id=integration_id,
        state="revoked",
        reason_code="user_revoked",
        missing_scopes=missing,
        granted_scopes=[],
        reauth_required=True,
        why_this_permission=why,
    )
    audit_log.log(
        "integration.permission_revoked",
        actor="api.integrations.revoke",
        resource=integration_id,
        outcome="revoked",
    )
    return record.model_dump(mode="json")
