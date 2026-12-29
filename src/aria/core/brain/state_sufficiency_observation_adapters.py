"""Cross-environment observation adapters for Phase 54 state sufficiency."""

from __future__ import annotations

import hashlib
import json
from typing import Any

from aria.core.brain.state_sufficiency_profiles import StateSufficiencyProfile, profile_environment_hint


def _canon(value: Any) -> str:
    try:
        return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str)
    except Exception:  # noqa: BLE001
        return str(value)


def _fp(value: Any) -> str:
    return hashlib.sha256(_canon(value).encode("utf-8")).hexdigest()[:24]


def normalize_observation_bundle(
    *,
    profile: StateSufficiencyProfile | str,
    observation_bundle: dict[str, Any] | None,
) -> dict[str, Any]:
    """Normalize raw bundle shape into a deterministic cross-env envelope."""

    bundle = dict(observation_bundle or {})
    env = str(bundle.get("environment") or profile_environment_hint(profile)).strip().lower() or "generic"
    data = bundle.get("data")
    if isinstance(data, dict):
        payload = dict(data)
    else:
        payload = {k: v for k, v in bundle.items() if k not in {"environment", "profile"}}
    return {
        "environment": env,
        "profile": str(getattr(profile, "value", profile)),
        "captured_at_ms": bundle.get("captured_at_ms"),
        "capture_attempt_index": int(bundle.get("capture_attempt_index") or 0),
        "data": payload,
        "fingerprint": _fp({"environment": env, "profile": str(getattr(profile, "value", profile)), "data": payload}),
    }


def adapt_observation_bundle(
    *,
    profile: StateSufficiencyProfile | str,
    observation_bundle: dict[str, Any] | None,
) -> dict[str, Any]:
    """Extract normalized signals and metadata from any supported environment bundle."""

    norm = normalize_observation_bundle(profile=profile, observation_bundle=observation_bundle)
    env = str(norm.get("environment") or "generic")
    data = dict(norm.get("data") or {})
    if env == "web":
        extracted = _adapt_web(data)
    elif env in {"desktop", "windows", "window"}:
        extracted = _adapt_desktop(data)
    elif env in {"filesystem", "file", "document"}:
        extracted = _adapt_filesystem(data)
    elif env in {"tool", "cli", "ide"}:
        extracted = _adapt_tool_cli_ide(data)
    else:
        extracted = _adapt_generic(data)
    return {
        **norm,
        "signals": extracted["signals"],
        "readiness_hints": extracted["readiness_hints"],
        "evidence_summary": extracted["evidence_summary"],
    }


def _adapt_web(data: dict[str, Any]) -> dict[str, Any]:
    links = data.get("links")
    result_count = None
    if isinstance(links, list):
        result_count = len([x for x in links if isinstance(x, dict) and x.get("href")])
    elif data.get("result_count") is not None:
        result_count = data.get("result_count")
    current_url = str(data.get("current_url") or data.get("url") or "")
    title = str(data.get("title") or "")
    url_stable = data.get("active_url_stable")
    if url_stable is None:
        prev = str(data.get("previous_url") or "")
        url_stable = bool(current_url and (not prev or prev == current_url))
    title_stable = data.get("title_stable")
    if title_stable is None:
        prev_title = str(data.get("previous_title") or "")
        title_stable = bool(title and (not prev_title or prev_title == title))
    skeleton_count = data.get("skeleton_count")
    if skeleton_count is None:
        skeleton_markers = int(bool(data.get("has_skeleton"))) + int(bool(data.get("has_placeholder_cards")))
        skeleton_count = skeleton_markers
    dom_mutation_rate = data.get("dom_mutation_rate")
    if dom_mutation_rate is None:
        dom_mutation_rate = data.get("mutation_rate")
    target_keyword_presence = data.get("target_keyword_presence")
    if target_keyword_presence is None:
        target_keyword_presence = bool(data.get("query") and str(data.get("query")).strip() and str(data.get("query")).split()[0] in str(data.get("visible_text") or ""))
    repeated_capture_consistency = data.get("repeated_capture_consistency")
    if repeated_capture_consistency is None:
        current_sig = str(data.get("capture_signature") or data.get("dom_signature") or "")
        prev_sig = str(data.get("previous_capture_signature") or data.get("previous_dom_signature") or "")
        if current_sig and prev_sig:
            repeated_capture_consistency = 1.0 if current_sig == prev_sig else 0.0
        else:
            repeated_capture_consistency = data.get("result_links_stable")
    signals = {
        "result_count": result_count,
        "skeleton_count": skeleton_count,
        "active_url_stable": url_stable,
        "title_stable": title_stable,
        "network_quiet_window_ms": data.get("network_quiet_window_ms"),
        "dom_mutation_rate": dom_mutation_rate,
        "target_keyword_presence": target_keyword_presence,
        "observation_age_ms": data.get("observation_age_ms"),
        "repeated_capture_consistency": repeated_capture_consistency,
    }
    return {
        "signals": signals,
        "readiness_hints": {
            "current_url": current_url,
            "title": title,
            "has_next_data": bool(data.get("has_next_data") or data.get("__NEXT_DATA__")),
            "has_captcha": bool(data.get("has_captcha")),
            "has_product_cards": bool((result_count or 0) > 0),
        },
        "evidence_summary": {
            "links_count_raw": int(result_count or 0),
            "dom_signature": str(data.get("dom_signature") or ""),
            "capture_signature": str(data.get("capture_signature") or ""),
        },
    }


def _adapt_desktop(data: dict[str, Any]) -> dict[str, Any]:
    controls_enabled_ratio = data.get("controls_enabled_ratio")
    if controls_enabled_ratio is None:
        try:
            total = int(data.get("control_count") or 0)
            enabled = int(data.get("enabled_control_count") or 0)
            controls_enabled_ratio = (enabled / total) if total > 0 else 0.0
        except Exception:  # noqa: BLE001
            controls_enabled_ratio = 0.0
    signals = {
        "window_focus": data.get("window_focus"),
        "dialog_visible": data.get("dialog_visible"),
        "process_busy": (not bool(data.get("process_busy"))) if data.get("process_busy") is not None else None,
        "target_keyword_presence": data.get("target_control_present"),
        "repeated_capture_consistency": data.get("repeated_capture_consistency"),
        "observation_age_ms": data.get("observation_age_ms"),
        "result_count": controls_enabled_ratio,
    }
    return {
        "signals": signals,
        "readiness_hints": {"window_title": str(data.get("window_title") or ""), "control_count": int(data.get("control_count") or 0)},
        "evidence_summary": {"ui_tree_signature": str(data.get("ui_tree_signature") or "")},
    }


def _adapt_filesystem(data: dict[str, Any]) -> dict[str, Any]:
    expected_cols = data.get("expected_columns_present")
    if isinstance(expected_cols, list):
        expected_cols_signal = len(expected_cols)
    else:
        expected_cols_signal = expected_cols
    signals = {
        "file_exists": data.get("file_exists"),
        "file_size_stable": data.get("file_size_stable"),
        "file_parse_success": data.get("file_parse_success"),
        "sheet_count": data.get("sheet_count"),
        "expected_columns_present": expected_cols_signal,
        "artifact_hash_present": bool(data.get("artifact_hash") or data.get("artifact_hash_present")),
        "observation_age_ms": data.get("observation_age_ms"),
        "repeated_capture_consistency": data.get("repeated_capture_consistency"),
    }
    return {
        "signals": signals,
        "readiness_hints": {"path": str(data.get("path") or ""), "parser": str(data.get("parser") or "")},
        "evidence_summary": {"size_bytes": int(data.get("size_bytes") or 0), "artifact_hash": str(data.get("artifact_hash") or "")},
    }


def _adapt_tool_cli_ide(data: dict[str, Any]) -> dict[str, Any]:
    exit_present = data.get("exit_code_present")
    if exit_present is None:
        exit_present = data.get("exit_code") is not None
    stdout_stable = data.get("stdout_stable")
    if stdout_stable is None and data.get("stdout_hash") is not None and data.get("previous_stdout_hash") is not None:
        stdout_stable = str(data.get("stdout_hash")) == str(data.get("previous_stdout_hash"))
    connector_status_terminal = data.get("connector_status_terminal")
    if connector_status_terminal is None:
        connector_status_terminal = str(data.get("connector_status") or "").lower() in {"succeeded", "failed", "cancelled", "done", "complete"}
    signals = {
        "stdout_stable": stdout_stable,
        "exit_code_present": exit_present,
        "artifact_hash_present": bool(data.get("artifact_hash_present") or data.get("artifact_hash")),
        "connector_status_terminal": connector_status_terminal,
        "tool_response_stable": data.get("tool_response_stable"),
        "observation_age_ms": data.get("observation_age_ms"),
        "repeated_capture_consistency": data.get("repeated_capture_consistency"),
    }
    return {
        "signals": signals,
        "readiness_hints": {
            "connector_status": str(data.get("connector_status") or ""),
            "exit_code": data.get("exit_code"),
            "expected_artifact_path": str(data.get("expected_artifact_path") or ""),
        },
        "evidence_summary": {"stdout_hash": str(data.get("stdout_hash") or ""), "stderr_hash": str(data.get("stderr_hash") or "")},
    }


def _adapt_generic(data: dict[str, Any]) -> dict[str, Any]:
    signals = {
        "target_keyword_presence": data.get("target_keyword_presence"),
        "repeated_capture_consistency": data.get("repeated_capture_consistency"),
        "observation_age_ms": data.get("observation_age_ms"),
        "artifact_hash_present": bool(data.get("artifact_hash_present") or data.get("artifact_hash")),
        "connector_status_terminal": data.get("connector_status_terminal"),
    }
    return {
        "signals": signals,
        "readiness_hints": {"source": str(data.get("source") or "generic")},
        "evidence_summary": {"fingerprint": _fp(data)},
    }

