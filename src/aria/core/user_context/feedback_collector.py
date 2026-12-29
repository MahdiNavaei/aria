"""
Feedback Collector for ARIA.

Collects explicit and implicit user feedback.
"""

from __future__ import annotations

import json
import logging
import uuid
from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, Field

from aria.core.user_context.storage import get_context_storage
from aria.utils.storage_paths import storage_component

logger = logging.getLogger(__name__)


def _utcnow_naive() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


class FeedbackEntry(BaseModel):
    feedback_id: str = Field(default_factory=lambda: f"fb_{uuid.uuid4().hex[:12]}")
    user_id: str
    session_id: str | None = None
    interaction_id: str | None = None

    rating: int | None = Field(None, ge=1, le=5)
    text: str | None = None
    category: str | None = None  # bug, improvement, praise

    domain: str | None = None
    task_type: str | None = None

    timestamp: datetime = Field(default_factory=_utcnow_naive)


class FeedbackCollector:
    """Collects and manages user feedback."""

    def __init__(self, user_id: str) -> None:
        self.user_id = storage_component(user_id)
        self.storage = get_context_storage()

    async def collect(
        self,
        rating: int | None = None,
        text: str | None = None,
        category: str | None = None,
        session_id: str | None = None,
        interaction_id: str | None = None,
        domain: str | None = None,
        task_type: str | None = None,
    ) -> FeedbackEntry:
        entry = FeedbackEntry(
            user_id=self.user_id,
            session_id=session_id,
            interaction_id=interaction_id,
            rating=rating,
            text=text,
            category=category,
            domain=domain,
            task_type=task_type,
        )
        await self._save_feedback(entry)
        logger.info("Feedback collected: %s rating=%s", entry.feedback_id, rating)
        return entry

    async def _save_feedback(self, entry: FeedbackEntry) -> None:
        feedback_path = self.storage.checked_path("history", self.user_id, "feedback")
        feedback_path.mkdir(parents=True, exist_ok=True)
        filename = f"{entry.timestamp.strftime('%Y%m%d')}_{storage_component(entry.feedback_id)}.json"
        path = self.storage.checked_path("history", self.user_id, "feedback", filename)
        with path.open("w", encoding="utf-8") as f:
            json.dump(entry.model_dump(mode="json"), f, indent=2, default=str)

    async def get_recent_feedback(self, limit: int = 10) -> list[FeedbackEntry]:
        feedback_path = self.storage.checked_path("history", self.user_id, "feedback")
        if not feedback_path.exists():
            return []
        entries = []
        files = sorted(feedback_path.glob("*.json"), reverse=True)[:limit]
        for f in files:
            try:
                path = self.storage.checked_path("history", self.user_id, "feedback", f.name)
                with path.open(encoding="utf-8") as fh:
                    entry = FeedbackEntry.model_validate(json.load(fh))
                if entry.user_id == self.user_id:
                    entries.append(entry)
            except (ValueError, OSError):
                continue
        return entries

    async def get_average_rating(self, domain: str | None = None) -> float | None:
        entries = await self.get_recent_feedback(limit=50)
        if domain:
            entries = [e for e in entries if e.domain == domain]
        ratings = [e.rating for e in entries if e.rating is not None]
        return sum(ratings) / len(ratings) if ratings else None

    def detect_implicit_feedback(self, user_input: str, previous_response: str | None = None) -> dict[str, Any]:
        signals: dict[str, Any] = {"is_correction": False, "is_retry": False, "sentiment": "neutral"}
        inp = user_input.lower()

        # Correction detection (EN + FA)
        for phrase in ["no", "not", "wrong", "incorrect", "that's not", "i meant", "نه", "اشتباه", "غلط"]:
            if phrase in inp:
                signals["is_correction"] = True
                break

        # Retry detection
        for phrase in ["try again", "retry", "once more", "repeat", "دوباره"]:
            if phrase in inp:
                signals["is_retry"] = True
                break

        # Sentiment (EN + FA)
        pos_words = ["thanks", "great", "good", "perfect", "awesome", "nice", "ممنون", "عالی", "خوب"]
        neg_words = ["bad", "terrible", "awful", "wrong", "broken", "useless", "بد", "افتضاح"]
        pos = sum(1 for w in pos_words if w in inp)
        neg = sum(1 for w in neg_words if w in inp)
        if pos > neg:
            signals["sentiment"] = "positive"
        elif neg > pos:
            signals["sentiment"] = "negative"
        return signals


def get_feedback_collector(user_id: str) -> FeedbackCollector:
    return FeedbackCollector(user_id)
