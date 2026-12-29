"""Human-readable report helpers for eval harness."""

from __future__ import annotations

from aria.eval_harness.models import EvalRunReport


def to_markdown(report: EvalRunReport) -> str:
    """Render eval run report as markdown."""

    lines = [
        "# ARIA Eval Harness Report",
        "",
        f"- Run ID: `{report.run_id}`",
        f"- Suite: `{report.suite}`",
        f"- Subset: `{report.subset}`",
        f"- Deterministic: `{report.deterministic}`",
        f"- Seed: `{report.seed}`",
        f"- Started: `{report.started_at.isoformat()}`",
        f"- Completed: `{report.completed_at.isoformat()}`",
        "",
        "## Summary",
        "",
        "| Metric | Value |",
        "|---|---|",
        f"| Total | {report.summary.total} |",
        f"| Passed | {report.summary.passed} |",
        f"| Failed | {report.summary.failed} |",
        f"| Success Rate | {report.summary.success_rate:.2%} |",
        f"| Intervention Rate | {report.summary.intervention_rate:.2%} |",
        f"| Judge Accept Rate | {report.summary.judge_accept_rate:.2%} |",
        f"| Regret Proxy Rate | {report.summary.regret_proxy_rate:.2%} |",
        f"| Total Cost (USD) | {report.summary.total_cost_usd:.4f} |",
        f"| p95 Latency (ms) | {report.summary.p95_latency_ms:.1f} |",
        f"| Tool Errors | {report.summary.total_tool_errors} |",
        f"| DLQ Events | {report.summary.total_dlq_events} |",
        "",
        "## Scenario Results",
        "",
        "| Scenario | Pass | Budget Violations | Reason Codes |",
        "|---|---|---|---|",
    ]
    for result in report.results:
        violations = ",".join(result.budget_violations) if result.budget_violations else "-"
        reasons = ",".join(result.reason_codes) if result.reason_codes else "-"
        lines.append(f"| `{result.scenario_id}` | `{result.passed}` | `{violations}` | `{reasons}` |")

    lines.extend(
        [
            "",
            "## Artifacts",
            "",
            f"- Trace Manifest: `{report.trace_manifest_path or ''}`",
            f"- Replay Proof: `{report.replay_proof_path or ''}`",
        ],
    )
    return "\n".join(lines)
