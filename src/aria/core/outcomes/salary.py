"""
Illustrative Salary Model for ARIA.

Local-first scenario estimates, not live market data or sampled salary statistics.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import Enum
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from aria.utils.storage_paths import bounded_storage_path

logger = logging.getLogger(__name__)


class SalaryPeriod(str, Enum):
    HOURLY = "hourly"
    MONTHLY = "monthly"
    YEARLY = "yearly"


class MarketPosition(str, Enum):
    WELL_BELOW = "well_below"
    BELOW = "below"
    AT_MARKET = "at_market"
    ABOVE = "above"
    WELL_ABOVE = "well_above"


class SalaryTrend(str, Enum):
    INCREASING = "increasing"
    STABLE = "stable"
    DECREASING = "decreasing"


class SalaryRange(BaseModel):
    min: float
    max: float
    median: float
    p25: float
    p50: float
    p75: float
    p90: float
    currency: str = "USD"
    period: SalaryPeriod = SalaryPeriod.YEARLY
    provenance: str = "illustrative_heuristic"
    verified_market_data: bool = False

    def format(self) -> str:
        sfx = {SalaryPeriod.YEARLY: "/year", SalaryPeriod.MONTHLY: "/month", SalaryPeriod.HOURLY: "/hour"}[self.period]
        return f"Illustrative estimate: ${self.p50:,.0f}{sfx} (range: ${self.p25:,.0f} - ${self.p75:,.0f})"


class SalaryQuery(BaseModel):
    role: str
    skills: list[str] = Field(default_factory=list)
    experience_years: int = 3
    location: str = "United States"
    company_size: str = "medium"

    def normalize(self) -> SalaryQuery:
        return SalaryQuery(role=self.role.lower().strip(), skills=[s.lower().strip() for s in self.skills], experience_years=max(0, min(30, self.experience_years)), location=self.location.lower().strip(), company_size=self.company_size.lower().strip())


@dataclass
class SalaryInsight:
    query: SalaryQuery
    range: SalaryRange
    your_position: MarketPosition
    position_percentile: float
    comparison_text: str
    top_paying_skills: list[tuple[str, float]]
    trend: SalaryTrend | None
    trend_percent: float | None
    data_freshness: datetime | None
    sample_size: int | None
    confidence: float | None

    def get_negotiation_tips(self) -> list[str]:
        tips = []
        if self.your_position in (MarketPosition.WELL_BELOW, MarketPosition.BELOW):
            tips.append(f"Against this illustrative estimate, your salary is lower. Validate current local market evidence before targeting ${self.range.p50:,.0f}.")
        if self.top_paying_skills:
            s, p = self.top_paying_skills[0]
            tips.append(f"The illustrative model assigns a +{p:.0f}% premium to {s}; this is not observed salary evidence.")
        if self.trend == SalaryTrend.INCREASING and self.trend_percent is not None:
            tips.append(f"Salaries trending up ({self.trend_percent:+.1f}% YoY). Good time to negotiate.")
        return tips


class LocalSalaryProvider:
    """Local salary data provider using bundled dataset."""

    DEFAULT_PATH = Path("data/salary_data.json")

    def __init__(self, data_path: Path | None = None) -> None:
        # Explicit data_path is a trusted local configuration, never an API field.
        self._path = (
            data_path.resolve(strict=False) if data_path is not None
            else bounded_storage_path(self.DEFAULT_PATH.parent, self.DEFAULT_PATH.name)
        )
        self._data: dict[str, Any] = {}
        self._skills_premium: dict[str, float] = {}
        self._loaded = False

    def load(self) -> bool:
        if not self._path.exists():
            self._create_default()
            return True
        try:
            with self._path.open(encoding="utf-8") as f:
                raw = json.load(f)
            self._data = raw.get("roles", {})
            self._skills_premium = raw.get("skill_premiums", {})
            self._loaded = True
            return True
        except Exception as e:
            logger.error(f"Failed to load salary data: {e}")
            self._create_default()
            return True

    def get_salary_range(self, query: SalaryQuery) -> SalaryRange | None:
        if not self._loaded:
            self.load()
        q = query.normalize()
        role_data = self._find_role(q.role)
        if not role_data:
            return None
        base = role_data.get("base", {})
        mult = self._exp_mult(q.experience_years, role_data.get("experience_curve", {})) * self._loc_mult(q.location) * self._size_mult(q.company_size)
        return SalaryRange(
            min=base.get("min", 50000) * mult, max=base.get("max", 150000) * mult,
            median=base.get("median", 80000) * mult,
            p25=base.get("p25", 65000) * mult, p50=base.get("p50", 80000) * mult,
            p75=base.get("p75", 100000) * mult, p90=base.get("p90", 130000) * mult,
        )

    def get_skills_premium(self, skills: list[str], base_role: str = "") -> dict[str, float]:
        if not self._loaded:
            self.load()
        return {s: self._skills_premium[s.lower()] for s in skills if s.lower() in self._skills_premium}

    def _find_role(self, role: str) -> dict | None:
        if role in self._data:
            return self._data[role]
        for key, data in self._data.items():
            if role in key or key in role:
                return data
            for alias in data.get("aliases", []):
                if role == alias.lower():
                    return data
        return None

    def _exp_mult(self, years: int, curve: dict) -> float:
        if not curve:
            curve = {"0": 0.7, "2": 0.85, "5": 1.0, "10": 1.3, "15": 1.5, "20": 1.6}
        pts = sorted((int(k), v) for k, v in curve.items())
        for i, (y, m) in enumerate(pts):
            if years <= y:
                if i == 0:
                    return m
                py, pm = pts[i - 1]
                return pm + (years - py) / (y - py) * (m - pm)
        return pts[-1][1]

    def _loc_mult(self, loc: str) -> float:
        factors = {"san francisco": 1.4, "new york": 1.3, "seattle": 1.25, "los angeles": 1.15, "austin": 1.05, "united states": 1.0, "remote": 0.95, "canada": 0.85, "united kingdom": 0.9, "germany": 0.85, "india": 0.35, "iran": 0.15}
        if loc in factors:
            return factors[loc]
        for k, v in factors.items():
            if k in loc or loc in k:
                return v
        return 1.0

    def _size_mult(self, size: str) -> float:
        return {"startup": 0.85, "small": 0.9, "medium": 1.0, "large": 1.1, "enterprise": 1.15}.get(size, 1.0)

    def _create_default(self) -> None:
        default = {
            "roles": {
                "software engineer": {"aliases": ["developer", "programmer", "swe", "backend engineer", "frontend engineer"], "base": {"min": 70000, "max": 200000, "median": 110000, "p25": 85000, "p50": 110000, "p75": 145000, "p90": 180000}, "experience_curve": {"0": 0.7, "2": 0.85, "5": 1.0, "10": 1.35, "15": 1.55}},
                "data scientist": {"aliases": ["ml engineer", "machine learning engineer", "ai engineer"], "base": {"min": 80000, "max": 220000, "median": 130000, "p25": 100000, "p50": 130000, "p75": 165000, "p90": 200000}},
                "product manager": {"aliases": ["pm", "product owner"], "base": {"min": 85000, "max": 200000, "median": 125000, "p25": 100000, "p50": 125000, "p75": 155000, "p90": 185000}},
                "devops engineer": {"aliases": ["sre", "platform engineer", "cloud engineer"], "base": {"min": 80000, "max": 210000, "median": 120000, "p25": 95000, "p50": 120000, "p75": 155000, "p90": 190000}},
                "data engineer": {"aliases": ["etl developer", "data platform"], "base": {"min": 75000, "max": 195000, "median": 115000, "p25": 90000, "p50": 115000, "p75": 150000, "p90": 180000}},
                "ux designer": {"aliases": ["ui designer", "product designer", "ui/ux"], "base": {"min": 65000, "max": 170000, "median": 100000, "p25": 80000, "p50": 100000, "p75": 130000, "p90": 155000}},
                "qa engineer": {"aliases": ["test engineer", "sdet", "quality assurance"], "base": {"min": 60000, "max": 160000, "median": 90000, "p25": 72000, "p50": 90000, "p75": 115000, "p90": 145000}},
                "project manager": {"aliases": ["scrum master", "agile coach"], "base": {"min": 70000, "max": 175000, "median": 105000, "p25": 85000, "p50": 105000, "p75": 135000, "p90": 160000}},
                "security engineer": {"aliases": ["cybersecurity", "infosec"], "base": {"min": 85000, "max": 220000, "median": 130000, "p25": 105000, "p50": 130000, "p75": 165000, "p90": 200000}},
                "mobile developer": {"aliases": ["ios developer", "android developer", "flutter developer"], "base": {"min": 75000, "max": 200000, "median": 115000, "p25": 90000, "p50": 115000, "p75": 150000, "p90": 185000}},
            },
            "skill_premiums": {
                "python": 5, "aws": 10, "kubernetes": 15, "machine learning": 15, "rust": 20, "go": 12, "react": 5, "typescript": 8, "system design": 10, "docker": 8, "terraform": 12, "graphql": 7, "java": 5, "c++": 10, "scala": 15,
            },
            "provenance": "illustrative_heuristic",
            "verified_market_data": False,
        }
        self._data = default["roles"]
        self._skills_premium = default["skill_premiums"]
        self._loaded = True
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            with self._path.open("w", encoding="utf-8") as f:
                json.dump(default, f, indent=2)
        except Exception as e:
            logger.warning(f"Could not save default salary data: {e}")


class SalaryService:
    """High-level salary analysis service."""

    def __init__(self, provider: LocalSalaryProvider | None = None) -> None:
        self._provider = provider or LocalSalaryProvider()
        self._provider.load()

    def evaluate_offer(self, offered_salary: float, query: SalaryQuery) -> SalaryInsight:
        sr = self._provider.get_salary_range(query)
        if sr is None:
            sr = SalaryRange(min=50000, max=150000, median=80000, p25=60000, p50=80000, p75=100000, p90=130000)
        pos, pct = self._position(offered_salary, sr)
        premiums = self._provider.get_skills_premium(query.skills, query.role)
        top = sorted(premiums.items(), key=lambda x: x[1], reverse=True)[:5]
        comparison = "Illustrative market estimate, not verified market data. " + self._comparison_text(offered_salary, sr, pos)
        return SalaryInsight(query=query, range=sr, your_position=pos, position_percentile=pct, comparison_text=comparison, top_paying_skills=top, trend=None, trend_percent=None, data_freshness=None, sample_size=None, confidence=None)

    def suggest_target(self, query: SalaryQuery) -> SalaryRange:
        base = self._provider.get_salary_range(query)
        if not base:
            return SalaryRange(min=70000, max=120000, median=90000, p25=75000, p50=90000, p75=105000, p90=115000)
        return SalaryRange(min=base.p50, max=base.p90, median=base.p75, p25=base.p50, p50=base.p75, p75=base.p90, p90=base.p90 * 1.1, currency=base.currency, period=base.period)

    def _position(self, salary: float, r: SalaryRange) -> tuple[MarketPosition, float]:
        def _segment_percentile(
            *,
            value: float,
            lower_bound: float,
            upper_bound: float,
            lower_percentile: float,
            upper_percentile: float,
        ) -> float:
            span = upper_bound - lower_bound
            if span <= 0:
                return upper_percentile if value >= upper_bound else lower_percentile
            ratio = (value - lower_bound) / span
            return lower_percentile + (ratio * (upper_percentile - lower_percentile))

        if salary < r.p25:
            baseline = max(r.p25, 1.0)
            percentile = (salary / baseline) * 25
            return MarketPosition.WELL_BELOW, max(0.0, min(25.0, percentile))
        if salary < r.p50:
            return MarketPosition.BELOW, _segment_percentile(
                value=salary,
                lower_bound=r.p25,
                upper_bound=r.p50,
                lower_percentile=25.0,
                upper_percentile=50.0,
            )
        if salary < r.p75:
            return MarketPosition.AT_MARKET, _segment_percentile(
                value=salary,
                lower_bound=r.p50,
                upper_bound=r.p75,
                lower_percentile=50.0,
                upper_percentile=75.0,
            )
        if salary < r.p90:
            return MarketPosition.ABOVE, _segment_percentile(
                value=salary,
                lower_bound=r.p75,
                upper_bound=r.p90,
                lower_percentile=75.0,
                upper_percentile=90.0,
            )
        return MarketPosition.WELL_ABOVE, 90 + min(10, ((salary - r.p90) / max(r.p90, 1)) * 20)

    def _comparison_text(self, salary: float, r: SalaryRange, pos: MarketPosition) -> str:
        diff = ((salary - r.p50) / r.p50 * 100) if r.p50 else 0
        labels = {MarketPosition.WELL_BELOW: "significantly below market", MarketPosition.BELOW: "below market", MarketPosition.AT_MARKET: "at market rate", MarketPosition.ABOVE: "above market", MarketPosition.WELL_ABOVE: "significantly above market"}
        return f"${salary:,.0f} is {labels[pos]}. Median: ${r.p50:,.0f} ({diff:+.1f}%)."


_service: SalaryService | None = None


def get_salary_service() -> SalaryService:
    global _service
    if _service is None:
        _service = SalaryService()
    return _service
