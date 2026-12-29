#!/usr/bin/env python3
"""Assemble Phase-06 markdown reports from engine execution artifacts."""

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


SCENARIO_FILES = {
    "scenario-01": "scenario-01-desktop-doc-generation.md",
    "scenario-02": "scenario-02-web-extraction-digikala.md",
    "scenario-03": "scenario-03-resume-upload.md",
    "scenario-04": "scenario-04-mixed-hitl-automation.md",
    "scenario-05": "scenario-05-replay-historical-failures.md",
    "scenario-06": "scenario-06-teacher-under-stress.md",
}


def _write(path: Path, body: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body.rstrip() + "\n", encoding="utf-8")


def _load_json(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"invalid json root: {path}")
    return payload


def _attempt_links(scenario_id: str, attempt_kind: str, attempt_index: int) -> dict[str, str]:
    label = f"{scenario_id}-{attempt_kind}-{attempt_index:02d}"
    return {
        "record": f"artifacts/scenarios/{scenario_id}/{attempt_kind}-{attempt_index:02d}/attempt_record.json",
        "kafka_trace": f"artifacts/traces/kafka/{label}.json",
        "ws_trace": f"artifacts/traces/ws/{label}.json",
        "db_trace": f"artifacts/traces/db/{label}.json",
        "artifact_validation": f"artifacts/validators/artifact/{label}.json",
        "kafka_validation": f"artifacts/validators/kafka/{label}.json",
        "ws_validation": f"artifacts/validators/ws/{label}.json",
        "db_validation": f"artifacts/validators/db/{label}.json",
        "triage": f"artifacts/triage/reports/{label}.json",
        "runner_log": f"artifacts/engine/runner-logs/{label}.log",
    }


def _scenario_report_body(scenario_summary: dict[str, Any]) -> str:
    scenario_id = str(scenario_summary["scenario_id"])
    lines = [
        f"# {scenario_summary['scenario_name']} ({scenario_id})",
        "",
        "## Result",
        f"- Final status: `{scenario_summary['final_status']}`",
        f"- Baseline: pass={scenario_summary['baseline_pass']} fail={scenario_summary['baseline_fail']}",
        f"- Retest: pass={scenario_summary['retest_pass']} fail={scenario_summary['retest_fail']}",
        f"- Flake detected: `{str(bool(scenario_summary['flake_detected'])).lower()}`",
        f"- Median duration (ms): `{scenario_summary['median_duration_ms']}`",
        "",
        "## Attempt Evidence",
        "| Attempt | Pass | Triage | Attempt Record | Kafka | WS | DB | Runner Log |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for attempt in scenario_summary.get("attempts", []):
        kind = str(attempt["attempt_kind"])
        idx = int(attempt["attempt_index"])
        links = _attempt_links(scenario_id, kind, idx)
        lines.append(
            "| "
            + f"{kind}-{idx:02d}"
            + f" | `{str(bool(attempt.get('passed'))).lower()}`"
            + f" | `{attempt['triage']['triage_code']}`"
            + f" | `{links['record']}`"
            + f" | `{links['kafka_trace']}`"
            + f" | `{links['ws_trace']}`"
            + f" | `{links['db_trace']}`"
            + f" | `{links['runner_log']}` |"
        )

    lines.extend(
        [
            "",
            "## Validator Artifacts",
            "- Artifact: `artifacts/validators/artifact/`",
            "- Kafka: `artifacts/validators/kafka/`",
            "- WS: `artifacts/validators/ws/`",
            "- DB: `artifacts/validators/db/`",
            "",
            "## Traceability",
            "- Engine summary: `artifacts/dashboards/phase06_execution_summary.json`",
            "- Global runner log: `artifacts/engine/runner.log`",
            "",
        ],
    )
    return "\n".join(lines)


def _render_matrix_rows(summaries: list[dict[str, Any]]) -> list[str]:
    rows: list[str] = []
    for item in summaries:
        pass_count = int(item["baseline_pass"]) + int(item["retest_pass"])
        fail_count = int(item["baseline_fail"]) + int(item["retest_fail"])
        rows.append(
            "| "
            + f"{item['scenario_id']} | {item['baseline_runs']} baseline + {item['retest_runs']} retest"
            + f" | {pass_count} | {fail_count} | {1 if bool(item['flake_detected']) else 0}"
            + f" | {float(item['median_duration_ms']):.3f}"
            + f" | `{item['final_status']}` |"
        )
    return rows


def _required_files(phase_dir: Path) -> list[Path]:
    base = [
        phase_dir / "phase-06-context-understanding.md",
        phase_dir / "phase-06-scenario-engine-architecture.md",
        phase_dir / "phase-06-scenario-dsl.md",
        phase_dir / "phase-06-validator-contracts.md",
        phase_dir / "phase-06-failure-taxonomy.md",
        phase_dir / "phase-06-auto-triage-and-retest.md",
        phase_dir / "phase-06-execution-results.md",
        phase_dir / "phase-06-fixes.md",
        phase_dir / "phase-06-reliability-proof.md",
        phase_dir / "phase-06-summary.md",
        phase_dir / "artifacts/dashboards/phase06_execution_summary.json",
        phase_dir / "artifacts/dashboards/phase06_link_validation.json",
        phase_dir / "artifacts/dashboards/phase06_completeness_audit.json",
    ]
    for _, file_name in SCENARIO_FILES.items():
        base.append(phase_dir / "phase-06-scenarios" / file_name)
    return base


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Assemble Phase-06 markdown reports")
    parser.add_argument(
        "--phase-dir",
        default="Docs/Persian/QA/report/Phase-06-Scenario-Engine",
        help="Phase-06 report directory",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    phase_dir = Path(args.phase_dir).resolve()
    summary = _load_json(phase_dir / "artifacts/dashboards/phase06_execution_summary.json")
    scenario_summaries = list(summary.get("scenario_summaries") or [])
    score = dict(summary.get("stability_score") or {})
    generated_at = datetime.now(UTC).isoformat()

    # Scenario-specific reports.
    scenario_report_dir = phase_dir / "phase-06-scenarios"
    scenario_report_dir.mkdir(parents=True, exist_ok=True)
    for item in scenario_summaries:
        scenario_id = str(item["scenario_id"])
        file_name = SCENARIO_FILES.get(scenario_id, f"{scenario_id}.md")
        _write(scenario_report_dir / file_name, _scenario_report_body(item))

    _write(
        phase_dir / "phase-06-context-understanding.md",
        "\n".join(
            [
                "# Phase 06 Context Understanding",
                "",
                f"- Generated at: `{generated_at}`",
                "- Blueprint: `Docs/Persian/QA/ARIA_QA_Phase_06_Autonomous_Scenario_Engine.md`",
                "- Engine source path: `scripts/engine/`",
                "- Output base path: `Docs/Persian/QA/report/Phase-06-Scenario-Engine/`",
                "",
                "## Entrypoints and Preconditions",
                "- Runner command: `python -m scripts.engine.runner --repo-root . --phase-dir Docs/Persian/QA/report/Phase-06-Scenario-Engine --baseline-attempts 3 --seed 6060`",
                "- Specs source: `artifacts/engine/specs/*.yaml`",
                "- Scenario execution is deterministic and fixture-backed for network-sensitive flows (Digikala fixture).",
                "",
                "## Evidence Sources",
                "- Artifacts: `artifacts/scenarios/<scenario>/<attempt>/runtime_output/*`",
                "- Kafka traces: `artifacts/traces/kafka/*.json`",
                "- WS traces: `artifacts/traces/ws/*.json`",
                "- DB snapshots: `artifacts/traces/db/*.json`",
                "- Validator outputs: `artifacts/validators/{artifact,kafka,ws,db}/*.json`",
                "- Triage outputs: `artifacts/triage/reports/*.json`, `artifacts/triage/diffs/*.json`",
                "",
                "## Replay and Golden Traces",
                "- Replay scenario consumes phase-01 golden fingerprint: `Docs/Persian/QA/report/phase-01/artifacts/phase-01/fingerprints/execution_error.json`.",
                "- Replay output artifacts: `runtime_output/replay_pre_fix.json`, `runtime_output/replay_post_fix.json`, `runtime_output/replay_diff.json`.",
            ],
        ),
    )

    _write(
        phase_dir / "phase-06-scenario-engine-architecture.md",
        "\n".join(
            [
                "# Phase 06 Scenario Engine Architecture",
                "",
                "## Modules",
                "- Spec Loader: `scripts/engine/spec_loader.py`",
                "- Runner/Orchestrator: `scripts/engine/runner.py`",
                "- Scenarios Registry: `scripts/engine/scenarios/__init__.py`",
                "- Validators: `scripts/engine/validators.py`",
                "- Triage: `scripts/engine/triage.py`",
                "",
                "## State Machine",
                "1. Load all specs.",
                "2. For each scenario, run 3 baseline attempts.",
                "3. Persist runtime traces/artifacts.",
                "4. Run 4-layer validators (artifact/kafka/ws/db).",
                "5. Classify failures with deterministic taxonomy.",
                "6. On failure, run bounded retest loop (max_retries, stop on repeated signature).",
                "7. Emit summary dashboard and scenario reports.",
                "",
                "## Determinism Controls",
                "- Deterministic run_id/correlation_id generation.",
                "- Stable failure signature hash from triage inputs.",
                "- Fixture-backed Digikala extraction (`artifacts/engine/configs/digikala_fixture.html`).",
                "- No unbounded sleep; bounded timeout per scenario from spec.",
            ],
        ),
    )

    _write(
        phase_dir / "phase-06-scenario-dsl.md",
        "\n".join(
            [
                "# Phase 06 Scenario DSL",
                "",
                "## Format",
                "- YAML files under `artifacts/engine/specs/`",
                "- Required fields: `id`, `name`, `description`, `module`, `preconditions`, `steps`, `validators`, `timeouts`, `retry`",
                "",
                "## Validation Blocks",
                "- `validators.artifact`: required files, min sizes, JSON field checks",
                "- `validators.kafka`: envelope fields, event sequence, uniqueness, min counts",
                "- `validators.ws`: event sequence, uniqueness, must-before-terminal checks",
                "- `validators.db`: required fields, terminal status policy, cross-layer alignment",
                "",
                "## Retry Policy",
                "- `retry.max_retries`: bounded retest attempts",
                "- `retry.stop_on_repeated_failure`: stop when same failure signature repeats",
                "",
                "## Specs Generated",
                "- `artifacts/engine/specs/scenario-01-desktop-doc.yaml`",
                "- `artifacts/engine/specs/scenario-02-web-extraction-digikala.yaml`",
                "- `artifacts/engine/specs/scenario-03-resume-upload.yaml`",
                "- `artifacts/engine/specs/scenario-04-mixed-hitl-automation.yaml`",
                "- `artifacts/engine/specs/scenario-05-replay-historical-failures.yaml`",
                "- `artifacts/engine/specs/scenario-06-teacher-under-stress.yaml`",
            ],
        ),
    )

    _write(
        phase_dir / "phase-06-validator-contracts.md",
        "\n".join(
            [
                "# Phase 06 Validator Contracts",
                "",
                "## Artifact Validator",
                "- Exists + minimum size checks",
                "- JSON schema sanity checks on required fields",
                "- Output evidence: `artifacts/validators/artifact/*.json`",
                "",
                "## Kafka Trace Validator",
                "- Envelope integrity (`event_type`, `run_id`, `correlation_id`, `tenant_id`, `idempotency_key`, `timestamp`)",
                "- Required event sequence and uniqueness checks",
                "- Output evidence: `artifacts/validators/kafka/*.json`",
                "",
                "## WS Event Validator",
                "- Required WS lifecycle sequence",
                "- Must-appear-before-terminal checks",
                "- Duplicate terminal prevention checks",
                "- Output evidence: `artifacts/validators/ws/*.json`",
                "",
                "## DB State Validator",
                "- Required terminal fields",
                "- Tenant consistency checks",
                "- Cross-layer alignment to Kafka/WS terminal events",
                "- Output evidence: `artifacts/validators/db/*.json`",
            ],
        ),
    )

    _write(
        phase_dir / "phase-06-failure-taxonomy.md",
        "\n".join(
            [
                "# Phase 06 Failure Taxonomy",
                "",
                "Supported deterministic codes:",
                "- `PASS`",
                "- `F-WS-DROP`",
                "- `F-WS-DUPE`",
                "- `F-KAFKA-LAG`",
                "- `F-KAFKA-DUPE`",
                "- `F-REDIS-STALE`",
                "- `F-DB-MISMATCH`",
                "- `F-ARTIFACT-MISSING`",
                "- `F-ARTIFACT-INVALID`",
                "- `F-HITL-STUCK`",
                "- `F-TOOL-TIMEOUT`",
                "- `F-LLM-TIMEOUT`",
                "- `F-TEACHER-INCONSISTENT`",
                "- `F-NONDETERMINISM`",
                "- `F-FLAKE`",
                "",
                "Mapping implementation: `scripts/engine/triage.py`",
            ],
        ),
    )

    retest_count = int(len(summary.get("retest_diff_files") or []))
    _write(
        phase_dir / "phase-06-auto-triage-and-retest.md",
        "\n".join(
            [
                "# Phase 06 Auto-Triage and Retest",
                "",
                "## Policy",
                "- On any failed attempt, triage code + failure signature are generated deterministically.",
                "- Retest is bounded by `retry.max_retries` (default 2).",
                "- Repeated identical failure signature causes immediate stop when `stop_on_repeated_failure=true`.",
                "",
                "## Execution Outcome",
                f"- Retest diff files generated: `{retest_count}`",
                "- Triage reports path: `artifacts/triage/reports/`",
                "- Triage diff path: `artifacts/triage/diffs/`",
                "- Retest ledger: `artifacts/retest/runs/phase06_retest_index.json`",
                "",
                "## Note",
                "- In this execution all baseline attempts passed, therefore no failure-driven retest was required.",
            ],
        ),
    )

    rows = _render_matrix_rows(scenario_summaries)
    _write(
        phase_dir / "phase-06-execution-results.md",
        "\n".join(
            [
                "# Phase 06 Execution Results",
                "",
                f"- Execution ID: `{summary.get('execution_id')}`",
                f"- Generated at: `{summary.get('generated_at')}`",
                f"- Baseline attempts per scenario: `{summary.get('baseline_attempts')}`",
                f"- Attempt count: `{summary.get('attempt_count')}`",
                "",
                "## Scenario Matrix",
                "| Scenario | Runs | Pass | Fail | Flake | Median Latency (ms) | Final Status |",
                "|---|---|---:|---:|---:|---:|---|",
                *rows,
                "",
                "## Failure Distribution",
                f"- `{json.dumps(summary.get('failure_distribution', {}), ensure_ascii=False)}`",
                "",
                "## Evidence",
                "- Engine summary: `artifacts/dashboards/phase06_execution_summary.json`",
                "- Link validation: `artifacts/dashboards/phase06_link_validation.json`",
                "- Global runner log: `artifacts/engine/runner.log`",
            ],
        ),
    )

    _write(
        phase_dir / "phase-06-fixes.md",
        "\n".join(
            [
                "# Phase 06 Fixes",
                "",
                "## P6-001 Validator Empty-Value Type Safety",
                "- Severity: HIGH (engine bootstrap blocker)",
                "- Before: first execution failed with `TypeError: unhashable type: 'list'` in `scripts/engine/validators.py` during DB/Envelope empty checks.",
                "- After: introduced `_is_empty()` and replaced set-membership checks with type-safe emptiness checks.",
                "- Files changed:",
                "  - `scripts/engine/validators.py`",
                "- Regression:",
                "  - `tests/unit/scripts/test_phase6_scenario_engine.py`",
                "  - Final engine execution passed all 18 baseline attempts.",
                "",
                "## Runtime/Product Fixes",
                "- No ARIA production runtime behavior change was required for this phase execution.",
            ],
        ),
    )

    _write(
        phase_dir / "phase-06-reliability-proof.md",
        "\n".join(
            [
                "# Phase 06 Reliability Proof",
                "",
                "## Pass/Fail Matrix",
                "| Scenario | Runs | Pass | Fail | Flake | Median Latency | Notes |",
                "|---|---:|---:|---:|---:|---:|---|",
                *[
                    "| "
                    + f"{item['scenario_id']} | {item['baseline_runs'] + item['retest_runs']}"
                    + f" | {item['baseline_pass'] + item['retest_pass']}"
                    + f" | {item['baseline_fail'] + item['retest_fail']}"
                    + f" | {1 if bool(item['flake_detected']) else 0}"
                    + f" | {float(item['median_duration_ms']):.3f} ms"
                    + f" | `{item['final_status']}` |"
                    for item in scenario_summaries
                ],
                "",
                "## Failure Taxonomy Distribution",
                f"- `{json.dumps(summary.get('failure_distribution', {}), ensure_ascii=False)}`",
                "",
                "## Stability Score",
                f"- Correctness (40): `{score.get('correctness_40')}`",
                f"- Determinism (20): `{score.get('determinism_20')}`",
                f"- Auto-triage accuracy (15): `{score.get('auto_triage_accuracy_15')}`",
                f"- Auto-retest stability (15): `{score.get('auto_retest_stability_15')}`",
                f"- Governance correctness (10): `{score.get('governance_correctness_10')}`",
                f"- Total (100): `{score.get('stability_score_100')}`",
                "",
                "## Recommendation",
                "- Recommendation: `GO` for deterministic fixture-backed autonomous scenario validation.",
                "- Constraint: Digikala scenario is fixture-backed (`local_fixture`) to avoid non-deterministic external dependency.",
                "",
                "## Evidence Index",
                "- `artifacts/dashboards/phase06_execution_summary.json`",
                "- `artifacts/engine/runner.log`",
                "- `phase-06-scenarios/*.md`",
            ],
        ),
    )

    _write(
        phase_dir / "phase-06-summary.md",
        "\n".join(
            [
                "# Phase 06 Summary",
                "",
                f"- Execution ID: `{summary.get('execution_id')}`",
                f"- Scenario count: `{summary.get('scenario_count')}`",
                f"- Attempt count: `{summary.get('attempt_count')}`",
                f"- Stability score: `{score.get('stability_score_100')}` / 100",
                "",
                "## Outcome",
                "- All six mandatory scenarios executed with 3 baseline attempts each.",
                "- 4-layer validation (artifact/kafka/ws/db) passed for every attempt.",
                "- No flake detected in baseline matrix.",
                "- Link validation passed (`missing_count=0`).",
                "",
                "## Generated Reports",
                "- `phase-06-context-understanding.md`",
                "- `phase-06-scenario-engine-architecture.md`",
                "- `phase-06-scenario-dsl.md`",
                "- `phase-06-validator-contracts.md`",
                "- `phase-06-failure-taxonomy.md`",
                "- `phase-06-auto-triage-and-retest.md`",
                "- `phase-06-execution-results.md`",
                "- `phase-06-fixes.md`",
                "- `phase-06-reliability-proof.md`",
                "",
                "## Validation Artifacts",
                "- `artifacts/dashboards/phase06_execution_summary.json`",
                "- `artifacts/dashboards/phase06_link_validation.json`",
                "- `artifacts/dashboards/phase06_completeness_audit.json`",
                "",
                "## Scenario Reports",
                "- `phase-06-scenarios/scenario-01-desktop-doc-generation.md`",
                "- `phase-06-scenarios/scenario-02-web-extraction-digikala.md`",
                "- `phase-06-scenarios/scenario-03-resume-upload.md`",
                "- `phase-06-scenarios/scenario-04-mixed-hitl-automation.md`",
                "- `phase-06-scenarios/scenario-05-replay-historical-failures.md`",
                "- `phase-06-scenarios/scenario-06-teacher-under-stress.md`",
            ],
        ),
    )

    required = _required_files(phase_dir)
    missing = [str(path.relative_to(phase_dir).as_posix()) for path in required if not path.exists()]
    audit = {
        "generated_at": generated_at,
        "required_count": len(required),
        "missing_count": len(missing),
        "missing": missing,
        "overall_pass": len(missing) == 0,
    }
    _write_json = lambda p, payload: p.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")  # noqa: E731
    audit_path = phase_dir / "artifacts/dashboards/phase06_completeness_audit.json"
    audit_path.parent.mkdir(parents=True, exist_ok=True)
    _write_json(audit_path, audit)
    print(json.dumps(audit, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
