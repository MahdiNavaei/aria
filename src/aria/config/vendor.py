"""Vendor integration configuration models."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class AIHawkConfig(BaseModel):
    """AIHawk integration settings."""

    enabled: bool = False
    auto_login: bool = False
    max_applications_per_session: int = 25
    apply_delay_seconds: int = 30
    easy_apply_only: bool = True
    linkedin_email: str | None = None
    linkedin_password: str | None = None


class SkyvernConfig(BaseModel):
    """Skyvern form filling integration settings."""

    enabled: bool = False
    use_for_complex_forms: bool = True
    vision_model: str = "aria-eye"
    confidence_threshold: float = 0.8
    fallback_to_dom: bool = True


class OpenAdaptConfig(BaseModel):
    """OpenAdapt demonstration recording settings."""

    enabled: bool = False
    recordings_dir: str = "data/recordings"
    auto_learn: bool = True
    min_recording_steps: int = 5


class BrowserUseConfig(BaseModel):
    """browser-use natural language automation settings."""

    enabled: bool = False
    headless: bool = False
    use_for_navigation: bool = True
    emit_events: bool = True
    executable_path: str | None = None
    user_data_dir: str | None = None


class VendorConfig(BaseModel):
    """Top-level vendor integration configuration."""

    model_config = ConfigDict(extra="ignore")

    aihawk: AIHawkConfig = Field(default_factory=AIHawkConfig)
    skyvern: SkyvernConfig = Field(default_factory=SkyvernConfig)
    openadapt: OpenAdaptConfig = Field(default_factory=OpenAdaptConfig)
    browser_use: BrowserUseConfig = Field(default_factory=BrowserUseConfig)
