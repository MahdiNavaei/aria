"""
Outcome Tracker for ARIA.

Manages application outcomes with JSON file persistence.
"""

from __future__ import annotations

import json
import logging
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Iterator

from aria.core.outcomes.schema import (
    ApplicationOutcome,
    FeedbackData,
    OutcomeStatus,
    StatusSource,
    create_outcome,
)

logger = logging.getLogger(__name__)


def _utcnow_naive() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


def _normalize_naive_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value
    return value.astimezone(UTC).replace(tzinfo=None)


class OutcomeTracker:
    """Tracks and manages application outcomes with JSON persistence."""

    def __init__(self, storage_path: str | None = None) -> None:
        self.no_reply_days = 30

        if storage_path:
            # Explicit path takes precedence
            self.storage_path = Path(storage_path)
        else:
            # Try to load from config
            try:
                from aria.config.settings import get_settings
                settings = get_settings()
                if hasattr(settings, "outcome_tracking"):
                    self.storage_path = Path(settings.outcome_tracking.storage_path)
                    self.no_reply_days = settings.outcome_tracking.no_reply_after_days
                else:
                    self.storage_path = Path("data/outcomes")
            except Exception:
                self.storage_path = Path("data/outcomes")
        self.storage_path.mkdir(parents=True, exist_ok=True)

        self._index_path = self.storage_path / "index.json"
        self._index: dict[str, str] = {}  # outcome_id -> filename
        self._app_index: dict[str, str] = {}  # application_id -> outcome_id
        self._load_index()

    def _load_index(self) -> None:
        if self._index_path.exists():
            try:
                with open(self._index_path) as f:
                    data = json.load(f)
                    self._index = data.get("outcomes", data) if isinstance(data, dict) else {}
                    self._app_index = data.get("applications", {}) if isinstance(data, dict) else {}
            except Exception as e:
                logger.error(f"Error loading index: {e}")
                self._rebuild_index()
        else:
            self._rebuild_index()

    def _rebuild_index(self) -> None:
        self._index = {}
        self._app_index = {}
        for file in self.storage_path.glob("outcome_*.json"):
            try:
                with open(file) as f:
                    data = json.load(f)
                    oid = data.get("outcome_id", "")
                    self._index[oid] = file.name
                    aid = data.get("application_id", "")
                    if aid:
                        self._app_index[aid] = oid
            except Exception as e:
                logger.error(f"Error reading {file}: {e}")
        self._save_index()

    def _save_index(self) -> None:
        with open(self._index_path, "w") as f:
            json.dump({"outcomes": self._index, "applications": self._app_index}, f, indent=2)

    def _outcome_path(self, outcome_id: str) -> Path:
        filename = self._index.get(outcome_id)
        if filename:
            return self.storage_path / filename
        return self.storage_path / f"{outcome_id}.json"

    # ===== CRUD =====

    def create(
        self,
        application_id: str,
        job_url: str | None = None,
        company_name: str | None = None,
        job_title: str | None = None,
        platform: str | None = None,
        matching_score: float | None = None,
        matching_label: str | None = None,
        matching_decision: str = "apply",
    ) -> ApplicationOutcome:
        outcome = create_outcome(
            application_id=application_id,
            job_url=job_url,
            company_name=company_name,
            job_title=job_title,
            platform=platform,
            matching_score=matching_score,
            matching_label=matching_label,
            matching_decision=matching_decision,
        )
        self._save(outcome)
        logger.info("Outcome created: %s for app %s", outcome.outcome_id, application_id)
        return outcome

    def get(self, outcome_id: str) -> ApplicationOutcome | None:
        path = self._outcome_path(outcome_id)
        if not path.exists():
            return None
        try:
            with open(path) as f:
                return ApplicationOutcome.model_validate(json.load(f))
        except Exception as e:
            logger.error(f"Error loading outcome {outcome_id}: {e}")
            return None

    def get_by_application(self, application_id: str) -> ApplicationOutcome | None:
        """O(1) lookup by application_id via index."""
        oid = self._app_index.get(application_id)
        if oid:
            return self.get(oid)
        # Fallback linear scan
        for outcome in self.list_all():
            if outcome.application_id == application_id:
                return outcome
        return None

    def update(
        self,
        outcome_id: str,
        new_status: OutcomeStatus,
        source: StatusSource = StatusSource.MANUAL,
        notes: str | None = None,
    ) -> ApplicationOutcome | None:
        outcome = self.get(outcome_id)
        if not outcome:
            return None
        old_status = outcome.status
        outcome.update_status(new_status, source, notes)
        self._save(outcome)
        logger.info("Outcome %s: %s -> %s", outcome_id, old_status.value, new_status.value)
        return outcome

    def update_feedback(
        self,
        outcome_id: str,
        rejection_reason: str | None = None,
        user_notes: str | None = None,
        would_apply_again: bool | None = None,
    ) -> ApplicationOutcome | None:
        outcome = self.get(outcome_id)
        if not outcome:
            return None
        if outcome.feedback is None:
            outcome.feedback = FeedbackData()
        if rejection_reason is not None:
            outcome.feedback.rejection_reason = rejection_reason
        if user_notes is not None:
            outcome.feedback.user_notes = user_notes
        if would_apply_again is not None:
            outcome.feedback.would_apply_again = would_apply_again
        outcome.updated_at = _utcnow_naive()
        self._save(outcome)
        return outcome

    def delete(self, outcome_id: str) -> bool:
        path = self._outcome_path(outcome_id)
        if path.exists():
            path.unlink()
            # Clean up indices
            app_id = None
            for aid, oid in self._app_index.items():
                if oid == outcome_id:
                    app_id = aid
                    break
            if app_id:
                del self._app_index[app_id]
            self._index.pop(outcome_id, None)
            self._save_index()
            return True
        return False

    def _save(self, outcome: ApplicationOutcome) -> None:
        path = self._outcome_path(outcome.outcome_id)
        with open(path, "w") as f:
            json.dump(outcome.model_dump(mode="json"), f, indent=2, default=str)
        self._index[outcome.outcome_id] = path.name
        self._app_index[outcome.application_id] = outcome.outcome_id
        self._save_index()

    # ===== Query Methods =====

    def list_all(self) -> Iterator[ApplicationOutcome]:
        for filename in list(self._index.values()):
            path = self.storage_path / filename
            if path.exists():
                try:
                    with open(path) as f:
                        yield ApplicationOutcome.model_validate(json.load(f))
                except Exception as e:
                    logger.error(f"Error loading {filename}: {e}")

    def list_by_status(self, status: OutcomeStatus) -> Iterator[ApplicationOutcome]:
        for outcome in self.list_all():
            if outcome.status == status:
                yield outcome

    def list_by_date_range(self, start: datetime, end: datetime | None = None) -> Iterator[ApplicationOutcome]:
        normalized_start = _normalize_naive_utc(start)
        normalized_end = _normalize_naive_utc(end or _utcnow_naive())
        for outcome in self.list_all():
            created_at = _normalize_naive_utc(outcome.created_at)
            if normalized_start <= created_at <= normalized_end:
                yield outcome

    def list_by_company(self, company_name: str) -> Iterator[ApplicationOutcome]:
        lower = company_name.lower()
        for outcome in self.list_all():
            if outcome.company_name and lower in outcome.company_name.lower():
                yield outcome

    def list_pending(self) -> Iterator[ApplicationOutcome]:
        for outcome in self.list_all():
            if not outcome.is_resolved():
                yield outcome

    def list_successful(self) -> Iterator[ApplicationOutcome]:
        for outcome in self.list_all():
            if outcome.is_success():
                yield outcome

    # ===== Maintenance =====

    def check_no_reply(self) -> list[ApplicationOutcome]:
        threshold = _utcnow_naive() - timedelta(days=self.no_reply_days)
        updated = []
        for outcome in list(self.list_by_status(OutcomeStatus.APPLIED)):
            if outcome.timeline and _normalize_naive_utc(outcome.timeline.applied_at) < threshold:
                self.update(
                    outcome.outcome_id,
                    OutcomeStatus.NO_REPLY,
                    StatusSource.INFERRED,
                    f"No response after {self.no_reply_days} days",
                )
                updated.append(outcome)
        return updated

    def get_stats(self) -> dict:
        stats: dict = {"total": 0, "by_status": {}, "success_count": 0, "pending_count": 0}
        for outcome in self.list_all():
            stats["total"] += 1
            key = outcome.status.value
            stats["by_status"][key] = stats["by_status"].get(key, 0) + 1
            if outcome.is_success():
                stats["success_count"] += 1
            if not outcome.is_resolved():
                stats["pending_count"] += 1
        stats["success_rate"] = stats["success_count"] / stats["total"] if stats["total"] > 0 else 0.0
        return stats

    def count(self) -> int:
        return len(self._index)


# Singleton
_tracker: OutcomeTracker | None = None


def get_outcome_tracker() -> OutcomeTracker:
    global _tracker
    if _tracker is None:
        _tracker = OutcomeTracker()
    return _tracker
