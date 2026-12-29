#!/usr/bin/env python3
"""Phase-06 autonomous scenario engine runner."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from scripts.engine.models import AttemptContext, AttemptRecord, ScenarioExecution, ScenarioSpec, ValidationResult
from scripts.engine.scenarios import REGISTRY
from scripts.engine.spec_loader import load_specs
from scripts.engine.triage import build_triage_result
from scripts.engine.validators import run_validators


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


def _stable_hash(payload: Any) -> str:  # noqa: ANN401
    body = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def _write_json(path: Path, payload: Any) -> None:  # noqa: ANN401
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")


def _write_text(path: Path, body: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")


def _append_log(path: Path, line: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(line.rstrip() + "\n")


def _prepare_dirs(phase_dir: Path) -> dict[str, Path]:
    paths = {
        "artifacts": phase_dir / "artifacts",
        "engine_specs": phase_dir / "artifacts/engine/specs",
        "engine_logs": phase_dir / "artifacts/engine/runner-logs",
        "engine_configs": phase_dir / "artifacts/engine/configs",
        "scenarios": phase_dir / "artifacts/scenarios",
        "validators_artifact": phase_dir / "artifacts/validators/artifact",
        "validators_kafka": phase_dir / "artifacts/validators/kafka",
        "validators_ws": phase_dir / "artifacts/validators/ws",
        "validators_db": phase_dir / "artifacts/validators/db",
        "traces_kafka": phase_dir / "artifacts/traces/kafka",
        "traces_ws": phase_dir / "artifacts/traces/ws",
        "traces_db": phase_dir / "artifacts/traces/db",
        "triage_reports": phase_dir / "artifacts/triage/reports",
        "triage_diffs": phase_dir / "artifacts/triage/diffs",
        "retest_runs": phase_dir / "artifacts/retest/runs",
        "dashboards": phase_dir / "artifacts/dashboards",
        "scripts": phase_dir / "scripts",
        "scenario_reports": phase_dir / "phase-06-scenarios",
    }
    for path in paths.values():
        path.mkdir(parents=True, exist_ok=True)
    return paths


def _write_digikala_fixture(paths: dict[str, Path]) -> None:
    fixture = paths["engine_configs"] / "digikala_fixture.html"
    if fixture.exists():
        return
    fixture.write_text(
        "\n".join(
            [
                "<!doctype html>",
                "<html lang='fa'>",
                "<head>",
                "  <meta property='og:url' content='https://www.digikala.com/product/dkp-123456/'>",
                "  <title>Digikala Fixture</title>",
                "</head>",
                "<body>",
                "  <h1 class='title'>گوشی موبایل نمونه مدل QA-Phone 128GB</h1>",
                "  <span class='price'>۳۲,۹۰۰,۰۰۰ تومان</span>",
                "  <span class='seller'>فروشنده رسمی دیجی‌کالا</span>",
                "</body>",
                "</html>",
            ],
        ),
        encoding="utf-8",
    )


def _attempt_label(scenario_id: str, attempt_kind: str, attempt_index: int) -> str:
    return f"{scenario_id}-{attempt_kind}-{attempt_index:02d}"


def _validator_for(name: str, validator_results: list[ValidationResult]) -> ValidationResult:
    for item in validator_results:
        if item.name == name:
            return item
    return ValidationResult(name=name, passed=False, failures=[f"validator result missing: {name}"], details={})


def _persist_attempt_artifacts(
    *,
    paths: dict[str, Path],
    attempt_label: str,
    attempt_dir: Path,
    execution: ScenarioExecution,
    validator_results: list[ValidationResult],
) -> None:
    traces_dir = attempt_dir / "traces"
    traces_dir.mkdir(parents=True, exist_ok=True)
    _write_json(traces_dir / "kafka_trace.json", execution.kafka_trace)
    _write_json(traces_dir / "ws_trace.json", execution.ws_trace)
    _write_json(traces_dir / "db_snapshot.json", execution.db_snapshot)
    _write_json(traces_dir / "runtime_output.json", execution.runtime_output)

    _write_json(paths["traces_kafka"] / f"{attempt_label}.json", execution.kafka_trace)
    _write_json(paths["traces_ws"] / f"{attempt_label}.json", execution.ws_trace)
    _write_json(paths["traces_db"] / f"{attempt_label}.json", execution.db_snapshot)

    _write_json(paths["validators_artifact"] / f"{attempt_label}.json", _validator_for("artifact", validator_results).as_dict())
    _write_json(paths["validators_kafka"] / f"{attempt_label}.json", _validator_for("kafka", validator_results).as_dict())
    _write_json(paths["validators_ws"] / f"{attempt_label}.json", _validator_for("ws", validator_results).as_dict())
    _write_json(paths["validators_db"] / f"{attempt_label}.json", _validator_for("db", validator_results).as_dict())


def _write_retest_diff(*, paths: dict[str, Path], left: AttemptRecord, right: AttemptRecord) -> Path:
    payload = {
        "scenario_id": left.scenario_id,
        "left_attempt": left.as_dict(),
        "right_attempt": right.as_dict(),
        "same_failure_signature": left.triage.failure_signature == right.triage.failure_signature,
        "left_passed": left.passed,
        "right_passed": right.passed,
    }
    out = paths["triage_diffs"] / f"{left.scenario_id}-{left.attempt_kind}-{left.attempt_index:02d}-to-{right.attempt_kind}-{right.attempt_index:02d}.json"
    _write_json(out, payload)
    return out


def _run_single_attempt(
    *,
    spec: ScenarioSpec,
    context: AttemptContext,
    paths: dict[str, Path],
) -> AttemptRecord:
    start = time.perf_counter()
    start_iso = _now_iso()
    attempt_label = _attempt_label(spec.scenario_id, context.attempt_kind, context.attempt_index)
    log_path = paths["engine_logs"] / f"{attempt_label}.log"
    _append_log(log_path, f"[start] {attempt_label} run_id={context.run_id} step_id={context.step_id}")

    execution = ScenarioExecution()
    runtime_success = False
    runtime_error = ""
    return_code = 0
    timed_out = False
    try:
        executor = REGISTRY.get(spec.module)
        if executor is None:
            raise ValueError(f"scenario executor not registered: {spec.module}")
        execution = executor(spec, context)
        runtime_success = True
    except Exception as exc:  # noqa: BLE001
        return_code = 1
        runtime_error = str(exc)
        runtime_success = False
        _append_log(log_path, f"[runtime_error] {runtime_error}")
    duration_ms = (time.perf_counter() - start) * 1000.0
    end_iso = _now_iso()

    if duration_ms > float(context.timeout_seconds) * 1000.0:
        timed_out = True
        return_code = 2
        runtime_success = False
        runtime_error = runtime_error or f"scenario timeout exceeded {context.timeout_seconds}s"

    validator_results = run_validators(spec=spec, execution=execution, attempt_dir=context.attempt_dir)
    triage = build_triage_result(
        scenario_id=spec.scenario_id,
        attempt_kind=context.attempt_kind,
        attempt_index=context.attempt_index,
        runtime_success=runtime_success,
        runtime_error=runtime_error,
        validator_results=validator_results,
    )

    _persist_attempt_artifacts(
        paths=paths,
        attempt_label=attempt_label,
        attempt_dir=context.attempt_dir,
        execution=execution,
        validator_results=validator_results,
    )
    _write_json(paths["triage_reports"] / f"{attempt_label}.json", triage.as_dict())

    record = AttemptRecord(
        scenario_id=spec.scenario_id,
        scenario_name=spec.name,
        attempt_kind=context.attempt_kind,
        attempt_index=context.attempt_index,
        run_id=context.run_id,
        correlation_id=context.correlation_id,
        tenant_id=context.tenant_id,
        start_iso=start_iso,
        end_iso=end_iso,
        duration_ms=duration_ms,
        return_code=return_code,
        runtime_success=runtime_success,
        timed_out=timed_out,
        runtime_error=runtime_error,
        validator_results=validator_results,
        triage=triage,
        attempt_dir=context.attempt_dir,
        log_path=log_path,
    )
    _write_json(context.attempt_dir / "attempt_record.json", record.as_dict())
    _append_log(
        log_path,
        f"[done] return_code={return_code} runtime_success={runtime_success} passed={record.passed} triage={triage.triage_code} duration_ms={duration_ms:.3f}",
    )
    return record


def _build_context(
    *,
    spec: ScenarioSpec,
    phase_dir: Path,
    paths: dict[str, Path],
    execution_id: str,
    attempt_kind: str,
    attempt_index: int,
    seed: int,
) -> AttemptContext:
    scenario_dir = paths["scenarios"] / spec.scenario_id
    scenario_dir.mkdir(parents=True, exist_ok=True)
    attempt_dir = scenario_dir / f"{attempt_kind}-{attempt_index:02d}"
    if attempt_dir.exists():
        shutil.rmtree(attempt_dir)
    attempt_dir.mkdir(parents=True, exist_ok=True)
    spec_copy = attempt_dir / "scenario_spec.yaml"
    spec_copy.write_text(spec.source_path.read_text(encoding="utf-8"), encoding="utf-8")
    run_id = f"{spec.scenario_id}-{attempt_kind}-{attempt_index:02d}"
    correlation_id = _stable_hash({"run_id": run_id, "scenario": spec.scenario_id})[:20]
    timeout_seconds = int(spec.timeouts.get("scenario_seconds", 120))
    step_id = f"{spec.scenario_id}:{attempt_kind}:{attempt_index:02d}"
    return AttemptContext(
        scenario_id=spec.scenario_id,
        scenario_name=spec.name,
        attempt_kind=attempt_kind,
        attempt_index=attempt_index,
        run_id=run_id,
        correlation_id=correlation_id,
        tenant_id=str(spec.preconditions.get("tenant_id") or "tenant-default"),
        phase_dir=phase_dir,
        attempt_dir=attempt_dir,
        timeout_seconds=timeout_seconds,
        execution_id=execution_id,
        step_id=step_id,
        seed=seed,
    )


def _scenario_summary(
    *,
    spec: ScenarioSpec,
    attempts: list[AttemptRecord],
) -> dict[str, Any]:
    baseline = [item for item in attempts if item.attempt_kind == "baseline"]
    retests = [item for item in attempts if item.attempt_kind == "retest"]
    baseline_pass = sum(1 for item in baseline if item.passed)
    baseline_fail = len(baseline) - baseline_pass
    flake = baseline_pass > 0 and baseline_fail > 0
    final_pass = all(item.passed for item in baseline) and not flake
    if not final_pass and baseline_pass > 0 and baseline_fail == 0:
        final_pass = True
    status = "pass"
    if flake:
        status = "blocker_flake"
    elif not final_pass:
        status = "fail"
    return {
        "scenario_id": spec.scenario_id,
        "scenario_name": spec.name,
        "baseline_runs": len(baseline),
        "baseline_pass": baseline_pass,
        "baseline_fail": baseline_fail,
        "retest_runs": len(retests),
        "retest_pass": sum(1 for item in retests if item.passed),
        "retest_fail": sum(1 for item in retests if not item.passed),
        "flake_detected": flake,
        "final_status": status,
        "median_duration_ms": (
            sorted([item.duration_ms for item in attempts])[len(attempts) // 2] if attempts else 0.0
        ),
        "attempts": [item.as_dict() for item in attempts],
    }


def _compute_stability_score(summaries: list[dict[str, Any]], attempts: list[AttemptRecord]) -> dict[str, Any]:
    scenario_count = len(summaries) or 1
    scenario_pass = sum(1 for item in summaries if item.get("final_status") == "pass")
    flake_count = sum(1 for item in summaries if bool(item.get("flake_detected")))

    correctness = round((scenario_pass / scenario_count) * 40.0, 3)
    determinism = 0.0 if flake_count > 0 else 20.0
    non_pass_triage = [
        item.triage.triage_code
        for item in attempts
        if not item.passed
    ]
    triage_accuracy = 15.0 if all(code and code != "PASS" for code in non_pass_triage) else (15.0 if not non_pass_triage else 7.5)

    recovered = 0
    total_recovered_candidates = 0
    for summary in summaries:
        if summary.get("baseline_fail", 0) > 0:
            total_recovered_candidates += 1
            if summary.get("retest_pass", 0) > 0:
                recovered += 1
    if total_recovered_candidates == 0:
        auto_retest = 15.0
    else:
        auto_retest = round((recovered / total_recovered_candidates) * 15.0, 3)

    teacher_ok = any(item.get("scenario_id") == "scenario-06" and item.get("final_status") == "pass" for item in summaries)
    governance = 10.0 if teacher_ok else 0.0
    total = round(correctness + determinism + triage_accuracy + auto_retest + governance, 3)
    return {
        "correctness_40": correctness,
        "determinism_20": determinism,
        "auto_triage_accuracy_15": triage_accuracy,
        "auto_retest_stability_15": auto_retest,
        "governance_correctness_10": governance,
        "stability_score_100": total,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run Phase-06 Autonomous Scenario Engine")
    parser.add_argument("--repo-root", default=".", help="Repository root")
    parser.add_argument(
        "--phase-dir",
        default="Docs/Persian/QA/report/Phase-06-Scenario-Engine",
        help="Phase-06 report directory",
    )
    parser.add_argument(
        "--specs-dir",
        default="artifacts/engine/specs",
        help="Spec directory relative to phase-dir (or absolute path)",
    )
    parser.add_argument("--baseline-attempts", type=int, default=3, help="Baseline attempts per scenario")
    parser.add_argument("--seed", type=int, default=6060, help="Deterministic seed")
    parser.add_argument("--execution-id", default="", help="Optional execution_id override")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    repo_root = Path(args.repo_root).resolve()
    phase_dir = (repo_root / args.phase_dir).resolve()
    paths = _prepare_dirs(phase_dir)
    _write_digikala_fixture(paths)

    specs_dir = Path(args.specs_dir)
    if not specs_dir.is_absolute():
        specs_dir = phase_dir / specs_dir
    specs = load_specs(specs_dir.resolve())
    execution_id = args.execution_id.strip() or f"phase6-{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}"

    global_log = phase_dir / "artifacts/engine/runner.log"
    _write_text(global_log, "")
    _append_log(global_log, f"[start] execution_id={execution_id} seed={args.seed} scenario_count={len(specs)}")

    all_attempts: list[AttemptRecord] = []
    scenario_summaries: list[dict[str, Any]] = []
    retest_diffs: list[str] = []

    for spec in specs:
        _append_log(global_log, f"[scenario_start] {spec.scenario_id} module={spec.module}")
        scenario_attempts: list[AttemptRecord] = []
        known_fail_signatures: list[str] = []

        for baseline_idx in range(1, int(args.baseline_attempts) + 1):
            ctx = _build_context(
                spec=spec,
                phase_dir=phase_dir,
                paths=paths,
                execution_id=execution_id,
                attempt_kind="baseline",
                attempt_index=baseline_idx,
                seed=args.seed,
            )
            baseline_record = _run_single_attempt(spec=spec, context=ctx, paths=paths)
            scenario_attempts.append(baseline_record)
            all_attempts.append(baseline_record)

            if baseline_record.passed:
                continue

            known_fail_signatures.append(baseline_record.triage.failure_signature)
            last_record = baseline_record
            for retest_idx in range(1, int(spec.retry.max_retries) + 1):
                retest_ctx = _build_context(
                    spec=spec,
                    phase_dir=phase_dir,
                    paths=paths,
                    execution_id=execution_id,
                    attempt_kind="retest",
                    attempt_index=retest_idx,
                    seed=args.seed,
                )
                retest_record = _run_single_attempt(spec=spec, context=retest_ctx, paths=paths)
                scenario_attempts.append(retest_record)
                all_attempts.append(retest_record)
                diff_path = _write_retest_diff(paths=paths, left=last_record, right=retest_record)
                retest_diffs.append(str(diff_path.as_posix()))
                last_record = retest_record
                if retest_record.passed:
                    break
                repeated = retest_record.triage.failure_signature in known_fail_signatures
                known_fail_signatures.append(retest_record.triage.failure_signature)
                if repeated and spec.retry.stop_on_repeated_failure:
                    _append_log(
                        global_log,
                        f"[retest_stop] {spec.scenario_id} repeated_failure_signature={retest_record.triage.failure_signature}",
                    )
                    break

        summary = _scenario_summary(spec=spec, attempts=scenario_attempts)
        scenario_summaries.append(summary)
        _write_json(paths["scenarios"] / spec.scenario_id / "scenario_summary.json", summary)
        _append_log(
            global_log,
            f"[scenario_done] {spec.scenario_id} final_status={summary['final_status']} baseline_pass={summary['baseline_pass']} baseline_fail={summary['baseline_fail']}",
        )

    failure_distribution: dict[str, int] = {}
    for item in all_attempts:
        if item.passed:
            continue
        code = item.triage.triage_code
        failure_distribution[code] = failure_distribution.get(code, 0) + 1

    score = _compute_stability_score(scenario_summaries, all_attempts)
    execution_summary = {
        "execution_id": execution_id,
        "generated_at": _now_iso(),
        "seed": args.seed,
        "baseline_attempts": int(args.baseline_attempts),
        "scenario_count": len(specs),
        "scenario_summaries": scenario_summaries,
        "attempt_count": len(all_attempts),
        "failure_distribution": failure_distribution,
        "stability_score": score,
        "all_attempts": [item.as_dict() for item in all_attempts],
        "retest_diff_files": retest_diffs,
    }
    _write_json(paths["dashboards"] / "phase06_execution_summary.json", execution_summary)
    _write_json(paths["retest_runs"] / "phase06_retest_index.json", {"diff_files": retest_diffs, "count": len(retest_diffs)})
    _append_log(global_log, f"[done] attempt_count={len(all_attempts)} score={score['stability_score_100']}")
    print(json.dumps(execution_summary, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

