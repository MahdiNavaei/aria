from __future__ import annotations

from typing import Any


def infer_environment_family(capability: str | None, payload: dict[str, Any] | None = None, *, state_domain: str | None = None) -> str:
    cap = str(capability or "")
    data = dict(payload or {})
    if cap.startswith("web.") or str(state_domain or "").lower() in {"web", "browser", "job_apply"}:
        return "web"
    if cap.startswith("desktop.") or cap.startswith("windows."):
        return "desktop"
    if any(x in cap for x in ["file", "document", "spreadsheet"]) or data.get("artifact_path") or data.get("file_path"):
        return "filesystem"
    if any(x in cap for x in ["cli", "command", "shell", "tool", "ide"]):
        return "tool"
    if isinstance((data.get("structured_observation") or {}), dict):
        domain = str(((data.get("structured_observation") or {}).get("domain") or "")).lower()
        if domain in {"web", "desktop", "tool", "filesystem", "cli", "ide"}:
            return "tool" if domain in {"cli", "ide"} else domain
    return "generic"


def build_source_context(*, state: dict[str, Any], capability: str | None = None, step_id: str | None = None, origin: str) -> dict[str, Any]:
    return {
        "origin": str(origin),
        "session_id": state.get("session_id"),
        "run_id": state.get("run_id"),
        "domain": state.get("domain"),
        "task_status": str(state.get("task_status") or ""),
        "step_id": step_id or (getattr(getattr(state.get("plan"), "current_step", None), "step_id", None) if state.get("plan") is not None else None),
        "capability": str(capability or ""),
    }


def build_planner_observation_payload(*, state: dict[str, Any], plan: Any) -> dict[str, Any]:  # noqa: ANN401
    current_obs = state.get("current_observation") if isinstance(state.get("current_observation"), dict) else {}
    next_capability = ""
    try:
        next_capability = str(getattr(getattr(plan, "current_step", None), "capability", "") or "")
    except Exception:  # noqa: BLE001
        next_capability = ""
    return {
        **dict(current_obs or {}),
        "next_capability": next_capability,
        "goal": str(state.get("goal") or ""),
    }


def build_executor_observation_payload(
    *,
    state: dict[str, Any],
    capability: str,
    parameters: dict[str, Any] | None,
    execution_payload: dict[str, Any] | None,
    execution_success: bool,
) -> dict[str, Any]:
    payload = dict(execution_payload or {})
    current_obs = state.get("current_observation") if isinstance(state.get("current_observation"), dict) else {}
    merged = {
        **dict(current_obs or {}),
        **payload,
        "capability": str(capability or ""),
        "parameters": dict(parameters or {}),
        "execution_success": bool(execution_success),
    }
    if merged.get("link_count") is None and isinstance(merged.get("links"), list):
        merged["link_count"] = len(merged.get("links") or [])
    return merged
