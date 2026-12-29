from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from aria.core.brain.policy_learning_config import load_policy_learning_config
from aria.core.brain.policy_learning_engine import PolicyLearningEngine


def _state() -> dict:
    return {"user_preferences": {}, "memory_context": {}, "execution_history": []}


def test_phase51_2_config_safe_default_disabled_and_rollout_modes() -> None:
    cfg = load_policy_learning_config({})
    assert cfg.enabled is False
    assert cfg.rollout_mode == "disabled"

    cfg2 = load_policy_learning_config({"enabled": True, "mode": "advisory"})
    assert cfg2.enabled is True
    # backward-compatible legacy mapping
    assert cfg2.rollout_mode == "planner_and_executor_feedback_loop"

    cfg3 = load_policy_learning_config(
        {
            "enabled": True,
            "mode": "active",
            "rollout_mode": "planner_weight_override_only",
            "diagnostics_mode": "verbose",
        }
    )
    assert cfg3.rollout_mode == "planner_weight_override_only"
    assert cfg3.diagnostics_mode == "verbose"
    assert len(cfg3.config_fingerprint()) == 24


def test_phase51_2_config_threshold_sanity_and_invalid_combos_fallback() -> None:
    cfg = load_policy_learning_config(
        {
            "enabled": True,
            "mode": "active",
            "strict_mode": True,
            "sources": {
                "simulation_feedback": False,
                "teacher_feedback": False,
                "qlora_feedback": False,
                "runtime_outcomes": False,
            },
            "thresholds": {
                "min_feedback_confidence_for_update": "NaN",
                "divergence_guard_threshold": 99,
                "payload_summary_max_bytes": 100,
                "payload_summary_max_list_items": -5,
            },
        }
    )
    # invalid strict/no-sources falls back to safe advisory mode (enabled but guarded)
    assert cfg.rollout_mode == "advisory_only"
    assert cfg.thresholds.min_feedback_confidence_for_update == 0.2
    assert cfg.thresholds.divergence_guard_threshold == 1.0
    assert cfg.thresholds.payload_summary_max_bytes >= 512
    assert cfg.thresholds.payload_summary_max_list_items >= 1


def test_phase51_2_teacher_signal_quality_handles_malformed_file(tmp_path: Path) -> None:
    p = tmp_path / "teacher.jsonl"
    p.write_text(
        "\n".join(
            [
                '{"feedback_id":"ok1","decision":"promote","confidence":0.8}',
                '{"feedback_id":"ok2","decision":"reject","confidence":"0.2"}',
                '{"feedback_id":"bad1","decision":"promote"',  # malformed
                '["unexpected", "list"]',  # non-dict
            ]
        ),
        encoding="utf-8",
    )
    state = _state()
    state["user_preferences"]["planner_policy_learning"] = {"enabled": True, "mode": "advisory", "teacher_feedback_path": str(p)}
    engine = PolicyLearningEngine(load_policy_learning_config(state))
    out = engine.prepare_preplan_context(state=state, retrieved_lessons=[{"feedback_id": "mem1", "decision": "promote"}])
    q = (out["teacher_feedback_summary"] or {}).get("quality_summary") or {}
    assert q["source_valid"] is True
    assert q["records_seen"] >= 4
    assert q["records_rejected"] >= 1
    assert any("malformed_json_line" == r or "non_dict_json_line" == r for r in q["rejection_reasons"])


def test_phase51_2_qlora_signal_quality_handles_malformed_rows(tmp_path: Path) -> None:
    p = tmp_path / "runs.json"
    p.write_text(
        json.dumps({"runs": [{"run_id": "r1", "status": "completed", "metrics": {"eval_score": 0.9}}, "bad", {"run_id": "r2", "status": "failed"}]}),
        encoding="utf-8",
    )
    state = _state()
    state["user_preferences"]["planner_policy_learning"] = {"enabled": True, "mode": "advisory", "qlora_runs_path": str(p)}
    engine = PolicyLearningEngine(load_policy_learning_config(state))
    out = engine.prepare_preplan_context(state=state, retrieved_lessons=[])
    q = (out["qlora_feedback_summary"] or {}).get("quality_summary") or {}
    assert q["source_valid"] is True
    assert q["records_seen"] == 3
    assert q["records_rejected"] >= 1
    assert "non_dict_run_row" in q["rejection_reasons"]


def test_phase51_2_runtime_payload_nan_inf_is_sanitized() -> None:
    cfg = load_policy_learning_config({"enabled": True, "mode": "advisory"})
    engine = PolicyLearningEngine(cfg)
    out = engine._collect_runtime_outcome_from_payload(  # noqa: SLF001
        capability="web.extract",
        payload={
            "semantic_success": True,
            "semantic_score": math.nan,
            "simulation_divergence_summary": {"divergence_score": math.inf},
            "multi_view_prediction_summary": {"prediction_confidence_score": -math.inf, "cross_view_alignment_score": math.nan},
            "state_diff_report": {"effect_occurred": True},
        },
    )
    assert out["semantic_score"] == 0.0
    assert out["divergence_risk"] == 0.0
    assert out["multi_view_prediction_confidence_score"] == 0.0
    assert out["cross_view_alignment_score"] == 0.0


def test_phase51_2_guardrails_weight_clipping_and_cumulative_budget() -> None:
    cfg = load_policy_learning_config(
        {
            "enabled": True,
            "mode": "active",
            "thresholds": {
                "max_weight_delta_per_update": 0.02,
                "max_cumulative_delta_budget_per_cycle": 0.03,
            },
        }
    )
    engine = PolicyLearningEngine(cfg)
    prev = engine._default_policy_state()  # noqa: SLF001
    updated, td = engine._update_policy_weights(  # noqa: SLF001
        policy_state=prev,
        reward_score=1.0,
        feedback_confidence=1.0,
        divergence_risk=0.0,
        simulation_context={"simulation_reward_score": 1.0, "prediction_confidence_score": 1.0},
        teacher_summary={"signal_score": 1.0, "item_count": 3},
        qlora_summary={"signal_score": 1.0, "run_count": 2},
        runtime_summary={"reward_score": 1.0, "sample_count": 5},
        signal_conflict_diagnostics={"conflict_detected": False, "high_confidence_conflict": False},
        update_stage="planner_cycle",
    )
    assert td["update_applied"] is True
    assert all(abs(float(v)) <= 0.02 + 1e-6 for v in (td["weight_deltas"] or {}).values())
    assert td["cumulative_abs_delta"] <= 0.03 + 1e-6
    assert "guardrail_decision" in td
    assert isinstance(updated["guardrails"], dict)


def test_phase51_2_strict_mode_freezes_on_high_conflict() -> None:
    cfg = load_policy_learning_config({"enabled": True, "mode": "active", "strict_mode": True})
    engine = PolicyLearningEngine(cfg)
    prev = engine._default_policy_state()  # noqa: SLF001
    _updated, td = engine._update_policy_weights(  # noqa: SLF001
        policy_state=prev,
        reward_score=0.4,
        feedback_confidence=0.6,
        divergence_risk=0.2,
        simulation_context={},
        teacher_summary={},
        qlora_summary={},
        runtime_summary={},
        signal_conflict_diagnostics={"conflict_detected": True, "high_confidence_conflict": True},
        update_stage="preplan",
    )
    assert td["update_applied"] is False
    assert td["freeze_reason"] == "strict_mode_signal_integrity_guard"
    assert td["guardrail_decision"] == "freeze"


def test_phase51_2_compact_and_verbose_summary_truncation() -> None:
    cfg = load_policy_learning_config(
        {
            "enabled": True,
            "mode": "active",
            "thresholds": {
                "payload_summary_max_bytes": 1024,
                "payload_summary_max_list_items": 3,
                "payload_summary_max_str_chars": 64,
            },
        }
    )
    engine = PolicyLearningEngine(cfg)
    summary = {
        "enabled": True,
        "mode": "active",
        "policy_state": engine._default_policy_state(),  # noqa: SLF001
        "policy_ranked_paths": [{"path_id": f"p{i}", "desc": "x" * 300} for i in range(20)],
        "policy_score_logs": [{"event_name": "PLANNER_POLICY_SCORE_EMITTED", "blob": "y" * 300} for _ in range(20)],
        "teacher_feedback_summary": {"items": ["z" * 400 for _ in range(20)]},
    }
    summary = engine._ensure_summary_metadata(summary)  # noqa: SLF001
    views = engine._finalize_summary_views(summary)  # noqa: SLF001
    compact = views["compact"]
    verbose = views["verbose"]
    assert compact["summary_compaction"]["truncated"] is True
    assert compact["summary_compaction"]["serialized_bytes"] <= cfg.thresholds.payload_summary_max_bytes
    assert verbose["summary_compaction"]["serialized_bytes"] >= compact["summary_compaction"]["serialized_bytes"]


def test_phase51_2_signal_conflict_and_confidence_trace_present() -> None:
    cfg = load_policy_learning_config({"enabled": True, "mode": "advisory"})
    engine = PolicyLearningEngine(cfg)
    out = engine.prepare_preplan_context(
        state=_state(),
        retrieved_lessons=[
            {"feedback_id": "t1", "decision": "promote", "confidence": 0.95},
            {"feedback_id": "t2", "decision": "reject", "confidence": 0.95},
        ],
    )
    assert "signal_conflict_diagnostics" in out
    assert "confidence_aggregation_trace" in out
    assert "reward_shaping_trace" in out
    assert out["summary_schema_version"].startswith("phase51.2")


def test_phase51_2_deterministic_compact_summary_same_input() -> None:
    cfg = load_policy_learning_config({"enabled": True, "mode": "advisory"})
    engine = PolicyLearningEngine(cfg)
    out1 = engine.prepare_preplan_context(state=_state(), retrieved_lessons=[{"feedback_id": "t1", "decision": "promote"}])
    out2 = engine.prepare_preplan_context(state=_state(), retrieved_lessons=[{"feedback_id": "t1", "decision": "promote"}])
    c1 = engine.compact_summary_for_payload(out1)
    c2 = engine.compact_summary_for_payload(out2)
    assert c1 == c2

