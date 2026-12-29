from __future__ import annotations

import pytest

import aria.core.brain.nodes.executor as executor_module
import aria.core.brain.nodes.planner as planner_module
from aria.core.brain.executor_core import DomainGuardResult
from aria.core.brain.nodes.executor import ExecutorNode
from aria.core.brain.nodes.planner import PlannerNode
from aria.core.brain.state import Plan, Step, TaskStatus, create_initial_state
from aria.core.brain.world_memory import append_transition
from aria.core.schemas.execution import ExecutionResult


def _planner_state() -> dict:
    state = create_initial_state(
        "sess-p51-2-planner",
        "user-p51-2-planner",
        "Open https://digikala.com and extract seller offers into excel output file",
        "job_apply",
        automation_mode=True,
    )
    state["task_status"] = TaskStatus.PLANNING
    state["current_observation"] = {"page_url": "https://example.com", "visible_ui_refs": ["search", "offers"]}
    return state


def _seed_world_memory() -> dict:
    store = None
    for i in range(3):
        store = append_transition(
            store,
            state={"domain": "web", "state_fingerprint": f"s{i}", "primary_signature": f"s{i}", "affordance_signature": "search"},
            action={"capability": "web.agent", "parameters": {"instruction": "search"}},
            next_state={"domain": "web", "state_fingerprint": f"s{i+1}", "primary_signature": f"s{i+1}", "affordance_signature": "offers"},
            diff_report={"diff_type": "web", "effect_occurred": True, "domain_hint": "web"},
            semantic_success=True,
            unified_failure_type="none",
        )
    return store or {}


async def _run_planner(monkeypatch: pytest.MonkeyPatch, state: dict) -> dict:
    async def _emit(*_a, **_k):
        return None

    monkeypatch.setattr(planner_module.EventEmitter, "emit", _emit)
    return await PlannerNode()(state)


class _CaptureHandExecutor:
    def __init__(self, response: ExecutionResult) -> None:
        self.response = response

    async def execute(self, _call):
        return self.response


def _executor_state(rollout_mode: str) -> dict:
    state = create_initial_state("sess-p51-2-exec", "user-p51-2-exec", "Extract offers", "job_apply")
    state["task_status"] = TaskStatus.EXECUTING
    state["user_preferences"]["planner_policy_learning"] = {
        "enabled": True,
        "mode": "active",
        "rollout_mode": rollout_mode,
        "thresholds": {"payload_summary_max_bytes": 1200, "payload_summary_max_list_items": 3, "payload_summary_max_str_chars": 80},
    }
    state["user_preferences"]["hierarchical_long_horizon_planning"] = {"enabled": True, "mode": "advisory"}
    state["user_preferences"]["multi_view_world_model"] = {"enabled": True, "mode": "advisory"}
    step = Step(step_id="s1", action="Extract", capability="web.extract", parameters={"instruction": "extract"}, max_retries=1)
    state["plan"] = Plan(plan_id="p1", goal="Extract offers", steps=[step])
    state["current_observation"] = {"page_url": "https://example.com", "visible_ui_refs": ["offers"]}
    state["memory_context"] = {
        "planner_policy_learning": {
            "enabled": True,
            "mode": "active",
            "rollout_mode": rollout_mode,
            "policy_state": {
                "adaptive_weight_overrides": {
                    "semantic_success": 1.0,
                    "unified_failure_risk": 1.0,
                    "predicted_effect_value": 0.5,
                    "structural_drift_stability": 0.5,
                    "observable_effect_confidence": 0.4,
                    "observable_state_diff_significance": 0.3,
                    "memory_similarity": 0.4,
                }
            },
            "reward_signal": {"planner_reward_score": 0.7},
            "confidence_propagation": {"planner_feedback_confidence": 0.7},
            "policy_score_logs": [{"x": "z" * 500} for _ in range(20)],
        },
        "hierarchical_planning": {"enabled": True, "mode": "advisory", "multi_view_world_model": {"enabled": True, "mode": "advisory"}},
    }
    return state


@pytest.mark.asyncio
async def test_phase51_2_planner_rollout_advisory_only_disables_weight_override(monkeypatch: pytest.MonkeyPatch) -> None:
    state = _planner_state()
    state["memory_context"] = {"world_memory": _seed_world_memory()}
    state["user_preferences"]["adaptive_model_based_planning"] = {"enabled": True, "mode": "active"}
    state["user_preferences"]["hierarchical_long_horizon_planning"] = {"enabled": True, "mode": "active"}
    state["user_preferences"]["multi_view_world_model"] = {"enabled": True, "mode": "active"}
    state["user_preferences"]["planner_policy_learning"] = {
        "enabled": True,
        "mode": "active",
        "rollout_mode": "advisory_only",
    }
    update = await _run_planner(monkeypatch, state)
    pll = ((update.get("memory_context") or {}).get("planner_policy_learning") or {})
    adaptive = ((update.get("memory_context") or {}).get("adaptive_decision") or {})
    assert pll.get("enabled") is True
    assert pll.get("rollout_mode") == "advisory_only"
    assert pll.get("adaptive_weight_overrides") is None
    assert adaptive.get("policy_learning_weight_overrides_applied") is False


@pytest.mark.asyncio
async def test_phase51_2_planner_rollout_planner_weight_override_only_applies_override(monkeypatch: pytest.MonkeyPatch) -> None:
    state = _planner_state()
    state["memory_context"] = {"world_memory": _seed_world_memory()}
    state["user_preferences"]["adaptive_model_based_planning"] = {"enabled": True, "mode": "active"}
    state["user_preferences"]["hierarchical_long_horizon_planning"] = {"enabled": True, "mode": "active"}
    state["user_preferences"]["multi_view_world_model"] = {"enabled": True, "mode": "active"}
    state["user_preferences"]["planner_policy_learning"] = {
        "enabled": True,
        "mode": "active",
        "rollout_mode": "planner_weight_override_only",
    }
    update = await _run_planner(monkeypatch, state)
    pll = ((update.get("memory_context") or {}).get("planner_policy_learning") or {})
    adaptive = ((update.get("memory_context") or {}).get("adaptive_decision") or {})
    assert isinstance(pll.get("adaptive_weight_overrides"), dict)
    assert adaptive.get("policy_learning_weight_overrides_applied") is True


@pytest.mark.asyncio
async def test_phase51_2_executor_rollout_planner_weight_override_only_skips_executor_update(monkeypatch: pytest.MonkeyPatch) -> None:
    async def _trust_ok(*_a, **_k):
        return True, None

    async def _no_policies(*_a, **_k):
        return None

    from aria.core.trust.integration import TrustGate  # noqa: PLC0415

    monkeypatch.setattr(TrustGate, "check_execution", _trust_ok)
    node = ExecutorNode()
    monkeypatch.setattr(node, "_evaluate_policies", _no_policies)
    monkeypatch.setattr(node._core, "enforce_runtime_destination", lambda **_k: DomainGuardResult(allowed=True))
    monkeypatch.setattr(executor_module, "get_hand", lambda: None)

    resp = ExecutionResult(
        call_id="c-p51-2",
        success=True,
        status="completed",
        result={"offers": [{"seller": "A"}]},
        observation={"visible_ui_refs": ["offers"], "current_url": "https://example.com"},
    )
    resp.mark_completed(success=True)
    monkeypatch.setattr(executor_module, "get_hand_executor", lambda: _CaptureHandExecutor(resp))
    state = _executor_state("planner_weight_override_only")
    update = await node(state)
    last = update["last_result"]
    summary = (last or {}).get("planner_policy_learning_summary") or {}
    assert summary.get("executor_td_update", {}).get("guardrail_decision") == "rollout_mode_no_executor_feedback_loop"
    assert isinstance(((state.get("memory_context") or {}).get("planner_policy_learning")), dict)
    assert isinstance(((state.get("memory_context") or {}).get("planner_policy_learning_compact")), dict)


@pytest.mark.asyncio
async def test_phase51_2_executor_compact_payload_and_memory_verbose_consistency(monkeypatch: pytest.MonkeyPatch) -> None:
    async def _trust_ok(*_a, **_k):
        return True, None

    async def _no_policies(*_a, **_k):
        return None

    from aria.core.trust.integration import TrustGate  # noqa: PLC0415

    monkeypatch.setattr(TrustGate, "check_execution", _trust_ok)
    node = ExecutorNode()
    monkeypatch.setattr(node, "_evaluate_policies", _no_policies)
    monkeypatch.setattr(node._core, "enforce_runtime_destination", lambda **_k: DomainGuardResult(allowed=True))
    monkeypatch.setattr(executor_module, "get_hand", lambda: None)

    resp = ExecutionResult(
        call_id="c-p51-2b",
        success=True,
        status="completed",
        result={"offers": [{"seller": "A"}]},
        observation={"visible_ui_refs": ["offers"], "current_url": "https://example.com"},
    )
    resp.mark_completed(success=True)
    monkeypatch.setattr(executor_module, "get_hand_executor", lambda: _CaptureHandExecutor(resp))
    state = _executor_state("planner_and_executor_feedback_loop")
    update = await node(state)
    last = update["last_result"]
    compact = (last or {}).get("planner_policy_learning_summary") or {}
    verbose = ((state.get("memory_context") or {}).get("planner_policy_learning")) or {}
    assert compact.get("summary_schema_version", "").startswith("phase51.2")
    assert compact.get("summary_compaction", {}).get("serialized_bytes", 0) <= 1200
    assert verbose.get("summary_views", {}).get("verbose") is not None
    assert compact.get("policy_fingerprint") == verbose.get("policy_fingerprint")


def test_phase51_2_parseback_legacy_malformed_and_future_additive_payloads() -> None:
    payload = {
        "summary_schema_version": "phase51.2.summary.v1",
        "policy_fingerprint": "abc",
        "unknown_future_key": {"nested": [1, 2, 3]},
        "huge": ["x" * 1000 for _ in range(20)],
    }
    sanitized = ExecutorNode._sanitize_planner_policy_learning_summary_phase51(payload)
    assert isinstance(sanitized, dict)
    assert sanitized.get("policy_fingerprint") == "abc"
    assert isinstance(sanitized.get("unknown_future_key"), dict)
    malformed = ExecutorNode._sanitize_planner_policy_learning_summary_phase51(["bad", "type"])
    assert malformed is None

    # Optional legacy parse-back helper existed in earlier phases; if present, it should remain tolerant.
    if hasattr(ExecutorNode, "_execution_result_from_payload_for_replay"):
        class _Dummy:
            error = None

        synthetic = ExecutorNode._execution_result_from_payload_for_replay(_Dummy(), {"planner_policy_learning_summary": payload})  # type: ignore[attr-defined]
        assert getattr(synthetic, "planner_policy_learning_summary", None)
