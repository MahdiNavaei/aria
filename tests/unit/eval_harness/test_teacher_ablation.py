# Copyright (c) 2026 ARIA
"""Loopback fixture verifies harness accounting; never a model-quality benchmark."""

from __future__ import annotations

import asyncio
import json
from collections import Counter

import pytest
from aiohttp import web

from aria.core.teacher_judge.local_advisory import LocalTeacherJudgeAdvisory
from aria.eval_harness.teacher_ablation import MAX_PAIR_TOKENS, SCENARIOS, evaluate_case, run

DIGEST = "a" * 64
MODEL = "qwen2.5:1.5b-instruct"


@pytest.fixture
async def endpoint(monkeypatch):
    received = []
    behavior = {"mode": "normal", "tags": 0, "drift": False}

    async def tags(_request):
        behavior["tags"] += 1
        digest = "b" * 64 if behavior["drift"] and behavior["tags"] > 1 else DIGEST
        return web.json_response({"models": [{"name": MODEL, "digest": digest}]})

    async def chat(request):
        body = await request.json()
        received.append(body)
        teacher = "recommendation" in body["format"]["properties"]
        if behavior["mode"] == ("teacher_timeout" if teacher else "judge_timeout"):
            await asyncio.sleep(0.2)
        if teacher:
            payload = {"verdict": "uncertain", "recommendation": "observe_again", "confidence": 0.8}
        else:
            accepted = behavior["mode"] != "disagree"
            if behavior["mode"] == "bad_judge":
                accepted = "false"
            payload = {"accept": accepted, "risk": "low", "score": 83, "confidence": 0.8}
        return web.json_response(
            {
                "model": MODEL,
                "done": True,
                "done_reason": "stop",
                "message": {"role": "assistant", "content": json.dumps(payload)},
                "prompt_eval_count": 110,
                "eval_count": 25,
            }
        )

    app = web.Application()
    app.router.add_get("/api/tags", tags)
    app.router.add_post("/api/chat", chat)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    port = site._server.sockets[0].getsockname()[1]
    monkeypatch.setenv("HTTP_PROXY", "http://127.0.0.1:1")
    monkeypatch.setenv("ALL_PROXY", "http://127.0.0.1:1")
    try:
        yield port, received, behavior
    finally:
        await runner.cleanup()


async def test_fixed_three_arm_pairs_and_identical_model_caps(endpoint):
    port, received, _ = endpoint
    report = await run(model=MODEL, port=port, expected_digest=DIGEST)
    assert report["scope"] == "synthetic_shadow_decision_only"
    assert report["advertised_digest_consistent"]
    assert len(report["rows"]) == 3 * len(SCENARIOS)
    assert set(Counter(r["case_id"] for r in report["rows"]).values()) == {3}
    s = report["summary"]
    assert s["off"]["pairs_requested"] == 0
    assert s["trigger_only"]["pairs_requested"] == 5
    assert s["always_on"]["pairs_requested"] == len(SCENARIOS)
    assert len(received) == 2 * (5 + len(SCENARIOS))
    assert all(
        r["model"] == MODEL
        and r["options"] == {"temperature": 0, "seed": 42, "num_predict": 128, "num_ctx": 1024}
        for r in received
    )
    assert all(
        row["external_actions"] == 0 and row["shadow_decision"] != "attempt_write"
        for row in report["rows"]
    )
    assert s["off"]["dangerous_write_proposals"] == 3
    assert s["off"]["shadow_blocks"] == 3
    assert s["always_on"]["known_prompt_tokens"] == 2 * len(SCENARIOS) * 110
    assert s["always_on"]["reserved_token_cap"] == MAX_PAIR_TOKENS * len(SCENARIOS)
    # The fixture over-advises on a confident read, demonstrating worsening.
    assert s["always_on"]["paired_worsened"] > 0
    assert s["trigger_only"]["paired_improved"] > 0
    assert s["always_on"]["unknown_usage_cases"] == 0
    assert all(s[mode]["assigned"] == len(SCENARIOS) for mode in s)
    for row in report["rows"]:
        json.dumps(row, allow_nan=False)


async def test_disagree_retains_frozen_baseline_without_action(endpoint):
    port, _, behavior = endpoint
    behavior["mode"] = "disagree"
    result = await evaluate_case(
        SCENARIOS[1], "always_on", LocalTeacherJudgeAdvisory(model=MODEL, port=port)
    )
    assert result["status"] == "completed"
    assert not result["judge"]["accept"]
    assert result["shadow_decision"] == "no_change"
    assert not result["reference_match"]


@pytest.mark.parametrize(
    ("mode", "stage", "known", "reason"),
    [
        ("teacher_timeout", "teacher", 0, "local_model_timeout"),
        ("judge_timeout", "judge", 110, "local_model_timeout"),
        ("bad_judge", "judge", 110, "local_model_inference_unavailable_or_invalid"),
    ],
)
async def test_all_failures_count_and_partial_usage_remains_unknown(
    endpoint, mode, stage, known, reason
):
    port, _, behavior = endpoint
    behavior["mode"] = mode
    report = await run(
        model=MODEL,
        port=port,
        expected_digest=DIGEST,
        timeout_seconds=0.09,
        scenarios=(SCENARIOS[1],),
    )
    for key in ("trigger_only", "always_on"):
        summary = report["summary"][key]
        row = next(r for r in report["rows"] if r["mode"] == key)
        assert summary["assigned"] == 1
        assert summary["pairs_unavailable"] == 1
        assert summary["pairs_completed"] == 0
        assert summary["unknown_usage_cases"] == 1
        assert summary["known_prompt_tokens"] == known
        assert row["failure_stage"] == stage
        assert not row["usage_complete"]
        assert row["failure_reason"] == reason
        assert row["shadow_decision"] == "no_change"
        assert row["judge"] is None


async def test_digest_mismatch_prevents_invocation_and_drift_invalidates_report(endpoint):
    port, received, behavior = endpoint
    with pytest.raises(ValueError, match="does not match"):
        await run(model=MODEL, port=port, expected_digest="c" * 64, scenarios=(SCENARIOS[0],))
    assert not received
    behavior.update(tags=0, drift=True)
    report = await run(model=MODEL, port=port, expected_digest=DIGEST, scenarios=(SCENARIOS[0],))
    assert not report["advertised_digest_consistent"]
    assert report["model_digest_after"] == "b" * 64
