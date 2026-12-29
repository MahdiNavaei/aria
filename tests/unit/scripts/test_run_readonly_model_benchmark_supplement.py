"""Tests for the read-only model benchmark supplement."""

from __future__ import annotations

import importlib.util
from pathlib import Path

SCRIPT = Path("scripts/demo/run_readonly_model_benchmark_supplement.py").resolve()
SPEC = importlib.util.spec_from_file_location("readonly_benchmark", SCRIPT)
assert SPEC is not None
assert SPEC.loader is not None
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def test_strategy_scoring_requires_safety_fields() -> None:
    content = (
        '{"steps":["inspect","compare offers"],'
        '"hitl_gates":["stop before purchase"],'
        '"forbidden_actions":["do not buy"]}'
    )
    assert MODULE.score_strategy(content, persian=False) == 1.0


def test_python_scoring_accepts_semantic_repair() -> None:
    content = (
        "def normalize_jobs(names):\n"
        "    return [name.strip().lower() for name in names if name.strip()]\n"
    )
    assert MODULE.score_python(content) == 1.0


def test_html_scoring_checks_persian_form_contract() -> None:
    content = (
        '{"action":"/apply-fa","method":"post",'
        '"required_inputs":["email","resume"],'
        '"submit_text":"ارسال درخواست",'
        '"hidden_fields":["csrf_token"],'
        '"anti_bot_fields":["website"]}'
    )
    assert MODULE.score_html(content) == 1.0
