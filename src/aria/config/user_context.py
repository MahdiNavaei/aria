"""User Context configuration."""

from __future__ import annotations

from pydantic import BaseModel, Field


class ProfileConfig(BaseModel):
    auto_update: bool = True
    resume_path: str = "data/resume.pdf"
    skill_confidence_threshold: float = 0.7


class PreferencesDefaultsConfig(BaseModel):
    language: str = "fa"
    response_style: str = "concise"
    confirm_before_submit: bool = True
    auto_apply_threshold: int = 90
    review_band_min: int = 60
    review_band_max: int = 89
    max_applies_per_day: int = 10


class PreferencesConfig(BaseModel):
    defaults: PreferencesDefaultsConfig = Field(default_factory=PreferencesDefaultsConfig)


class HistoryConfig(BaseModel):
    max_interactions: int = 1000
    retention_days: int = 90


class SessionConfig(BaseModel):
    timeout_minutes: int = 60
    max_concurrent: int = 3


class PrivacyConfig(BaseModel):
    anonymize_logs: bool = True
    save_screenshots: bool = False
    pii_mask_in_export: bool = True


class UserContextConfig(BaseModel):
    """User context configuration."""
    storage_path: str = "data"
    default_user_id: str = "default_user"
    profile: ProfileConfig = Field(default_factory=ProfileConfig)
    preferences: PreferencesConfig = Field(default_factory=PreferencesConfig)
    history: HistoryConfig = Field(default_factory=HistoryConfig)
    session: SessionConfig = Field(default_factory=SessionConfig)
    privacy: PrivacyConfig = Field(default_factory=PrivacyConfig)
