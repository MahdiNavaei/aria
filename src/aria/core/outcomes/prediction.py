"""
Success Prediction Model for ARIA.

ML-based prediction with rule-based fallback for job application success.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from pathlib import Path
from typing import Any

import numpy as np
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class Recommendation(str, Enum):
    STRONG_APPLY = "strong_apply"
    APPLY = "apply"
    CONSIDER = "consider"
    SKIP = "skip"


class CompetitionLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    UNKNOWN = "unknown"


class PredictionFeatures(BaseModel):
    skill_match_score: float = Field(ge=0, le=1)
    experience_years_delta: float = 0.0
    resume_keyword_match: float = Field(ge=0, le=1, default=0.5)
    company_response_rate: float = Field(ge=0, le=1, default=0.5)
    company_size: str = "medium"
    job_freshness_days: int = 0
    competition_level: CompetitionLevel = CompetitionLevel.UNKNOWN
    job_type: str = "full-time"
    is_remote_match: bool = True
    salary_in_range: bool = True
    platform: str = "linkedin"
    similar_job_success_rate: float = Field(ge=0, le=1, default=0.5)

    def to_array(self) -> np.ndarray:
        comp = {CompetitionLevel.LOW: 0.2, CompetitionLevel.MEDIUM: 0.5, CompetitionLevel.HIGH: 0.8, CompetitionLevel.UNKNOWN: 0.5}
        size = {"startup": 0.2, "small": 0.4, "medium": 0.6, "large": 0.8, "enterprise": 1.0}
        plat = {"linkedin": 0.6, "indeed": 0.4, "glassdoor": 0.5, "company_website": 0.7, "other": 0.5}
        return np.array([
            self.skill_match_score,
            self.experience_years_delta / 10,
            self.resume_keyword_match,
            self.company_response_rate,
            size.get(self.company_size, 0.5),
            min(self.job_freshness_days / 30, 1.0),
            comp.get(self.competition_level, 0.5),
            1.0 if self.is_remote_match else 0.0,
            1.0 if self.salary_in_range else 0.0,
            plat.get(self.platform, 0.5),
            self.similar_job_success_rate,
        ])

    @classmethod
    def feature_names(cls) -> list[str]:
        return ["skill_match", "experience_delta", "keyword_match", "company_response", "company_size", "job_freshness", "competition", "remote_match", "salary_match", "platform", "similar_success"]


@dataclass
class PredictionResult:
    interview_probability: float
    offer_probability: float
    confidence: float
    recommendation: Recommendation
    explanation: str
    top_factors: list[tuple[str, float]] = field(default_factory=list)
    model_version: str = "1.0"

    @property
    def interview_percent(self) -> int:
        return int(self.interview_probability * 100)


class SuccessPredictionModel:
    """ML model for predicting job application success."""

    MIN_TRAINING_SAMPLES = 100
    MODEL_PATH = Path("data/models/success_predictor.joblib")

    def __init__(self) -> None:
        self._model: Any = None
        self._is_trained = False
        self._feature_importance: dict[str, float] = {}
        self._training_samples = 0
        self._last_trained: datetime | None = None

    def train(self, features_list: list[PredictionFeatures], outcomes: list[bool]) -> dict[str, float]:
        if len(features_list) < self.MIN_TRAINING_SAMPLES:
            logger.warning(f"Only {len(features_list)} samples, need {self.MIN_TRAINING_SAMPLES}")
            return {}

        X = np.array([f.to_array() for f in features_list])
        y = np.array(outcomes, dtype=int)

        try:
            from sklearn.ensemble import GradientBoostingClassifier
            self._model = GradientBoostingClassifier(n_estimators=100, max_depth=5, learning_rate=0.1, random_state=42)
        except ImportError:
            logger.error("scikit-learn not available for training")
            return {}

        try:
            from sklearn.model_selection import cross_val_score
            cv_scores = cross_val_score(self._model, X, y, cv=min(5, len(y)), scoring="f1")
        except Exception:
            cv_scores = np.array([0.0])

        self._model.fit(X, y)
        names = PredictionFeatures.feature_names()
        self._feature_importance = dict(zip(names, self._model.feature_importances_))
        self._is_trained = True
        self._training_samples = len(features_list)
        self._last_trained = datetime.now(UTC)

        return {"f1_mean": float(np.mean(cv_scores)), "f1_std": float(np.std(cv_scores)), "samples": len(features_list)}

    def predict(self, features: PredictionFeatures) -> PredictionResult:
        if not self._is_trained:
            return self._rule_based_predict(features)

        X = features.to_array().reshape(1, -1)
        proba = self._model.predict_proba(X)[0]
        interview_prob = proba[1] if len(proba) > 1 else proba[0]
        offer_prob = interview_prob * 0.30
        confidence = self._calc_confidence(features)
        top_factors = self._top_factors(features)
        rec = self._recommend(interview_prob, confidence)
        explanation = self._explain(interview_prob, top_factors, rec)

        return PredictionResult(interview_prob, offer_prob, confidence, rec, explanation, top_factors)

    def save_model(self, path: Path | None = None) -> None:
        path = path or self.MODEL_PATH
        path.parent.mkdir(parents=True, exist_ok=True)
        import joblib
        joblib.dump({"model": self._model, "importance": self._feature_importance, "samples": self._training_samples, "trained": self._last_trained}, path)

    def load_model(self, path: Path | None = None) -> bool:
        path = path or self.MODEL_PATH
        if not path.exists():
            return False
        try:
            import joblib
            data = joblib.load(path)
            self._model = data["model"]
            self._feature_importance = data["importance"]
            self._training_samples = data["samples"]
            self._last_trained = data["trained"]
            self._is_trained = True
            return True
        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            return False

    def needs_retraining(self, new_outcomes: int) -> bool:
        if not self._is_trained:
            return new_outcomes >= self.MIN_TRAINING_SAMPLES
        return new_outcomes > self._training_samples * 0.5

    def _rule_based_predict(self, f: PredictionFeatures) -> PredictionResult:
        score = (
            f.skill_match_score * 0.30 + f.resume_keyword_match * 0.20 +
            f.company_response_rate * 0.15 + (1.0 if f.is_remote_match else 0.5) * 0.10 +
            (1.0 if f.salary_in_range else 0.5) * 0.10 +
            max(0, 1 - f.job_freshness_days / 30) * 0.10 + f.similar_job_success_rate * 0.05
        )
        if f.competition_level == CompetitionLevel.HIGH:
            score *= 0.7
        elif f.competition_level == CompetitionLevel.LOW:
            score *= 1.2
        ip = min(1.0, max(0.0, score))
        rec = self._recommend(ip, 0.5)
        return PredictionResult(ip, ip * 0.3, 0.5, rec, "Rule-based: skill match is primary factor.", [("skill_match", f.skill_match_score), ("keyword_match", f.resume_keyword_match)], "rule-based")

    def _calc_confidence(self, f: PredictionFeatures) -> float:
        known = sum([f.company_response_rate != 0.5, f.competition_level != CompetitionLevel.UNKNOWN, f.similar_job_success_rate != 0.5])
        return min(0.95, 0.6 + known * 0.1)

    def _top_factors(self, f: PredictionFeatures) -> list[tuple[str, float]]:
        if not self._feature_importance:
            return []
        vals = dict(zip(PredictionFeatures.feature_names(), f.to_array()))
        contribs = [(n, self._feature_importance.get(n, 0) * v) for n, v in vals.items()]
        contribs.sort(key=lambda x: abs(x[1]), reverse=True)
        return contribs[:5]

    def _recommend(self, prob: float, conf: float) -> Recommendation:
        adj = prob * conf
        if adj >= 0.4:
            return Recommendation.STRONG_APPLY
        if adj >= 0.25:
            return Recommendation.APPLY
        if adj >= 0.15:
            return Recommendation.CONSIDER
        return Recommendation.SKIP

    def _explain(self, prob: float, factors: list[tuple[str, float]], rec: Recommendation) -> str:
        names = {"skill_match": "تطابق مهارت", "experience_delta": "تجربه", "keyword_match": "کلمات کلیدی", "company_response": "پاسخ شرکت", "job_freshness": "تازگی آگهی"}
        pct = int(prob * 100)
        pos = [names.get(n, n) for n, v in factors if v > 0.1][:3]
        rec_text = {Recommendation.STRONG_APPLY: "قویاً توصیه", Recommendation.APPLY: "توصیه", Recommendation.CONSIDER: "قابل بررسی", Recommendation.SKIP: "اولویت پایین"}
        return f"احتمال مصاحبه: {pct}%. {rec_text[rec]}. عوامل: {', '.join(pos) or '-'}"


_model: SuccessPredictionModel | None = None


def get_success_predictor() -> SuccessPredictionModel:
    global _model
    if _model is None:
        _model = SuccessPredictionModel()
        _model.load_model()
    return _model
