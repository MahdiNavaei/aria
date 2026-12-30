"""Filesystem registry for versioned learning artifacts and rollout state."""

from __future__ import annotations

from datetime import UTC, datetime
import hashlib
import json
from pathlib import Path
from typing import Any

from aria.core.learning_artifacts.models import (
    ArtifactProvenance,
    ArtifactType,
    LearningArtifact,
    PromotionState,
    PromotionTransition,
    RiskLevel,
    RolloutSnapshot,
)
from aria.core.learning_artifacts.signing import canonical_digest

_ALLOWED_TRANSITIONS: dict[PromotionState, set[PromotionState]] = {
    PromotionState.PROPOSED: {PromotionState.JUDGED, PromotionState.RETIRED},
    PromotionState.JUDGED: {PromotionState.SHADOW, PromotionState.RETIRED},
    PromotionState.SHADOW: {PromotionState.PR_READY, PromotionState.RETIRED},
    PromotionState.PR_READY: {PromotionState.CANARY, PromotionState.RETIRED},
    PromotionState.CANARY: {PromotionState.STAGED, PromotionState.ROLLED_BACK, PromotionState.RETIRED},
    PromotionState.STAGED: {PromotionState.PROMOTED, PromotionState.ROLLED_BACK, PromotionState.RETIRED},
    PromotionState.PROMOTED: {PromotionState.ROLLED_BACK, PromotionState.RETIRED},
    PromotionState.ROLLED_BACK: {PromotionState.RETIRED},
    PromotionState.RETIRED: set(),
}


class OptimisticTransitionConflict(RuntimeError):
    """Raised when optimistic transition sequencing detects a conflict."""


class LearningArtifactRegistry:
    """Versioned on-disk registry with idempotent transitions."""

    def __init__(self, *, root_dir: str = "artifacts") -> None:
        self._root = Path(root_dir).resolve()
        self._policy_dir = self._root / "policy_patches"
        self._memory_dir = self._root / "memory_notes"
        self._eval_dir = self._root / "eval_cases"
        self._rollout_dir = self._root / "rollouts"
        self._dashboard_dir = self._rollout_dir / "dashboard"
        self._audit_dir = self._root / "audit_summaries"
        self._manifest_path = self._root / "manifest.json"
        for path in (
            self._policy_dir,
            self._memory_dir,
            self._eval_dir,
            self._rollout_dir,
            self._dashboard_dir,
            self._audit_dir,
        ):
            path.mkdir(parents=True, exist_ok=True)

    def create_artifact(
        self,
        *,
        artifact_type: ArtifactType,
        source_run_id: str,
        source_step_ids: list[str],
        created_by: str,
        payload: dict[str, Any],
        scope: str = "global",
        risk_level: RiskLevel = RiskLevel.MEDIUM,
        teacher_critique_ref: str | None = None,
        judge_verdict_ref: str | None = None,
        judge_accept: bool | None = None,
        judge_score: int | None = None,
        metadata: dict[str, Any] | None = None,
        provenance: ArtifactProvenance | None = None,
    ) -> LearningArtifact:
        """Create and persist one artifact version entry."""

        artifact_id = self._artifact_id(
            artifact_type=artifact_type,
            source_run_id=source_run_id,
            source_step_ids=source_step_ids,
            payload=payload,
        )
        version = self._next_version(artifact_id)
        semver = f"{version}.0.0"
        canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True, default=str)
        digest = canonical_digest(canonical)
        artifact = LearningArtifact(
            artifact_id=artifact_id,
            artifact_type=artifact_type,
            version=version,
            semver=semver,
            created_by=str(created_by or "aria-system"),
            source_run_id=str(source_run_id or ""),
            source_step_ids=[str(item) for item in source_step_ids],
            teacher_critique_ref=teacher_critique_ref,
            judge_verdict_ref=judge_verdict_ref,
            judge_accept=judge_accept,
            judge_score=judge_score,
            risk_level=risk_level,
            scope=str(scope or "global"),
            payload=payload,
            digest=digest,
            provenance=provenance or ArtifactProvenance(),
            metadata=dict(metadata or {}),
        )
        artifact_path = self.artifact_path(artifact_type=artifact_type, artifact_id=artifact_id, version=version)
        artifact_path.parent.mkdir(parents=True, exist_ok=True)
        artifact_path.write_text(
            artifact.model_dump_json(indent=2),
            encoding="utf-8",
        )
        self._upsert_manifest(artifact=artifact, artifact_path=artifact_path)
        self._write_audit_summary(artifact=artifact, artifact_path=artifact_path)
        if not self.rollout_path(artifact_id).exists():
            snapshot = RolloutSnapshot(
                artifact_id=artifact_id,
                version=version,
                state=PromotionState.PROPOSED,
            )
            self._write_rollout(snapshot)
        return artifact

    def transition(
        self,
        *,
        artifact_id: str,
        version: int,
        to_state: PromotionState,
        transition_id: str,
        actor: str,
        reason_code: str,
        notes: str = "",
        metrics_snapshot: dict[str, Any] | None = None,
        attribution: dict[str, Any] | None = None,
        rollout_percent: int | None = None,
        segments: list[str] | None = None,
        expected_sequence: int | None = None,
    ) -> RolloutSnapshot:
        """Apply one idempotent state transition."""

        snapshot = self._read_rollout(artifact_id=artifact_id, version=version)
        if expected_sequence is not None and len(snapshot.transitions) != int(expected_sequence):
            msg = (
                f"Optimistic transition conflict for {artifact_id}: "
                f"expected_sequence={expected_sequence} actual={len(snapshot.transitions)}"
            )
            raise OptimisticTransitionConflict(msg)
        existing = next((item for item in snapshot.transitions if item.transition_id == transition_id), None)
        if existing is not None:
            return snapshot
        from_state = snapshot.state
        if to_state not in _ALLOWED_TRANSITIONS.get(from_state, set()):
            msg = f"Invalid transition {from_state.value} -> {to_state.value}"
            raise ValueError(msg)
        transition = PromotionTransition(
            transition_id=transition_id,
            from_state=from_state,
            to_state=to_state,
            actor=actor,
            reason_code=reason_code,
            notes=notes,
            metrics_snapshot=dict(metrics_snapshot or {}),
            attribution=dict(attribution or {}),
        )
        snapshot.transitions.append(transition)
        snapshot.state = to_state
        if rollout_percent is not None:
            snapshot.rollout_percent = max(0, min(100, int(rollout_percent)))
        if segments is not None:
            snapshot.segments = [str(item) for item in segments]
        if to_state == PromotionState.ROLLED_BACK:
            snapshot.rollback_reasons.append(reason_code)
            snapshot.rollout_percent = 0
        snapshot.updated_at = datetime.now(UTC)
        self._write_rollout(snapshot)
        self._write_rollout_event(snapshot=snapshot, transition=transition)
        self._update_manifest_state(artifact_id=artifact_id, state=to_state, version=version)
        return snapshot

    def set_eval_report(self, *, artifact_id: str, version: int, report_path: str) -> RolloutSnapshot:
        """Attach latest eval report reference to rollout snapshot."""

        snapshot = self._read_rollout(artifact_id=artifact_id, version=version)
        snapshot.latest_eval_report = str(report_path)
        snapshot.updated_at = datetime.now(UTC)
        self._write_rollout(snapshot)
        return snapshot

    def get_artifact(self, *, artifact_type: ArtifactType, artifact_id: str, version: int) -> LearningArtifact:
        """Load one artifact version from registry."""

        path = self.artifact_path(artifact_type=artifact_type, artifact_id=artifact_id, version=version)
        return LearningArtifact.model_validate_json(path.read_text(encoding="utf-8"))

    def expected_artifact_digest(self, *, artifact_type: ArtifactType, artifact_id: str, version: int) -> str:
        """Read the independently stored registry digest for the exact artifact version."""
        record = self._read_manifest().get("artifacts", {}).get(artifact_id, {})
        if record.get("artifact_type") != artifact_type.value:
            raise ValueError("Artifact type absent from registry manifest")
        digest = record.get("versions", {}).get(str(version), {}).get("digest")
        if not isinstance(digest, str) or len(digest) != 64:
            raise ValueError("Artifact digest absent from registry manifest")
        return digest

    def get_rollout(self, *, artifact_id: str, version: int) -> RolloutSnapshot:
        """Load rollout snapshot for artifact."""

        return self._read_rollout(artifact_id=artifact_id, version=version)

    def artifact_path(self, *, artifact_type: ArtifactType, artifact_id: str, version: int) -> Path:
        """Return canonical artifact file path."""

        base = {
            ArtifactType.POLICY_PATCH: self._policy_dir,
            ArtifactType.MEMORY_NOTE: self._memory_dir,
            ArtifactType.EVAL_CASE: self._eval_dir,
        }[artifact_type]
        return base / artifact_id / f"v{version}.json"

    def rollout_path(self, artifact_id: str) -> Path:
        """Return rollout state path for artifact id."""

        return self._rollout_dir / f"{artifact_id}.json"

    def _artifact_id(
        self,
        *,
        artifact_type: ArtifactType,
        source_run_id: str,
        source_step_ids: list[str],
        payload: dict[str, Any],
    ) -> str:
        canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True, default=str)
        raw = f"{artifact_type.value}|{source_run_id}|{','.join(sorted(source_step_ids))}|{canonical}"
        digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]
        return f"{artifact_type.value}_{digest}"

    def _next_version(self, artifact_id: str) -> int:
        manifest = self._read_manifest()
        record = manifest.get("artifacts", {}).get(artifact_id, {})
        latest = int(record.get("latest_version", 0) or 0)
        return latest + 1

    def _write_rollout_event(self, *, snapshot: RolloutSnapshot, transition: PromotionTransition) -> None:
        attribution = self._normalize_attribution(
            attribution=transition.attribution,
            reason_code=transition.reason_code,
            segments=snapshot.segments,
        )
        event_payload = {
            "artifact_id": snapshot.artifact_id,
            "version": snapshot.version,
            "from_state": transition.from_state.value,
            "to_state": transition.to_state.value,
            "transition_id": transition.transition_id,
            "actor": transition.actor,
            "reason_code": transition.reason_code,
            "rollout_percent": snapshot.rollout_percent,
            "segments": snapshot.segments,
            "metrics_snapshot": transition.metrics_snapshot,
            "attribution": attribution,
            "at": transition.at.isoformat(),
        }
        path = self._rollout_dir / f"{snapshot.artifact_id}_events.jsonl"
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(event_payload, ensure_ascii=False, sort_keys=True))
            handle.write("\n")
        self._update_dashboard_summary(snapshot=snapshot, event_payload=event_payload)

    @staticmethod
    def _normalize_attribution(
        *,
        attribution: dict[str, Any] | None,
        reason_code: str,
        segments: list[str],
    ) -> dict[str, Any]:
        raw = dict(attribution or {})
        raw_slice = raw.get("slice")
        if isinstance(raw_slice, dict):
            slice_payload = raw_slice
        else:
            slice_payload = {}
        raw_window = raw.get("comparison_window")
        if isinstance(raw_window, dict):
            comparison_window = raw_window
        else:
            comparison_window = {}
        run_ids = raw.get("contributing_run_ids")
        if isinstance(run_ids, list):
            normalized_run_ids = [str(item) for item in run_ids if str(item).strip()]
        else:
            normalized_run_ids = []
        return {
            "slice": {
                "tool": str(slice_payload.get("tool") or "unknown"),
                "domain": str(slice_payload.get("domain") or "unknown"),
                "tenant": str(slice_payload.get("tenant") or "default"),
                "segment": str(slice_payload.get("segment") or (segments[0] if segments else "default")),
            },
            "trigger_metric": str(raw.get("trigger_metric") or reason_code),
            "comparison_window": {
                "label": str(comparison_window.get("label") or "unspecified"),
                "start": str(comparison_window.get("start") or ""),
                "end": str(comparison_window.get("end") or ""),
            },
            "contributing_run_ids": normalized_run_ids,
        }

    def _update_dashboard_summary(self, *, snapshot: RolloutSnapshot, event_payload: dict[str, Any]) -> None:
        summary_path = self._dashboard_dir / f"{snapshot.artifact_id}_v{snapshot.version}.json"
        payload = {
            "artifact_id": snapshot.artifact_id,
            "version": snapshot.version,
            "state": snapshot.state.value,
            "rollout_percent": snapshot.rollout_percent,
            "segments": snapshot.segments,
            "latest_event": event_payload,
            "transition_count": len(snapshot.transitions),
            "rollback_reasons": snapshot.rollback_reasons,
            "latest_eval_report": snapshot.latest_eval_report,
            "updated_at": snapshot.updated_at.isoformat(),
        }
        summary_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True),
            encoding="utf-8",
        )

    def _write_audit_summary(self, *, artifact: LearningArtifact, artifact_path: Path) -> None:
        summary = [
            f"# Audit Summary: {artifact.artifact_id} v{artifact.version}",
            "",
            f"- Artifact Type: `{artifact.artifact_type.value}`",
            f"- Created At: `{artifact.created_at.isoformat()}`",
            f"- Created By: `{artifact.created_by}`",
            f"- Source Run: `{artifact.source_run_id}`",
            f"- Source Steps: `{','.join(artifact.source_step_ids)}`",
            f"- Teacher Ref: `{artifact.teacher_critique_ref or ''}`",
            f"- Judge Ref: `{artifact.judge_verdict_ref or ''}`",
            f"- Judge Accept: `{artifact.judge_accept}`",
            f"- Judge Score: `{artifact.judge_score}`",
            f"- Risk Level: `{artifact.risk_level.value}`",
            f"- Scope: `{artifact.scope}`",
            f"- Digest: `{artifact.digest}`",
            f"- Artifact Path: `{artifact_path}`",
        ]
        out = self._audit_dir / f"{artifact.artifact_id}_v{artifact.version}.md"
        out.write_text("\n".join(summary), encoding="utf-8")

    def _read_rollout(self, *, artifact_id: str, version: int) -> RolloutSnapshot:
        path = self.rollout_path(artifact_id)
        if not path.exists():
            return RolloutSnapshot(artifact_id=artifact_id, version=version, state=PromotionState.PROPOSED)
        payload = json.loads(path.read_text(encoding="utf-8"))
        return RolloutSnapshot.model_validate(payload)

    def _write_rollout(self, snapshot: RolloutSnapshot) -> None:
        self.rollout_path(snapshot.artifact_id).write_text(
            snapshot.model_dump_json(indent=2),
            encoding="utf-8",
        )

    def _read_manifest(self) -> dict[str, Any]:
        if not self._manifest_path.exists():
            return {"artifacts": {}, "generated_at": datetime.now(UTC).isoformat()}
        payload = json.loads(self._manifest_path.read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            return {"artifacts": {}, "generated_at": datetime.now(UTC).isoformat()}
        payload.setdefault("artifacts", {})
        return payload

    def _save_manifest(self, payload: dict[str, Any]) -> None:
        payload["generated_at"] = datetime.now(UTC).isoformat()
        self._manifest_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True, default=str),
            encoding="utf-8",
        )

    def _upsert_manifest(self, *, artifact: LearningArtifact, artifact_path: Path) -> None:
        manifest = self._read_manifest()
        artifacts = manifest.setdefault("artifacts", {})
        record = artifacts.setdefault(
            artifact.artifact_id,
            {
                "artifact_type": artifact.artifact_type.value,
                "latest_version": 0,
                "state": PromotionState.PROPOSED.value,
                "versions": {},
            },
        )
        versions = record.setdefault("versions", {})
        versions[str(artifact.version)] = {
            "path": str(artifact_path),
            "digest": artifact.digest,
            "created_at": artifact.created_at.isoformat(),
        }
        record["latest_version"] = max(int(record.get("latest_version", 0)), int(artifact.version))
        self._save_manifest(manifest)

    def _update_manifest_state(self, *, artifact_id: str, state: PromotionState, version: int) -> None:
        manifest = self._read_manifest()
        record = manifest.setdefault("artifacts", {}).setdefault(artifact_id, {})
        record["state"] = state.value
        record["latest_version"] = int(version)
        self._save_manifest(manifest)
