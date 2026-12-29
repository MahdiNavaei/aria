"""File-change to eval-subset routing logic for CI gates."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class EvalSubsetSelection:
    """Computed subset selection for changed files."""

    subset: str
    reasons: list[str]


def detect_subset_for_changes(changed_files: list[str]) -> EvalSubsetSelection:
    """Map changed paths to required eval subset."""

    normalized = [item.replace("\\", "/").strip() for item in changed_files if item.strip()]
    reasons: list[str] = []
    subset = "fast"

    if any(path.startswith(("policies/", "config/policy_wall", "contracts/policy_wall")) for path in normalized):
        subset = "policy"
        reasons.append("policy artifacts changed")

    if any(path.startswith("src/aria/core/brain/") for path in normalized):
        subset = "graph"
        reasons.append("brain graph/runtime changed")

    if any(path.startswith(("src/aria/core/hand/", "src/aria/adapters/")) for path in normalized):
        subset = "adapter"
        reasons.append("execution adapters changed")

    if any(path.startswith(("src/aria/core/learning_artifacts/", "contracts/learning_artifacts/")) for path in normalized):
        subset = "learning"
        reasons.append("learning artifacts changed")

    if any(path.startswith("evals/") for path in normalized):
        subset = "golden"
        reasons.append("eval definitions changed")

    if not reasons:
        reasons.append("default fast subset")
    return EvalSubsetSelection(subset=subset, reasons=reasons)
