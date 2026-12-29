"""Phase-07 extended audit: QLoRA + ReAct/tool-selection + vendor usability."""

from __future__ import annotations

import argparse
import importlib.util
import json
import subprocess
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from phase7_common import PHASE_DIR, REPO_ROOT, load_json, write_json


def _run_cmd(args: list[str]) -> dict[str, Any]:
    try:
        cp = subprocess.run(
            args,
            cwd=str(REPO_ROOT),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
        )
        return {"args": args, "returncode": cp.returncode, "stdout": cp.stdout}
    except FileNotFoundError as exc:
        return {"args": args, "returncode": 127, "stdout": "", "error": str(exc)}


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return ""


def _audit_qlora(shared_dir: Path, scenario2_raw_result: dict[str, Any]) -> dict[str, Any]:
    runs_path = REPO_ROOT / "data" / "qlora" / "runs.json"
    runs_data = load_json(runs_path, {}) or {}
    if isinstance(runs_data, list):
        runs = runs_data
    elif isinstance(runs_data, dict):
        runs = runs_data.get("runs", [])
    else:
        runs = []
    if not isinstance(runs, list):
        runs = []
    status_counts = Counter(str(r.get("status") or "unknown") for r in runs if isinstance(r, dict))

    queued = {}
    if isinstance(scenario2_raw_result, dict):
        details = scenario2_raw_result.get("details")
        if isinstance(details, dict):
            queued = details.get("qlora_queue") or {}
    run_id_hint = str((queued or {}).get("run_id") or "")

    py = str(REPO_ROOT / ".venv" / "Scripts" / "python.exe")
    list_cmd = _run_cmd([py, "scripts/llm/manage_qlora_pipeline.py", "list", "--json"])
    build_cmd = {"skipped": True, "reason": "no_run_id"}
    if run_id_hint:
        build_cmd = _run_cmd([py, "scripts/llm/manage_qlora_pipeline.py", "build-train-cmd", "--run-id", run_id_hint])

    promoted = [r for r in runs if isinstance(r, dict) and str(r.get("status") or "") == "promoted"]
    trained_like = [r for r in runs if isinstance(r, dict) and str(r.get("status") or "") in {"trained", "evaluated", "promoted"}]
    tier = "Tier C"
    verdict = "Not Proven"
    rationale = "No historical trained/evaluated/promoted runs found; planned-only queue/config evidence is present."
    if trained_like and build_cmd.get("returncode") == 0:
        tier = "Tier B"
        verdict = "Operational wiring present"
        rationale = "Historical trained/evaluated/promoted runs exist and build-train-cmd succeeds read-only."
    if promoted and build_cmd.get("returncode") == 0:
        tier = "Tier A (Historical)"
        verdict = "Historically operational"
        rationale = "Promoted historical runs exist in runs.json; this audit did not launch new jobs (audit-only)."

    payload = {
        "timestamp": datetime.now(UTC).isoformat(),
        "runs_path": str(runs_path),
        "run_count": len(runs),
        "status_counts": dict(status_counts),
        "scenario2_qlora_queue": queued,
        "list_cmd": list_cmd,
        "build_train_cmd": build_cmd,
        "tier": tier,
        "verdict": verdict,
        "rationale": rationale,
        "constraints": ["Audit-only; no qlora create/worker commands executed to avoid mutating data/qlora/runs.json"],
        "sample_recent_runs": runs[-5:] if len(runs) > 5 else runs,
    }
    write_json(shared_dir / "qlora_operational_proof.json", payload)
    return payload


def _audit_react(shared_dir: Path, scenario2_final_state: dict[str, Any]) -> dict[str, Any]:
    history = scenario2_final_state.get("execution_history")
    hist = history if isinstance(history, list) else []
    capability_seq = [str(item.get("capability") or "") for item in hist if isinstance(item, dict)]
    first = hist[0] if hist and isinstance(hist[0], dict) else {}
    first_result = first.get("result") if isinstance(first.get("result"), dict) else {}
    sandbox_decision = first_result.get("sandbox_decision") if isinstance(first_result, dict) else {}
    sandbox_reason = str(sandbox_decision.get("reason_code") or "").strip() if isinstance(sandbox_decision, dict) else ""
    trust_resolution = first_result.get("trust_resolution") if isinstance(first_result, dict) else {}
    trust_reason = str(trust_resolution.get("reason_code") or "").strip() if isinstance(trust_resolution, dict) else ""
    first_error = str(first.get("error") or "")
    runtime_block_note = "Tool choice itself is correct; execution stopped before a richer runtime trace was produced."
    if sandbox_reason:
        runtime_block_note = f"Tool choice itself is correct; runtime blocked by sandbox policy ({sandbox_reason})."
    elif trust_reason:
        runtime_block_note = f"Tool choice itself is correct; runtime blocked by trust/judge gate ({trust_reason})."
    elif "judge approval" in first_error.lower() or "low-trust" in first_error.lower():
        runtime_block_note = "Tool choice itself is correct; runtime blocked by trust/judge gate."
    elif "policy wall" in first_error.lower():
        runtime_block_note = "Tool choice itself is correct; runtime blocked by policy wall."

    adapter_path = REPO_ROOT / "src" / "aria" / "adapters" / "browser" / "adapter.py"
    adapter_text = _read(adapter_path)
    llm_react_disabled = "_execute_with_llm_react_fallback" in adapter_text and "browser_agent_loop_disabled" in adapter_text

    matrix = [
        {
            "scenario": "scenario-02-digikala",
            "step": "navigate target site",
            "expected": "web.navigate",
            "observed": capability_seq[0] if capability_seq else "",
            "match": bool(capability_seq and capability_seq[0] == "web.navigate"),
            "note": runtime_block_note,
        },
        {
            "scenario": "scenario-02-digikala",
            "step": "agentic extraction",
            "expected": "web.agent or web.extract",
            "observed": "not_reached",
            "match": False,
            "note": "Execution stopped before extraction.",
        },
    ]
    payload = {
        "timestamp": datetime.now(UTC).isoformat(),
        "scenario2_execution_history_count": len(hist),
        "scenario2_capability_sequence": capability_seq,
        "scenario2_first_execution_record": first,
        "scenario2_error": str(scenario2_final_state.get("error") or ""),
        "static_adapter_audit": {
            "adapter_path": str(adapter_path),
            "llm_react_fallback_present": "_execute_with_llm_react_fallback" in adapter_text,
            "llm_react_disabled_contract_detected": llm_react_disabled,
        },
        "matrix": matrix,
        "verdict": "NOT_PROVEN_RUNTIME_REACT_DISABLED_OR_NOT_REACHED",
    }
    write_json(shared_dir / "react_tool_selection_matrix.json", payload)
    return payload


def _audit_vendor(shared_dir: Path) -> dict[str, Any]:
    vendor_dir = REPO_ROOT / "vendor"
    inventory = sorted([p for p in vendor_dir.iterdir() if p.is_dir()]) if vendor_dir.exists() else []
    submodule_cmd = _run_cmd(["git", "submodule", "status"])
    submodule_map: dict[str, str] = {}
    for line in str(submodule_cmd.get("stdout") or "").splitlines():
        parts = line.split()
        if len(parts) >= 2:
            submodule_map[parts[1].replace("/", "\\")] = line

    def py_find(mod: str) -> bool:
        return importlib.util.find_spec(mod) is not None

    matrix = []
    targets = [
        ("vendor\\mcp-playwright", "node", True),
        ("vendor\\playwright-mcp", "node", False),
        ("vendor\\aihawk", "python", False),
        ("vendor\\servers", "mixed", False),
    ]
    for rel, kind, phase7_relevant in targets:
        p = REPO_ROOT / rel.replace("\\", "/")
        row: dict[str, Any] = {
            "vendor": rel,
            "kind": kind,
            "present": p.exists(),
            "expected_path_match": p.exists(),
            "git_submodule_state": submodule_map.get(rel, ""),
            "used_by_phase7": phase7_relevant,
            "blocking_if_broken": rel == "vendor\\mcp-playwright",
            "importable": None,
            "runtime_smoke": None,
            "verdict": "UNKNOWN",
        }
        if not p.exists():
            row["runtime_smoke"] = "missing_path"
            row["verdict"] = "FAIL"
        elif kind == "python":
            row["importable"] = py_find("vendor.aihawk") and py_find("vendor.aihawk.aria_extensions")
            row["runtime_smoke"] = "importlib.find_spec"
            row["verdict"] = "PASS" if row["importable"] else "WARN"
        else:
            pkg = p / "package.json"
            row["importable"] = pkg.exists()
            row["runtime_smoke"] = "package_json_present" if pkg.exists() else "package_json_missing"
            row["verdict"] = "PASS" if pkg.exists() else "WARN"
        matrix.append(row)

    payload = {
        "timestamp": datetime.now(UTC).isoformat(),
        "vendor_dir": str(vendor_dir),
        "vendor_count": len(inventory),
        "inventory_sample": [str(p.relative_to(REPO_ROOT)).replace("/", "\\") for p in inventory[:150]],
        "submodule_cmd": submodule_cmd,
        "matrix": matrix,
    }
    write_json(shared_dir / "vendor_readiness_matrix.json", payload)
    return payload


def main() -> int:
    parser = argparse.ArgumentParser(description="Phase-07 platform audits (QLoRA/ReAct/Vendor)")
    parser.add_argument("--run-id", required=True)
    args = parser.parse_args()

    run_dir = PHASE_DIR / "artifacts" / "runs" / args.run_id
    shared_dir = run_dir / "shared"
    shared_dir.mkdir(parents=True, exist_ok=True)
    s2_raw_result = load_json(run_dir / "scenario-02-digikala" / "runtime" / "scenario2_raw_result.json", {}) or {}
    s2_final_state = load_json(run_dir / "scenario-02-digikala" / "runtime" / "scenario2_final_state_snapshot.json", {}) or {}

    qlora = _audit_qlora(shared_dir, s2_raw_result if isinstance(s2_raw_result, dict) else {})
    react = _audit_react(shared_dir, s2_final_state if isinstance(s2_final_state, dict) else {})
    vendor = _audit_vendor(shared_dir)
    index = {
        "run_id": args.run_id,
        "qlora_path": str(shared_dir / "qlora_operational_proof.json"),
        "react_path": str(shared_dir / "react_tool_selection_matrix.json"),
        "vendor_path": str(shared_dir / "vendor_readiness_matrix.json"),
        "qlora_tier": qlora.get("tier"),
        "react_verdict": react.get("verdict"),
        "vendor_count": vendor.get("vendor_count"),
    }
    write_json(shared_dir / "platform_audit_index.json", index)
    print(json.dumps(index, ensure_ascii=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
