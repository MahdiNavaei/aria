from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace

from aria.core.matching.calibration import calibrate_thresholds


class _Status:
    def __init__(self, *, interview: bool = False, offer: bool = False) -> None:
        self._interview = interview
        self._offer = offer

    def is_interview(self) -> bool:
        return self._interview

    def is_offer(self) -> bool:
        return self._offer


def _settings(*, enabled: bool, min_samples: int) -> SimpleNamespace:
    calibration_cfg = SimpleNamespace(
        enabled=enabled,
        min_samples=min_samples,
        update_interval_days=7,
        target_interview_rate=0.30,
    )
    matching_cfg = SimpleNamespace(min_score_to_apply=75, calibration=calibration_cfg)
    return SimpleNamespace(matching=matching_cfg)


def _outcome(*, has_matching: bool, interview: bool = False, offer: bool = False) -> SimpleNamespace:
    return SimpleNamespace(
        created_at=datetime.now(UTC),
        matching_data={"score": 80} if has_matching else None,
        status=_Status(interview=interview, offer=offer),
    )


def test_calibration_returns_disabled_report(monkeypatch) -> None:
    import aria.core.matching.calibration as calibration_module

    monkeypatch.setattr(calibration_module, "get_settings", lambda: _settings(enabled=False, min_samples=50))

    report = calibrate_thresholds()

    assert report.current_threshold == 75
    assert report.recommended_threshold is None
    assert report.updated is False
    assert report.rationale == "Calibration disabled"


def test_calibration_reports_recommendation_with_sufficient_samples(monkeypatch) -> None:
    import aria.core.matching.calibration as calibration_module

    outcomes = [
        _outcome(has_matching=True, interview=True),
        _outcome(has_matching=True, offer=True),
        _outcome(has_matching=True),
    ]
    tracker = SimpleNamespace(list_all=lambda: outcomes)
    recommendation = SimpleNamespace(recommended_threshold=78, rationale="Higher precision at 78")
    analyzer = SimpleNamespace(recommend_threshold=lambda **_kwargs: recommendation)

    monkeypatch.setattr(calibration_module, "get_settings", lambda: _settings(enabled=True, min_samples=3))
    monkeypatch.setattr(calibration_module, "get_outcome_tracker", lambda: tracker)
    monkeypatch.setattr(calibration_module, "get_analyzer", lambda: analyzer)

    report = calibrate_thresholds()

    assert report.current_threshold == 75
    assert report.recommended_threshold == 78
    assert report.sample_count == 3
    assert report.interview_rate == (2 / 3)
    assert report.updated is False
    assert report.rationale == "Higher precision at 78"
