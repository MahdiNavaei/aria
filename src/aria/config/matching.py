"""Matching configuration models."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class MatchingWeights(BaseModel):
    """Weights for overlap scoring."""

    skills: float = 0.40
    experience: float = 0.25
    education: float = 0.15
    domain: float = 0.20


class MatchingHardFilters(BaseModel):
    """Hard filter toggles."""

    check_location: bool = True
    check_visa: bool = True
    check_seniority: bool = True
    check_must_have_skills: bool = True
    check_exclude_keywords: bool = True


class MatchingLLMConfig(BaseModel):
    """LLM justification settings."""

    enabled: bool = True
    confidence_adjustment_max: int = 10
    red_flag_penalty: int = 15


class MatchingCalibrationConfig(BaseModel):
    """Calibration settings."""

    enabled: bool = True
    min_samples: int = 50
    update_interval_days: int = 7
    target_interview_rate: float = 0.30


class MatchingConfig(BaseModel):
    """Top-level matching config."""

    model_config = ConfigDict(extra="ignore")

    min_score_to_apply: int = 75
    min_score_to_auto_apply: int = 90
    review_band_min: int = 60
    review_band_max: int = 89

    weights: MatchingWeights = MatchingWeights()
    hard_filters: MatchingHardFilters = MatchingHardFilters()
    llm: MatchingLLMConfig = MatchingLLMConfig()
    calibration: MatchingCalibrationConfig = MatchingCalibrationConfig()
