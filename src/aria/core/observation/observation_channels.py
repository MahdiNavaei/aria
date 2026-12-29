from __future__ import annotations

from typing import Any

from aria.core.observation.observation_bundle_models import ObservationChannel, ObservationSignalRecord
from aria.core.observation.observation_normalization import normalize_signal_key, normalize_observation_value
from aria.core.observation.observation_serialization import deterministic_fingerprint


def _signal(channel: str, key: str, value: Any, *, value_type: str | None = None, age_ms: int | None = None, provenance: dict[str, Any] | None = None) -> ObservationSignalRecord:
    clean_key = normalize_signal_key(key)
    norm = normalize_observation_value(value, max_list_items=8, max_str_chars=128, max_depth=3)
    if value_type is None:
        if isinstance(norm, bool):
            value_type = "bool"
        elif isinstance(norm, int):
            value_type = "int"
        elif isinstance(norm, float):
            value_type = "float"
        elif isinstance(norm, str):
            value_type = "str"
        elif isinstance(norm, list):
            value_type = "list"
        elif isinstance(norm, dict):
            value_type = "dict"
        elif norm is None:
            value_type = "null"
        else:
            value_type = "unknown"
    return ObservationSignalRecord(
        key=clean_key,
        value=norm,
        value_type=value_type,
        source_channel=channel,
        observation_age_ms=age_ms,
        freshness_ms=age_ms,
        provenance=dict(provenance or {}),
    )


def build_channels_for_environment(
    *,
    environment_family: str,
    data: dict[str, Any] | None,
    capture_policy: dict[str, Any] | None = None,
) -> list[ObservationChannel]:
    env = str(environment_family or "generic").lower()
    payload = dict(data or {})
    if env == "web":
        return _web_channels(payload)
    if env in {"desktop", "windows", "ui"}:
        return _desktop_channels(payload)
    if env in {"filesystem", "file", "document", "spreadsheet"}:
        return _filesystem_channels(payload)
    if env in {"tool", "cli", "ide"}:
        return _tool_channels(payload)
    return _generic_channels(payload)


def _channel(channel_type: str, signals: list[ObservationSignalRecord], metadata: dict[str, Any] | None = None) -> ObservationChannel:
    ch = ObservationChannel(channel_type=channel_type, signals=signals, metadata=dict(metadata or {}))
    ch.channel_fingerprint = deterministic_fingerprint(ch.model_dump(mode="json"))
    return ch


def _web_channels(data: dict[str, Any]) -> list[ObservationChannel]:
    nav_signals = [
        _signal("web_navigation_state", "current_url", data.get("current_url") or data.get("page_url")),
        _signal("web_navigation_state", "title", data.get("title")),
        _signal("web_navigation_state", "active_url_stable", data.get("active_url_stable")),
        _signal("web_navigation_state", "title_stable", data.get("title_stable")),
        _signal("web_navigation_state", "observation_age_ms", data.get("observation_age_ms"), value_type="float"),
    ]
    dom_signals = [
        _signal("web_dom", "result_count", data.get("result_count"), value_type="float"),
        _signal("web_dom", "link_count", data.get("link_count") if data.get("link_count") is not None else (len(data.get("links") or []) if isinstance(data.get("links"), list) else None), value_type="float"),
        _signal("web_dom", "skeleton_count", data.get("skeleton_count"), value_type="float"),
        _signal("web_dom", "dom_mutation_rate", data.get("dom_mutation_rate"), value_type="float"),
        _signal("web_dom", "repeated_capture_consistency", data.get("repeated_capture_consistency"), value_type="float"),
        _signal("web_dom", "target_keyword_presence", data.get("target_keyword_presence")),
    ]
    network_signals = [
        _signal("web_network_summary", "network_quiet_window_ms", data.get("network_quiet_window_ms"), value_type="float"),
        _signal("web_network_summary", "status_code", data.get("status_code"), value_type="int"),
    ]
    return [
        _channel("web_navigation_state", nav_signals, {"environment_family": "web"}),
        _channel("web_dom", dom_signals, {"environment_family": "web"}),
        _channel("web_network_summary", network_signals, {"environment_family": "web"}),
    ]


def _desktop_channels(data: dict[str, Any]) -> list[ObservationChannel]:
    win_signals = [
        _signal("desktop_window_state", "window_visible", data.get("window_visible")),
        _signal("desktop_window_state", "window_focus", data.get("window_focus") or data.get("focus")),
        _signal("desktop_window_state", "process_busy", data.get("process_busy") or data.get("busy")),
        _signal("desktop_window_state", "window_title", data.get("window_title")),
    ]
    ui_signals = [
        _signal("desktop_ui_state", "control_tree_count", data.get("control_tree_count") or data.get("control_count"), value_type="float"),
        _signal("desktop_ui_state", "dialog_visible", data.get("dialog_visible")),
        _signal("desktop_ui_state", "controls_enabled", data.get("controls_enabled")),
        _signal("desktop_ui_state", "observation_age_ms", data.get("observation_age_ms"), value_type="float"),
    ]
    return [
        _channel("desktop_window_state", win_signals, {"environment_family": "desktop"}),
        _channel("desktop_ui_state", ui_signals, {"environment_family": "desktop"}),
    ]


def _filesystem_channels(data: dict[str, Any]) -> list[ObservationChannel]:
    fs_signals = [
        _signal("filesystem_state", "file_exists", data.get("file_exists")),
        _signal("filesystem_state", "file_size_stable", data.get("file_size_stable")),
        _signal("filesystem_state", "file_size", data.get("file_size"), value_type="float"),
        _signal("filesystem_state", "artifact_hash_present", bool(data.get("artifact_hash"))),
        _signal("filesystem_state", "path", data.get("path") or data.get("artifact_path")),
    ]
    doc_signals = [
        _signal("document_parse_state", "file_parse_success", data.get("file_parse_success") or data.get("parse_success")),
        _signal("document_parse_state", "sheet_count", data.get("sheet_count"), value_type="float"),
        _signal("document_parse_state", "expected_columns_present", data.get("expected_columns_present")),
    ]
    spreadsheet_signals = [
        _signal("spreadsheet_schema_state", "sheet_count", data.get("sheet_count"), value_type="float"),
        _signal("spreadsheet_schema_state", "expected_columns_present", data.get("expected_columns_present")),
        _signal("spreadsheet_schema_state", "required_columns", data.get("required_columns")),
    ]
    return [
        _channel("filesystem_state", fs_signals, {"environment_family": "filesystem"}),
        _channel("document_parse_state", doc_signals, {"environment_family": "filesystem"}),
        _channel("spreadsheet_schema_state", spreadsheet_signals, {"environment_family": "filesystem"}),
    ]


def _tool_channels(data: dict[str, Any]) -> list[ObservationChannel]:
    process_signals = [
        _signal("cli_process_state", "exit_code", data.get("exit_code"), value_type="int"),
        _signal("cli_process_state", "exit_code_present", data.get("exit_code_present") if data.get("exit_code_present") is not None else (data.get("exit_code") is not None)),
        _signal("cli_process_state", "connector_status", data.get("connector_status")),
        _signal("cli_process_state", "connector_status_terminal", data.get("connector_status_terminal")),
    ]
    output_signals = [
        _signal("cli_output_state", "stdout_stable", data.get("stdout_stable")),
        _signal("cli_output_state", "stdout_hash", data.get("stdout_hash")),
        _signal("cli_output_state", "previous_stdout_hash", data.get("previous_stdout_hash")),
        _signal("cli_output_state", "line_count", data.get("line_count"), value_type="float"),
        _signal("cli_output_state", "artifact_hash_present", bool(data.get("artifact_hash"))),
    ]
    return [
        _channel("cli_process_state", process_signals, {"environment_family": "tool"}),
        _channel("cli_output_state", output_signals, {"environment_family": "tool"}),
    ]


def _generic_channels(data: dict[str, Any]) -> list[ObservationChannel]:
    signals = [
        _signal("generic_runtime_state", "observation_age_ms", data.get("observation_age_ms"), value_type="float"),
        _signal("generic_runtime_state", "target_keyword_presence", data.get("target_keyword_presence")),
        _signal("generic_runtime_state", "artifact_hash_present", bool(data.get("artifact_hash"))),
        _signal("generic_runtime_state", "connector_status_terminal", data.get("connector_status_terminal")),
    ]
    return [_channel("generic_runtime_state", signals, {"environment_family": "generic"})]
