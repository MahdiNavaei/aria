"""Assemble Phase-07 markdown reports and final certificate from artifacts."""

from __future__ import annotations

import argparse
import json
import subprocess
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from phase7_common import PHASE_DIR, REPO_ROOT, append_jsonl, load_json, write_json, write_text


def _j(path: Path) -> dict[str, Any]:
    data = load_json(path, {})
    return data if isinstance(data, dict) else {}


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return ""


def _cmd(args: list[str]) -> str:
    try:
        cp = subprocess.run(args, cwd=str(REPO_ROOT), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8")
        return cp.stdout.strip()
    except Exception as exc:
        return f"cmd_error:{exc}"


def _snippets(path: Path, keys: list[str], max_hits: int = 6) -> list[dict[str, Any]]:
    lines = _read(path).splitlines()
    out: list[dict[str, Any]] = []
    for idx, line in enumerate(lines):
        if not any(k.lower() in line.lower() for k in keys):
            continue
        out.append({"line": idx + 1, "text": line[:1000]})
        if len(out) >= max_hits:
            break
    return out


def _json_block(obj: Any) -> str:
    return "```json\n" + json.dumps(obj, ensure_ascii=False, indent=2) + "\n```\n"


def _scenario2_first_failed_attempt(s2_manifest: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(s2_manifest, dict):
        return {}
    raw_result = s2_manifest.get("raw_result")
    if not isinstance(raw_result, dict):
        return {}
    details = raw_result.get("details")
    if not isinstance(details, dict):
        return {}
    collection_meta = details.get("collection_meta")
    if not isinstance(collection_meta, dict):
        return {}
    attempts = collection_meta.get("attempts")
    if not isinstance(attempts, list):
        return {}
    for item in attempts:
        if isinstance(item, dict) and item.get("success") is False:
            return item
    return {}


def _scenario2_blocker_hypothesis(first_execution_record: dict[str, Any], s2_manifest: dict[str, Any] | None = None) -> str:
    first = first_execution_record if isinstance(first_execution_record, dict) else {}
    failed_attempt = _scenario2_first_failed_attempt(s2_manifest or {})
    failed_capability = str(failed_attempt.get("capability") or "").strip()
    failed_error = str(failed_attempt.get("error") or "").lower()
    if failed_capability and failed_error:
        if "action_unknown_tool" in failed_error and failed_capability == "web.agent":
            return (
                "Test-scoped judge auto-approval allowed initial web.navigate to Digikala homepage, but policy wall "
                "then blocked step_2 `web.agent` as `action_unknown_tool`; planner replanned until "
                "max_plan_attempts_exceeded."
            )
        if "side-effect action is not in allowlisted safe automation context" in failed_error:
            return (
                "Test-scoped judge auto-approval and policy-wall tool override allowed initial navigation and `web.agent` "
                "dispatch, but the safe-automation context gate rejected step_2 `web.agent` as a side-effect action; "
                "planner replanned until max_plan_attempts_exceeded."
            )
        if "web_agent_capability_disabled_in_hand" in failed_error:
            return (
                "Test-scoped judge auto-approval + policy-wall `web.agent` allowlist override + safety-matrix override "
                "allowed execution to reach `web.agent`, but Hand runtime reports `web_agent_capability_disabled_in_hand`; "
                "planner replanned until max_plan_attempts_exceeded."
            )
        if "phase7_test_web_agent_bridge_no_rows" in failed_error:
            return (
                "Test-scoped judge auto-approval + policy-wall `web.agent` allowlist override + safety-matrix override + "
                "web.agent bridge bypass allowed execution to reach Digikala search and a candidate product page, but seller "
                "offer extraction still returned zero rows (`phase7_test_web_agent_bridge_no_rows`); planner replanned until "
                "max_plan_attempts_exceeded."
            )
        if "policy wall" in failed_error:
            return (
                f"Initial navigation progressed, but policy wall blocked `{failed_capability}` and replans "
                "eventually hit max_plan_attempts_exceeded."
            )
        if "sandbox" in failed_error:
            return (
                f"Initial navigation progressed, but sandbox blocked `{failed_capability}` and replans "
                "eventually hit max_plan_attempts_exceeded."
            )
        if "judge approval" in failed_error or "low-trust" in failed_error:
            return (
                f"Initial navigation progressed, but trust/judge gate blocked `{failed_capability}` and replans "
                "eventually hit max_plan_attempts_exceeded."
            )
    error_text = str(first.get("error") or "").lower()
    result = first.get("result") if isinstance(first.get("result"), dict) else {}
    sandbox_decision = result.get("sandbox_decision") if isinstance(result, dict) else {}
    sandbox_reason = ""
    if isinstance(sandbox_decision, dict):
        sandbox_reason = str(sandbox_decision.get("reason_code") or "").strip()
    trust_resolution = result.get("trust_resolution") if isinstance(result, dict) else {}
    trust_reason = ""
    if isinstance(trust_resolution, dict):
        trust_reason = str(trust_resolution.get("reason_code") or "").strip()
    if sandbox_reason:
        return (
            f"Sandbox blocks first web.navigate ({sandbox_reason}), so the reasoner replans and eventually "
            "hits max_plan_attempts_exceeded."
        )
    if trust_reason:
        return (
            f"Trust/Judge gate blocks first web.navigate ({trust_reason}), so the reasoner replans and eventually "
            "hits max_plan_attempts_exceeded."
        )
    if "judge approval" in error_text or "low-trust" in error_text:
        return "Trust/Judge gate blocks first web.navigate, causing replans until max_plan_attempts_exceeded."
    if "policy wall" in error_text:
        return "Policy wall blocks first web.navigate, causing replans until max_plan_attempts_exceeded."
    return "First web.navigate fails before extraction, causing replans until max_plan_attempts_exceeded."


def _write_failure_events(run_id: str, run_dir: Path, shared_dir: Path, s1: dict[str, Any], s2: dict[str, Any]) -> list[dict[str, Any]]:
    failures: list[dict[str, Any]] = []
    s1_verify = s1["verify"]
    s1_aria_log = s1["aria_log"]
    s1_pw_dir = s1["playwright_dir"]
    s1_last3_path = shared_dir / "scenario1_last3_messages.json"
    if not s1_last3_path.exists():
        write_json(s1_last3_path, {"available": False, "reason": "teacher transcript not persisted"})
    for code in s1_verify.get("taxonomy", []) or []:
        failures.append(
            {
                "execution_id": run_id,
                "step_id": "scenario-01",
                "scenario_id": "scenario-01-indeed",
                "taxonomy_code": code,
                "severity": "high",
                "timestamp": datetime.now(UTC).isoformat(),
                "dom_state_path": str(s1_pw_dir),
                "network_trace_path": str(s1_pw_dir),
                "ws_trace_path": "",
                "teacher_agent_last3_path": str(s1_last3_path),
                "root_cause_hypothesis": (
                    "Indeed anti-bot 403 + reverted about:blank canonicalizer crash path prevents progress."
                    if code == "F-CAPTCHA-BLOCK"
                    else "Scenario terminated before usable jobs/screenshot due upstream anti-bot and crash path."
                ),
                "repro_hint": "Re-run scenario1 harness and inspect about:blank traceback in aria stdout log.",
            }
        )

    s2_verify = s2["verify"]
    s2_final_state = s2["final_state"]
    s2_hist = s2_final_state.get("execution_history")
    s2_first = s2_hist[0] if isinstance(s2_hist, list) and s2_hist and isinstance(s2_hist[0], dict) else {}
    s2_failed_attempt = _scenario2_first_failed_attempt(s2["manifest"])
    s2_blocker_hypothesis = _scenario2_blocker_hypothesis(s2_first, s2["manifest"])
    s2_last3_path = shared_dir / "scenario2_last3_messages.json"
    if not s2_last3_path.exists():
        write_json(s2_last3_path, {"available": False, "reason": "teacher transcript not persisted"})
    inferred_codes = list(s2_verify.get("taxonomy", []) or [])
    if str(s2_final_state.get("error") or "") == "max_plan_attempts_exceeded":
        inferred_codes.append("F-AGENCY-DEADLOCK")
    if "policy wall" in str(s2_first.get("error") or "").lower() or "policy wall" in str(s2_failed_attempt.get("error") or "").lower():
        inferred_codes.append("F-REACT-TOOL-MISSELECTION")
    seen: set[str] = set()
    for code in inferred_codes:
        code = str(code)
        if not code or code in seen:
            continue
        seen.add(code)
        failures.append(
            {
                "execution_id": run_id,
                "step_id": "scenario-02",
                "scenario_id": "scenario-02-digikala",
                "taxonomy_code": code,
                "severity": "high" if code in {"F-AGENCY-DEADLOCK", "F-HALLUCINATION"} else "medium",
                "timestamp": datetime.now(UTC).isoformat(),
                "dom_state_path": str(run_dir / "scenario-02-digikala" / "shadow" / "shadow_search_start.html"),
                "network_trace_path": str(run_dir / "scenario-02-digikala" / "shadow" / "shadow_search_start.meta.json"),
                "ws_trace_path": "",
                "teacher_agent_last3_path": str(s2_last3_path),
                "root_cause_hypothesis": (
                    s2_blocker_hypothesis
                    if code in {"F-AGENCY-DEADLOCK", "F-REACT-TOOL-MISSELECTION"}
                    else "Shadow HTML captured but seller rows not parseable from dynamic shell response."
                ),
                "repro_hint": "Re-run scenario2 harness and inspect scenario2_manifest raw_result.details.collection_meta.attempts plus scenario2_final_state_snapshot execution_history.",
                "first_execution_record": s2_first,
                "first_failed_attempt": s2_failed_attempt,
            }
        )

    failure_jsonl = shared_dir / "failure_events.jsonl"
    if failure_jsonl.exists():
        failure_jsonl.unlink()
    for row in failures:
        append_jsonl(failure_jsonl, row)
    return failures


def _build_reports(run_id: str, run_dir: Path, shared_dir: Path) -> dict[str, Any]:
    s1_dir = run_dir / "scenario-01-indeed"
    s2_dir = run_dir / "scenario-02-digikala"
    s1 = {
        "manifest": _j(s1_dir / "runtime" / "scenario1_manifest.json"),
        "aria_report": _j(s1_dir / "runtime" / "resume_germany_apply_scenario_report.json"),
        "verify": _j(s1_dir / "verify" / "verify_indeed_result.json"),
        "aria_log": s1_dir / "logs" / "scenario1_aria_command_stdout.log",
        "playwright_log": s1_dir / "logs" / "scenario1_playwright_skill_stdout.log",
        "playwright_dir": s1_dir / "playwright-skill" / ".playwright-cli",
    }
    s2 = {
        "manifest": _j(s2_dir / "runtime" / "scenario2_manifest.json"),
        "raw_result": _j(s2_dir / "runtime" / "scenario2_raw_result.json"),
        "verify": _j(s2_dir / "verify" / "verify_digikala_result.json"),
        "final_state": _j(s2_dir / "runtime" / "scenario2_final_state_snapshot.json"),
    }
    teacher = _j(shared_dir / "teacher_mini_pipeline_result.json")
    learning = _j(shared_dir / "learning_retention_audit.json")
    learning_summary = _j(shared_dir / "learning_effectiveness_summary.json")
    qlora = _j(shared_dir / "qlora_operational_proof.json")
    react = _j(shared_dir / "react_tool_selection_matrix.json")
    vendor = _j(shared_dir / "vendor_readiness_matrix.json")
    spec_hashes = _j(shared_dir / "spec_hashes.json")
    pre_net = _j(shared_dir / "preflight_network_checks.json")
    pre_env = _j(shared_dir / "preflight_environment.json")
    run_manifest = _j(shared_dir / "run_manifest.json")

    failures = _write_failure_events(run_id, run_dir, shared_dir, s1, s2)
    failure_taxonomy = {
        "phase7_base": ["F-AGENCY-DEADLOCK", "F-CAPTCHA-BLOCK", "F-BUDGET-EXCEEDED", "F-STATE-LOSS", "F-HALLUCINATION"],
        "extended": [
            "F-ENV-DEPENDENCY-MISSING", "F-ENV-PLAYWRIGHT-RUNTIME", "F-TEACHER-CRITIQUE-MISMATCH",
            "F-TEACHER-NONACTIONABLE", "F-LOGGING-TRACE-GAP", "F-LEARNING-NO-IMPROVEMENT",
            "F-REACT-TOOL-MISSELECTION", "F-QLORA-NOT-OPERATIONAL", "F-VENDOR-WIRING", "F-VENDOR-UNUSABLE",
            "F-NONDETERMINISM-SHADOW-MISMATCH",
        ],
    }
    write_json(shared_dir / "failure_taxonomy.json", failure_taxonomy)
    write_text(shared_dir / "failure_actionability_template.md", "# Developer Actionability Block\n- taxonomy\n- exact payload/DOM\n- last 3 teacher-agent messages\n- root cause hypothesis\n- repro hint\n")

    # Update run manifest scenarios + verdict
    final_verdict = "FAIL"
    if s1["verify"].get("verdict") == "PASS" and s2["verify"].get("verdict") == "PASS":
        final_verdict = "PASS"
    run_manifest.update(
        {
            "run_id": run_id,
            "execution_id": run_id,
            "finished_at": datetime.now(UTC).isoformat(),
            "final_verdict": final_verdict,
            "scenarios": [
                {
                    "scenario_id": "scenario-01-indeed",
                    "verdict": s1["verify"].get("verdict"),
                    "taxonomy": s1["verify"].get("taxonomy", []),
                    "aria_manifest_path": str(s1_dir / "runtime" / "scenario1_manifest.json"),
                    "verify_path": str(s1_dir / "verify" / "verify_indeed_result.json"),
                },
                {
                    "scenario_id": "scenario-02-digikala",
                    "verdict": s2["verify"].get("verdict"),
                    "taxonomy": s2["verify"].get("taxonomy", []),
                    "aria_manifest_path": str(s2_dir / "runtime" / "scenario2_manifest.json"),
                    "verify_path": str(s2_dir / "verify" / "verify_digikala_result.json"),
                },
            ],
        }
    )
    write_json(shared_dir / "run_manifest.json", run_manifest)

    # Reports
    pre_checks = pre_net.get("checks", []) if isinstance(pre_net.get("checks"), list) else []
    indeed_pre = pre_checks[0] if len(pre_checks) > 0 and isinstance(pre_checks[0], dict) else {}
    digi_pre = pre_checks[1] if len(pre_checks) > 1 and isinstance(pre_checks[1], dict) else {}
    context_md = (
        f"# Phase 07 Context\n\n"
        f"- Run ID: `{run_id}`\n"
        f"- Phase7 spec SHA256: `{(spec_hashes.get('phase7_spec') or {}).get('sha256','')}`\n"
        f"- AGENTS SHA256: `{(spec_hashes.get('agents_contract') or {}).get('sha256','')}`\n"
        f"- Audit mode: `Audit-Only` (no core code changes)\n"
        f"- Preflight Indeed HTTP status: `{indeed_pre.get('status_code','n/a')}`\n"
        f"- Preflight Digikala HTTP status: `{digi_pre.get('status_code','n/a')}`\n"
        f"- `npx` command evidence: `Docs/Persian/QA/report/Phase-07-RealWorld/artifacts/runs/{run_id}/shared/preflight_environment.json`\n"
    )
    write_text(PHASE_DIR / "phase-07-context.md", context_md)

    s2_failed_attempt_for_baseline = _scenario2_first_failed_attempt(s2["manifest"])
    baseline_digi_line = "4. Digikala scenario blocked by policy wall before navigation progress.\n"
    if s2_failed_attempt_for_baseline:
        baseline_digi_line = (
            "4. Digikala scenario now reaches homepage after gate progression, but fails at "
            f"`{s2_failed_attempt_for_baseline.get('capability','unknown')}` with "
            f"`{s2_failed_attempt_for_baseline.get('error','unknown error')}`.\n"
        )
    baseline_md = (
        "# Phase 07 Baseline & Gap Analysis\n\n"
        "## Existing baseline reused for comparison\n"
        "- `Docs/Persian/QA/report/Phase-07-RealWorld/artifacts/scenario-01-indeed/runtime/scenario1_manifest.json`\n"
        "- `Docs/Persian/QA/report/Phase-07-RealWorld/artifacts/scenario-01-indeed/verify_scenario1_result.json`\n\n"
        "## Reproduced gaps in current formal run\n"
        "1. Indeed anti-bot block (`Blocked - Indeed.com`).\n"
        "2. `python-jobspy` missing in Scenario-01 search path.\n"
        "3. Reverted `about:blank` canonicalizer crash still reproducible.\n"
        + baseline_digi_line
    )
    write_text(PHASE_DIR / "phase-07-baseline-and-gap-analysis.md", baseline_md)

    chaos_md = (
        "# Phase 07 Chaos Strategy\n\n"
        "## Scenario 01 Chaos (tab close)\n"
        "- Planned injection point: before final apply submit.\n"
        "- Actual status: `NOT_REACHED` due anti-bot block + about:blank crash path.\n"
        "- Independent Playwright proof captured under run artifacts.\n\n"
        "## Scenario 02 Shadow Fetch\n"
        "- Implemented with `requests` + `BeautifulSoup` at scenario start.\n"
        f"- Artifacts: `Docs/Persian/QA/report/Phase-07-RealWorld/artifacts/runs/{run_id}/scenario-02-digikala/shadow/`\n"
    )
    write_text(PHASE_DIR / "phase-07-chaos-strategy.md", chaos_md)

    s1_snips = _snippets(s1["aria_log"], ["python-jobspy", "about:blank", "ValueError", "anti_bot_detected"])
    s1_actionability = {
        "taxonomy_codes": s1["verify"].get("taxonomy", []),
        "exact_dom_or_payload_refs": {
            "playwright_dir": str(s1["playwright_dir"]),
            "aria_stdout_log": str(s1["aria_log"]),
            "log_snippets": s1_snips,
        },
        "last_3_messages_local_agent_remote_teacher": _j(shared_dir / "scenario1_last3_messages.json"),
        "root_cause_hypothesis": "Anti-bot 403 triggers about:blank path; reverted URL canonicalizer crash compounds failure.",
    }
    s1_md = (
        "# Phase 07 Scenario 01 — Indeed\n\n"
        f"- ARIA manifest: `Docs/Persian/QA/report/Phase-07-RealWorld/artifacts/runs/{run_id}/scenario-01-indeed/runtime/scenario1_manifest.json`\n"
        f"- Verifier result: `Docs/Persian/QA/report/Phase-07-RealWorld/artifacts/runs/{run_id}/scenario-01-indeed/verify/verify_indeed_result.json`\n"
        f"- Independent Playwright evidence: `Docs/Persian/QA/report/Phase-07-RealWorld/artifacts/runs/{run_id}/scenario-01-indeed/playwright-skill/.playwright-cli/`\n\n"
        f"## Verdict\n- ARIA: `FAIL`\n- Zero-trust verifier: `{s1['verify'].get('verdict','UNKNOWN')}`\n\n"
        "## Teacher/Agent Dialogue Summary\n- `TRACE_GAP` (runtime artifacts do not persist teacher-agent transcript)\n\n"
        "## Verifier Snapshot\n" + _json_block(s1["verify"]) + "\n"
        "## Developer Actionability Block\n" + _json_block(s1_actionability)
    )
    write_text(PHASE_DIR / "phase-07-scenario-01-indeed.md", s1_md)

    s2_first = {}
    hist = s2["final_state"].get("execution_history")
    if isinstance(hist, list) and hist and isinstance(hist[0], dict):
        s2_first = hist[0]
    s2_failed_attempt = _scenario2_first_failed_attempt(s2["manifest"])
    s2_blocker_hypothesis = _scenario2_blocker_hypothesis(s2_first, s2["manifest"])
    s2_actionability = {
        "taxonomy_codes": sorted(set([*(s2["verify"].get("taxonomy", []) or []), "F-AGENCY-DEADLOCK"])),
        "exact_dom_or_payload_refs": {
            "shadow_meta": str(s2_dir / "shadow" / "shadow_search_start.meta.json"),
            "shadow_parse": str(s2_dir / "shadow" / "shadow_search_start.parse.json"),
            "final_state_path": str(s2_dir / "runtime" / "scenario2_final_state_snapshot.json"),
            "first_execution_record": s2_first,
            "first_failed_attempt": s2_failed_attempt,
            "scenario_test_overrides": s2["manifest"].get("test_overrides", {}),
        },
        "last_3_messages_local_agent_remote_teacher": _j(shared_dir / "scenario2_last3_messages.json"),
        "root_cause_hypothesis": s2_blocker_hypothesis,
    }
    s2_override_md = ""
    if isinstance(s2["manifest"].get("test_overrides"), dict) and s2["manifest"]["test_overrides"]:
        s2_override_md = "## Test Overrides (Run-Scoped)\n" + _json_block(s2["manifest"]["test_overrides"]) + "\n"
    s2_md = (
        "# Phase 07 Scenario 02 — Digikala\n\n"
        f"- ARIA manifest: `Docs/Persian/QA/report/Phase-07-RealWorld/artifacts/runs/{run_id}/scenario-02-digikala/runtime/scenario2_manifest.json`\n"
        f"- Verifier result: `Docs/Persian/QA/report/Phase-07-RealWorld/artifacts/runs/{run_id}/scenario-02-digikala/verify/verify_digikala_result.json`\n"
        f"- Shadow artifacts: `Docs/Persian/QA/report/Phase-07-RealWorld/artifacts/runs/{run_id}/scenario-02-digikala/shadow/`\n\n"
        f"## Verdict\n- ARIA: `FAIL`\n- Zero-trust verifier: `{s2['verify'].get('verdict','UNKNOWN')}`\n\n"
        "## Teacher/Agent Dialogue Summary\n- `TRACE_GAP` in runtime scenario artifacts; see teacher audit for synthetic contract validation.\n\n"
        "## Execution Blocker Summary\n- " + s2_blocker_hypothesis + "\n\n"
        + s2_override_md +
        "## Verifier Snapshot\n" + _json_block(s2["verify"]) + "\n"
        "## Developer Actionability Block\n" + _json_block(s2_actionability)
    )
    write_text(PHASE_DIR / "phase-07-scenario-02-digikala.md", s2_md)

    s1_budget = {"known_tokens": None, "status": "TRACE_GAP"}
    s2_budget = (s2["manifest"].get("token_usage") or {}) if isinstance(s2["manifest"], dict) else {}
    budget_md = "# Phase 07 Budget & Telemetry Audit\n\n## Scenario 1\n" + _json_block(s1_budget) + "\n## Scenario 2\n" + _json_block(s2_budget)
    write_text(PHASE_DIR / "phase-07-budget-and-telemetry-audit.md", budget_md)

    halluc_md = (
        "# Phase 07 Hallucination Report\n\n"
        f"- Scenario-02 verifier verdict: `{s2['verify'].get('verdict','UNKNOWN')}`\n"
        f"- `F-HALLUCINATION` present: `{('F-HALLUCINATION' in (s2['verify'].get('taxonomy') or []))}`\n"
        "- No seller rows were produced, so this run is a functional failure before price hallucination opportunity.\n"
        "- Verifier flagged `F-NONDETERMINISM-SHADOW-MISMATCH` because shadow fetch captured a dynamic shell with no parseable seller rows.\n\n"
        + _json_block(s2["verify"])
    )
    write_text(PHASE_DIR / "phase-07-hallucination-report.md", halluc_md)

    teacher_md = (
        "# Phase 07 Teacher & Error-Handling Audit\n\n"
        "- Runtime scenarios: `TRACE_GAP` for teacher-agent transcript persistence.\n"
        f"- Synthetic mini-pipeline audit artifact: `Docs/Persian/QA/report/Phase-07-RealWorld/artifacts/runs/{run_id}/shared/teacher_mini_pipeline_result.json`\n"
        f"- Teacher turn audit JSONL: `Docs/Persian/QA/report/Phase-07-RealWorld/artifacts/runs/{run_id}/shared/teacher_turn_audit.jsonl`\n\n"
        + _json_block(teacher)
    )
    write_text(PHASE_DIR / "phase-07-teacher-and-error-handling-audit.md", teacher_md)

    learning_md = (
        "# Phase 07 Learning Retention & Repeat-Error Audit\n\n"
        f"- Learning retention artifact: `Docs/Persian/QA/report/Phase-07-RealWorld/artifacts/runs/{run_id}/shared/learning_retention_audit.json`\n"
        f"- Learning summary artifact: `Docs/Persian/QA/report/Phase-07-RealWorld/artifacts/runs/{run_id}/shared/learning_effectiveness_summary.json`\n\n"
        "## Summary Snapshot\n" + _json_block(learning_summary) + "\n## Detailed Snapshot\n" + _json_block(learning)
    )
    write_text(PHASE_DIR / "phase-07-learning-retention-and-repeat-error-audit.md", learning_md)

    write_text(PHASE_DIR / "phase-07-qlora-operational-proof.md", "# Phase 07 QLoRA Operational Proof\n\n" + _json_block(qlora))
    write_text(PHASE_DIR / "phase-07-react-tool-selection-audit.md", "# Phase 07 ReAct Tool Selection Audit\n\n" + _json_block(react))
    write_text(PHASE_DIR / "phase-07-vendor-integration-usability-audit.md", "# Phase 07 Vendor Integration Usability Audit\n\n" + _json_block(vendor))

    fail_counts = dict(Counter(str(f.get("taxonomy_code") or "") for f in failures))
    failure_md = (
        "# Phase 07 Failure Taxonomy Ledger\n\n"
        f"- Raw ledger: `Docs/Persian/QA/report/Phase-07-RealWorld/artifacts/runs/{run_id}/shared/failure_events.jsonl`\n"
        f"- Total failure events: `{len(failures)}`\n\n"
        "## Counts\n" + _json_block(fail_counts) + "\n## Abridged Events\n" + _json_block(failures[:10])
    )
    write_text(PHASE_DIR / "phase-07-failure-taxonomy-ledger.md", failure_md)

    # Certificate and summary
    commit_sha = _cmd(["git", "rev-parse", "HEAD"])
    cert_md = (
        "# Phase 07 Final Autonomous Agency Certificate\n\n"
        f"- Overall verdict: `{final_verdict}`\n"
        f"- Scenario-01 (Indeed): `{s1['verify'].get('verdict','UNKNOWN')}` | taxonomy: `{', '.join(s1['verify'].get('taxonomy',[]) or ['none'])}`\n"
        f"- Scenario-02 (Digikala): `{s2['verify'].get('verdict','UNKNOWN')}` | taxonomy: `{', '.join(s2['verify'].get('taxonomy',[]) or ['none'])}`\n"
        "- 5 Pillars result: FAIL/PARTIAL overall (anti-bot + policy-wall deadlock + trace gaps).\n"
        f"- Teacher runtime traceability: `TRACE_GAP`; synthetic mini-pipeline audit captured.\n"
        f"- Learning improvement verdict: `{learning_summary.get('verdict','')}`\n"
        f"- QLoRA verdict: `{qlora.get('tier','')} / {qlora.get('verdict','')}`\n"
        f"- ReAct verdict: `{react.get('verdict','')}`\n"
        f"- Scenario-02 current blocker (evidence-derived): `{s2_blocker_hypothesis}`\n"
        f"- Scenario-02 test override (run-scoped auto judge approve): `{bool((s2['manifest'].get('test_overrides') or {}).get('auto_approve_judge'))}`\n"
        f"- Scenario-02 test override (run-scoped policy `web.agent` allowlist): `{bool((s2['manifest'].get('test_overrides') or {}).get('allow_policy_web_agent'))}`\n"
        f"- Scenario-02 test override (run-scoped safety-matrix `web.agent` bypass): `{bool((s2['manifest'].get('test_overrides') or {}).get('allow_safe_automation_web_agent'))}`\n"
        f"- Scenario-02 test override (run-scoped `web.agent` bridge for Hand-disabled agent loop): `{bool((s2['manifest'].get('test_overrides') or {}).get('allow_bridge_web_agent_disabled'))}`\n"
        "- No core code changes were made during this audit run.\n\n"
        "## Traceability\n"
        f"- Run ID: `{run_id}`\n"
        f"- Branch: `{run_manifest.get('repo_branch','')}`\n"
        f"- Commit SHA: `{commit_sha}`\n"
        f"- Phase7 spec SHA256: `{(spec_hashes.get('phase7_spec') or {}).get('sha256','')}`\n"
        f"- AGENTS SHA256: `{(spec_hashes.get('agents_contract') or {}).get('sha256','')}`\n"
        "- Validation stdout: `Docs/Persian/QA/report/Phase-07-RealWorld/validation_stdout.log`\n"
    )
    write_text(PHASE_DIR / "phase-07-final-agency-certificate.md", cert_md)
    summary_md = (
        "# Phase 07 Summary\n\n"
        f"- Run ID: `{run_id}`\n"
        f"- Final verdict: `{final_verdict}`\n"
        f"- Scenario-02 blocker progression (current): `{s2_blocker_hypothesis}`\n"
        f"- Scenario-02 test override used: `{bool((s2['manifest'].get('test_overrides') or {}).get('auto_approve_judge'))}`\n"
        f"- Scenario-02 policy `web.agent` override used: `{bool((s2['manifest'].get('test_overrides') or {}).get('allow_policy_web_agent'))}`\n"
        f"- Scenario-02 safety-matrix `web.agent` override used: `{bool((s2['manifest'].get('test_overrides') or {}).get('allow_safe_automation_web_agent'))}`\n"
        f"- Scenario-02 `web.agent` bridge override used: `{bool((s2['manifest'].get('test_overrides') or {}).get('allow_bridge_web_agent_disabled'))}`\n"
    )
    write_text(PHASE_DIR / "phase-07-summary.md", summary_md)

    completeness = {
        "run_id": run_id,
        "generated_at": datetime.now(UTC).isoformat(),
        "required": [
            "phase-07-chaos-strategy.md",
            "phase-07-scenario-01-indeed.md",
            "phase-07-scenario-02-digikala.md",
            "phase-07-budget-and-telemetry-audit.md",
            "phase-07-hallucination-report.md",
            "phase-07-final-agency-certificate.md",
            "verify_indeed.py",
            "verify_digikala.py",
            "validation_stdout.log",
        ],
    }
    completeness["missing"] = [x for x in completeness["required"] if not (PHASE_DIR / x).exists()]
    completeness["overall_pass"] = len(completeness["missing"]) == 0
    completeness["final_verdict"] = final_verdict
    write_json(shared_dir / "phase7_completeness_audit.json", completeness)
    return {"final_verdict": final_verdict, "failures": failures, "completeness": completeness}


def main() -> int:
    parser = argparse.ArgumentParser(description="Assemble Phase-07 reports")
    parser.add_argument("--run-id", required=True)
    args = parser.parse_args()
    run_dir = PHASE_DIR / "artifacts" / "runs" / args.run_id
    shared_dir = run_dir / "shared"
    out = _build_reports(args.run_id, run_dir, shared_dir)
    print(json.dumps({"run_id": args.run_id, "final_verdict": out["final_verdict"], "missing": out["completeness"]["missing"]}, ensure_ascii=True, indent=2))
    return 0 if out["completeness"]["overall_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
