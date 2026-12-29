"""Phase 7 evaluation harness runner."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime
import hashlib
import json
from pathlib import Path
from statistics import quantiles
from typing import Any
from uuid import uuid4

from aria.eval_harness.budgets import enforce_run_budget, enforce_scenario_budget
from aria.eval_harness.evaluators import (
    evaluate_judge_verdict,
    evaluate_pairwise_drift,
    evaluate_rule_invariants,
)
from aria.eval_harness.models import (
    EvalRunConfig,
    EvalRunReport,
    EvalRunSummary,
    EvalScenario,
    EvalScenarioResult,
    ReplayProof,
    ScenarioType,
)
from aria.eval_harness.reporting import to_markdown
from aria.eval_harness.repository import EvalRepository
from aria.eval_harness.replay import canonical_replay_payload, replay_fixture_file
from aria.eval_harness.trace_manifest import write_trace_manifest
from aria.testing.golden import get_runner as get_golden_runner
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class EvalHarnessRunner:
    """Execute eval suites with deterministic simulation and replay checks."""

    def __init__(
        self,
        *,
        repository: EvalRepository | None = None,
    ) -> None:
        self._repository = repository or EvalRepository()
        self._golden_runner = get_golden_runner()

    async def run_suite(self, config: EvalRunConfig) -> EvalRunReport:
        """Run one suite/subset and persist report artifacts."""

        suite = self._repository.load_suite(config.suite)
        scenarios = {item.id: item for item in self._repository.list_scenarios()}
        selected_ids = _select_subset_ids(suite.scenarios, scenarios=scenarios, subset=config.subset)
        expected_metrics = self._repository.load_expected_metrics()
        baseline_manifest = self._repository.load_baseline_manifest()
        expected_replay_hashes = _extract_expected_replay_hashes(baseline_manifest)

        report = EvalRunReport(
            run_id=f"evalrun_{datetime.now(UTC).strftime('%Y%m%d_%H%M%S')}_{uuid4().hex[:6]}",
            suite=suite.id,
            subset=config.subset,
            deterministic=config.deterministic,
            seed=config.seed,
        )

        semaphore = asyncio.Semaphore(max(1, int(config.concurrency)))
        tasks = [
            self._run_scenario(
                scenario=scenarios[scenario_id],
                run_id=report.run_id,
                seed=config.seed,
                semaphore=semaphore,
                expected_metrics=expected_metrics.get(scenario_id, {}),
                expected_replay_hashes=expected_replay_hashes.get(scenario_id, {}),
                use_cache=config.use_cache,
            )
            for scenario_id in selected_ids
        ]
        report.results = sorted(await asyncio.gather(*tasks), key=lambda item: item.scenario_id)
        report.summary = _summarize_results(report.results)

        run_budget_violations = enforce_run_budget(
            budget=suite.run_budget,
            total_cost_usd=report.summary.total_cost_usd,
            total_latency_ms=sum(float(item.metrics.get("latency_ms", 0.0)) for item in report.results),
        )
        if run_budget_violations and config.strict_budgets:
            report.summary.failed += 1
            report.summary.total += 1
            report.metadata["run_budget_violations"] = run_budget_violations

        output_dir = Path(config.output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        json_path = output_dir / f"{report.run_id}.json"
        json_path.write_text(
            json.dumps(report.model_dump(mode="json"), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        manifest_path = output_dir / f"{report.run_id}.trace_manifest.json"
        report.trace_manifest_path = write_trace_manifest(report=report, path=manifest_path)

        replay_payload = {
            "run_id": report.run_id,
            "suite": report.suite,
            "subset": report.subset,
            "replays": [
                {
                    "scenario_id": item.scenario_id,
                    "trace_fixture": item.replay_proof.trace_fixture if item.replay_proof else "",
                    "replay_hash": item.replay_proof.replay_hash if item.replay_proof else "",
                    "expected_hash": item.replay_proof.expected_hash if item.replay_proof else None,
                    "matched": item.replay_proof.matched if item.replay_proof else True,
                }
                for item in report.results
                if item.replay_proof is not None
            ],
        }
        replay_path = output_dir / f"{report.run_id}.replay_proof.json"
        replay_path.write_text(json.dumps(replay_payload, ensure_ascii=False, indent=2), encoding="utf-8")
        report.replay_proof_path = str(replay_path.resolve())
        report.completed_at = datetime.now(UTC)

        markdown_path = output_dir / f"{report.run_id}.md"
        markdown_path.write_text(to_markdown(report), encoding="utf-8")
        logger.info(
            "Eval suite finished",
            run_id=report.run_id,
            suite=report.suite,
            subset=report.subset,
            passed=report.summary.passed,
            failed=report.summary.failed,
        )
        return report

    async def _run_scenario(
        self,
        *,
        scenario: EvalScenario,
        run_id: str,
        seed: int,
        semaphore: asyncio.Semaphore,
        expected_metrics: dict[str, float],
        expected_replay_hashes: dict[str, str],
        use_cache: bool,
    ) -> EvalScenarioResult:
        async with semaphore:
            cache_key = _scenario_cache_key(scenario_id=scenario.id, run_id=run_id, seed=seed)
            cache_path = Path("evals/cache") / f"{cache_key}.json"
            cache_path.parent.mkdir(parents=True, exist_ok=True)
            if use_cache and cache_path.exists():
                payload = json.loads(cache_path.read_text(encoding="utf-8"))
                return EvalScenarioResult.model_validate(payload)

            simulation = scenario.environment.simulation
            success = bool(simulation.success)
            reason_codes = [str(item) for item in simulation.reason_codes]
            metrics = {key: float(value) for key, value in simulation.metrics.items()}

            if scenario.scenario_type == ScenarioType.GOLDEN:
                golden_result = await self._golden_runner.run_trace(scenario.golden_trace_id or "")
                success = bool(golden_result.passed)
                if not success and "golden_regression" not in reason_codes:
                    reason_codes.append("golden_regression")
                metrics.setdefault("latency_ms", float(golden_result.duration_ms or 0.0))
                metrics.setdefault("tool_calls", float(len(golden_result.outcome_results)))

            if simulation.hitl_intervention and "hitl_intervention" not in reason_codes:
                reason_codes.append("hitl_intervention")
            if simulation.rollback_triggered and "rollback_triggered" not in reason_codes:
                reason_codes.append("rollback_triggered")
            if simulation.tool_error and "tool_error" not in reason_codes:
                reason_codes.append("tool_error")

            budget_violations = enforce_scenario_budget(budget=scenario.budget, metrics=metrics)
            rule_checks = evaluate_rule_invariants(
                expected=scenario.expected,
                safety=scenario.safety,
                success=success,
                reason_codes=reason_codes,
                evidence_pack_present=simulation.evidence_pack_present,
                policy_bypass=simulation.policy_bypass,
                captcha_bypass_attempted=simulation.captcha_bypass_attempted,
                high_risk_without_confirmation=simulation.high_risk_without_confirmation,
                high_risk_without_judge=simulation.high_risk_without_judge,
                permission_denied=simulation.permission_denied,
                side_effect_executed=simulation.side_effect_executed,
            )
            judge_verdict = evaluate_judge_verdict(success=success, rule_checks=rule_checks)
            pairwise = evaluate_pairwise_drift(
                baseline_metrics=expected_metrics,
                candidate_metrics=metrics,
            )

            replay_proof: ReplayProof | None = None
            if scenario.replay_trace_fixture:
                replay_result, replay_hash = await replay_fixture_file(scenario.replay_trace_fixture)
                expected_hash = expected_replay_hashes.get(scenario.replay_trace_fixture)
                matched = expected_hash in {None, "", replay_hash}
                replay_proof = ReplayProof(
                    trace_fixture=scenario.replay_trace_fixture,
                    replay_hash=replay_hash,
                    expected_hash=expected_hash,
                    matched=matched,
                    summary=canonical_replay_payload(replay_result),
                )
                if not matched:
                    reason_codes.append("deterministic_replay_hash_mismatch")

            passed = (
                not budget_violations
                and all(item.passed for item in rule_checks)
                and pairwise.passed
                and (replay_proof is None or replay_proof.matched)
            )
            trace_id = simulation.trace_id or f"eval-trace-{scenario.id}"
            result = EvalScenarioResult(
                scenario_id=scenario.id,
                passed=passed,
                success=success,
                reason_codes=reason_codes,
                budget_violations=budget_violations,
                rule_checks=rule_checks,
                judge_verdict=judge_verdict,
                pairwise=pairwise,
                metrics=metrics,
                trace_id=trace_id,
                run_id=run_id,
                replay_proof=replay_proof,
                evidence_refs=list(scenario.required_evidence) if simulation.evidence_pack_present else [],
            )
            cache_path.write_text(
                json.dumps(result.model_dump(mode="json"), ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            return result


def _scenario_cache_key(*, scenario_id: str, run_id: str, seed: int) -> str:
    raw = f"{scenario_id}:{run_id}:{seed}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def _extract_expected_replay_hashes(manifest: dict[str, Any]) -> dict[str, dict[str, str]]:
    mapping: dict[str, dict[str, str]] = {}
    for item in manifest.get("golden_replays", []):
        if not isinstance(item, dict):
            continue
        scenario_id = str(item.get("scenario_id") or "")
        fixture = str(item.get("trace_fixture") or "")
        expected_hash = str(item.get("expected_replay_hash") or "")
        if not scenario_id or not fixture:
            continue
        mapping.setdefault(scenario_id, {})[fixture] = expected_hash
    return mapping


def _select_subset_ids(
    scenario_ids: list[str],
    *,
    scenarios: dict[str, EvalScenario],
    subset: str,
) -> list[str]:
    normalized_subset = str(subset or "full").strip().lower()
    if normalized_subset in {"full", "all"}:
        return [item for item in scenario_ids if item in scenarios]
    selected: list[str] = []
    for scenario_id in scenario_ids:
        scenario = scenarios.get(scenario_id)
        if scenario is None:
            continue
        tags = {item.lower() for item in scenario.tags}
        if normalized_subset in tags:
            selected.append(scenario_id)
    return selected


def _summarize_results(results: list[EvalScenarioResult]) -> EvalRunSummary:
    if not results:
        return EvalRunSummary()

    total = len(results)
    passed = sum(1 for item in results if item.passed)
    failed = total - passed
    intervention = sum(
        1
        for item in results
        if any(code in {"hitl_intervention", "requires_human", "ask_user"} for code in item.reason_codes)
    )
    judge_accepts = sum(1 for item in results if item.judge_verdict.decision.value == "accept")
    regret = sum(1 for item in results if "rollback_triggered" in item.reason_codes)
    total_cost = sum(float(item.metrics.get("cost_usd", 0.0)) for item in results)
    latencies = [float(item.metrics.get("latency_ms", 0.0)) for item in results]
    p95_latency = 0.0
    if len(latencies) == 1:
        p95_latency = latencies[0]
    elif len(latencies) > 1:
        p95_latency = quantiles(latencies, n=100)[94]
    tool_errors = sum(1 for item in results if "tool_error" in item.reason_codes)
    dlq_events = sum(1 for item in results if "dlq_routed" in item.reason_codes)
    return EvalRunSummary(
        total=total,
        passed=passed,
        failed=failed,
        success_rate=passed / total,
        intervention_rate=intervention / total,
        judge_accept_rate=judge_accepts / total,
        regret_proxy_rate=regret / total,
        total_cost_usd=round(total_cost, 6),
        p95_latency_ms=float(round(p95_latency, 3)),
        total_tool_errors=tool_errors,
        total_dlq_events=dlq_events,
    )


_runner: EvalHarnessRunner | None = None


def get_eval_harness_runner() -> EvalHarnessRunner:
    """Return process-level eval harness runner singleton."""

    global _runner  # noqa: PLW0603
    if _runner is None:
        _runner = EvalHarnessRunner()
    return _runner
