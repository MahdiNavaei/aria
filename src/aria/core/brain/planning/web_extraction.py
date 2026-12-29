"""Deterministic planning template for web extraction tasks.

This module is core-only and domain-agnostic. It must not contain site-specific
logic or selectors.
"""

from __future__ import annotations

from typing import Any

from aria.core.brain.state import Plan, Step, StepStatus
from aria.utils.net import extract_domains


_WEB_SIGNAL_TOKENS = (
    "site",
    "website",
    "سایت",
    "وب",
)
_EXTRACTION_SIGNAL_TOKENS = (
    "seller",
    "sellers",
    "discount",
    "price",
    "فروشنده",
    "تخفیف",
    "قیمت",
)
_OUTPUT_SIGNAL_TOKENS = (
    "excel",
    "xlsx",
    "desktop",
    "اکسل",
    "دسکتاپ",
    "xlsx",
)

_TEMPLATE_CAPABILITIES: list[str] = [
    "web.navigate",
    "web.agent",
    "brain.verify_product_page",
    "brain.discover_seller_area",
    "brain.extract_and_persist_offers",
    "brain.validate_offers",
    "brain.write_excel",
    "brain.verify_learning_pipeline",
    "brain.write_run_report",
]


def is_web_extraction_goal(goal: str) -> bool:
    text = str(goal or "")
    lowered = text.lower()
    has_domain = bool(extract_domains(text))
    has_web = any(token in lowered for token in _WEB_SIGNAL_TOKENS) or has_domain
    has_extraction = any(token in lowered for token in _EXTRACTION_SIGNAL_TOKENS)
    has_output = any(token in lowered for token in _OUTPUT_SIGNAL_TOKENS)
    return bool(has_web and has_extraction and has_output)


def build_web_extraction_plan(*, goal: str) -> Plan:
    domains = extract_domains(goal)
    primary = domains[0] if domains else ""
    url = f"https://{primary}" if primary else ""

    steps = [
        Step(
            step_id="step_1",
            action="Navigate to the user-requested website",
            capability="web.navigate",
            parameters={"url": url} if url else {},
            status=StepStatus.PENDING,
        ),
        Step(
            step_id="step_2",
            action="Search within the website and open the exact target product page",
            capability="web.agent",
            parameters={
                "instruction": (
                    "Use the website's navigation/search to open the exact product page described in the goal below.\n"
                    f"GOAL:\n{goal}\n\n"
                    "Do not extract sellers yet. If multiple variants exist, choose the exact match."
                ),
            },
            status=StepStatus.PENDING,
        ),
        Step(
            step_id="step_3",
            action="Verify the opened page matches the exact requested product variant",
            capability="brain.verify_product_page",
            parameters={},
            status=StepStatus.PENDING,
        ),
        Step(
            step_id="step_4",
            action="Discover the multi-seller area and ensure it is visible",
            capability="brain.discover_seller_area",
            parameters={},
            status=StepStatus.PENDING,
        ),
        Step(
            step_id="step_5",
            action="Extract seller offers, normalize prices, and persist crash-safe partial results",
            capability="brain.extract_and_persist_offers",
            parameters={},
            status=StepStatus.PENDING,
        ),
        Step(
            step_id="step_6",
            action="Validate extracted offers and exclude invalid rows",
            capability="brain.validate_offers",
            parameters={},
            status=StepStatus.PENDING,
        ),
        Step(
            step_id="step_7",
            action="Write validated offers to Excel on the resolved Desktop path",
            capability="brain.write_excel",
            parameters={},
            status=StepStatus.PENDING,
        ),
        Step(
            step_id="step_8",
            action="Verify learning persistence + retrieval + application across Redis/Kafka/Qdrant",
            capability="brain.verify_learning_pipeline",
            parameters={},
            status=StepStatus.PENDING,
        ),
        Step(
            step_id="step_9",
            action="Write run report and artifacts (including learning logs and checksums)",
            capability="brain.write_run_report",
            parameters={},
            status=StepStatus.PENDING,
        ),
    ]

    from uuid import uuid4  # noqa: PLC0415

    return Plan(plan_id=str(uuid4()), goal=goal, steps=steps)


def verify_web_extraction_plan(plan: Plan) -> tuple[bool, list[str]]:
    errors: list[str] = []
    if not plan.steps:
        return False, ["no_steps"]

    capabilities = [str(step.capability) for step in plan.steps]
    if capabilities != _TEMPLATE_CAPABILITIES:
        errors.append("capability_sequence_mismatch")

    # Granularity checks: reject vague steps
    vague_markers = ("do the task", "do task", "complete the task", "انجام بده", "انجام بده این کار")
    for step in plan.steps:
        action = str(step.action or "").strip().lower()
        if not action:
            errors.append(f"empty_action:{step.step_id}")
            continue
        if any(marker in action for marker in vague_markers):
            errors.append(f"vague_action:{step.step_id}")

    # Logical order: navigate must come before extraction, write must come after validate.
    try:
        idx_nav = capabilities.index("web.navigate")
        idx_extract = capabilities.index("brain.extract_and_persist_offers")
        idx_write = capabilities.index("brain.write_excel")
        if idx_nav > idx_extract:
            errors.append("order_violation:navigate_after_extract")
        if idx_write < idx_extract:
            errors.append("order_violation:write_before_extract")
    except ValueError:
        errors.append("missing_required_steps")

    return (len(errors) == 0), errors


def template_capabilities() -> list[str]:
    return list(_TEMPLATE_CAPABILITIES)


def template_debug_summary(plan: Plan) -> dict[str, Any]:
    return {
        "plan_id": plan.plan_id,
        "step_count": len(plan.steps),
        "capabilities": [step.capability for step in plan.steps],
    }
