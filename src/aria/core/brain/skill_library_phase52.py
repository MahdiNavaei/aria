"""Phase 52 skill schema + registry (deterministic, additive)."""

from __future__ import annotations

import hashlib
import json
from typing import Any, Literal

from pydantic import BaseModel, Field


SKILL_RECORD_SCHEMA_VERSION = "phase52.skill_record.v1"
SKILL_REGISTRY_SCHEMA_VERSION = "phase52.skill_registry.v1"


def _canonical_json(value: Any) -> str:
    try:
        return json.dumps(value, sort_keys=True, ensure_ascii=False, default=str, separators=(",", ":"))
    except Exception:  # noqa: BLE001
        return str(value)


def _fingerprint(value: Any, *, size: int = 24) -> str:
    return hashlib.sha256(_canonical_json(value).encode("utf-8")).hexdigest()[: max(8, int(size))]


def _sanitize_text_token(value: Any) -> str:
    text = str(value or "").strip().lower()
    return " ".join(text.split())[:240]


def _tokenize(text: str) -> list[str]:
    cleaned = "".join(ch if ch.isalnum() or ch in {"_", "-", " "} else " " for ch in str(text or "").lower())
    return [t for t in cleaned.split() if t]


class SkillRecord(BaseModel):
    """Versioned reusable skill record."""

    schema_version: str = SKILL_RECORD_SCHEMA_VERSION
    skill_id: str
    version: int = 1
    skill_type: Literal["atomic", "composite", "api_synthesized"] = "atomic"
    domain: Literal["web", "desktop", "api", "cli", "document", "mixed"] = "mixed"
    intent_signature: str
    preconditions: dict[str, Any] = Field(default_factory=dict)
    postconditions: dict[str, Any] = Field(default_factory=dict)
    input_schema: dict[str, Any] = Field(default_factory=dict)
    output_schema: dict[str, Any] = Field(default_factory=dict)
    action_pattern: list[dict[str, Any]] = Field(default_factory=list)
    capability_sequence: list[str] = Field(default_factory=list)
    invariants: list[str] = Field(default_factory=list)
    idempotency_considerations: dict[str, Any] = Field(default_factory=dict)
    policy_trust_compatibility: dict[str, Any] = Field(default_factory=dict)
    evidence_refs: list[dict[str, Any]] = Field(default_factory=list)
    provenance: dict[str, Any] = Field(default_factory=dict)
    quality_metrics: dict[str, Any] = Field(default_factory=dict)
    drift_sensitivity: dict[str, Any] = Field(default_factory=dict)
    deprecation_status: Literal["active", "deprecated", "blocked"] = "active"
    deprecation_reason: str | None = None
    admission_status: Literal["active", "shadow"] = "shadow"
    admission_reason: str | None = None
    tags: list[str] = Field(default_factory=list)
    record_fingerprint: str | None = None

    def canonical_core_for_id(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "skill_type": self.skill_type,
            "domain": self.domain,
            "intent_signature": self.intent_signature,
            "action_pattern": self.action_pattern,
            "capability_sequence": self.capability_sequence,
            "input_schema": self.input_schema,
            "output_schema": self.output_schema,
        }

    def ensure_fingerprints(self) -> SkillRecord:
        if not self.skill_id:
            self.skill_id = SkillRegistryPhase52.compute_skill_id(self.canonical_core_for_id())
        self.record_fingerprint = _fingerprint(self.model_dump(mode="json"))
        return self


class SkillRegistryPhase52:
    """Deterministic in-memory registry helpers using JSON-safe store dicts."""

    @staticmethod
    def empty_store() -> dict[str, Any]:
        return {
            "schema_version": SKILL_REGISTRY_SCHEMA_VERSION,
            "registry_version": 1,
            "skills": [],
            "index": {"active_count": 0, "shadow_count": 0, "domains": {}, "fingerprint": _fingerprint([])},
            "updated_at": None,
        }

    @staticmethod
    def compute_skill_id(core: dict[str, Any]) -> str:
        return f"skill_{_fingerprint(core, size=20)}"

    @classmethod
    def normalize_store(cls, store: dict[str, Any] | None) -> dict[str, Any]:
        base = cls.empty_store()
        if not isinstance(store, dict):
            return base
        raw_skills = list(store.get("skills") or [])
        normalized: list[dict[str, Any]] = []
        for row in raw_skills:
            if not isinstance(row, dict):
                continue
            try:
                record = SkillRecord.model_validate(row)
            except Exception:  # noqa: BLE001
                # tolerant parse-back: keep known fields, drop malformeds
                payload = dict(row)
                payload.setdefault("schema_version", SKILL_RECORD_SCHEMA_VERSION)
                payload.setdefault("skill_id", cls.compute_skill_id(payload))
                payload.setdefault("intent_signature", _sanitize_text_token(payload.get("intent_signature") or payload.get("skill_id")))
                payload.setdefault("capability_sequence", [])
                payload.setdefault("action_pattern", [])
                payload.setdefault("input_schema", {})
                payload.setdefault("output_schema", {})
                payload.setdefault("policy_trust_compatibility", {})
                payload.setdefault("evidence_refs", [])
                payload.setdefault("provenance", {})
                payload.setdefault("quality_metrics", {})
                payload.setdefault("drift_sensitivity", {})
                payload.setdefault("admission_status", "shadow")
                payload.setdefault("domain", "mixed")
                payload.setdefault("skill_type", "atomic")
                try:
                    record = SkillRecord.model_validate(payload)
                except Exception:
                    continue
            record.ensure_fingerprints()
            normalized.append(record.model_dump(mode="json"))

        normalized.sort(key=lambda x: (str(x.get("admission_status") or "shadow"), str(x.get("skill_id") or "")))
        active_count = sum(1 for s in normalized if s.get("admission_status") == "active")
        shadow_count = sum(1 for s in normalized if s.get("admission_status") == "shadow")
        domains: dict[str, int] = {}
        for s in normalized:
            d = str(s.get("domain") or "mixed")
            domains[d] = domains.get(d, 0) + 1
        base.update(
            {
                "registry_version": int(store.get("registry_version") or 1),
                "skills": normalized,
                "updated_at": store.get("updated_at"),
                "index": {
                    "active_count": active_count,
                    "shadow_count": shadow_count,
                    "domains": dict(sorted(domains.items())),
                    "fingerprint": _fingerprint(normalized),
                },
            }
        )
        return base

    @classmethod
    def list_skills(
        cls,
        store: dict[str, Any] | None,
        *,
        domain: str | None = None,
        intent_query: str | None = None,
        admission_status: str | None = None,
        include_deprecated: bool = False,
    ) -> list[dict[str, Any]]:
        normalized = cls.normalize_store(store)
        rows = list(normalized.get("skills") or [])
        q_tokens = set(_tokenize(intent_query or ""))
        out: list[dict[str, Any]] = []
        for row in rows:
            if not isinstance(row, dict):
                continue
            if domain and str(row.get("domain") or "") != str(domain):
                continue
            if admission_status and str(row.get("admission_status") or "") != str(admission_status):
                continue
            if not include_deprecated and str(row.get("deprecation_status") or "active") != "active":
                continue
            if q_tokens:
                row_tokens = set(_tokenize(str(row.get("intent_signature") or ""))) | set(
                    _tokenize(" ".join([str(t) for t in list(row.get("tags") or [])]))
                )
                if not (q_tokens & row_tokens):
                    continue
            out.append(dict(row))
        out.sort(key=lambda x: (-(float(((x.get("quality_metrics") or {}).get("quality_score") or 0.0))), str(x.get("skill_id") or "")))
        return out

    @classmethod
    def get_skill(cls, store: dict[str, Any] | None, skill_id: str) -> dict[str, Any] | None:
        for row in cls.normalize_store(store).get("skills") or []:
            if isinstance(row, dict) and str(row.get("skill_id") or "") == str(skill_id):
                return dict(row)
        return None

    @classmethod
    def upsert_skill(cls, store: dict[str, Any] | None, skill: dict[str, Any] | SkillRecord) -> dict[str, Any]:
        normalized = cls.normalize_store(store)
        record = skill if isinstance(skill, SkillRecord) else SkillRecord.model_validate(skill)
        record.ensure_fingerprints()
        skills = [dict(x) for x in list(normalized.get("skills") or []) if isinstance(x, dict)]
        replaced = False
        for idx, row in enumerate(skills):
            if str(row.get("skill_id") or "") == record.skill_id:
                old_version = int(row.get("version") or 1)
                new_payload = record.model_dump(mode="json")
                new_payload["version"] = max(old_version, int(record.version or 1))
                skills[idx] = new_payload
                replaced = True
                break
        if not replaced:
            skills.append(record.model_dump(mode="json"))
        normalized["skills"] = skills
        normalized["updated_at"] = record.provenance.get("extraction_anchor_time")
        return cls.normalize_store(normalized)

    @classmethod
    def deprecate_skill(
        cls,
        store: dict[str, Any] | None,
        *,
        skill_id: str,
        reason: str,
        blocked: bool = False,
    ) -> dict[str, Any]:
        normalized = cls.normalize_store(store)
        skills = [dict(x) for x in list(normalized.get("skills") or []) if isinstance(x, dict)]
        for idx, row in enumerate(skills):
            if str(row.get("skill_id") or "") != str(skill_id):
                continue
            row["deprecation_status"] = "blocked" if blocked else "deprecated"
            row["deprecation_reason"] = str(reason or "").strip()[:240] or None
            skills[idx] = row
            break
        normalized["skills"] = skills
        return cls.normalize_store(normalized)

