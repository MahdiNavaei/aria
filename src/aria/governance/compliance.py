"""GDPR-style compliance mapping."""

from __future__ import annotations

from typing import Any

GDPR_MAPPING: dict[str, dict[str, str]] = {
    "Art.5": {"requirement": "Data Minimization", "implementation": "Retention windows", "component": "RetentionManager"},
    "Art.12": {"requirement": "Transparent Communication", "implementation": "Data Transparency UI with plain language", "component": "DataTransparencyAPI"},
    "Art.13": {"requirement": "Information at Collection", "implementation": "Onboarding safety disclosure + data category display", "component": "OnboardingManager"},
    "Art.14": {"requirement": "Information Not from Data Subject", "implementation": "Disclose scraped job data sources in UI", "component": "DataTransparencyAPI"},
    "Art.6": {"requirement": "Lawful Basis", "implementation": "Consent/HITL + Purpose tags", "component": "UIContractValidator"},
    "Art.15": {"requirement": "Right of Access", "implementation": "Export summary data", "component": "DataExportService"},
    "Art.16": {"requirement": "Right to Rectification", "implementation": "User profile edit + skill correction via HITL", "component": "UserDataControls"},
    "Art.17": {"requirement": "Right to Erasure", "implementation": "Hard/Logical Delete", "component": "DeletionEngine"},
    "Art.18": {"requirement": "Right to Restriction", "implementation": "Quarantine", "component": "QuarantineManager"},
    "Art.20": {"requirement": "Data Portability", "implementation": "Export readable format", "component": "DataExportService"},
    "Art.25": {"requirement": "Privacy by Design", "implementation": "TTL, Forgetting", "component": "KnowledgeDecayManager"},
    "Art.30": {"requirement": "Records of Processing", "implementation": "Audit logs", "component": "AuditLogger"},
    "Art.32": {"requirement": "Security", "implementation": "Secrets mgmt + encryption", "component": "SecretsManager"},
}


class ComplianceMapper:
    def get_for_article(self, article: str) -> dict[str, str]:
        return GDPR_MAPPING.get(article, {})

    def get_all(self) -> dict[str, dict[str, str]]:
        return dict(GDPR_MAPPING)

    def get_components_needed(self) -> list[str]:
        return sorted({v["component"] for v in GDPR_MAPPING.values()})


_mapper: ComplianceMapper | None = None


def get_compliance_mapper() -> ComplianceMapper:
    global _mapper  # noqa: PLW0603
    if _mapper is None:
        _mapper = ComplianceMapper()
    return _mapper
