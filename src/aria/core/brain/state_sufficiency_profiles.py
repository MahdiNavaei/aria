"""Phase 54 state sufficiency profiles and deterministic defaults."""

from __future__ import annotations

from enum import Enum
from typing import Any


class StateSufficiencyProfile(str, Enum):
    """Cross-environment sufficiency profile identifiers."""

    SEARCH_RESULTS_READY = "SEARCH_RESULTS_READY"
    LIST_EXTRACT_READY = "LIST_EXTRACT_READY"
    DETAIL_VIEW_READY = "DETAIL_VIEW_READY"
    FORM_INTERACTION_READY = "FORM_INTERACTION_READY"
    FORM_SUBMIT_READY = "FORM_SUBMIT_READY"
    FILE_WRITE_COMPLETE = "FILE_WRITE_COMPLETE"
    FILE_READ_PARSEABLE = "FILE_READ_PARSEABLE"
    SPREADSHEET_SCHEMA_READY = "SPREADSHEET_SCHEMA_READY"
    CLI_COMMAND_SETTLED = "CLI_COMMAND_SETTLED"
    IDE_TASK_COMPLETE = "IDE_TASK_COMPLETE"
    ARTIFACT_AVAILABLE = "ARTIFACT_AVAILABLE"
    TOOL_RESPONSE_STABLE = "TOOL_RESPONSE_STABLE"
    GENERIC_OBSERVATION_SUFFICIENT = "GENERIC_OBSERVATION_SUFFICIENT"


PROFILE_ENVIRONMENT_HINTS: dict[StateSufficiencyProfile, str] = {
    StateSufficiencyProfile.SEARCH_RESULTS_READY: "web",
    StateSufficiencyProfile.LIST_EXTRACT_READY: "web",
    StateSufficiencyProfile.DETAIL_VIEW_READY: "web",
    StateSufficiencyProfile.FORM_INTERACTION_READY: "web",
    StateSufficiencyProfile.FORM_SUBMIT_READY: "web",
    StateSufficiencyProfile.FILE_WRITE_COMPLETE: "filesystem",
    StateSufficiencyProfile.FILE_READ_PARSEABLE: "filesystem",
    StateSufficiencyProfile.SPREADSHEET_SCHEMA_READY: "filesystem",
    StateSufficiencyProfile.CLI_COMMAND_SETTLED: "tool",
    StateSufficiencyProfile.IDE_TASK_COMPLETE: "tool",
    StateSufficiencyProfile.ARTIFACT_AVAILABLE: "tool",
    StateSufficiencyProfile.TOOL_RESPONSE_STABLE: "tool",
    StateSufficiencyProfile.GENERIC_OBSERVATION_SUFFICIENT: "generic",
}


def profile_environment_hint(profile: StateSufficiencyProfile | str) -> str:
    """Return default environment family for a profile."""

    try:
        prof = profile if isinstance(profile, StateSufficiencyProfile) else StateSufficiencyProfile(str(profile))
    except ValueError:
        return "generic"
    return PROFILE_ENVIRONMENT_HINTS.get(prof, "generic")


def default_profile_thresholds(profile: StateSufficiencyProfile | str) -> dict[str, float]:
    """Default deterministic thresholds for each profile."""

    try:
        prof = profile if isinstance(profile, StateSufficiencyProfile) else StateSufficiencyProfile(str(profile))
    except ValueError:
        return {"sufficient_score": 0.65, "confidence_min": 0.25}
    if prof in {StateSufficiencyProfile.SEARCH_RESULTS_READY, StateSufficiencyProfile.LIST_EXTRACT_READY}:
        return {"sufficient_score": 0.72, "confidence_min": 0.45}
    if prof in {StateSufficiencyProfile.DETAIL_VIEW_READY, StateSufficiencyProfile.FORM_INTERACTION_READY, StateSufficiencyProfile.FORM_SUBMIT_READY}:
        return {"sufficient_score": 0.75, "confidence_min": 0.45}
    if prof in {StateSufficiencyProfile.FILE_WRITE_COMPLETE, StateSufficiencyProfile.FILE_READ_PARSEABLE, StateSufficiencyProfile.SPREADSHEET_SCHEMA_READY}:
        return {"sufficient_score": 0.8, "confidence_min": 0.5}
    if prof in {StateSufficiencyProfile.CLI_COMMAND_SETTLED, StateSufficiencyProfile.IDE_TASK_COMPLETE, StateSufficiencyProfile.TOOL_RESPONSE_STABLE}:
        return {"sufficient_score": 0.78, "confidence_min": 0.45}
    if prof == StateSufficiencyProfile.ARTIFACT_AVAILABLE:
        return {"sufficient_score": 0.85, "confidence_min": 0.55}
    return {"sufficient_score": 0.65, "confidence_min": 0.25}


def default_profile_required_signals(profile: StateSufficiencyProfile | str) -> list[str]:
    """Required signals used to form blocking reasons."""

    try:
        prof = profile if isinstance(profile, StateSufficiencyProfile) else StateSufficiencyProfile(str(profile))
    except ValueError:
        return []
    if prof == StateSufficiencyProfile.SEARCH_RESULTS_READY:
        return ["active_url_stable", "result_count"]
    if prof == StateSufficiencyProfile.LIST_EXTRACT_READY:
        return ["result_count", "repeated_capture_consistency"]
    if prof in {StateSufficiencyProfile.DETAIL_VIEW_READY, StateSufficiencyProfile.FORM_INTERACTION_READY}:
        return ["title_stable", "active_url_stable"]
    if prof == StateSufficiencyProfile.FORM_SUBMIT_READY:
        return ["active_url_stable", "target_keyword_presence"]
    if prof == StateSufficiencyProfile.FILE_WRITE_COMPLETE:
        return ["file_exists", "file_size_stable"]
    if prof == StateSufficiencyProfile.FILE_READ_PARSEABLE:
        return ["file_exists", "file_parse_success"]
    if prof == StateSufficiencyProfile.SPREADSHEET_SCHEMA_READY:
        return ["file_parse_success", "expected_columns_present"]
    if prof == StateSufficiencyProfile.CLI_COMMAND_SETTLED:
        return ["exit_code_present", "stdout_stable"]
    if prof in {StateSufficiencyProfile.IDE_TASK_COMPLETE, StateSufficiencyProfile.TOOL_RESPONSE_STABLE}:
        return ["connector_status_terminal"]
    if prof == StateSufficiencyProfile.ARTIFACT_AVAILABLE:
        return ["artifact_hash_present"]
    return []


def default_profile_weights(profile: StateSufficiencyProfile | str) -> dict[str, float]:
    """Profile-specific signal weights (pre-normalization)."""

    try:
        prof = profile if isinstance(profile, StateSufficiencyProfile) else StateSufficiencyProfile(str(profile))
    except ValueError:
        return {"observation_age_ms": -0.2, "repeated_capture_consistency": 0.8}
    if prof == StateSufficiencyProfile.SEARCH_RESULTS_READY:
        return {
            "result_count": 1.2,
            "skeleton_count": -1.0,
            "active_url_stable": 0.9,
            "title_stable": 0.6,
            "network_quiet_window_ms": 0.8,
            "repeated_capture_consistency": 1.0,
            "observation_age_ms": -0.5,
        }
    if prof == StateSufficiencyProfile.LIST_EXTRACT_READY:
        return {
            "result_count": 1.1,
            "target_keyword_presence": 0.8,
            "repeated_capture_consistency": 1.2,
            "dom_mutation_rate": -0.7,
            "skeleton_count": -0.8,
            "observation_age_ms": -0.4,
        }
    if prof in {StateSufficiencyProfile.FILE_WRITE_COMPLETE, StateSufficiencyProfile.FILE_READ_PARSEABLE, StateSufficiencyProfile.SPREADSHEET_SCHEMA_READY}:
        return {
            "file_exists": 0.9,
            "file_size_stable": 1.0,
            "file_parse_success": 1.0,
            "expected_columns_present": 1.2,
            "sheet_count": 0.4,
            "observation_age_ms": -0.2,
        }
    if prof in {StateSufficiencyProfile.CLI_COMMAND_SETTLED, StateSufficiencyProfile.TOOL_RESPONSE_STABLE, StateSufficiencyProfile.IDE_TASK_COMPLETE}:
        return {
            "stdout_stable": 1.0,
            "exit_code_present": 1.0,
            "connector_status_terminal": 1.0,
            "artifact_hash_present": 0.7,
            "observation_age_ms": -0.2,
        }
    return {
        "repeated_capture_consistency": 1.0,
        "target_keyword_presence": 0.6,
        "observation_age_ms": -0.4,
    }


def infer_profile_from_capability(capability: str, parameters: dict[str, Any] | None = None) -> StateSufficiencyProfile:
    """Best-effort deterministic profile inference for executor integration."""

    cap = str(capability or "").lower()
    params = dict(parameters or {})
    if cap.startswith("web."):
        if cap in {"web.extract", "web.agent"}:
            return StateSufficiencyProfile.LIST_EXTRACT_READY
        if cap in {"web.click", "web.fill"}:
            return StateSufficiencyProfile.FORM_INTERACTION_READY
        if cap == "web.navigate":
            return StateSufficiencyProfile.DETAIL_VIEW_READY
        return StateSufficiencyProfile.GENERIC_OBSERVATION_SUFFICIENT
    if "spreadsheet" in cap or str(params.get("format") or "").lower() in {"xlsx", "excel"}:
        return StateSufficiencyProfile.SPREADSHEET_SCHEMA_READY
    if "file" in cap or "document" in cap:
        return StateSufficiencyProfile.FILE_READ_PARSEABLE
    if "cli" in cap or "command" in cap or "cursor.run_command" == cap:
        return StateSufficiencyProfile.CLI_COMMAND_SETTLED
    if "artifact" in cap:
        return StateSufficiencyProfile.ARTIFACT_AVAILABLE
    return StateSufficiencyProfile.GENERIC_OBSERVATION_SUFFICIENT

