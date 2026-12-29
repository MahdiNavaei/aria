"""Outcome Tracking configuration."""

from __future__ import annotations

from pydantic import BaseModel, Field


class EmailConfig(BaseModel):
    """Email integration config."""
    enabled: bool = False
    check_interval_hours: int = 6
    imap_server: str = "imap.gmail.com"
    imap_port: int = 993
    address: str = ""
    password: str = ""
    check_folder: str = "INBOX"
    interview_keywords: list[str] = Field(default_factory=lambda: [
        "schedule a call", "phone screen", "interview",
        "speak with you", "meet the team", "next steps",
    ])
    rejection_keywords: list[str] = Field(default_factory=lambda: [
        "unfortunately", "not moving forward", "decided to pursue",
        "other candidates", "not a fit", "position has been filled",
    ])


class CalendarConfig(BaseModel):
    """Calendar integration config."""
    enabled: bool = False
    check_interval_hours: int = 1
    interview_keywords: list[str] = Field(default_factory=lambda: [
        "interview", "call", "meeting",
    ])


class CalibrationConfig(BaseModel):
    """Calibration settings."""
    min_samples: int = 50
    target_interview_rate: float = 0.30
    analysis_window_days: int = 90


class ReportsConfig(BaseModel):
    """Reports settings."""
    weekly_enabled: bool = True
    monthly_enabled: bool = True
    output_path: str = "data/outcomes/reports"


class OutcomeTrackingConfig(BaseModel):
    """Outcome tracking configuration."""
    enabled: bool = True
    storage_path: str = "data/outcomes"
    no_reply_after_days: int = 30
    email: EmailConfig = Field(default_factory=EmailConfig)
    calendar: CalendarConfig = Field(default_factory=CalendarConfig)
    calibration: CalibrationConfig = Field(default_factory=CalibrationConfig)
    reports: ReportsConfig = Field(default_factory=ReportsConfig)


class AnalyticsConfig(BaseModel):
    """BI Analytics configuration."""
    enabled: bool = True

    class BenchmarksConfig(BaseModel):
        interview_rate: float = 0.10
        offer_rate: float = 0.30
        accept_rate: float = 0.80
        avg_time_to_response_days: int = 14
        avg_applications_per_week: int = 10
        manual_time_per_application_minutes: int = 20

    benchmarks: BenchmarksConfig = Field(default_factory=BenchmarksConfig)

    class PredictionConfig(BaseModel):
        enabled: bool = True
        model_type: str = "gradient_boosting"
        retrain_after_outcomes: int = 50
        min_training_samples: int = 100

    prediction: PredictionConfig = Field(default_factory=PredictionConfig)

    class SalaryConfig(BaseModel):
        enabled: bool = True
        data_source: str = "local"
        cache_ttl_days: int = 7

    salary: SalaryConfig = Field(default_factory=SalaryConfig)
