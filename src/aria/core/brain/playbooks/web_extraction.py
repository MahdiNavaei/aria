"""Deterministic web extraction playbook used by Brain executor."""

from __future__ import annotations

import asyncio
import time
from pathlib import Path
from typing import Any, Awaitable, Callable

from aria.core.brain.state import AgentState
from aria.core.hand import get_hand
from aria.utils.net import extract_domains


async def run_extract_and_persist_offers(
    state: AgentState,
    *,
    step_id: str,
    parse_first_json: Callable[[str], dict[str, Any] | None],
    capture_failure_screenshot: Callable[..., Awaitable[str | None]],
    learning_log_path: Callable[[AgentState], Path],
    get_retrieved_lessons: Callable[[AgentState], list[dict[str, Any]]],
    get_retrieved_lessons_counts: Callable[[AgentState], dict[str, Any]],
    past_lessons_consulted: Callable[[AgentState], list[str]],
    lessons_prompt_block: Callable[[AgentState], str],
) -> dict[str, Any]:
    """Run extraction loop and persist discovered offer rows to JSONL."""
    goal = str(state.get("goal") or "")

    from aria.core.brain.extraction.offers import append_jsonl, coerce_offer_row, partial_results_path  # noqa: PLC0415
    from aria.core.eye import get_eye  # noqa: PLC0415
    from aria.core.learning.lessons import append_learning_event  # noqa: PLC0415
    from aria.core.llm import Message, ModelRole, get_llm_client  # noqa: PLC0415

    raw_path = str(state.get("partial_results_jsonl_path") or "").strip()
    jsonl_path = Path(raw_path) if raw_path else partial_results_path(goal)
    state["partial_results_jsonl_path"] = str(jsonl_path)  # type: ignore[index]
    jsonl_path.parent.mkdir(parents=True, exist_ok=True)

    eye = await get_eye()
    hand = await get_hand()
    approved_domains = extract_domains(goal)
    past_lessons = past_lessons_consulted(state)
    user_preferences = dict(state.get("user_preferences") or {})
    auto_approve = bool(state.get("automation_mode", False)) or bool(user_preferences.get("auto_approve", False))
    try:
        max_scroll_iterations = int(user_preferences.get("extraction_max_scrolls", 12) or 12)
    except (TypeError, ValueError):
        max_scroll_iterations = 12
    max_scroll_iterations = max(3, min(max_scroll_iterations, 30))
    try:
        max_runtime_seconds = int(user_preferences.get("extraction_max_seconds", 360) or 360)
    except (TypeError, ValueError):
        max_runtime_seconds = 360
    max_runtime_seconds = max(60, min(max_runtime_seconds, 1800))
    extraction_started_at = time.monotonic()
    ctx = {
        "session_id": state.get("session_id", "unknown"),
        "domain": state.get("domain", "generic"),
        "user_id": state.get("user_id", "unknown"),
        "approved_domains": approved_domains,
        "domain_scope_source": "user_goal",
        "user_preferences": user_preferences,
        "automation_mode": bool(state.get("automation_mode", False)),
        "metadata": {
            "retrieved_lessons": get_retrieved_lessons(state),
            "retrieved_lessons_counts": get_retrieved_lessons_counts(state),
            "past_lessons_consulted": past_lessons,
        },
    }
    lessons_block = lessons_prompt_block(state)

    unique: set[str] = set()
    offers_out: list[dict[str, Any]] = []
    no_new_scrolls = 0
    scroll_stall_count = 0

    for scroll_iter in range(1, max_scroll_iterations + 1):
        elapsed = float(time.monotonic() - extraction_started_at)
        if elapsed >= float(max_runtime_seconds):
            append_learning_event(
                path=learning_log_path(state),
                payload={
                    "type": "extraction_runtime_budget_reached",
                    "elapsed_seconds": round(elapsed, 3),
                    "max_runtime_seconds": int(max_runtime_seconds),
                    "scroll_iter": scroll_iter,
                    "jsonl_path": str(jsonl_path),
                },
            )
            break

        observation = await eye.observe(
            domain=state.get("domain", "generic"),
            context={"goal": goal, "step_id": step_id, "scroll_iter": scroll_iter},
            source="browser",
        )
        prompt = (
            "Extract seller offers currently visible on the page.\n"
            "Return JSON only:\n"
            '{"offers":[{"seller_name":"...","discount":"yes|no|unknown","price_with_discount":"...","price_without_discount":"...","discount_percentage":"...","url":"..."}]}\n\n'
            f"{lessons_block}"
            f"GOAL:\n{goal}\n\n"
            f"PAGE URL:\n{observation.page_url or ''}\n\n"
            f"PAGE TEXT:\n{(observation.text_content or '')[:12000]}\n"
        )
        response = await get_llm_client().generate(
            messages=[
                Message(role="system", content="Return JSON only."),
                Message(role="user", content=prompt),
            ],
            role=ModelRole.CODER,
            temperature=0.0,
            max_tokens=900,
        )
        payload = parse_first_json(response.content) or {}
        raw_offers = payload.get("offers") if isinstance(payload, dict) else None
        if not isinstance(raw_offers, list):
            raw_offers = []

        new_count = 0
        for raw in raw_offers:
            if not isinstance(raw, dict):
                continue
            row = {
                "seller_name": raw.get("seller_name"),
                "discount": raw.get("discount"),
                "price_with_discount": raw.get("price_with_discount"),
                "price_without_discount": raw.get("price_without_discount"),
                "discount_percentage": raw.get("discount_percentage"),
                "url": raw.get("url") or observation.page_url,
            }
            offer = coerce_offer_row(row)
            if offer is None:
                continue
            key = offer.key()
            if key in unique:
                continue
            unique.add(key)
            new_count += 1
            offers_out.append(row)
            append_jsonl(
                jsonl_path,
                {
                    "seller_name": offer.seller_name,
                    "price": offer.price,
                    "has_discount": offer.has_discount,
                    "original_price": offer.original_price,
                    "discounted_price": offer.discounted_price,
                    "discount_percentage": offer.discount_percentage,
                    "url": offer.url,
                    "session_id": state.get("session_id"),
                    "trace_id": state.get("trace_id"),
                },
            )

        no_new_scrolls = (no_new_scrolls + 1) if new_count == 0 else 0
        append_learning_event(
            path=learning_log_path(state),
            payload={
                "type": "scroll_iteration",
                "scroll_iter": scroll_iter,
                "new_offers": new_count,
                "no_new_scrolls": no_new_scrolls,
                "url": observation.page_url,
                "jsonl_path": str(jsonl_path),
            },
        )

        if no_new_scrolls >= 2:
            break

        scroll_ctx = dict(ctx)
        scroll_metadata = dict(ctx.get("metadata") or {})
        if auto_approve:
            session_id = str(state.get("session_id") or "unknown").strip()
            scroll_metadata.update(
                {
                    "recent_human_approval": False,
                    "human_approval_reason": "automation_auto_approve",
                    "phase2_approved": True,
                    "judge_approved": True,
                    "approved_step_id": str(step_id),
                    "approved_capability": "web.scroll",
                    "approval_source": "auto_approve",
                    "approval_nonce": f"auto::{session_id}::{step_id}::web.scroll",
                },
            )
        scroll_ctx["metadata"] = scroll_metadata
        scroll_result = await hand.execute("web.scroll", {"direction": "down", "amount": 800}, scroll_ctx)
        append_learning_event(
            path=learning_log_path(state),
            payload={
                "type": "action_correlation",
                "action": "web.scroll",
                "reasoning": "incremental_scroll_for_lazy_loaded_sellers",
                "past_lessons_consulted": past_lessons,
                "lesson_influence": "retrieved_lessons_injected" if past_lessons else "",
                "confidence": 0.7,
                "alternatives_considered": ["web.wait"],
                "why_this_action": "more_content_expected",
                "result": {"success": scroll_result.success, "error": scroll_result.error, "data": scroll_result.data},
            },
        )

        if not scroll_result.success:
            safety_decision = (
                (scroll_result.data or {}).get("safety_decision") if isinstance(scroll_result.data, dict) else None
            )
            if safety_decision == "require_human" and bool(state.get("automation_mode", False)):
                raise RuntimeError("safety_block")
        elif isinstance(scroll_result.data, dict):
            before = scroll_result.data.get("scroll_y_before")
            after = scroll_result.data.get("scroll_y_after")
            try:
                before_val = int(before) if before is not None else None
                after_val = int(after) if after is not None else None
            except (TypeError, ValueError):
                before_val = None
                after_val = None
            if before_val is not None and after_val is not None and after_val <= before_val:
                scroll_stall_count += 1
            else:
                scroll_stall_count = 0
            if scroll_stall_count >= 2:
                append_learning_event(
                    path=learning_log_path(state),
                    payload={
                        "type": "extraction_scroll_stall",
                        "scroll_iter": scroll_iter,
                        "scroll_stall_count": scroll_stall_count,
                        "scroll_y_before": before_val,
                        "scroll_y_after": after_val,
                        "jsonl_path": str(jsonl_path),
                    },
                )
                break

        await asyncio.sleep(0.2)

    if not offers_out:
        await capture_failure_screenshot(state, label="no_offers_extracted")

    return {"offers": offers_out, "unique_offers": len(unique), "jsonl_path": str(jsonl_path)}
