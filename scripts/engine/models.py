from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


@dataclass(slots=True)
class RetryPolicy:
    max_retries: int = 2
    stop_on_repeated_failure: bool = True


@dataclass(slots=True)
class ScenarioSpec:
    scenario_id: str
    name: str
    description: str
    module: str
    preconditions: dict[str, Any]
    steps: list[dict[str, Any]]
    validators: dict[str, Any]
    timeouts: dict[str, Any]
    retry: RetryPolicy
    evidence: dict[str, Any]
    source_path: Path

    def as_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["source_path"] = str(self.source_path.as_posix())
        payload["retry"] = asdict(self.retry)
        return payload


@dataclass(slots=True)
class AttemptContext:
    scenario_id: str
    scenario_name: str
    attempt_kind: str
    attempt_index: int
    run_id: str
    correlation_id: str
    tenant_id: str
    phase_dir: Path
    attempt_dir: Path
    timeout_seconds: int
    execution_id: str
    step_id: str
    seed: int


@dataclass(slots=True)
class ScenarioExecution:
    artifact_files: list[Path] = field(default_factory=list)
    kafka_trace: list[dict[str, Any]] = field(default_factory=list)
    ws_trace: list[dict[str, Any]] = field(default_factory=list)
    db_snapshot: dict[str, Any] = field(default_factory=dict)
    runtime_output: dict[str, Any] = field(default_factory=dict)
    runtime_error: str = ""
    timed_out: bool = False


@dataclass(slots=True)
class ValidationResult:
    name: str
    passed: bool
    failures: list[str]
    details: dict[str, Any]

    def as_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "passed": self.passed,
            "failures": list(self.failures),
            "details": dict(self.details),
        }


@dataclass(slots=True)
class TriageResult:
    scenario_id: str
    attempt_kind: str
    attempt_index: int
    triage_code: str
    triage_reason: str
    failure_signature: str
    runtime_success: bool
    runtime_error: str
    validator_results: list[ValidationResult]

    def as_dict(self) -> dict[str, Any]:
        return {
            "scenario_id": self.scenario_id,
            "attempt_kind": self.attempt_kind,
            "attempt_index": self.attempt_index,
            "triage_code": self.triage_code,
            "triage_reason": self.triage_reason,
            "failure_signature": self.failure_signature,
            "runtime_success": self.runtime_success,
            "runtime_error": self.runtime_error,
            "validator_results": [item.as_dict() for item in self.validator_results],
        }


@dataclass(slots=True)
class AttemptRecord:
    scenario_id: str
    scenario_name: str
    attempt_kind: str
    attempt_index: int
    run_id: str
    correlation_id: str
    tenant_id: str
    start_iso: str
    end_iso: str
    duration_ms: float
    return_code: int
    runtime_success: bool
    timed_out: bool
    runtime_error: str
    validator_results: list[ValidationResult]
    triage: TriageResult
    attempt_dir: Path
    log_path: Path

    @property
    def passed(self) -> bool:
        return self.return_code == 0 and self.runtime_success and all(v.passed for v in self.validator_results)

    def as_dict(self) -> dict[str, Any]:
        return {
            "scenario_id": self.scenario_id,
            "scenario_name": self.scenario_name,
            "attempt_kind": self.attempt_kind,
            "attempt_index": self.attempt_index,
            "run_id": self.run_id,
            "correlation_id": self.correlation_id,
            "tenant_id": self.tenant_id,
            "start_iso": self.start_iso,
            "end_iso": self.end_iso,
            "duration_ms": self.duration_ms,
            "return_code": self.return_code,
            "runtime_success": self.runtime_success,
            "timed_out": self.timed_out,
            "runtime_error": self.runtime_error,
            "passed": self.passed,
            "validator_results": [item.as_dict() for item in self.validator_results],
            "triage": self.triage.as_dict(),
            "attempt_dir": str(self.attempt_dir.as_posix()),
            "log_path": str(self.log_path.as_posix()),
        }

