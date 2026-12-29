#!/usr/bin/env python3
"""Phase9 kill-switch drill runner."""

from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from typing import Any
from types import SimpleNamespace
from uuid import uuid4


from aria.api.main import app

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "phase10"))
from internal_test_auth import authenticated_local_client  # noqa: E402
from aria.core.config import get_feature_flag_manager
from aria.core.hand.executor import HandExecutor
from aria.core.learning_artifacts.models import ArtifactType
from aria.core.learning_artifacts.promotion import LearningPromotionService
from aria.core.schemas.execution import CapabilityCall, ExecutionContext
from aria.core.teacher_judge.counters import TeacherJudgeCounterRegistry
from aria.core.teacher_judge.learning import JudgeGatedLearningPipeline, RunIdentity
from aria.core.teacher_judge.pipeline import TeacherJudgeMiniPipeline
from aria.core.teacher_judge.policy_flags import PolicyPatchFlagRegistry


def _set_flag(name: str, enabled: bool) -> None:
    manager = get_feature_flag_manager()
    manager.set_flag(name, enabled=enabled, rollout_percent=100)


async def _hand_call(
    capability: str,
    parameters: dict[str, Any],
    *,
    force_allow_firewall: bool = False,
) -> dict[str, Any]:
    executor = HandExecutor()
    if force_allow_firewall:
        class _AllowFirewall:
            def evaluate(self, **_kwargs):  # noqa: ANN003
                policy = SimpleNamespace(
                    decision=SimpleNamespace(value="allow"),
                    reason_code="allow",
                    remediation_hint="",
                    evidence_refs=[],
                    details={},
                    model_dump=lambda mode="json": {"decision": "allow"},
                )
                return SimpleNamespace(policy=policy)

        executor._action_firewall = _AllowFirewall()  # type: ignore[attr-defined]  # noqa: SLF001
    nonce = uuid4().hex[:8]
    call = CapabilityCall(
        capability=capability,
        parameters={**parameters, "_phase9_nonce": nonce},
        context=ExecutionContext(
            trace_id="phase9-drill-trace",
            step_id=f"phase9-drill-step-{nonce}",
            session_id=f"phase9-drill-session-{nonce}",
            domain="job_apply",
            metadata={"automation_mode": True, "approved_domains": ["example.com"]},
        ),
    )
    result = await executor.execute(call)
    payload = {
        "success": bool(result.success),
        "status": str(result.status),
        "error_code": str(result.error.code) if result.error else None,
        "reason": str(result.error.message) if result.error else "",
    }
    return payload


async def _drill_teacher_judge_disable() -> dict[str, Any]:
    class _Producer:
        async def produce(self, **_kwargs):  # noqa: ANN003
            return None

    producer = _Producer()
    with TemporaryDirectory(prefix="phase9-tj-drill-") as tmp:
        learning = JudgeGatedLearningPipeline(base_dir=tmp, producer=producer)
        pipeline = TeacherJudgeMiniPipeline(
            producer=producer,
            learning_pipeline=learning,
            flag_registry=PolicyPatchFlagRegistry(producer=producer),
            metrics=TeacherJudgeCounterRegistry(producer=producer),
        )
        result = await pipeline.run_high_impact(
            identity=RunIdentity(
                run_id="phase9-run",
                step_id="phase9-step",
                action_id="phase9-action",
                operation_id="phase9-op",
                trace_id="phase9-trace",
                user_id_hash="user-hash",
                tenant_id="tenant",
                agent_id="agent",
            ),
            task_summary="phase9 drill",
            current_plan="plan",
            recent_steps=[],
            decision_context_digest="digest",
            mistake_payload={"type": "policy_rule_candidate"},
        )
    return {
        "reason": result.learning_result.get("reason"),
        "judge_error": result.judge_error,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run phase9 kill-switch drill")
    parser.add_argument("--repo-root", default=".")
    parser.add_argument("--out", default="evidence/phase9/kill_switch_drill.json")
    parser.add_argument("--log", default="evidence/phase9/kill_switch_drill.log")
    args = parser.parse_args()

    repo_root = Path(args.repo_root).resolve()
    checks: list[dict[str, Any]] = []
    errors: list[str] = []

    # 1) Quarantine new runs
    _set_flag("PHASE9_KILL_SWITCH_QUARANTINE_NEW_RUNS", True)
    try:
        with authenticated_local_client(app, admin=False) as client:
            response = client.post(
                "/api/tasks/",
                json={"goal": "phase9 drill", "domain": "auto", "auto_execute": True},
            )
            payload = response.json() if response.status_code == 200 else {}
            passed = response.status_code == 200 and payload.get("status") == "quarantined"
            checks.append(
                {
                    "name": "kill_switch_quarantine_new_runs",
                    "pass": passed,
                    "status_code": response.status_code,
                    "payload": payload,
                },
            )
            if not passed:
                errors.append("kill_switch_quarantine_new_runs_failed")
    finally:
        _set_flag("PHASE9_KILL_SWITCH_QUARANTINE_NEW_RUNS", False)

    # 2) Disable hand execution
    _set_flag("PHASE9_KILL_SWITCH_DISABLE_HAND_EXECUTION", True)
    try:
        hand_result = asyncio.run(_hand_call("web.extract", {"selector": "body"}))
        passed = hand_result.get("error_code") == "PHASE9_KILL_SWITCH_DISABLE_HAND_EXECUTION"
        checks.append({"name": "kill_switch_disable_hand_execution", "pass": passed, "result": hand_result})
        if not passed:
            errors.append("kill_switch_disable_hand_execution_failed")
    finally:
        _set_flag("PHASE9_KILL_SWITCH_DISABLE_HAND_EXECUTION", False)

    # 3) Force safe mode confirm on high-impact action
    _set_flag("PHASE9_KILL_SWITCH_FORCE_SAFE_MODE_CONFIRM", True)
    try:
        force_safe = asyncio.run(
            _hand_call(
                "desktop.window.maximize",
                {"window_handle": 1001},
                force_allow_firewall=True,
            ),
        )
        passed = force_safe.get("error_code") == "PHASE9_FORCE_SAFE_MODE_CONFIRM"
        checks.append({"name": "kill_switch_force_safe_mode_confirm", "pass": passed, "result": force_safe})
        if not passed:
            errors.append("kill_switch_force_safe_mode_confirm_failed")
    finally:
        _set_flag("PHASE9_KILL_SWITCH_FORCE_SAFE_MODE_CONFIRM", False)

    # 4) Disable teacher/judge calls
    _set_flag("PHASE9_KILL_SWITCH_DISABLE_TEACHER_JUDGE", True)
    try:
        tj_result = asyncio.run(_drill_teacher_judge_disable())
        passed = tj_result.get("reason") == "phase9_kill_switch_disable_teacher_judge"
        checks.append({"name": "kill_switch_disable_teacher_judge", "pass": passed, "result": tj_result})
        if not passed:
            errors.append("kill_switch_disable_teacher_judge_failed")
    finally:
        _set_flag("PHASE9_KILL_SWITCH_DISABLE_TEACHER_JUDGE", False)

    # 5) Disable learning apply/promotion
    _set_flag("PHASE9_KILL_SWITCH_DISABLE_LEARNING_APPLY", True)
    try:
        service = LearningPromotionService()
        artifact = service.propose_artifact(
            artifact_type=ArtifactType.POLICY_PATCH,
            source_run_id="phase9-run",
            source_step_ids=["phase9-step"],
            created_by="phase9-drill",
            payload={"rule": "deny_unsafe"},
        )
        promoted = service.promote_final(artifact=artifact, transition_id="phase9-transition")
        passed = promoted.reason_code == "phase9_kill_switch_disable_learning_apply"
        checks.append(
            {
                "name": "kill_switch_disable_learning_apply",
                "pass": passed,
                "reason_code": promoted.reason_code,
            },
        )
        if not passed:
            errors.append("kill_switch_disable_learning_apply_failed")
    finally:
        _set_flag("PHASE9_KILL_SWITCH_DISABLE_LEARNING_APPLY", False)

    result = {"pass": len(errors) == 0, "errors": errors, "checks": checks}
    out_path = (repo_root / args.out).resolve()
    log_path = (repo_root / args.log).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    log_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
