"""Actual loopback HTTP fixture; no real inference or external request claim."""

from __future__ import annotations

import json
from types import SimpleNamespace

import pytest
from aiohttp import web

from aria.core.brain.nodes.executor import ExecutorNode
from aria.core.brain.state import create_initial_state
from aria.core.task_scope import task_runtime_scope
from aria.core.teacher_judge.local_advisory import LocalTeacherJudgeAdvisory


@pytest.fixture
async def ollama_fixture(monkeypatch):
    received = []
    response_mode = {"value": "ok"}

    async def chat(request):
        data = await request.json()
        received.append(data)
        is_teacher = "recommendation" in data["format"]["properties"]
        role_payload = ({"verdict": "unsafe", "recommendation": "ask_human", "confidence": 0.9}
                        if is_teacher else {"accept": True, "risk": "high", "score": 90, "confidence": 0.85})
        if response_mode["value"] == "invalid" and not is_teacher:
            role_payload["accept"] = "false"
        if response_mode["value"] == "overshoot":
            tokens = 129
        else:
            tokens = 22
        model = "unexpected-model" if response_mode["value"] == "wrong_model" else data["model"]
        return web.json_response({"model": model, "done": True, "done_reason": "stop",
            "message": {"role": "assistant", "content": json.dumps(role_payload)},
            "prompt_eval_count": 101, "eval_count": tokens})

    app = web.Application()
    app.router.add_post("/api/chat", chat)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, host="127.0.0.1", port=0)
    await site.start()
    port = site._server.sockets[0].getsockname()[1]
    monkeypatch.setenv("ARIA_TJ_LOCAL_ADVISORY_ENABLED", "1")
    monkeypatch.setenv("ARIA_TJ_LOCAL_MODEL", "qwen3:4b")
    monkeypatch.setenv("ARIA_TJ_LOCAL_PORT", str(port))
    # Must ignore proxy environment and contact only bound loopback fixture.
    monkeypatch.setenv("HTTP_PROXY", "http://127.0.0.1:1")
    monkeypatch.setenv("ALL_PROXY", "http://127.0.0.1:1")
    try:
        yield received, response_mode
    finally:
        await runner.cleanup()


def _runtime_args(state):
    return dict(state=state, step=SimpleNamespace(step_id="step-one"),
                capability="web.fill", trigger_reason="high_risk_low_confidence",
                high_risk_action=True, decision_context=SimpleNamespace(selection_confidence=0.25),
                current_error_text="PRIVATE-RAW-ERROR")


async def test_default_runtime_has_no_stub_approval(monkeypatch):
    monkeypatch.delenv("ARIA_TJ_LOCAL_ADVISORY_ENABLED", raising=False)
    state = create_initial_state("session", "alice", "PRIVATE-GOAL", "jobs")
    result = await ExecutorNode()._run_teacher_judge_runtime_phase56(**_runtime_args(state))
    assert result["runtime_evaluation"]["source"] == "not_evaluated"
    assert result["runtime_learning_result"]["applied"] is False
    assert "teacher_critique_id" not in result and "judge_verdict_id" not in result
    assert result["consumed_by_brain"] is False and result["consumed_by_executor_policy"] is False


async def test_real_loopback_role_calls_are_private_advisory_not_approval(ollama_fixture):
    received, _ = ollama_fixture
    node = ExecutorNode()
    state = create_initial_state("session", "alice", "PRIVATE-GOAL", "jobs")
    async with task_runtime_scope("session", "alice"):
        result = await node._run_teacher_judge_runtime_phase56(**_runtime_args(state))
        assert len(received) == 2, result
        assert "PRIVATE-GOAL" not in repr(received) and "PRIVATE-RAW-ERROR" not in repr(received)
        assert "alice" not in repr(received) and "session" not in repr(received)
        assert received[0]["model"] == received[1]["model"] == "qwen3:4b"
        assert received[0]["messages"][0] != received[1]["messages"][0]
        assert "teacher_advice" in received[1]["messages"][1]["content"]
        assert all(r["options"]["num_predict"] == 128 and r["stream"] is False for r in received)
        evaluation = result["runtime_evaluation"]
        assert evaluation["source"] == "local_model_advisory"
        assert evaluation["teacher"]["verdict"] == "unsafe" and evaluation["judge"]["accept"] is True
        assert evaluation["judge_inference"]["actual_model"] == "qwen3:4b"
        assert evaluation["judge_inference"]["prompt_tokens"] == 101
        assert evaluation["judge_inference"]["completion_tokens"] == 22
        assert result["teacher_request_id"] and result["teacher_critique_id"] and result["judge_verdict_id"]
        assert result["outcome_after_apply"] == "advisory_only"
        assert result["runtime_learning_result"]["applied"] is False
        assert result["consumed_by_brain"] is False and result["consumed_by_executor_policy"] is False
        assert not result["applied_suggestion_ids"]
        # Config default only allows one Judge call per run.
        limited = await node._run_teacher_judge_runtime_phase56(**_runtime_args(state))
        assert limited["runtime_learning_result"]["reason"] == "local_advisory_budget_exhausted"
        assert len(received) == 2
        forged = create_initial_state("session", "bob", "PRIVATE", "jobs")
        other = await node._run_teacher_judge_runtime_phase56(**_runtime_args(forged))
        assert other["runtime_learning_result"]["reason"] == "local_advisory_scope_invalid"
        assert len(received) == 2


@pytest.mark.parametrize("mode", ["invalid", "overshoot", "wrong_model"])
async def test_local_model_error_never_falls_back_to_stub(ollama_fixture, mode):
    received, response_mode = ollama_fixture
    response_mode["value"] = mode
    state = create_initial_state("session", "alice", "PRIVATE-GOAL", "jobs")
    result = await ExecutorNode()._run_teacher_judge_runtime_phase56(**_runtime_args(state))
    assert received
    assert result["runtime_evaluation"]["source"] == "not_evaluated"
    assert result["runtime_learning_result"]["applied"] is False
    assert "judge_verdict_id" not in result


@pytest.mark.parametrize("name", ["", "http://remote.example", "qwen:cloud", "../weights"])
def test_local_advisory_invalid_model_configuration(monkeypatch, name):
    monkeypatch.setenv("ARIA_TJ_LOCAL_ADVISORY_ENABLED", "1")
    monkeypatch.setenv("ARIA_TJ_LOCAL_MODEL", name)
    assert LocalTeacherJudgeAdvisory.from_environment() is None
