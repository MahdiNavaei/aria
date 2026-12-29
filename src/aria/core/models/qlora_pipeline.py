"""QLoRA continual training pipeline primitives."""

from __future__ import annotations

import json
import os
import shlex
import subprocess
import sys
import uuid
import math
from datetime import UTC, datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field

from aria.core.models.deployer import DeploymentStrategy, ModelDeployer
from aria.core.models.hot_swap import ModelSlot
from aria.core.models.qlora_background import QLoRABackgroundPolicy
from aria.core.models.qlora_hygiene import QLoRADataHygiene
from aria.core.models.registry import ModelRegistry
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class QLoRARole(str, Enum):
    """Logical adapter roles for continual fine-tuning."""

    BRAIN = "brain"
    BRAIN_PERSIAN = "brain_persian"
    REASONING = "reasoning"
    CODER = "coder"
    VISION = "vision"


class QLoRATrainingBackend(str, Enum):
    """Supported QLoRA/SFT training engines."""

    TRL = "trl"
    UNSLOTH = "unsloth"
    AXOLOTL = "axolotl"


class QLoRAThresholds(BaseModel):
    """Release thresholds used by evaluation gate."""

    overall_min: float = 0.72
    coding_min: float = 0.70
    english_min: float = 0.75
    persian_min: float = 0.75
    lesson_avoidance_min: float = 0.70


class QLoRATrainingSettings(BaseModel):
    """Training chunk settings for low-impact background execution."""

    target_steps_per_run: int = 300
    chunk_max_steps: int = 16
    backend: QLoRATrainingBackend = QLoRATrainingBackend.TRL
    unsloth_script: str = "scripts/llm/train_unsloth_sft.py"
    axolotl_wrapper_script: str = "scripts/llm/train_axolotl_recipe.py"
    axolotl_recipe_dir: str = "data/qlora/recipes"
    auto_materialize_learning_dataset: bool = True


class QLoRARun(BaseModel):
    """One QLoRA run lifecycle record."""

    run_id: str
    role: QLoRARole
    base_model: str
    adapter_name: str
    dataset_paths: list[str] = Field(default_factory=list)
    training_backend: QLoRATrainingBackend | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    status: str = "planned"  # planned|running|trained|evaluated|promoted|failed
    priority: int = 100
    attempts: int = 0
    next_retry_at: datetime | None = None
    training_metrics: dict[str, Any] = Field(default_factory=dict)
    eval_result: dict[str, Any] = Field(default_factory=dict)
    promoted_model_id: str | None = None
    last_error: str | None = None


class QLoRAEvalResult(BaseModel):
    """Evaluation outcome for one candidate run."""

    run_id: str
    passed: bool
    overall: float
    coding: float
    english: float
    persian: float
    lesson_avoidance: float | None = None
    lesson_avoidance_status: str = "not_applicable"
    reason: str


class QLoRAPipeline:
    """Manage plan/eval/promote flow for QLoRA adapters."""

    ROLE_TO_SLOT = {
        QLoRARole.BRAIN: ModelSlot.PLANNER,
        QLoRARole.BRAIN_PERSIAN: ModelSlot.PLANNER,
        QLoRARole.REASONING: ModelSlot.REASONING,
        QLoRARole.CODER: ModelSlot.EVALUATOR,
        QLoRARole.VISION: ModelSlot.VISION,
    }

    def __init__(
        self,
        *,
        runs_path: str = "data/qlora/runs.json",
        config_path: str = "config/qlora.yaml",
        registry: ModelRegistry | None = None,
        deployer: ModelDeployer | None = None,
        hygiene: QLoRADataHygiene | None = None,
    ) -> None:
        self._runs_path = Path(runs_path)
        self._runs_path.parent.mkdir(parents=True, exist_ok=True)
        self._registry = registry or ModelRegistry()
        self._deployer = deployer or ModelDeployer()
        self._hygiene = hygiene or QLoRADataHygiene()
        self._thresholds = self._load_thresholds(Path(config_path))
        self._training = self._load_training_settings(Path(config_path))
        self._background_policy = self._load_background_policy(Path(config_path))
        self._runs = self._load_runs()

    @property
    def background_policy(self) -> QLoRABackgroundPolicy:
        """Return configured background execution policy."""
        return self._background_policy.model_copy(deep=True)

    @property
    def training_settings(self) -> QLoRATrainingSettings:
        """Return configured training settings."""
        return self._training.model_copy(deep=True)

    def create_run(
        self,
        *,
        role: QLoRARole,
        base_model: str,
        adapter_name: str,
        dataset_paths: list[str],
        training_backend: QLoRATrainingBackend | None = None,
        priority: int = 100,
        user_id: str = "default",
        personalization_signal: dict[str, Any] | None = None,
    ) -> QLoRARun:
        """Create and persist a new planned run."""
        run_id = self._generate_run_id()
        chosen_backend = training_backend or self._training.backend
        model_version = self._hygiene.next_model_version(user_id)
        if personalization_signal is not None:
            hygiene_result = self._hygiene.sanitize_signal(personalization_signal)
            if not hygiene_result.trainable:
                msg = (
                    "Personalization signal blocked by data hygiene policy: "
                    + ",".join(hygiene_result.reasons or ["unknown"])
                )
                raise ValueError(msg)
        run = QLoRARun(
            run_id=run_id,
            role=role,
            base_model=base_model,
            adapter_name=adapter_name,
            dataset_paths=dataset_paths,
            training_backend=chosen_backend,
            priority=max(1, int(priority)),
            training_metrics={
                "target_steps": self._training.target_steps_per_run,
                "completed_steps": 0,
                "chunk_max_steps": self._training.chunk_max_steps,
                "training_backend": chosen_backend.value,
                "user_id": str(user_id or "default"),
                "model_version": model_version,
            },
        )
        self._runs[run_id] = run
        self._save_runs()
        return run.model_copy(deep=True)

    def set_run_datasets(self, run_id: str, dataset_paths: list[str]) -> QLoRARun:
        """Replace dataset paths for a run and persist."""
        run = self._require_run(run_id)
        run.dataset_paths = [str(item).strip() for item in dataset_paths if str(item).strip()]
        self._runs[run_id] = run
        self._save_runs()
        return run.model_copy(deep=True)

    def set_training_backend(
        self,
        run_id: str,
        backend: QLoRATrainingBackend,
    ) -> QLoRARun:
        """Set backend for one run."""
        run = self._require_run(run_id)
        run.training_backend = backend
        run.training_metrics["training_backend"] = backend.value
        self._runs[run_id] = run
        self._save_runs()
        return run.model_copy(deep=True)

    def mark_trained(self, run_id: str, metrics: dict[str, Any] | None = None) -> QLoRARun:
        """Mark a run as trained and attach optional training metrics."""
        run = self._require_run(run_id)
        run.status = "trained"
        if metrics:
            run.training_metrics = metrics
        self._runs[run_id] = run
        self._save_runs()
        return run.model_copy(deep=True)

    def mark_training_chunk_complete(
        self,
        run_id: str,
        *,
        chunk_steps: int,
        duration_sec: int,
    ) -> QLoRARun:
        """Update progress after one successful micro-training chunk."""
        run = self._require_run(run_id)
        completed = int(run.training_metrics.get("completed_steps", 0))
        target = int(run.training_metrics.get("target_steps", self._training.target_steps_per_run))
        new_completed = completed + max(1, int(chunk_steps))
        run.training_metrics["completed_steps"] = new_completed
        run.training_metrics["last_chunk_duration_sec"] = int(duration_sec)
        run.training_metrics["last_chunk_finished_at"] = datetime.now(UTC).isoformat()
        if new_completed >= target:
            run.status = "trained"
        else:
            run.status = "planned"
            pause_sec = max(30, int(self._background_policy.min_pause_between_runs_seconds))
            run.next_retry_at = datetime.now(UTC) + timedelta(seconds=pause_sec)
        self._runs[run_id] = run
        self._save_runs()
        return run.model_copy(deep=True)

    def mark_running(self, run_id: str, *, command: str, pid: int | None = None) -> QLoRARun:
        """Mark run as running and store command metadata."""
        run = self._require_run(run_id)
        run.status = "running"
        run.attempts += 1
        run.last_error = None
        run.training_metrics["command"] = command
        if pid is not None:
            run.training_metrics["pid"] = pid
        run.training_metrics["started_at"] = datetime.now(UTC).isoformat()
        self._runs[run_id] = run
        self._save_runs()
        return run.model_copy(deep=True)

    def mark_training_failed(self, run_id: str, *, error: str) -> QLoRARun:
        """Mark run as failed and schedule retry window."""
        run = self._require_run(run_id)
        run.status = "failed"
        run.last_error = error.strip()[:500]
        retry_seconds = max(30, int(self._background_policy.retry_backoff_seconds))
        run.next_retry_at = datetime.now(UTC) + timedelta(seconds=retry_seconds)
        run.training_metrics["failed_at"] = datetime.now(UTC).isoformat()
        self._runs[run_id] = run
        self._save_runs()
        return run.model_copy(deep=True)

    def mark_training_paused(
        self,
        run_id: str,
        *,
        reason: str,
        cooldown_seconds: int | None = None,
    ) -> QLoRARun:
        """Pause run after runtime pressure and schedule a safe retry."""
        run = self._require_run(run_id)
        run.status = "planned"
        run.last_error = reason.strip()[:500]
        pause_seconds = max(
            60,
            int(
                cooldown_seconds
                if cooldown_seconds is not None
                else self._background_policy.cooldown_after_pressure_seconds
            ),
        )
        run.next_retry_at = datetime.now(UTC) + timedelta(seconds=pause_seconds)
        run.training_metrics["paused_at"] = datetime.now(UTC).isoformat()
        run.training_metrics["pause_reason"] = reason.strip()[:200]
        self._runs[run_id] = run
        self._save_runs()
        return run.model_copy(deep=True)

    def requeue(self, run_id: str) -> QLoRARun:
        """Move failed/planned run back to planned queue."""
        run = self._require_run(run_id)
        run.status = "planned"
        run.next_retry_at = None
        self._runs[run_id] = run
        self._save_runs()
        return run.model_copy(deep=True)

    def build_training_command(
        self,
        run_id: str,
        *,
        output_dir: str = "data/qlora/artifacts",
        low_impact: bool = True,
        max_steps_override: int | None = None,
    ) -> str:
        """Build reproducible TRL+PEFT training command for one run."""
        _, command = self.prepare_training_execution(
            run_id,
            output_dir=output_dir,
            low_impact=low_impact,
            max_steps_override=max_steps_override,
        )
        return command

    def build_training_args(
        self,
        run_id: str,
        *,
        output_dir: str = "data/qlora/artifacts",
        low_impact: bool = True,
        max_steps_override: int | None = None,
    ) -> list[str]:
        """Build argv form of training command for shell-safe execution."""
        args, _ = self.prepare_training_execution(
            run_id,
            output_dir=output_dir,
            low_impact=low_impact,
            max_steps_override=max_steps_override,
        )
        return args

    def prepare_training_execution(
        self,
        run_id: str,
        *,
        output_dir: str = "data/qlora/artifacts",
        low_impact: bool = True,
        max_steps_override: int | None = None,
    ) -> tuple[list[str], str]:
        """Prepare argv + command string and persist execution metadata."""
        run = self._require_run(run_id)
        dataset_paths = self._normalize_dataset_paths(run)
        datasets = ",".join(dataset_paths)
        target_dir = Path(output_dir) / run.adapter_name / run_id
        resume = target_dir.exists()
        target_dir.mkdir(parents=True, exist_ok=True)
        batch_size = 1 if low_impact else 2
        grad_acc = 16 if low_impact else 8
        max_steps = max_steps_override or int(
            run.training_metrics.get("chunk_max_steps", self._training.chunk_max_steps)
        )
        python_executable = sys.executable or "python"
        backend = self._resolve_training_backend(run)
        args: list[str]
        if backend == QLoRATrainingBackend.TRL:
            args = self._build_trl_training_args(
                run=run,
                datasets=datasets,
                target_dir=target_dir,
                batch_size=batch_size,
                grad_acc=grad_acc,
                max_steps=max_steps,
                resume=resume,
                python_executable=python_executable,
            )
        elif backend == QLoRATrainingBackend.UNSLOTH:
            args = self._build_unsloth_training_args(
                run=run,
                datasets=datasets,
                target_dir=target_dir,
                batch_size=batch_size,
                grad_acc=grad_acc,
                max_steps=max_steps,
                resume=resume,
                python_executable=python_executable,
            )
        else:
            args = self._build_axolotl_training_args(
                run=run,
                datasets=dataset_paths,
                target_dir=target_dir,
                batch_size=batch_size,
                grad_acc=grad_acc,
                max_steps=max_steps,
                python_executable=python_executable,
            )
        command = subprocess.list2cmdline(args) if os.name == "nt" else shlex.join(args)
        run.training_metrics["recommended_command"] = command
        run.training_metrics["python_executable"] = python_executable
        run.training_metrics["mode"] = "low_impact" if low_impact else "normal"
        run.training_metrics["resume"] = resume
        run.training_metrics["training_backend"] = backend.value
        run.training_metrics["dataset_count"] = len(dataset_paths)
        run.training_metrics["datasets"] = dataset_paths
        self._runs[run_id] = run
        self._save_runs()
        return args, command

    def evaluate(self, run_id: str, benchmark_path: str) -> QLoRAEvalResult:
        """Evaluate one run against benchmark gates."""
        run = self._require_run(run_id)
        benchmark_file = Path(benchmark_path)
        try:
            benchmark = json.loads(benchmark_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            msg = f"Invalid benchmark file '{benchmark_path}': {exc}"
            raise ValueError(msg) from exc
        if not isinstance(benchmark, dict):
            msg = "Benchmark payload must be a JSON object"
            raise ValueError(msg)

        results = benchmark.get("results", [])
        if not isinstance(results, list) or not results:
            msg = "Benchmark file has no results"
            raise ValueError(msg)
        candidate_rows = [row for row in results if isinstance(row, dict)]
        if not candidate_rows:
            msg = "Benchmark file has no valid result objects"
            raise ValueError(msg)

        candidate = self._find_candidate_result(candidate_rows, run)
        coding = self._extract_score(candidate, "coding", default=0.0)
        english = self._extract_score(candidate, "english", default=0.0)
        persian = self._extract_score(candidate, "persian", default=0.0)
        overall = self._extract_score(candidate, "overall_score", default=0.0)
        lesson_avoidance, lesson_avoidance_status = self._extract_optional_score(
            candidate,
            "lesson_avoidance",
        )

        self._validate_score_range("coding", coding)
        self._validate_score_range("english", english)
        self._validate_score_range("persian", persian)
        self._validate_score_range("overall_score", overall)
        if lesson_avoidance is not None:
            self._validate_score_range("lesson_avoidance", lesson_avoidance)

        passed, reason = self._role_gate(
            run.role,
            overall=overall,
            coding=coding,
            english=english,
            persian=persian,
            lesson_avoidance=lesson_avoidance,
        )
        user_id = str(run.training_metrics.get("user_id") or "default")
        baseline_override = run.training_metrics.get("frozen_eval_baseline")
        max_regression = float(run.training_metrics.get("frozen_eval_max_regression", 0.03) or 0.03)
        baseline_score: float | None
        try:
            baseline_score = (
                float(baseline_override)
                if baseline_override is not None
                else None
            )
        except (TypeError, ValueError):
            baseline_score = None
        drift_ok, drift_reason = self._hygiene.passes_frozen_eval_gate(
            user_id=user_id,
            candidate_score=overall,
            max_regression=max_regression,
            baseline_score=baseline_score,
        )
        if not drift_ok:
            passed = False
            reason = drift_reason
        result = QLoRAEvalResult(
            run_id=run_id,
            passed=passed,
            overall=overall,
            coding=coding,
            english=english,
            persian=persian,
            lesson_avoidance=lesson_avoidance,
            lesson_avoidance_status=lesson_avoidance_status,
            reason=reason,
        )
        run.status = "evaluated"
        run.eval_result = result.model_dump(mode="json")
        run.training_metrics["frozen_eval_gate_reason"] = drift_reason
        self._runs[run_id] = run
        self._save_runs()
        return result

    def promote(
        self,
        run_id: str,
        *,
        provider: str = "vllm",
        strategy: DeploymentStrategy = DeploymentStrategy.BLUE_GREEN,
        memory_gb: float | None = None,
    ) -> dict[str, Any]:
        """Promote a passed run into registry and deploy slot."""
        run = self._require_run(run_id)
        eval_result = QLoRAEvalResult.model_validate(run.eval_result or {})
        if not eval_result.passed:
            msg = f"Cannot promote failed run: {eval_result.reason}"
            raise ValueError(msg)

        model_id = f"{run.adapter_name}:{run_id}"
        tags = {
            "role": run.role.value,
            "base_model": run.base_model,
            "run_id": run_id,
            "kind": "qlora_adapter",
        }
        self._registry.register(
            model_id=model_id,
            version=run_id,
            provider=provider,
            memory_gb=memory_gb,
            tags=tags,
        )
        slot = self.ROLE_TO_SLOT[run.role]
        deployment = self._deployer.deploy(slot, model_id, strategy=strategy)

        run.promoted_model_id = model_id
        run.status = "promoted"
        self._runs[run_id] = run
        self._save_runs()
        return {
            "run_id": run_id,
            "model_id": model_id,
            "slot": slot.value,
            "deployment_id": deployment.deployment_id,
            "strategy": strategy.value,
        }

    def list_runs(self) -> list[QLoRARun]:
        """Return all runs sorted by creation time."""
        return sorted(
            [item.model_copy(deep=True) for item in self._runs.values()],
            key=lambda item: item.created_at,
        )

    def get_run(self, run_id: str) -> QLoRARun:
        """Return one run by id."""
        return self._require_run(run_id).model_copy(deep=True)

    def next_pending_run(self) -> QLoRARun | None:
        """Return next eligible pending run according to priority and retry window."""
        now = datetime.now(UTC)
        candidates = []
        for run in self._runs.values():
            if run.status not in {"planned", "failed"}:
                continue
            if run.next_retry_at and run.next_retry_at > now:
                continue
            candidates.append(run)
        if not candidates:
            return None
        selected = sorted(
            candidates,
            key=lambda item: (item.priority, item.created_at),
        )[0]
        return selected.model_copy(deep=True)

    def _find_candidate_result(self, rows: list[dict[str, Any]], run: QLoRARun) -> dict[str, Any]:
        allowed_model_names = {
            run.base_model.strip(),
            run.adapter_name.strip(),
            f"{run.adapter_name}:{run.run_id}",
        }
        for row in rows:
            model_name = str(row.get("model", "")).strip()
            adapter_name = str(row.get("adapter_name") or row.get("adapter") or "").strip()
            if model_name in allowed_model_names or adapter_name in allowed_model_names:
                return row
        available = sorted(
            {
                str(row.get("model", "")).strip()
                for row in rows
                if str(row.get("model", "")).strip()
            },
        )
        available_text = ", ".join(available) if available else "none"
        msg = (
            "Benchmark result for the current run is missing. "
            f"Expected model '{run.base_model}' (adapter '{run.adapter_name}'). "
            f"Available models: {available_text}."
        )
        raise ValueError(msg)

    @staticmethod
    def _to_float(value: Any, *, default: float) -> float:
        """Best-effort numeric parsing for benchmark values."""
        try:
            return float(value)
        except (TypeError, ValueError):
            return default

    @classmethod
    def _extract_score(cls, row: dict[str, Any], key: str, *, default: float) -> float:
        """Read score from either nested dict or plain numeric payload."""
        payload = row.get(key)
        if isinstance(payload, dict):
            return cls._to_float(payload.get("score"), default=default)
        return cls._to_float(payload, default=default)

    @classmethod
    def _extract_optional_score(
        cls,
        row: dict[str, Any],
        key: str,
    ) -> tuple[float | None, str]:
        """Read optional score; supports explicit not_applicable payloads."""
        payload = row.get(key)
        if payload is None:
            return None, "not_applicable"
        if isinstance(payload, str):
            if payload.strip().lower() in {"n/a", "na", "none", "not_applicable"}:
                return None, "not_applicable"
            return cls._to_float(payload, default=0.0), "applied"
        if isinstance(payload, dict):
            status = str(payload.get("status") or "").strip().lower()
            if status in {"not_applicable", "n/a", "na"}:
                return None, "not_applicable"
            score_value = payload.get("score")
            if score_value is None:
                return None, "not_applicable"
            return cls._to_float(score_value, default=0.0), "applied"
        try:
            return float(payload), "applied"
        except (TypeError, ValueError):
            return None, "not_applicable"

    @staticmethod
    def _validate_score_range(name: str, value: float) -> None:
        if not math.isfinite(value):
            msg = f"Benchmark score '{name}' is not finite: {value}"
            raise ValueError(msg)
        if not 0.0 <= value <= 1.0:
            msg = f"Benchmark score '{name}' out of range [0,1]: {value}"
            raise ValueError(msg)

    def _role_gate(
        self,
        role: QLoRARole,
        *,
        overall: float,
        coding: float,
        english: float,
        persian: float,
        lesson_avoidance: float | None,
    ) -> tuple[bool, str]:
        th = self._thresholds
        checks: list[tuple[bool, str]] = [(overall >= th.overall_min, f"overall<{th.overall_min}")]
        # This gate is role-agnostic: if we can't avoid repeating known failures, promotion is unsafe.
        if lesson_avoidance is not None:
            checks.append(
                (
                    lesson_avoidance >= th.lesson_avoidance_min,
                    f"lesson_avoidance<{th.lesson_avoidance_min}",
                ),
            )
        if role == QLoRARole.CODER:
            checks.append((coding >= th.coding_min, f"coding<{th.coding_min}"))
        elif role in {QLoRARole.BRAIN, QLoRARole.REASONING}:
            checks.append((english >= th.english_min, f"english<{th.english_min}"))
            checks.append((persian >= th.persian_min, f"persian<{th.persian_min}"))
        elif role == QLoRARole.BRAIN_PERSIAN:
            checks.append((persian >= th.persian_min, f"persian<{th.persian_min}"))
        elif role == QLoRARole.VISION:
            checks.append(
                (overall >= (th.overall_min - 0.05), f"vision_overall<{th.overall_min - 0.05:.2f}")
            )

        failed = [label for ok, label in checks if not ok]
        if failed:
            return False, ",".join(failed)
        return True, "all_gates_passed"

    def _require_run(self, run_id: str) -> QLoRARun:
        run = self._runs.get(run_id)
        if run is None:
            msg = f"Unknown run_id: {run_id}"
            raise ValueError(msg)
        return run

    def _generate_run_id(self) -> str:
        """Generate collision-safe run id for high-frequency queue inserts."""
        for _ in range(8):
            candidate = datetime.now(UTC).strftime("qlora-%Y%m%d-%H%M%S-%f")
            if candidate not in self._runs:
                return candidate
        while True:
            candidate = f"qlora-{uuid.uuid4().hex[:16]}"
            if candidate not in self._runs:
                return candidate

    def _load_runs(self) -> dict[str, QLoRARun]:
        if not self._runs_path.exists():
            return {}
        try:
            payload = json.loads(self._runs_path.read_text(encoding="utf-8"))
            if not isinstance(payload, list):
                return {}
            return {
                item["run_id"]: QLoRARun.model_validate(item)
                for item in payload
                if isinstance(item, dict)
            }
        except Exception as exc:  # noqa: BLE001
            logger.warning("Failed to load qlora runs", error=str(exc))
            return {}

    def _save_runs(self) -> None:
        payload = [item.model_dump(mode="json") for item in self._runs.values()]
        self._runs_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    @staticmethod
    def _load_thresholds(path: Path) -> QLoRAThresholds:
        if not path.exists():
            return QLoRAThresholds()
        try:
            payload = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
            section = payload.get("qlora", {}).get("gates", {})
            return QLoRAThresholds.model_validate(section)
        except Exception:  # noqa: BLE001
            return QLoRAThresholds()

    @staticmethod
    def _load_background_policy(path: Path) -> QLoRABackgroundPolicy:
        if not path.exists():
            return QLoRABackgroundPolicy()
        try:
            payload = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
            section = payload.get("qlora", {}).get("background", {})
            return QLoRABackgroundPolicy.model_validate(section)
        except Exception:  # noqa: BLE001
            return QLoRABackgroundPolicy()

    @staticmethod
    def _load_training_settings(path: Path) -> QLoRATrainingSettings:
        if not path.exists():
            return QLoRATrainingSettings()
        try:
            payload = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
            section = payload.get("qlora", {}).get("training", {})
            return QLoRATrainingSettings.model_validate(section)
        except Exception:  # noqa: BLE001
            return QLoRATrainingSettings()

    def _resolve_training_backend(self, run: QLoRARun) -> QLoRATrainingBackend:
        if isinstance(run.training_backend, QLoRATrainingBackend):
            return run.training_backend
        raw = str(run.training_metrics.get("training_backend") or "").strip().lower()
        if raw:
            try:
                return QLoRATrainingBackend(raw)
            except ValueError:
                logger.warning("Unknown run backend; falling back to config default", backend=raw)
        return self._training.backend

    @staticmethod
    def _normalize_dataset_paths(run: QLoRARun) -> list[str]:
        cleaned = [str(path).strip() for path in (run.dataset_paths or []) if str(path).strip()]
        if cleaned:
            return cleaned
        return ["data/llm/feedback/default.jsonl"]

    @staticmethod
    def _build_trl_training_args(
        *,
        run: QLoRARun,
        datasets: str,
        target_dir: Path,
        batch_size: int,
        grad_acc: int,
        max_steps: int,
        resume: bool,
        python_executable: str,
    ) -> list[str]:
        args = [
            python_executable,
            "-m",
            "trl.scripts.sft",
            "--model_name_or_path",
            run.base_model,
            "--dataset_name",
            datasets,
            "--load_in_4bit",
            "true",
            "--use_peft",
            "true",
            "--lora_r",
            "32",
            "--lora_alpha",
            "64",
            "--lora_dropout",
            "0.05",
            "--gradient_checkpointing",
            "true",
            "--optim",
            "paged_adamw_8bit",
            "--max_seq_length",
            "1024",
            "--per_device_train_batch_size",
            str(batch_size),
            "--gradient_accumulation_steps",
            str(grad_acc),
            "--learning_rate",
            "2e-4",
            "--num_train_epochs",
            "2",
            "--max_steps",
            str(max(1, int(max_steps))),
            "--save_strategy",
            "steps",
            "--save_steps",
            str(max(1, int(max_steps))),
            "--output_dir",
            str(target_dir),
        ]
        if resume:
            args.extend(["--resume_from_checkpoint", "true"])
        return args

    def _build_unsloth_training_args(
        self,
        *,
        run: QLoRARun,
        datasets: str,
        target_dir: Path,
        batch_size: int,
        grad_acc: int,
        max_steps: int,
        resume: bool,
        python_executable: str,
    ) -> list[str]:
        script_path = Path(self._training.unsloth_script)
        args = [
            python_executable,
            str(script_path),
            "--model-name",
            run.base_model,
            "--dataset",
            datasets,
            "--output-dir",
            str(target_dir),
            "--max-steps",
            str(max(1, int(max_steps))),
            "--batch-size",
            str(max(1, int(batch_size))),
            "--gradient-accumulation-steps",
            str(max(1, int(grad_acc))),
        ]
        if resume:
            args.append("--resume")
        return args

    def _build_axolotl_training_args(
        self,
        *,
        run: QLoRARun,
        datasets: list[str],
        target_dir: Path,
        batch_size: int,
        grad_acc: int,
        max_steps: int,
        python_executable: str,
    ) -> list[str]:
        recipe_path = self._write_axolotl_recipe(
            run=run,
            datasets=datasets,
            target_dir=target_dir,
            batch_size=batch_size,
            grad_acc=grad_acc,
            max_steps=max_steps,
        )
        script_path = Path(self._training.axolotl_wrapper_script)
        return [
            python_executable,
            str(script_path),
            "--recipe",
            str(recipe_path),
            "--run-id",
            run.run_id,
        ]

    def _write_axolotl_recipe(
        self,
        *,
        run: QLoRARun,
        datasets: list[str],
        target_dir: Path,
        batch_size: int,
        grad_acc: int,
        max_steps: int,
    ) -> Path:
        recipe_dir = Path(self._training.axolotl_recipe_dir)
        recipe_dir.mkdir(parents=True, exist_ok=True)
        recipe_path = recipe_dir / f"{run.run_id}.yml"
        dataset_entries = [{"path": str(path), "type": "completion"} for path in datasets]
        payload = {
            "base_model": run.base_model,
            "model_type": "AutoModelForCausalLM",
            "tokenizer_type": "AutoTokenizer",
            "datasets": dataset_entries,
            "adapter": "qlora",
            "load_in_4bit": True,
            "lora_r": 32,
            "lora_alpha": 64,
            "lora_dropout": 0.05,
            "micro_batch_size": max(1, int(batch_size)),
            "gradient_accumulation_steps": max(1, int(grad_acc)),
            "max_steps": max(1, int(max_steps)),
            "sequence_len": 1024,
            "output_dir": str(target_dir),
            "run_name": run.run_id,
        }
        recipe_path.write_text(yaml.safe_dump(payload, sort_keys=False), encoding="utf-8")
        return recipe_path
