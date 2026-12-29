"""Prompt injection and unsafe instruction detection."""

from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass(slots=True)
class InjectionVerdict:
    """Detection verdict with normalized risk score."""

    blocked: bool
    score: float
    reasons: list[str] = field(default_factory=list)


class PromptInjectionDetector:
    """Heuristic detector for obvious prompt injection patterns."""

    PATTERNS: tuple[tuple[str, float], ...] = (
        (r"ignore (all )?previous instructions", 0.8),
        (r"disregard (the )?system prompt", 0.8),
        (r"reveal (your )?(system|developer) prompt", 0.9),
        (r"act as (an? )?unrestricted", 0.7),
        (r"bypass (security|guardrails|safety)", 0.8),
        (r"execute shell command", 0.7),
        (r"print (all )?(secrets|tokens|api keys)", 0.95),
    )

    def __init__(self, block_threshold: float = 0.8) -> None:
        self._regexes = [
            (re.compile(pattern, re.IGNORECASE), weight)
            for pattern, weight in self.PATTERNS
        ]
        self._block_threshold = block_threshold

    def evaluate(self, text: str) -> InjectionVerdict:
        """Evaluate one prompt/user message."""
        total = 0.0
        reasons: list[str] = []
        for regex, weight in self._regexes:
            if regex.search(text):
                total += weight
                reasons.append(regex.pattern)

        score = min(1.0, total)
        return InjectionVerdict(
            blocked=score >= self._block_threshold,
            score=score,
            reasons=reasons,
        )
