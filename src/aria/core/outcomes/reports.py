"""
Report Generator for ARIA Outcome Tracking.

Generates weekly and monthly reports in text/JSON/HTML formats.
"""

from __future__ import annotations

import json as json_mod
import logging
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from aria.core.outcomes.analyzer import OutcomeAnalyzer, get_analyzer

from aria.utils.storage_paths import bounded_storage_path, storage_component

logger = logging.getLogger(__name__)


def _utcnow_naive() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


class ReportGenerator:
    """Generates outcome reports in multiple formats."""

    def __init__(self, analyzer: OutcomeAnalyzer | None = None) -> None:
        self.analyzer = analyzer or get_analyzer()
        self.output_path = Path("data/outcomes/reports")
        try:
            from aria.config.settings import get_settings
            self.output_path = Path(get_settings().outcome_tracking.reports.output_path)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Failed to load reports output path from settings: %s", exc)
        self.output_path.mkdir(parents=True, exist_ok=True)

    def generate_weekly_report(self, end_date: datetime | None = None, format: str = "text") -> str | dict[str, Any]:
        end_date = end_date or _utcnow_naive()
        start_date = end_date - timedelta(days=7)
        funnel = self.analyzer.analyze_funnel(start_date, end_date)
        prev_funnel = self.analyzer.analyze_funnel(start_date - timedelta(days=7), start_date)
        score_analysis = self.analyzer.analyze_score_effectiveness()
        recommendation = self.analyzer.recommend_threshold()

        data: dict[str, Any] = {
            "report_type": "weekly",
            "period": {"start": start_date.isoformat(), "end": end_date.isoformat()},
            "funnel": {
                "applications": funnel.total_applications,
                "responses": funnel.with_response,
                "response_rate": round(funnel.response_rate * 100, 1),
                "interviews": funnel.with_interview,
                "interview_rate": round(funnel.interview_rate * 100, 1),
                "offers": funnel.with_offer,
                "offer_rate": round(funnel.offer_rate * 100, 1),
            },
            "comparison": {
                "prev_applications": prev_funnel.total_applications,
                "applications_change": funnel.total_applications - prev_funnel.total_applications,
                "interview_rate_change": round((funnel.interview_rate - prev_funnel.interview_rate) * 100, 1),
            },
            "score_analysis": [
                {"range": b.range_label, "applied": b.applied, "interview_rate": round(b.interview_rate * 100, 1)}
                for b in score_analysis
            ],
            "recommendation": {
                "current_threshold": recommendation.current_threshold if recommendation else None,
                "recommended_threshold": recommendation.recommended_threshold if recommendation else None,
                "rationale": recommendation.rationale if recommendation else None,
            },
            "generated_at": _utcnow_naive().isoformat(),
        }
        if format == "json":
            return data
        return self._render_text(data, "weekly")

    def generate_monthly_report(self, end_date: datetime | None = None, format: str = "text") -> str | dict[str, Any]:
        end_date = end_date or _utcnow_naive()
        start_date = end_date - timedelta(days=30)
        funnel = self.analyzer.analyze_funnel(start_date, end_date)
        weeks = []
        current = start_date
        while current < end_date:
            week_end = min(current + timedelta(days=7), end_date)
            wf = self.analyzer.analyze_funnel(current, week_end)
            weeks.append({"week_start": current.strftime("%Y-%m-%d"), "applications": wf.total_applications, "interview_rate": round(wf.interview_rate * 100, 1)})
            current = week_end
        feature_analysis = self.analyzer.analyze_feature_importance()
        data: dict[str, Any] = {
            "report_type": "monthly",
            "period": {"start": start_date.isoformat(), "end": end_date.isoformat()},
            "summary": {
                "total_applications": funnel.total_applications,
                "total_interviews": funnel.with_interview,
                "total_offers": funnel.with_offer,
                "overall_interview_rate": round(funnel.interview_rate * 100, 1),
                "overall_offer_rate": round(funnel.offer_rate * 100, 1),
            },
            "weekly_trend": weeks,
            "feature_analysis": {"most_predictive": feature_analysis.get("most_predictive"), "recommendation": feature_analysis.get("recommendation")},
            "generated_at": _utcnow_naive().isoformat(),
        }
        if format == "json":
            return data
        return self._render_text(data, "monthly")

    def _render_text(self, data: dict, report_type: str) -> str:
        period = data["period"]
        lines = [
            f"=== ARIA {report_type.title()} Outcome Report ===",
            f"Period: {period['start'][:10]} to {period['end'][:10]}",
            "",
        ]
        if report_type == "weekly":
            f = data["funnel"]
            lines += [
                f"Applications:  {f['applications']}",
                f"Responses:     {f['responses']} ({f['response_rate']}%)",
                f"Interviews:    {f['interviews']} ({f['interview_rate']}%)",
                f"Offers:        {f['offers']} ({f['offer_rate']}%)",
                "",
                "Score Effectiveness:",
            ]
            for b in data["score_analysis"]:
                if b["applied"] > 0:
                    lines.append(f"  {b['range']}: {b['interview_rate']}% interview rate ({b['applied']} applied)")
        else:
            s = data["summary"]
            lines += [
                f"Total Applications: {s['total_applications']}",
                f"Total Interviews:   {s['total_interviews']}",
                f"Total Offers:       {s['total_offers']}",
                f"Interview Rate:     {s['overall_interview_rate']}%",
            ]
        lines.append(f"\nGenerated: {data['generated_at'][:19]}")
        return "\n".join(lines)

    def save_report(self, report: str | dict, filename: str, format: str = "text") -> Path:
        ext = {"json": ".json", "html": ".html"}.get(format, ".txt")
        name = storage_component(filename)
        filepath = bounded_storage_path(self.output_path, f"{name}{ext}")
        if format == "json":
            with filepath.open("w", encoding="utf-8") as f:
                json_mod.dump(report, f, indent=2)
        else:
            with filepath.open("w", encoding="utf-8") as f:
                f.write(str(report))
        return filepath


def generate_and_save_weekly() -> Path:
    gen = ReportGenerator()
    report = gen.generate_weekly_report(format="text")
    return gen.save_report(report, f"weekly_{_utcnow_naive().strftime('%Y%m%d')}")


def generate_and_save_monthly() -> Path:
    gen = ReportGenerator()
    report = gen.generate_monthly_report(format="text")
    return gen.save_report(report, f"monthly_{_utcnow_naive().strftime('%Y%m')}")
