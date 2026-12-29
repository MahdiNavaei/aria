from __future__ import annotations

import json
import os
import subprocess
import sys
from copy import deepcopy
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[6]
ARTIFACT_DIR = Path(__file__).resolve().parent

sys.path.insert(0, str(REPO_ROOT / "src"))

from aria.core.brain.state_sufficiency_config import load_state_sufficiency_config
from aria.core.brain.state_sufficiency_engine import StateSufficiencyEngine
from aria.core.observation.observation_fabric_config import load_observation_fabric_config
from aria.core.observation.observation_fabric_engine import ObservationFabricEngine
from aria.core.observation.observation_serialization import (
    canonical_bundle_json,
    parse_bundle_best_effort,
    sanitize_compact_summary,
)
from aria.core.observation.observation_stability import analyze_capture_stability


PHASE55_SCOPE_FILES = [
    "src/aria/core/observation/__init__.py",
    "src/aria/core/observation/observation_bundle_models.py",
    "src/aria/core/observation/observation_channels.py",
    "src/aria/core/observation/observation_fabric_config.py",
    "src/aria/core/observation/observation_fabric_engine.py",
    "src/aria/core/observation/observation_integration_helpers.py",
    "src/aria/core/observation/observation_normalization.py",
    "src/aria/core/observation/observation_normalization_helpers.py",
    "src/aria/core/observation/observation_redaction.py",
    "src/aria/core/observation/observation_serialization.py",
    "src/aria/core/observation/observation_stability.py",
    "src/aria/core/brain/nodes/planner.py",
    "src/aria/core/brain/nodes/executor.py",
    "src/aria/core/brain/state_sufficiency_engine.py",
    "src/aria/core/brain/state.py",
    "src/aria/core/schemas/execution.py",
    "tests/unit/core/observation/test_observation_fabric_config_phase55.py",
    "tests/unit/core/observation/test_observation_bundle_models_phase55.py",
    "tests/unit/core/observation/test_observation_normalization_phase55.py",
    "tests/unit/core/observation/test_observation_serialization_phase55.py",
    "tests/unit/core/observation/test_observation_stability_phase55.py",
    "tests/unit/core/observation/test_observation_redaction_phase55.py",
    "tests/unit/core/observation/test_observation_fabric_engine_phase55.py",
    "tests/unit/core/brain/test_phase55_observation_phase54_handshake.py",
    "tests/unit/core/brain/test_planner_observation_fabric_phase55.py",
    "tests/unit/core/brain/test_executor_observation_fabric_phase55.py",
    "tests/unit/core/hand/test_contracts_observation_fabric_phase55.py",
]


def run(cmd: list[str], *, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        cwd=REPO_ROOT,
        text=True,
        capture_output=True,
        check=check,
    )


def write_text(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8")


def write_json(path: Path, payload: Any) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")


def rel(path: Path) -> str:
    try:
        return path.relative_to(REPO_ROOT).as_posix()
    except Exception:
        return str(path)


def git_status_scoped() -> dict[str, str]:
    proc = run(["git", "status", "--short", "--"] + PHASE55_SCOPE_FILES, check=False)
    out: dict[str, str] = {}
    for line in proc.stdout.splitlines():
        if not line.strip():
            continue
        status = line[:2]
        file_path = line[3:].strip()
        out[file_path.replace("\\", "/")] = status
    return out


def git_ls_tracked() -> set[str]:
    proc = run(["git", "ls-files", "--"] + PHASE55_SCOPE_FILES, check=False)
    return {ln.strip().replace("\\", "/") for ln in proc.stdout.splitlines() if ln.strip()}


def build_touched_files() -> None:
    tracked = git_ls_tracked()
    scoped_status = git_status_scoped()
    lines = []
    lines.append("# Phase55 touched_files.txt")
    lines.append("")
    lines.append("## scope_files")
    for fp in PHASE55_SCOPE_FILES:
        key = fp.replace("\\", "/")
        lines.append(f"- {key} | tracked={'yes' if key in tracked else 'no'} | status={scoped_status.get(key, '--')}")
    write_text(ARTIFACT_DIR / "touched_files.txt", "\n".join(lines) + "\n")
    write_json(
        ARTIFACT_DIR / "phase55_scoped_status.json",
        {"tracked_files": sorted(tracked), "scoped_status": scoped_status},
    )


def build_git_artifacts() -> None:
    write_text(ARTIFACT_DIR / "git_status_short.txt", run(["git", "status", "--short"], check=False).stdout)
    write_text(ARTIFACT_DIR / "git_head.txt", run(["git", "rev-parse", "HEAD"], check=False).stdout)
    write_text(ARTIFACT_DIR / "git_branch_show_current.txt", run(["git", "branch", "--show-current"], check=False).stdout)
    write_text(ARTIFACT_DIR / "git_status_short_scoped_phase55.txt", run(["git", "status", "--short", "--"] + PHASE55_SCOPE_FILES, check=False).stdout)
    write_text(ARTIFACT_DIR / "diff_stat.txt", run(["git", "diff", "--stat", "--"] + PHASE55_SCOPE_FILES, check=False).stdout)
    write_text(ARTIFACT_DIR / "scoped_git_patch.patch", run(["git", "diff", "--"] + PHASE55_SCOPE_FILES, check=False).stdout)
    write_text(
        ARTIFACT_DIR / "git_diff_event_contract_paths.txt",
        run(
            [
                "git",
                "diff",
                "--",
                "src/aria/models/events/envelope.py",
                "src/aria/core/events/envelope_contract.py",
                "src/aria/adapters/kafka/event_bus.py",
            ],
            check=False,
        ).stdout,
    )
    note = (
        "Phase55 artifacts use a scoped tracked `git diff` export. Untracked new files under `src/aria/core/observation/` and new tests may not appear in "
        "`scoped_git_patch.patch` / `diff_stat.txt`; see `touched_files.txt` and `git_status_short_scoped_phase55.txt` for full scope visibility.\n"
    )
    write_text(ARTIFACT_DIR / "dirty_worktree_scope_note.txt", note)


def _scan_lines(file_rel: str, predicates: list[str]) -> list[str]:
    path = REPO_ROOT / file_rel
    if not path.exists():
        return [f"{file_rel}:<missing>"]
    lines = path.read_text(encoding="utf-8").splitlines()
    out: list[str] = []
    for i, line in enumerate(lines, start=1):
        if any(p in line for p in predicates):
            out.append(f"{file_rel}:{i}: {line.strip()}")
    return out


def build_line_refs() -> None:
    core_map: dict[str, list[str]] = {
        "src/aria/core/observation/observation_bundle_models.py": [
            "class ObservationSignalRecord",
            "class ObservationChannel",
            "class ObservationStabilitySummary",
            "class ObservationBundle",
        ],
        "src/aria/core/observation/observation_fabric_config.py": [
            "class ObservationCapturePolicy",
            "class ObservationFabricConfig",
            "def load_observation_fabric_config",
        ],
        "src/aria/core/observation/observation_fabric_engine.py": [
            "class ObservationFabricEngine",
            "def capture_bundle",
            "def build_planner_context",
            "def build_executor_feedback",
            "_phase54_handshake_payload",
        ],
        "src/aria/core/observation/observation_channels.py": [
            "def build_channels_for_environment",
            "def _web_channels",
            "def _desktop_channels",
            "def _filesystem_channels",
            "def _tool_channels",
            "def _generic_channels",
        ],
        "src/aria/core/observation/observation_normalization.py": [
            "def normalize_observation_value",
            "def canonical_json",
            "def normalize_signal_key",
        ],
        "src/aria/core/observation/observation_redaction.py": [
            "def redact_observation_value",
            "def _redact_string",
        ],
        "src/aria/core/observation/observation_serialization.py": [
            "def deterministic_fingerprint",
            "def canonical_bundle_json",
            "def sanitize_compact_summary",
            "def parse_bundle_best_effort",
        ],
        "src/aria/core/observation/observation_stability.py": [
            "def analyze_capture_stability",
        ],
        "src/aria/core/observation/observation_integration_helpers.py": [
            "def infer_environment_family",
            "def build_planner_observation_payload",
            "def build_executor_observation_payload",
            "def build_source_context",
        ],
    }
    lines: list[str] = []
    for f, pats in core_map.items():
        lines.extend(_scan_lines(f, pats))
        lines.append("")
    write_text(ARTIFACT_DIR / "phase55_line_refs_core_observation_modules.txt", "\n".join(lines).rstrip() + "\n")

    planner_exec_map = {
        "src/aria/core/brain/nodes/planner.py": [
            "ObservationFabricEngine",
            "load_observation_fabric_config",
            "_build_observation_fabric_phase55_planner_context",
            "observation_fabric_phase55",
            "phase55_observation_ctx",
        ],
        "src/aria/core/brain/nodes/executor.py": [
            "ObservationFabricEngine",
            "load_observation_fabric_config",
            "_annotate_execution_result_observation_fabric_phase55",
            "_attach_phase55_summaries",
            "observation_fabric_summary",
            "phase55_observation_",
        ],
    }
    lines = []
    for f, pats in planner_exec_map.items():
        lines.extend(_scan_lines(f, pats))
        lines.append("")
    write_text(ARTIFACT_DIR / "phase55_line_refs_planner_executor_integration.txt", "\n".join(lines).rstrip() + "\n")

    handshake_lines = []
    handshake_lines.extend(
        _scan_lines(
            "src/aria/core/brain/state_sufficiency_engine.py",
            ["phase55_observation", "_merge_phase55_signals_into_data", "observation_fabric_summary"],
        )
    )
    write_text(ARTIFACT_DIR / "phase55_line_refs_phase54_handshake_points.txt", "\n".join(handshake_lines) + "\n")

    contract_lines = []
    contract_lines.extend(_scan_lines("src/aria/core/schemas/execution.py", ["observation_fabric_summary"]))
    contract_lines.extend(_scan_lines("src/aria/core/brain/state.py", ["observation_fabric_summary"]))
    write_text(ARTIFACT_DIR / "phase55_line_refs_contract_model_changes.txt", "\n".join(contract_lines) + "\n")

    test_files = [
        "tests/unit/core/observation/test_observation_fabric_config_phase55.py",
        "tests/unit/core/observation/test_observation_bundle_models_phase55.py",
        "tests/unit/core/observation/test_observation_normalization_phase55.py",
        "tests/unit/core/observation/test_observation_serialization_phase55.py",
        "tests/unit/core/observation/test_observation_stability_phase55.py",
        "tests/unit/core/observation/test_observation_redaction_phase55.py",
        "tests/unit/core/observation/test_observation_fabric_engine_phase55.py",
        "tests/unit/core/brain/test_phase55_observation_phase54_handshake.py",
        "tests/unit/core/brain/test_planner_observation_fabric_phase55.py",
        "tests/unit/core/brain/test_executor_observation_fabric_phase55.py",
        "tests/unit/core/hand/test_contracts_observation_fabric_phase55.py",
    ]
    lines = []
    for f in test_files:
        lines.extend(_scan_lines(f, ["def test_"]))
    write_text(ARTIFACT_DIR / "phase55_line_refs_tests.txt", "\n".join(lines) + "\n")


def _engine_from_config(raw: dict[str, Any]) -> ObservationFabricEngine:
    return ObservationFabricEngine(load_observation_fabric_config(raw))


def build_config_examples() -> None:
    examples = {
        "default": load_observation_fabric_config({}).model_dump(mode="json"),
        "advisory_rich": load_observation_fabric_config(
            {
                "enabled": True,
                "rollout_mode": "advisory",
                "capture_policy": {
                    "diagnostics_mode": "verbose",
                    "repeated_capture_strategy": "bounded",
                    "repeated_capture_count": 3,
                    "repeated_capture_window_ms": 1200,
                    "payload_max_bytes": 2048,
                    "payload_max_channel_count": 8,
                    "payload_max_signals_per_channel": 12,
                    "payload_max_list_items": 6,
                    "payload_max_str_chars": 128,
                    "stability_selected_keys": {
                        "web": ["result_count", "link_count", "skeleton_count", "title", "current_url"],
                        "tool": ["connector_status", "stdout_hash", "exit_code"],
                    },
                },
            }
        ).model_dump(mode="json"),
        "active_guarded": load_observation_fabric_config(
            {
                "enabled": True,
                "rollout_mode": "active_guarded",
                "capture_policy": {
                    "repeated_capture_strategy": "bounded",
                    "repeated_capture_count": 2,
                    "strict_mode": True,
                },
            }
        ).model_dump(mode="json"),
        "redaction_modes": {
            "standard": load_observation_fabric_config({"enabled": True, "rollout_mode": "advisory", "capture_policy": {"redaction_mode": "standard"}}).model_dump(mode="json"),
            "strict": load_observation_fabric_config({"enabled": True, "rollout_mode": "advisory", "capture_policy": {"redaction_mode": "strict"}}).model_dump(mode="json"),
            "none": load_observation_fabric_config({"enabled": True, "rollout_mode": "advisory", "capture_policy": {"redaction_mode": "none"}}).model_dump(mode="json"),
        },
    }
    write_json(ARTIFACT_DIR / "phase55_config_examples.json", examples)


def build_sample_bundles() -> None:
    rich_cfg = {
        "enabled": True,
        "rollout_mode": "advisory",
        "capture_policy": {
            "diagnostics_mode": "verbose",
            "repeated_capture_strategy": "bounded",
            "repeated_capture_count": 3,
            "payload_max_bytes": 1800,
            "payload_max_channel_count": 8,
            "payload_max_signals_per_channel": 12,
            "payload_max_list_items": 6,
            "payload_max_str_chars": 80,
            "stability_selected_keys": {
                "web": ["result_count", "skeleton_count", "title", "current_url", "link_count"],
                "filesystem": ["file_size", "file_size_stable", "file_parse_success"],
                "tool": ["stdout_hash", "exit_code", "connector_status"],
                "desktop": ["window_focus", "process_busy", "control_tree_count"],
            },
        },
    }
    engine = _engine_from_config(rich_cfg)
    samples: dict[str, Any] = {}

    samples["web_unstable_capture"] = engine.capture_bundle(
        environment_family="web",
        observation_data={
            "current_url": "https://x/search?q=foo",
            "title": "Search",
            "result_count": 0,
            "skeleton_count": 4,
            "link_count": 10,
            "network_quiet_window_ms": 200,
            "captured_at_ms": 1,
        },
        repeated_capture_observations=[
            {"current_url": "https://x/search?q=foo", "title": "Search", "result_count": 3, "skeleton_count": 2, "link_count": 15},
            {"current_url": "https://x/search?q=foo", "title": "Search", "result_count": 12, "skeleton_count": 0, "link_count": 20},
        ],
        capture_sequence_index=0,
        attempt_index=0,
    ).model_dump(mode="json")
    samples["web_stabilized_capture"] = engine.capture_bundle(
        environment_family="web",
        observation_data={"current_url": "https://x/search?q=foo", "title": "Search", "result_count": 12, "skeleton_count": 0, "link_count": 20},
        repeated_capture_observations=[{"current_url": "https://x/search?q=foo", "title": "Search", "result_count": 12, "skeleton_count": 0, "link_count": 20}] * 2,
        capture_sequence_index=1,
        attempt_index=0,
    ).model_dump(mode="json")
    samples["filesystem_file_write_stabilization"] = engine.capture_bundle(
        environment_family="filesystem",
        observation_data={"file_exists": True, "file_size": 100, "file_size_stable": False, "file_parse_success": False, "sheet_count": 0, "artifact_path": "D:/tmp/out.xlsx"},
        repeated_capture_observations=[{"file_exists": True, "file_size": 120, "file_size_stable": True, "file_parse_success": True, "sheet_count": 1, "artifact_path": "D:/tmp/out.xlsx"}],
        capture_sequence_index=2,
        attempt_index=0,
    ).model_dump(mode="json")
    samples["cli_tool_settle"] = engine.capture_bundle(
        environment_family="tool",
        observation_data={
            "stdout_stable": False,
            "stdout_hash": "h1",
            "line_count": 12,
            "connector_status": "running",
            "connector_status_terminal": False,
            "exit_code": None,
            "stdout": "token=super-secret-12345\nprocessing...",
        },
        repeated_capture_observations=[
            {
                "stdout_stable": True,
                "stdout_hash": "h2",
                "line_count": 18,
                "connector_status": "succeeded",
                "connector_status_terminal": True,
                "exit_code": 0,
                "artifact_hash": "sha256:abc",
            }
        ],
        capture_sequence_index=3,
        attempt_index=0,
    ).model_dump(mode="json")
    samples["desktop_unstable_to_stable"] = engine.capture_bundle(
        environment_family="desktop",
        observation_data={"window_visible": True, "window_focus": False, "process_busy": True, "control_tree_count": 2},
        repeated_capture_observations=[
            {"window_visible": True, "window_focus": True, "process_busy": False, "control_tree_count": 8},
            {"window_visible": True, "window_focus": True, "process_busy": False, "control_tree_count": 8},
        ],
        capture_sequence_index=4,
        attempt_index=0,
    ).model_dump(mode="json")
    write_json(ARTIFACT_DIR / "sample_observation_bundles_phase55.json", samples)

    compact_verbose = {}
    for name, bundle in samples.items():
        compact_verbose[name] = {
            "compact_summary": (bundle.get("compact_summary") or {}),
            "verbose_diagnostics_present": isinstance(bundle.get("verbose_diagnostics"), dict),
            "omitted_sections": bundle.get("omitted_sections"),
            "bundle_fingerprint": bundle.get("bundle_fingerprint"),
        }
    write_json(ARTIFACT_DIR / "sample_observation_bundle_summaries_phase55.json", compact_verbose)


def build_stability_and_perf_artifacts() -> None:
    caps_web_unstable = [
        {"result_count": 0, "skeleton_count": 4, "link_count": 8, "title": "Search"},
        {"result_count": 4, "skeleton_count": 2, "link_count": 14, "title": "Search"},
        {"result_count": 12, "skeleton_count": 0, "link_count": 20, "title": "Search"},
    ]
    caps_web_stable = [
        {"result_count": 12, "skeleton_count": 0, "link_count": 20, "title": "Search"},
        {"result_count": 12, "skeleton_count": 0, "link_count": 20, "title": "Search"},
    ]
    unstable = analyze_capture_stability(caps_web_unstable, selected_keys=["result_count", "skeleton_count", "link_count", "title"], stabilization_window_ms=1200)
    stable = analyze_capture_stability(caps_web_stable, selected_keys=["result_count", "skeleton_count", "link_count", "title"], stabilization_window_ms=1200)
    stable_replay = analyze_capture_stability(caps_web_stable, selected_keys=["result_count", "skeleton_count", "link_count", "title"], stabilization_window_ms=1200)
    write_json(
        ARTIFACT_DIR / "stability_replay_outputs_phase55.json",
        {
            "web_unstable": unstable.model_dump(mode="json"),
            "web_stable": stable.model_dump(mode="json"),
            "web_stable_replay_equal": stable.model_dump(mode="json") == stable_replay.model_dump(mode="json"),
        },
    )

    engine_small = _engine_from_config(
        {
            "enabled": True,
            "rollout_mode": "advisory",
            "capture_policy": {
                "diagnostics_mode": "verbose",
                "repeated_capture_strategy": "bounded",
                "repeated_capture_count": 3,
                "payload_max_bytes": 1024,
                "payload_max_list_items": 6,
                "payload_max_signals_per_channel": 10,
                "payload_max_str_chars": 96,
            },
        }
    )
    huge_payload = {
        "stdout": "TOKEN=sk-secret-verylong-" + ("x" * 10000),
        "links": [f"https://example.com/{i}" for i in range(500)],
        "connector_status": "running",
        "connector_status_terminal": False,
    }
    bundle = engine_small.capture_bundle(environment_family="tool", observation_data=huge_payload, repeated_capture_observations=[{"connector_status": "succeeded", "connector_status_terminal": True, "exit_code": 0}] * 10)
    compact = bundle.compact_summary or {}
    compaction = compact.get("summary_compaction") or {}
    perf = {
        "bundle_fingerprint": bundle.bundle_fingerprint,
        "channel_count": len(bundle.channels),
        "repeated_capture_count": (bundle.stability_metadata.repeated_capture_count if bundle.stability_metadata else None),
        "max_repeated_capture_count_config": engine_small.config.capture_policy.repeated_capture_count,
        "summary_compaction": compaction,
        "compact_bytes_reported": compaction.get("serialized_bytes"),
        "compact_truncated": compaction.get("truncated"),
        "bundle_truncation": bundle.truncation,
    }
    write_json(ARTIFACT_DIR / "performance_sanity_report_phase55.json", perf)


def build_serialization_artifacts() -> None:
    engine = _engine_from_config(
        {"enabled": True, "rollout_mode": "advisory", "capture_policy": {"repeated_capture_strategy": "disabled", "diagnostics_mode": "compact"}}
    )
    data_a = {"title": "Search", "current_url": "https://x", "result_count": 5, "skeleton_count": 0}
    data_b = {"skeleton_count": 0, "result_count": 5, "current_url": "https://x", "title": "Search"}
    b1 = engine.capture_bundle(environment_family="web", observation_data=deepcopy(data_a), capture_sequence_index=1, attempt_index=2)
    b2 = engine.capture_bundle(environment_family="web", observation_data=deepcopy(data_b), capture_sequence_index=1, attempt_index=2)
    c1 = deepcopy(b1.compact_summary or {})
    c2 = deepcopy(b2.compact_summary or {})
    for c in (c1, c2):
        cap = dict(c.get("capture") or {})
        cap.pop("capture_timestamp", None)
        c["capture"] = cap
        c.pop("summary_fingerprint", None)
    canonical_equal_excluding_runtime_ts = c1 == c2
    bundle_json_1 = canonical_bundle_json(b1)
    parsed_legacy = parse_bundle_best_effort({"bundle_id": "obs_x", "schema_version": "phase55.observation_bundle.v1", "environment_family": "web"})
    parsed_future = parse_bundle_best_effort(
        {
            "bundle_id": "obs_y",
            "schema_version": "phase55.observation_bundle.v1",
            "environment_family": "tool",
            "future_field": {"x": 1, "y": [1, 2, 3]},
            "channels": [{"channel_type": "cli_process_state", "signals": [{"key": "exit_code", "value": 0, "value_type": "int", "source_channel": "cli_process_state"}]}],
        }
    )
    malformed_summary = sanitize_compact_summary({"x": float("nan"), "y": {"z": float("inf")}, "big": "a" * 5000})
    write_json(
        ARTIFACT_DIR / "serialization_determinism_evidence_phase55.json",
        {
            "compact_summary_equal_excluding_runtime_ts_and_summary_fp": canonical_equal_excluding_runtime_ts,
            "bundle1_fingerprint": b1.bundle_fingerprint,
            "bundle2_fingerprint": b2.bundle_fingerprint,
            "bundle1_canonical_json_len": len(bundle_json_1.encode("utf-8")),
            "bundle1_compact_summary_summary_compaction": (b1.compact_summary or {}).get("summary_compaction"),
        },
    )
    write_json(
        ARTIFACT_DIR / "parseback_compatibility_evidence_phase55.json",
        {
            "legacy_minimal_bundle_parseback": parsed_legacy,
            "future_additive_bundle_parseback": parsed_future,
            "malformed_compact_summary_sanitized": malformed_summary,
        },
    )


def build_phase54_handshake_samples() -> None:
    phase55_engine = _engine_from_config(
        {
            "enabled": True,
            "rollout_mode": "advisory",
            "capture_policy": {"repeated_capture_strategy": "bounded", "repeated_capture_count": 2},
        }
    )
    p55 = phase55_engine.build_executor_feedback(
        state={"session_id": "s", "user_id": "u", "domain": "job_apply", "memory_context": {}},
        capability="web.extract",
        parameters={"instruction": "extract rows"},
        execution_result_payload={"rows": [], "result_count": 12, "skeleton_count": 0, "repeated_capture_consistency": 1.0, "title": "Search"},
        execution_success=True,
    )
    phase54 = StateSufficiencyEngine(load_state_sufficiency_config({"enabled": True, "rollout_mode": "advisory"}))
    p54 = phase54.build_executor_feedback(
        state={"memory_context": {"state_sufficiency_phase54_runtime": {"capture_attempt_index": 0}}},
        capability="web.extract",
        parameters={"instruction": "extract rows"},
        execution_result_payload={"observation_fabric_summary": p55["observation_fabric_summary_compact"]},
        execution_success=True,
    )
    write_json(
        ARTIFACT_DIR / "phase55_phase54_handshake_samples.json",
        {
            "phase55_executor_feedback_compact": p55["observation_fabric_summary_compact"],
            "phase55_runtime": p55["observation_fabric_runtime"],
            "phase54_assessment": p54.get("state_sufficiency_assessment"),
            "phase54_compact_summary": p54.get("state_sufficiency_summary_compact"),
        },
    )


def build_runtime_coverage_limits() -> None:
    text = """# phase55_runtime_coverage_limits

Phase55 implements a cross-environment observation producer layer with production wiring in Planner/Executor and Phase54 handshake propagation.

## Production-wired (runtime integration)
- `web` (via generic planner/executor observation payloads + current observation / execution payload merge)
- `filesystem` (artifact/file/document/spreadsheet signals when payloads expose file/schema metadata)
- `tool` / `cli` / `ide` (tool/process/output/connector signals via execution payload + capability inference)
- `generic` fallback

## Partially runtime-covered / abstraction-level
- `desktop` / `windows ui`: channel producers implemented and integrated, but live Windows UI hook coverage depends on upstream runtime payload availability.

## Synthetic-tested (explicit)
- Desktop instability/stabilization scenarios
- Web early/late capture consistency deltas
- Filesystem write stabilization
- CLI/tool settle and connector oscillation

## Limits (current phase scope)
- No direct raw HTML/full DOM dumping in propagated payloads (metadata/signals only, redacted and capped)
- No direct browser network instrumentation introduced by Phase55 itself
- No new sufficiency verdict logic (Phase54 remains evaluator)
"""
    write_text(ARTIFACT_DIR / "phase55_runtime_coverage_limits.md", text)


def build_artifact_index() -> None:
    rows = []
    for p in sorted(ARTIFACT_DIR.iterdir(), key=lambda x: x.name.lower()):
        if p.name == "artifact_file_index.txt":
            continue
        if p.is_file():
            rows.append((p.name, p.stat().st_size))
        elif p.is_dir():
            rows.append((p.name + "/", 0))
    lines = ["# artifact_file_index.txt", "", "name\tsize_bytes"]
    for name, sz in rows:
        lines.append(f"{name}\t{sz}")
    write_text(ARTIFACT_DIR / "artifact_file_index.txt", "\n".join(lines) + "\n")


def main() -> None:
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    build_touched_files()
    build_git_artifacts()
    build_line_refs()
    build_config_examples()
    build_sample_bundles()
    build_stability_and_perf_artifacts()
    build_serialization_artifacts()
    build_phase54_handshake_samples()
    build_runtime_coverage_limits()
    build_artifact_index()
    print("Phase55 artifacts generated:", rel(ARTIFACT_DIR))


if __name__ == "__main__":
    main()
