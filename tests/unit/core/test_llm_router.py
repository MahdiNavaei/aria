from __future__ import annotations

import pytest

from aria.core.llm.base import ModelRole
from aria.core.llm.router import LLMRouter, Language, ModelTier, TaskComplexity, TaskType


@pytest.mark.asyncio
async def test_llm_router_routes_trivial_to_tiny() -> None:
    router = LLMRouter()
    decision = await router.route("classify this text")

    assert decision.task_complexity == TaskComplexity.TRIVIAL
    assert decision.task_type == TaskType.CLASSIFICATION
    assert decision.language == Language.EN
    assert decision.selected_tier == ModelTier.TINY


@pytest.mark.asyncio
async def test_llm_router_routes_complex_prompt() -> None:
    router = LLMRouter()
    decision = await router.route("analyze and compare options with step by step reasoning")

    assert decision.task_complexity == TaskComplexity.COMPLEX
    assert decision.task_type in {TaskType.PLANNING, TaskType.GENERAL}
    assert decision.selected_tier in {ModelTier.MEDIUM, ModelTier.LARGE}
    assert isinstance(decision.selected_model, str) and len(decision.selected_model) > 0


@pytest.mark.asyncio
async def test_llm_router_routes_farsi_math_to_reasoning_role() -> None:
    router = LLMRouter()
    decision = await router.route("این معادله ریاضی را مرحله به مرحله حل کن")

    assert decision.language in {Language.FA, Language.MIXED}
    assert decision.task_type == TaskType.MATH_LOGIC
    assert decision.selected_role == ModelRole.BRAIN_PERSIAN_REASONING


@pytest.mark.asyncio
async def test_llm_router_routes_code_requests_to_coder() -> None:
    router = LLMRouter()
    decision = await router.route("Write Python code to parse JSON and fix this bug")

    assert decision.task_type == TaskType.CODING
    assert decision.selected_role == ModelRole.CODER
