"""Deterministic context budgeting and pruning helpers."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any


@dataclass(slots=True)
class ContextBudget:
    """Character budgets for per-section context assembly."""

    max_total_chars: int = 8_000
    goal_chars: int = 800
    constraints_chars: int = 800
    working_chars: int = 1_800
    episodic_chars: int = 1_400
    skills_chars: int = 1_000
    policies_chars: int = 800
    knowledge_chars: int = 1_200
    max_list_items: int = 5


class ContextAssembler:
    """Builds bounded LLM context with deterministic priority pruning."""

    def __init__(self, budget: ContextBudget | None = None) -> None:
        self._budget = budget or ContextBudget()

    def assemble(
        self,
        *,
        goal: str,
        critical_constraints: list[str],
        working_recent: str,
        episodic: list[dict[str, Any]],
        skills: list[dict[str, Any]],
        policies: list[dict[str, Any]],
        knowledge: list[dict[str, Any]],
    ) -> dict[str, Any]:
        constraints_text = self._join_lines(critical_constraints, self._budget.constraints_chars)
        context = {
            "goal": self._trim_text(goal, self._budget.goal_chars),
            "constraints": constraints_text,
            "working": {"recent": self._trim_text(working_recent, self._budget.working_chars)},
            "episodic": self._trim_items(episodic, self._budget.episodic_chars),
            "skills": self._trim_items(skills, self._budget.skills_chars),
            "policies": self._trim_items(policies, self._budget.policies_chars),
            "knowledge": self._trim_items(knowledge, self._budget.knowledge_chars),
        }
        self._enforce_total_budget(context)
        assembled_chars = self._estimate_chars(context)
        context["_meta"] = {
            "max_total_chars": self._budget.max_total_chars,
            "assembled_chars": assembled_chars,
            "section_order": [
                "goal",
                "constraints",
                "working",
                "episodic",
                "skills",
                "policies",
                "knowledge",
            ],
        }
        return context

    @staticmethod
    def _trim_text(text: str, limit: int) -> str:
        raw = str(text or "").strip()
        if limit <= 0 or len(raw) <= limit:
            return raw
        if limit < 16:
            return raw[:limit]
        head = max(8, int(limit * 0.7))
        tail = max(4, limit - head - 3)
        return f"{raw[:head]}...{raw[-tail:]}"

    def _trim_items(self, items: list[dict[str, Any]], budget_chars: int) -> list[dict[str, Any]]:
        if not isinstance(items, list):
            return []
        out: list[dict[str, Any]] = []
        used = 0
        for item in items[: self._budget.max_list_items]:
            if not isinstance(item, dict):
                continue
            encoded = json.dumps(item, ensure_ascii=False, sort_keys=True, default=str)
            if used >= budget_chars:
                break
            remaining = max(0, budget_chars - used)
            if len(encoded) > remaining:
                trimmed = self._trim_text(encoded, remaining)
                out.append({"summary": trimmed})
                used = budget_chars
                break
            out.append(item)
            used += len(encoded)
        return out

    def _enforce_total_budget(self, context: dict[str, Any]) -> None:
        order = ["knowledge", "policies", "skills", "episodic"]
        attempts = 0
        while self._estimate_chars(context) > self._budget.max_total_chars and attempts < 64:
            attempts += 1
            before = self._estimate_chars(context)
            changed = False
            for key in order:
                value = context.get(key)
                if isinstance(value, list) and value:
                    value.pop()
                    changed = True
                    if self._estimate_chars(context) <= self._budget.max_total_chars:
                        return
            if not changed:
                recent = context.get("working", {}).get("recent", "")
                if isinstance(recent, str) and len(recent) > 64:
                    context["working"]["recent"] = self._trim_text(recent, max(24, len(recent) // 2))
                    changed = True
                elif isinstance(context.get("constraints"), str) and context["constraints"]:
                    constraints = str(context["constraints"])
                    context["constraints"] = self._trim_text(constraints, max(24, len(constraints) // 2))
                    changed = True
                elif isinstance(context.get("goal"), str) and context["goal"]:
                    goal = str(context["goal"])
                    context["goal"] = self._trim_text(goal, max(24, len(goal) // 2))
                    changed = True
            after = self._estimate_chars(context)
            if not changed or after >= before:
                break

    @staticmethod
    def _join_lines(lines: list[str], limit: int) -> str:
        text = "\n".join(f"- {line}" for line in lines if str(line).strip())
        return ContextAssembler._trim_text(text, limit)

    @staticmethod
    def _estimate_chars(payload: dict[str, Any]) -> int:
        try:
            return len(json.dumps(payload, ensure_ascii=False, sort_keys=True, default=str))
        except Exception:
            return len(str(payload))
