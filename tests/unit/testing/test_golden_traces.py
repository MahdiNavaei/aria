from __future__ import annotations

import json

import pytest
from click.testing import CliRunner

import aria.testing.golden.cli as golden_cli
from aria.core.artifacts.schemas.trace import (
    ExecutionTrace,
    StepInput,
    StepOutcome,
    StepOutput,
    StepRecord,
)
from aria.core.artifacts.schemas.trace_store import TraceStore
from aria.testing.golden.report import RegressionReport, TraceResult
from aria.testing.golden.repository import GoldenTraceRepository
from aria.testing.golden.runner import GoldenTraceRunner
from aria.testing.golden.trace import ExpectedOutcome, GoldenTrace, OutcomeType, TraceStep


def _sample_trace(trace_id: str = "trace_1", teacher_approved: bool = True) -> GoldenTrace:
    return GoldenTrace(
        id=trace_id,
        version="1.0.0",
        min_compatible_version="1.0.0",
        domain="job_apply",
        description="sample trace",
        teacher_approved=teacher_approved,
        steps=[
            TraceStep(
                step_index=0,
                capability="web.navigate",
                parameters={"url": "https://example.com"},
            ),
        ],
        expected_outcomes=[
            ExpectedOutcome(
                outcome_type=OutcomeType.TASK_COMPLETED,
                description="task completed",
                verification_key="expected.status",
                expected_value="completed",
                exact_match=True,
            ),
        ],
    )


def test_trace_yaml_roundtrip(tmp_path) -> None:
    trace = _sample_trace()
    path = tmp_path / "trace.yaml"

    trace.to_yaml(path)
    loaded = GoldenTrace.from_yaml(path)

    assert loaded.id == trace.id
    assert loaded.version == trace.version
    assert loaded.expected_outcomes[0].expected_value == "completed"


def test_repository_load_and_filters(tmp_path) -> None:
    path = tmp_path / "golden_traces"
    trace_a = _sample_trace(trace_id="a", teacher_approved=True)
    trace_b = _sample_trace(trace_id="b", teacher_approved=False)
    trace_b.domain = "desktop"
    trace_b.tags = ["desktop"]

    trace_a.to_yaml(path / "job_apply" / "a.yaml")
    trace_b.to_yaml(path / "desktop" / "b.yaml")

    repo = GoldenTraceRepository(base_path=path)
    assert repo.load_all() == 2
    assert repo.get("a") is not None
    assert len(repo.filter_by_domain("desktop")) == 1
    assert len(repo.filter_teacher_approved()) == 1
    assert len(repo.filter_by_tags(["desktop"])) == 1
    assert len(repo.get_compatible("1.0.0")) == 2


def test_repository_promote_from_execution(tmp_path) -> None:
    store = TraceStore(base_path=str(tmp_path / "traces"))
    trace = ExecutionTrace(
        task_id="task_1",
        goal="apply for role",
        domain="job_apply",
        session_id="session_1",
        user_id="user_1",
    )
    trace.add_step(
        StepRecord(
            input=StepInput(capability="web.navigate", parameters={"url": "https://example.com"}),
            output=StepOutput(outcome=StepOutcome.SUCCESS),
        ),
    )
    trace.complete(StepOutcome.SUCCESS)
    store.save(trace)

    repo = GoldenTraceRepository(base_path=tmp_path / "golden")
    promoted = repo.promote_from_execution(
        trace.trace_id,
        version="1.1.0",
        teacher_feedback_id="feedback_1",
        trace_store=store,
    )

    assert promoted is not None
    assert promoted.source_trace_id == trace.trace_id
    assert promoted.teacher_approved is True
    assert (tmp_path / "golden" / "job_apply").exists()


class _ReplaySuccess:
    success = True
    match_rate = 1.0
    first_divergence = None


class _ReplayFailure:
    success = False
    match_rate = 0.4
    first_divergence = "step_2"


class _FakeReplayEngine:
    def __init__(self, result: object) -> None:
        self._result = result
        self.calls: list[str] = []

    async def replay(self, trace_id: str) -> object:
        self.calls.append(trace_id)
        return self._result


@pytest.mark.asyncio
async def test_runner_run_all_success(tmp_path) -> None:
    repo = GoldenTraceRepository(base_path=tmp_path / "golden")
    repo.add_trace(_sample_trace(trace_id="ok_1", teacher_approved=True))

    runner = GoldenTraceRunner(repository=repo, replay_engine=_FakeReplayEngine(_ReplaySuccess()))
    report = await runner.run_all()

    assert report.total_traces == 1
    assert report.passed == 1
    assert report.failed == 0
    assert report.has_regressions is False


@pytest.mark.asyncio
async def test_runner_detects_replay_regression(tmp_path) -> None:
    repo = GoldenTraceRepository(base_path=tmp_path / "golden")
    trace = _sample_trace(trace_id="fail_1", teacher_approved=True)
    trace.source_trace_id = "source_123"
    repo.add_trace(trace)

    replay = _FakeReplayEngine(_ReplayFailure())
    runner = GoldenTraceRunner(repository=repo, replay_engine=replay)
    result = await runner.run_trace("fail_1")

    assert replay.calls == ["source_123"]
    assert result.passed is False
    assert result.is_regression is True
    assert "Replay diverged" in (result.failure_reason or "")


def test_report_formats() -> None:
    report = RegressionReport(total_traces=2, passed=1, failed=1, duration_ms=123)
    report.regressions.append(
        TraceResult(
            trace_id="trace_bad",
            trace_version="1.0.0",
            domain="job_apply",
            passed=False,
            is_regression=True,
            failure_reason="Mismatch",
        ),
    )

    ci_payload = report.to_ci_format()
    markdown = report.to_markdown()

    assert ci_payload["summary"]["total"] == 2
    assert ci_payload["summary"]["regressions"] == 1
    assert "Golden Trace Regression Report" in markdown
    assert "trace_bad" in markdown


def test_cli_run_all_and_check_regressions(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    class _FakeRunner:
        async def run_all(
            self,
            version: str | None = None,
            *,
            teacher_approved_only: bool = True,
        ) -> RegressionReport:
            _ = version, teacher_approved_only
            return RegressionReport(total_traces=1, passed=1, failed=0, duration_ms=10)

        async def run_domain(
            self,
            domain: str,
            *,
            teacher_approved_only: bool = True,
        ) -> RegressionReport:
            _ = domain, teacher_approved_only
            return RegressionReport(total_traces=1, passed=1, failed=0, duration_ms=10)

    monkeypatch.setattr(golden_cli, "get_runner", lambda: _FakeRunner())

    report_md = tmp_path / "golden.md"
    report_json = tmp_path / "golden.json"
    runner = CliRunner()

    result = runner.invoke(
        golden_cli.cli,
        [
            "run-all",
            "--output",
            str(report_md),
            "--json-output",
            str(report_json),
            "--ci",
        ],
    )
    assert result.exit_code == 0
    assert report_md.exists()
    assert report_json.exists()

    check = runner.invoke(
        golden_cli.cli,
        [
            "check-regressions",
            "--input",
            str(report_json),
        ],
    )
    assert check.exit_code == 0


def test_cli_ci_fails_on_regression(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    class _FakeRunner:
        async def run_all(
            self,
            version: str | None = None,
            *,
            teacher_approved_only: bool = True,
        ) -> RegressionReport:
            _ = version, teacher_approved_only
            report = RegressionReport(total_traces=1, passed=0, failed=1, duration_ms=10)
            report.regressions.append(
                TraceResult(
                    trace_id="bad_1",
                    trace_version="1.0.0",
                    domain="job_apply",
                    passed=False,
                    is_regression=True,
                    failure_reason="Regression detected",
                ),
            )
            return report

        async def run_domain(
            self,
            domain: str,
            *,
            teacher_approved_only: bool = True,
        ) -> RegressionReport:
            _ = domain, teacher_approved_only
            return await self.run_all()

    monkeypatch.setattr(golden_cli, "get_runner", lambda: _FakeRunner())

    report_md = tmp_path / "golden.md"
    report_json = tmp_path / "golden.json"
    runner = CliRunner()
    result = runner.invoke(
        golden_cli.cli,
        [
            "run-all",
            "--output",
            str(report_md),
            "--json-output",
            str(report_json),
            "--ci",
        ],
    )
    assert result.exit_code == 1

    payload = json.loads(report_json.read_text(encoding="utf-8"))
    assert payload["summary"]["failed"] == 1
