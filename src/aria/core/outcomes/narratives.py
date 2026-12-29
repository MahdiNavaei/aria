"""
Value Narratives for ARIA.

Generates periodic summaries of what ARIA did and what value was created.
Maintains shared mental model with user (Persian text).
"""

from __future__ import annotations

from datetime import UTC, datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field

from aria.core.outcomes.taxonomy import OutcomeTaxonomyTracker


def _utcnow_naive() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


class NarrativePeriod(str, Enum):
    SESSION = "session"
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"


class NarrativeSection(BaseModel):
    title: str
    content: str
    metrics: dict[str, Any] = Field(default_factory=dict)
    highlights: list[str] = Field(default_factory=list)


class ValueNarrative(BaseModel):
    narrative_id: str
    period: NarrativePeriod
    period_start: datetime
    period_end: datetime
    generated_at: datetime = Field(default_factory=_utcnow_naive)
    summary: str
    what_was_done: NarrativeSection
    what_changed: NarrativeSection
    what_was_learned: NarrativeSection
    what_comes_next: NarrativeSection
    overall_metrics: dict[str, Any] = Field(default_factory=dict)


class NarrativeGenerator:
    """Generates value narratives from outcome data."""

    def __init__(self, taxonomy_tracker: OutcomeTaxonomyTracker) -> None:
        self._tracker = taxonomy_tracker

    def generate_narrative(
        self,
        period: NarrativePeriod,
        period_start: datetime,
        period_end: datetime,
        learned_skills: list[str] | None = None,
        suggestions: list[str] | None = None,
    ) -> ValueNarrative:
        summary = self._tracker.get_value_summary()
        return ValueNarrative(
            narrative_id=f"{period.value}_{period_start.isoformat()[:10]}",
            period=period,
            period_start=period_start,
            period_end=period_end,
            summary=self._one_liner(summary, period),
            what_was_done=self._what_was_done(summary),
            what_changed=self._what_changed(summary),
            what_was_learned=self._what_learned(learned_skills or []),
            what_comes_next=self._what_next(suggestions or []),
            overall_metrics=summary,
        )

    def _what_was_done(self, s: dict[str, Any]) -> NarrativeSection:
        a = s.get("actions", {})
        o = s.get("outputs", {})
        return NarrativeSection(
            title="\u0686\u0647 \u06a9\u0627\u0631\u0647\u0627\u06cc\u06cc \u0627\u0646\u062c\u0627\u0645 \u0634\u062f",
            content=f"\u062f\u0631 \u0627\u06cc\u0646 \u062f\u0648\u0631\u0647\u060c {a.get('total', 0)} \u0627\u0642\u062f\u0627\u0645 \u0627\u0646\u062c\u0627\u0645 \u0634\u062f \u06a9\u0647 {a.get('completed', 0)} \u0645\u0648\u0631\u062f \u0645\u0648\u0641\u0642 \u0628\u0648\u062f\u0646\u062f. {o.get('total', 0)} \u062e\u0631\u0648\u062c\u06cc \u062a\u0648\u0644\u06cc\u062f \u0634\u062f.",
            metrics={"total_actions": a.get("total", 0), "success_rate": f"{a.get('success_rate', 0)*100:.0f}%"},
            highlights=[f"\u2705 {a.get('completed', 0)} \u0627\u0642\u062f\u0627\u0645 \u0645\u0648\u0641\u0642"] if a.get("completed", 0) > 0 else [],
        )

    def _what_changed(self, s: dict[str, Any]) -> NarrativeSection:
        out = s.get("outcomes", {})
        imp = s.get("impacts", {})
        highlights = []
        if imp.get("time_saved_hours", 0) > 0:
            highlights.append(f"\u23f1\ufe0f {imp['time_saved_hours']} \u0633\u0627\u0639\u062a \u0632\u0645\u0627\u0646 \u0630\u062e\u06cc\u0631\u0647 \u0634\u062f")
        if imp.get("monetary_value", 0) > 0:
            highlights.append(f"\U0001f4b0 \u0627\u0631\u0632\u0634 \u0645\u0627\u0644\u06cc: ${imp['monetary_value']:,.0f}")
        return NarrativeSection(
            title="\u0686\u0647 \u0686\u06cc\u0632\u06cc \u062a\u063a\u06cc\u06cc\u0631 \u06a9\u0631\u062f",
            content=f"\u0627\u0632 {out.get('total', 0)} \u0646\u062a\u06cc\u062c\u0647\u060c {out.get('positive', 0)} \u0645\u0648\u0631\u062f \u0645\u062b\u0628\u062a \u0628\u0648\u062f\u0646\u062f.",
            metrics={"positive_rate": f"{out.get('positive_rate', 0)*100:.0f}%"},
            highlights=highlights,
        )

    def _what_learned(self, skills: list[str]) -> NarrativeSection:
        if not skills:
            return NarrativeSection(title="\u0686\u0647 \u0686\u06cc\u0632\u06cc \u06cc\u0627\u062f \u06af\u0631\u0641\u062a\u0647 \u0634\u062f", content="\u0647\u06cc\u0686 skill \u062c\u062f\u06cc\u062f\u06cc \u062f\u0631 \u0627\u06cc\u0646 \u062f\u0648\u0631\u0647 \u06cc\u0627\u062f \u06af\u0631\u0641\u062a\u0647 \u0646\u0634\u062f.", metrics={"skills_learned": 0})
        return NarrativeSection(
            title="\u0686\u0647 \u0686\u06cc\u0632\u06cc \u06cc\u0627\u062f \u06af\u0631\u0641\u062a\u0647 \u0634\u062f",
            content=f"{len(skills)} skill \u062c\u062f\u06cc\u062f \u06cc\u0627\u062f \u06af\u0631\u0641\u062a\u0647 \u0634\u062f.",
            metrics={"skills_learned": len(skills)},
            highlights=[f"\U0001f393 {s}" for s in skills[:5]],
        )

    def _what_next(self, suggestions: list[str]) -> NarrativeSection:
        if not suggestions:
            return NarrativeSection(title="\u0642\u062f\u0645\u200c\u0647\u0627\u06cc \u0628\u0639\u062f\u06cc", content="\u067e\u06cc\u0634\u0646\u0647\u0627\u062f\u06cc \u0648\u062c\u0648\u062f \u0646\u062f\u0627\u0631\u062f.", metrics={"suggestions_count": 0})
        return NarrativeSection(
            title="\u0642\u062f\u0645\u200c\u0647\u0627\u06cc \u0628\u0639\u062f\u06cc",
            content=f"{len(suggestions)} \u067e\u06cc\u0634\u0646\u0647\u0627\u062f \u0628\u0631\u0627\u06cc \u0628\u0647\u0628\u0648\u062f.",
            metrics={"suggestions_count": len(suggestions)},
            highlights=[f"\U0001f4a1 {s}" for s in suggestions[:5]],
        )

    def _one_liner(self, s: dict[str, Any], period: NarrativePeriod) -> str:
        a = s.get("actions", {})
        o = s.get("outcomes", {})
        names = {NarrativePeriod.SESSION: "\u0627\u06cc\u0646 \u062c\u0644\u0633\u0647", NarrativePeriod.DAILY: "\u0627\u0645\u0631\u0648\u0632", NarrativePeriod.WEEKLY: "\u0627\u06cc\u0646 \u0647\u0641\u062a\u0647", NarrativePeriod.MONTHLY: "\u0627\u06cc\u0646 \u0645\u0627\u0647"}
        return f"{names.get(period, '')}: {a.get('completed', 0)} \u0627\u0642\u062f\u0627\u0645 \u0645\u0648\u0641\u0642\u060c {o.get('positive', 0)} \u0646\u062a\u06cc\u062c\u0647 \u0645\u062b\u0628\u062a"


async def generate_session_narrative(tracker: OutcomeTaxonomyTracker, session_start: datetime, learned_skills: list[str] | None = None) -> ValueNarrative:
    gen = NarrativeGenerator(tracker)
    return gen.generate_narrative(
        NarrativePeriod.SESSION,
        session_start,
        datetime.now(UTC),
        learned_skills,
    )
