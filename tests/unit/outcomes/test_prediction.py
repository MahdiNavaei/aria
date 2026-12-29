"""Tests for success prediction model."""

import pytest
import numpy as np
from aria.core.outcomes.prediction import (
    PredictionFeatures, SuccessPredictionModel, Recommendation, CompetitionLevel, PredictionResult,
)


class TestPredictionFeatures:
    def test_to_array(self):
        f = PredictionFeatures(skill_match_score=0.8, experience_years_delta=2.0)
        arr = f.to_array()
        assert isinstance(arr, np.ndarray)
        assert len(arr) == 11

    def test_feature_names(self):
        names = PredictionFeatures.feature_names()
        assert len(names) == 11
        assert "skill_match" in names


class TestRuleBasedPrediction:
    def test_high_match(self):
        model = SuccessPredictionModel()
        f = PredictionFeatures(skill_match_score=0.9, resume_keyword_match=0.85, company_response_rate=0.7)
        result = model.predict(f)
        assert isinstance(result, PredictionResult)
        assert result.interview_probability > 0
        assert result.recommendation in Recommendation
        assert result.model_version == "rule-based"

    def test_low_match(self):
        model = SuccessPredictionModel()
        f = PredictionFeatures(skill_match_score=0.2, resume_keyword_match=0.1, company_response_rate=0.1, competition_level=CompetitionLevel.HIGH)
        result = model.predict(f)
        assert result.interview_probability < 0.4
        assert result.recommendation in {Recommendation.SKIP, Recommendation.CONSIDER}

    def test_competition_affects_score(self):
        model = SuccessPredictionModel()
        f_low = PredictionFeatures(skill_match_score=0.7, competition_level=CompetitionLevel.LOW)
        f_high = PredictionFeatures(skill_match_score=0.7, competition_level=CompetitionLevel.HIGH)
        r_low = model.predict(f_low)
        r_high = model.predict(f_high)
        assert r_low.interview_probability > r_high.interview_probability


class TestModelTraining:
    def test_insufficient_data(self):
        model = SuccessPredictionModel()
        features = [PredictionFeatures(skill_match_score=0.5 + i * 0.01) for i in range(10)]
        outcomes = [i % 2 == 0 for i in range(10)]
        result = model.train(features, outcomes)
        assert result == {}  # Not enough data

    def test_needs_retraining(self):
        model = SuccessPredictionModel()
        assert model.needs_retraining(100)  # Not trained yet
        assert not model.needs_retraining(50)  # Below threshold


class TestExplanation:
    def test_persian_explanation(self):
        model = SuccessPredictionModel()
        f = PredictionFeatures(skill_match_score=0.8)
        result = model.predict(f)
        assert "احتمال مصاحبه" in result.explanation or "Rule-based" in result.explanation
