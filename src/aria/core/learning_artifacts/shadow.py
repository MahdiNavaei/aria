"""Shadow-mode evaluation for non-invasive artifact validation."""

from __future__ import annotations

import hashlib
import json
from typing import Any

from aria.core.learning_artifacts.models import LearningArtifact, ShadowEvaluationResult


def evaluate_shadow(
    *,
    artifact: LearningArtifact,
    context: dict[str, Any],
) -> ShadowEvaluationResult:
    """Evaluate whether artifact would have fired without mutating runtime state."""

    context_copy = json.loads(json.dumps(context or {}, ensure_ascii=False, default=str))
    payload_text = json.dumps(artifact.payload, ensure_ascii=False, sort_keys=True, default=str).lower()
    context_text = json.dumps(context_copy, ensure_ascii=False, sort_keys=True, default=str).lower()
    matched_signals: list[str] = []
    for token in ("error_code", "trigger", "policy", "risk", "unsafe", "confirm"):
        if token in payload_text and token in context_text:
            matched_signals.append(token)
    would_fire = bool(matched_signals)
    benefit = min(1.0, 0.25 + (0.15 * len(matched_signals)))
    false_positive_risk = max(0.0, 0.6 - (0.1 * len(matched_signals)))
    digest = hashlib.sha256(context_text.encode("utf-8")).hexdigest()
    return ShadowEvaluationResult(
        artifact_id=artifact.artifact_id,
        version=int(artifact.version),
        would_have_fired=would_fire,
        false_positive_risk=round(false_positive_risk, 3),
        estimated_benefit=round(benefit, 3),
        matched_signals=matched_signals,
        context_digest=f"sha256:{digest}",
    )

