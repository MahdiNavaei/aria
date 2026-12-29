"""PRR checklist schema and default checklist definition."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class PRRCategory(str, Enum):
    """Production readiness checklist categories."""

    TESTING = "testing"
    OBSERVABILITY = "observability"
    SECURITY = "security"
    PERFORMANCE = "performance"
    ARCHITECTURE = "architecture"
    DOCUMENTATION = "documentation"


class PRRSeverity(str, Enum):
    """Severity levels used for release gating."""

    BLOCKER = "blocker"
    CRITICAL = "critical"
    MAJOR = "major"
    MINOR = "minor"


class PRRItem(BaseModel):
    """One PRR checklist item."""

    id: str
    category: PRRCategory
    severity: PRRSeverity
    title: str
    description: str
    verification_method: str = "automated"  # automated | manual
    check_function: str | None = None


class PRRChecklist(BaseModel):
    """PRR checklist version and items."""

    version: str = "2026.02"
    items: list[PRRItem] = Field(default_factory=list)

    @classmethod
    def get_default(cls) -> PRRChecklist:
        """Return the baseline PRR checklist for ARIA."""
        return cls(
            items=[
                PRRItem(
                    id="test_unit",
                    category=PRRCategory.TESTING,
                    severity=PRRSeverity.BLOCKER,
                    title="Unit tests pass",
                    description="Unit test suite passes without failures",
                    check_function="check_unit_tests",
                ),
                PRRItem(
                    id="test_golden",
                    category=PRRCategory.TESTING,
                    severity=PRRSeverity.BLOCKER,
                    title="Golden traces pass",
                    description="Golden traces run without regressions",
                    check_function="check_golden_traces",
                ),
                PRRItem(
                    id="test_e2e",
                    category=PRRCategory.TESTING,
                    severity=PRRSeverity.CRITICAL,
                    title="E2E suite healthy",
                    description="E2E scenarios are executable and healthy",
                    check_function="check_e2e_tests",
                ),
                PRRItem(
                    id="obs_metrics",
                    category=PRRCategory.OBSERVABILITY,
                    severity=PRRSeverity.CRITICAL,
                    title="Metrics instrumentation available",
                    description="Prometheus metrics module is present",
                    check_function="check_metrics",
                ),
                PRRItem(
                    id="obs_logging",
                    category=PRRCategory.OBSERVABILITY,
                    severity=PRRSeverity.MAJOR,
                    title="Structured logging active",
                    description="Structured logger can be initialized",
                    check_function="check_logging",
                ),
                PRRItem(
                    id="sec_trust",
                    category=PRRCategory.SECURITY,
                    severity=PRRSeverity.BLOCKER,
                    title="Trust envelope active",
                    description="Trust envelope is available at runtime",
                    check_function="check_trust_envelope",
                ),
                PRRItem(
                    id="sec_etac",
                    category=PRRCategory.SECURITY,
                    severity=PRRSeverity.BLOCKER,
                    title="ETAC router active",
                    description="ETAC router can be instantiated",
                    check_function="check_etac",
                ),
                PRRItem(
                    id="sec_pii",
                    category=PRRCategory.SECURITY,
                    severity=PRRSeverity.BLOCKER,
                    title="PII protection enabled",
                    description="PII detection and log redaction are enabled",
                    check_function="check_pii_protection",
                ),
                PRRItem(
                    id="perf_latency",
                    category=PRRCategory.PERFORMANCE,
                    severity=PRRSeverity.CRITICAL,
                    title="Latency SLO enforcer available",
                    description="Latency SLO enforcer can be created",
                    check_function="check_latency_slos",
                ),
                PRRItem(
                    id="perf_memory",
                    category=PRRCategory.PERFORMANCE,
                    severity=PRRSeverity.MAJOR,
                    title="Memory usage under threshold",
                    description="Current process memory stays under expected threshold",
                    check_function="check_memory",
                ),
                PRRItem(
                    id="arch_teacher",
                    category=PRRCategory.ARCHITECTURE,
                    severity=PRRSeverity.CRITICAL,
                    title="Teacher analyzer available",
                    description="Teacher feedback analyzer can be instantiated",
                    check_function="check_teacher",
                ),
                PRRItem(
                    id="arch_replay",
                    category=PRRCategory.ARCHITECTURE,
                    severity=PRRSeverity.MAJOR,
                    title="Replay engine available",
                    description="Replay engine can be instantiated",
                    check_function="check_replay",
                ),
                PRRItem(
                    id="doc_api",
                    category=PRRCategory.DOCUMENTATION,
                    severity=PRRSeverity.MAJOR,
                    title="API schema available",
                    description="FastAPI OpenAPI schema can be generated",
                    check_function="check_api_docs",
                ),
                PRRItem(
                    id="doc_readme",
                    category=PRRCategory.DOCUMENTATION,
                    severity=PRRSeverity.MINOR,
                    title="README reviewed",
                    description="README was reviewed for release",
                    verification_method="manual",
                ),
            ],
        )
