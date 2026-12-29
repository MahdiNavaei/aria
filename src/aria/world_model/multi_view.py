"""Multi-view world model augmentation (Phase 50, additive and deterministic)."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, Field

from aria.core.brain.world_memory import append_transition, recent_transitions
from aria.core.brain.world_model import WorldModelLearner


class MultiViewScoringWeights(BaseModel):
    local_view: float = 0.35
    global_view: float = 0.25
    cross_view_alignment: float = 0.2
    worst_case: float = 0.1
    average_outcome: float = 0.1


class MultiViewThresholds(BaseModel):
    alignment_degrade_threshold: float = Field(default=0.35, ge=0.0, le=1.0)
    confidence_single_view_threshold: float = Field(default=0.3, ge=0.0, le=1.0)
    planner_selection_min_score_delta: float = Field(default=0.05, ge=0.0, le=1.0)


class MultiViewWorldModelConfig(BaseModel):
    enabled: bool = False
    mode: str = "disabled"  # disabled|advisory|active
    view_list: list[str] = Field(default_factory=lambda: ["local_agent", "global_state", "external_observer", "latent_system"])
    default_horizon: int = 3
    max_view_transitions: int = 256
    max_candidates: int = 8
    enable_planner_selection: bool = True
    enable_executor_updates: bool = True
    emit_telemetry_logs: bool = True
    scoring_weights: MultiViewScoringWeights = Field(default_factory=MultiViewScoringWeights)
    thresholds: MultiViewThresholds = Field(default_factory=MultiViewThresholds)


def load_multi_view_world_model_config(state_or_preferences: Any) -> MultiViewWorldModelConfig:
    """Load phase50 config from AgentState/user_preferences/memory_context (backward compatible)."""
    user_prefs: dict[str, Any] = {}
    if isinstance(state_or_preferences, dict):
        maybe_prefs = state_or_preferences.get("user_preferences")
        if isinstance(maybe_prefs, dict):
            user_prefs = maybe_prefs
        else:
            user_prefs = state_or_preferences
    cfg_payload = user_prefs.get("multi_view_world_model")
    if not isinstance(cfg_payload, dict):
        return MultiViewWorldModelConfig()
    try:
        return MultiViewWorldModelConfig.model_validate(cfg_payload)
    except Exception:
        return MultiViewWorldModelConfig()


class MultiViewWorldModel:
    """Deterministic multi-view memory + prediction wrapper built over per-view transition models."""

    VERSION = "phase50.multi_view_world_model.v1"

    def __init__(self, store: dict[str, Any] | None = None) -> None:
        self._store = _normalize_store(store)

    @classmethod
    def from_store(cls, store: dict[str, Any] | None) -> "MultiViewWorldModel":
        return cls(store)

    @classmethod
    def bootstrap_from_world_memory(
        cls,
        world_memory_store: dict[str, Any] | None,
        *,
        view_list: list[str] | None = None,
        max_transitions: int = 256,
    ) -> "MultiViewWorldModel":
        model = cls()
        views = list(view_list or ["local_agent", "global_state", "external_observer", "latent_system"])
        transitions = recent_transitions(world_memory_store, limit=max_transitions)
        for row in transitions:
            if not isinstance(row, dict):
                continue
            local_pre = dict(row.get("pre_state") or {})
            local_post = dict(row.get("post_state") or {})
            action = dict(row.get("action") or {})
            diff = dict(row.get("state_diff_report") or {})
            drift = dict(row.get("drift_report") or {})
            semantic_success = row.get("semantic_success")
            unified_failure_type = row.get("unified_failure_type")
            metadata = dict(row.get("metadata") or {})
            for view_id in views:
                pre_view, post_view = _project_transition_to_view(view_id, local_pre, local_post, action, diff)
                model.update(
                    view_id,
                    {
                        "pre_state": pre_view,
                        "action": action,
                        "post_state": post_view,
                        "state_diff_report": diff,
                        "drift_report": drift,
                        "semantic_success": semantic_success,
                        "unified_failure_type": unified_failure_type,
                        "metadata": {**metadata, "bootstrapped_from_phase47_world_memory": True},
                    },
                    max_transitions=max_transitions,
                )
        return model

    def to_store(self) -> dict[str, Any]:
        return _normalize_store(self._store)

    def list_views(self) -> list[str]:
        return sorted(list((self._store.get("views") or {}).keys()))

    def view_memory(self, view_id: str) -> dict[str, Any]:
        views = self._store.setdefault("views", {})
        raw = views.get(str(view_id)) if isinstance(views, dict) else None
        return _normalize_view_store(raw, view_id=str(view_id))

    def update(
        self,
        view_id: str,
        transition: dict[str, Any] | None,
        *,
        max_transitions: int | None = None,
    ) -> dict[str, Any]:
        """Update world model per view after execution event (deterministic)."""
        view = str(view_id or "unknown").strip() or "unknown"
        payload = dict(transition or {})
        ts = str(payload.get("timestamp") or datetime.now(UTC).isoformat())
        pre_state = dict(payload.get("pre_state") or {})
        post_state = dict(payload.get("post_state") or {})
        action = payload.get("action")
        diff = payload.get("state_diff_report")
        drift = payload.get("drift_report")
        semantic_success = payload.get("semantic_success")
        unified_failure_type = payload.get("unified_failure_type")
        metadata = dict(payload.get("metadata") or {})
        metadata.setdefault("view_id", view)
        metadata.setdefault("timestamp", ts)

        views = self._store.setdefault("views", {})
        view_store = _normalize_view_store(views.get(view), view_id=view)
        views[view] = append_transition(
            view_store,
            state={**pre_state, "view_id": view},
            action=action,
            next_state={**post_state, "view_id": view},
            diff_report=diff,
            semantic_success=semantic_success,
            unified_failure_type=str(unified_failure_type or "none"),
            drift_report=drift,
            metadata=metadata,
            max_transitions=max_transitions or int(self._store.get("max_view_transitions") or 256),
        )
        self._store["views"] = dict(sorted(views.items(), key=lambda kv: str(kv[0])))

        log_row = {
            "event_name": "MULTI_VIEW_PREDICTION_COMPLETED",
            "event_type": "update",
            "view_id": view,
            "timestamp": ts,
            "transition_fingerprint": (((self._store["views"][view] or {}).get("last_transition") or {}).get("transition_fingerprint")),
        }
        telemetry = list(self._store.get("telemetry_logs") or [])
        telemetry.append(log_row)
        self._store["telemetry_logs"] = telemetry[-512:]
        self._store["version"] = self.VERSION
        self._store["updated_at"] = ts
        self._store["index"] = self._build_global_index()
        return self.to_store()

    def predict(
        self,
        view_id: str,
        context_snapshot: dict[str, Any] | None,
        *,
        horizon: int | None = None,
        related_views: list[str] | None = None,
    ) -> dict[str, Any]:
        """Predict future states for a view and compute cross-view alignment vectors."""
        view = str(view_id or "unknown").strip() or "unknown"
        h = max(1, int(horizon or 1))
        ctx = dict(context_snapshot or {})
        view_store = self.view_memory(view)
        learner = WorldModelLearner()
        summary = learner.update_model(recent_transitions(view_store, limit=128))
        action = ctx.get("action") if isinstance(ctx.get("action"), (dict, str)) else {"capability": "world.noop"}
        current = _snapshot_like(ctx, view_id=view)

        future_vectors: list[dict[str, Any]] = []
        predicted = dict(current)
        for step in range(h):
            next_pred = learner.predict_next_state(predicted, action)
            vector = {
                "view_id": view,
                "step": step + 1,
                "state_signature": str(next_pred.get("predicted_state_signature") or predicted.get("state_fingerprint") or "unknown"),
                "semantic_success_likelihood": float(next_pred.get("semantic_success_likelihood") or 0.0),
                "failure_risk": float(next_pred.get("failure_risk") or 0.0),
                "effect_score": float(next_pred.get("effect_score") or 0.0),
                "confidence": float(next_pred.get("confidence") or 0.0),
            }
            vector["latent_vector"] = _latent_vector(vector["state_signature"], dims=4)
            vector["vector_fingerprint"] = _hash_json(vector)
            future_vectors.append(vector)
            predicted = {
                "domain": str(next_pred.get("domain") or current.get("domain") or "unknown"),
                "state_fingerprint": vector["state_signature"],
                "primary_signature": vector["state_signature"],
                "affordance_signature": current.get("affordance_signature"),
            }

        peer_source = self.list_views() if related_views is None else list(related_views)
        peers = [v for v in peer_source if str(v) != view]
        alignment_vectors: dict[str, list[dict[str, Any]]] = {}
        for peer in sorted(peers):
            peer_vectors = self._predict_peer_vectors(peer, ctx, horizon=h)
            zipped: list[dict[str, Any]] = []
            for lv, pv in zip(future_vectors, peer_vectors, strict=False):
                align = _signature_alignment(str(lv.get("state_signature") or ""), str(pv.get("state_signature") or ""))
                zipped.append(
                    {
                        "step": int(lv.get("step") or 0),
                        "peer_view_id": str(peer),
                        "alignment_score": round(align, 6),
                        "local_state_signature": str(lv.get("state_signature") or ""),
                        "peer_state_signature": str(pv.get("state_signature") or ""),
                    }
                )
            alignment_vectors[str(peer)] = zipped

        confidence = _mean([float(v.get("confidence") or 0.0) for v in future_vectors])
        align_scores = [
            float(r.get("alignment_score") or 0.0)
            for rows in alignment_vectors.values()
            for r in rows
            if isinstance(r, dict)
        ]
        out = {
            "view_id": view,
            "future_state_vectors": future_vectors,
            "cross_view_alignment_vectors": alignment_vectors,
            "prediction_confidence_score": round(_clamp01(confidence), 6),
            "prediction_uncertainty_score": round(_clamp01(1.0 - confidence), 6),
            "cross_view_alignment_score": round(_clamp01(_mean(align_scores)), 6),
            "world_model_summary": summary.model_dump(mode="json"),
        }
        out["prediction_fingerprint"] = _hash_json(out)
        return out

    def build_replay_batches(self, *, batch_size: int = 32) -> dict[str, Any]:
        """Return deterministic per-view replay batches for batch training/replay workflows."""
        size = max(1, int(batch_size))
        views = self._store.get("views") if isinstance(self._store.get("views"), dict) else {}
        batches: list[dict[str, Any]] = []
        for view_id in sorted(views.keys()):
            rows = list(((views.get(view_id) or {}).get("transitions")) or [])
            for i in range(0, len(rows), size):
                chunk = [dict(x) for x in rows[i : i + size] if isinstance(x, dict)]
                item = {
                    "view_id": str(view_id),
                    "batch_index": i // size,
                    "size": len(chunk),
                    "transitions": chunk,
                }
                item["batch_fingerprint"] = _hash_json(
                    {"view_id": item["view_id"], "batch_index": item["batch_index"], "transitions": [r.get("transition_fingerprint") for r in chunk]}
                )
                batches.append(item)
        out = {"version": self.VERSION, "batch_size": size, "batches": batches}
        out["replay_fingerprint"] = _hash_json(out)
        return out

    def batch_training_payloads(self, *, batch_size: int = 32) -> dict[str, Any]:
        """Alias for replay/batch training export (prompt-required feature)."""
        replay = self.build_replay_batches(batch_size=batch_size)
        return {
            "version": self.VERSION,
            "batch_size": replay["batch_size"],
            "view_batch_counts": _view_batch_counts(replay["batches"]),
            "batches": replay["batches"],
            "replay_fingerprint": replay["replay_fingerprint"],
        }

    def _predict_peer_vectors(self, view_id: str, ctx: dict[str, Any], *, horizon: int) -> list[dict[str, Any]]:
        peer = self.predict(view_id, ctx, horizon=horizon, related_views=[])
        return [dict(x) for x in list(peer.get("future_state_vectors") or []) if isinstance(x, dict)]

    def _build_global_index(self) -> dict[str, Any]:
        views = self._store.get("views") if isinstance(self._store.get("views"), dict) else {}
        per_view_counts: dict[str, int] = {}
        total = 0
        for view_id in sorted(views.keys()):
            count = len(list(((views.get(view_id) or {}).get("transitions")) or []))
            per_view_counts[str(view_id)] = count
            total += count
        index = {
            "version": self.VERSION,
            "view_count": len(per_view_counts),
            "transition_count": total,
            "per_view_transition_counts": per_view_counts,
            "telemetry_count": len(list(self._store.get("telemetry_logs") or [])),
        }
        index["index_fingerprint"] = _hash_json(index)
        return index


def _normalize_store(store: dict[str, Any] | None) -> dict[str, Any]:
    raw = dict(store or {})
    raw.setdefault("version", MultiViewWorldModel.VERSION)
    raw.setdefault("views", {})
    if not isinstance(raw.get("views"), dict):
        raw["views"] = {}
    raw["views"] = {
        str(k): _normalize_view_store(v, view_id=str(k))
        for k, v in raw["views"].items()
        if isinstance(v, dict)
    }
    if not isinstance(raw.get("telemetry_logs"), list):
        raw["telemetry_logs"] = []
    if not isinstance(raw.get("index"), dict):
        raw["index"] = {}
    raw.setdefault("max_view_transitions", 256)
    return raw


def _normalize_view_store(store: dict[str, Any] | None, *, view_id: str) -> dict[str, Any]:
    out = dict(store or {})
    out.setdefault("view_id", str(view_id))
    if not isinstance(out.get("transitions"), list):
        out["transitions"] = []
    if not isinstance(out.get("index"), dict):
        out["index"] = {}
    return out


def _project_transition_to_view(
    view_id: str,
    pre_state: dict[str, Any],
    post_state: dict[str, Any],
    action: dict[str, Any],
    diff: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any]]:
    view = str(view_id or "unknown")
    pre = dict(pre_state or {})
    post = dict(post_state or {})
    if view == "local_agent":
        return ({**pre, "view_id": view}, {**post, "view_id": view})
    if view == "global_state":
        return (_aggregate_snapshot(pre, action, diff, phase="pre"), _aggregate_snapshot(post, action, diff, phase="post"))
    if view == "external_observer":
        return (_observer_projection(pre, action, diff, phase="pre"), _observer_projection(post, action, diff, phase="post"))
    if view == "latent_system":
        return (_latent_projection(pre, action, diff, phase="pre"), _latent_projection(post, action, diff, phase="post"))
    return ({**pre, "view_id": view}, {**post, "view_id": view})


def _aggregate_snapshot(snapshot: dict[str, Any], action: dict[str, Any], diff: dict[str, Any], *, phase: str) -> dict[str, Any]:
    domain = str(snapshot.get("domain") or "unknown")
    sig = str(snapshot.get("state_fingerprint") or snapshot.get("primary_signature") or "unknown")
    return {
        "domain": f"global:{domain}",
        "view_id": "global_state",
        "state_fingerprint": _hash_json({"phase": phase, "sig": sig, "cap": action.get("capability"), "diff": diff.get("diff_type")}),
        "primary_signature": sig,
        "affordance_signature": str(snapshot.get("affordance_signature") or ""),
        "metadata": {"phase": phase, "capability": str(action.get("capability") or ""), "diff_type": str(diff.get("diff_type") or "generic")},
    }


def _observer_projection(snapshot: dict[str, Any], action: dict[str, Any], diff: dict[str, Any], *, phase: str) -> dict[str, Any]:
    sig = str(snapshot.get("state_fingerprint") or snapshot.get("primary_signature") or "unknown")
    return {
        "domain": str(snapshot.get("domain") or "unknown"),
        "view_id": "external_observer",
        "state_fingerprint": _hash_json({"observer": True, "phase": phase, "sig": sig}),
        "primary_signature": sig,
        "affordance_signature": str(snapshot.get("affordance_signature") or ""),
        "metadata": {"phase": phase, "observed_capability": str(action.get("capability") or ""), "effect_occurred": bool(diff.get("effect_occurred"))},
    }


def _latent_projection(snapshot: dict[str, Any], action: dict[str, Any], diff: dict[str, Any], *, phase: str) -> dict[str, Any]:
    sig = str(snapshot.get("state_fingerprint") or snapshot.get("primary_signature") or "unknown")
    lat_sig = _hash_json({"latent": True, "phase": phase, "sig": sig, "cap": action.get("capability"), "diff": diff.get("diff_type")})
    return {
        "domain": "latent_system",
        "view_id": "latent_system",
        "state_fingerprint": lat_sig,
        "primary_signature": sig,
        "affordance_signature": str(snapshot.get("affordance_signature") or ""),
        "metadata": {"latent_vector": _latent_vector(lat_sig, dims=6)},
    }


def _snapshot_like(snapshot: dict[str, Any], *, view_id: str) -> dict[str, Any]:
    sig = str(snapshot.get("state_fingerprint") or snapshot.get("primary_signature") or snapshot.get("page_url") or "unknown")
    return {
        "domain": str(snapshot.get("domain") or "unknown"),
        "view_id": str(view_id),
        "state_fingerprint": sig,
        "primary_signature": sig,
        "affordance_signature": str(snapshot.get("affordance_signature") or ""),
        "action": snapshot.get("action"),
    }


def _latent_vector(signature: str, *, dims: int = 4) -> list[float]:
    sig = str(signature or "unknown").encode("utf-8")
    digest = hashlib.sha256(sig).digest()
    vals: list[float] = []
    for i in range(max(1, int(dims))):
        chunk = digest[i * 2 : (i * 2) + 2]
        if len(chunk) < 2:
            chunk = (chunk + b"\x00\x00")[:2]
        raw = int.from_bytes(chunk, "big")
        vals.append(round((raw / 65535.0), 6))
    return vals


def _signature_alignment(a: str, b: str) -> float:
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0
    return (len(set(a[:16]).intersection(set(b[:16]))) / max(1, len(set(a[:16]).union(set(b[:16])))))


def _view_batch_counts(batches: list[dict[str, Any]]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for row in batches:
        vid = str((row or {}).get("view_id") or "unknown")
        counts[vid] = counts.get(vid, 0) + 1
    return dict(sorted(counts.items()))


def _mean(values: list[float]) -> float:
    rows = [float(v) for v in values]
    return (sum(rows) / len(rows)) if rows else 0.0


def _clamp01(v: float) -> float:
    if v <= 0.0:
        return 0.0
    if v >= 1.0:
        return 1.0
    return float(v)


def _hash_json(value: Any) -> str:
    try:
        raw = json.dumps(value, sort_keys=True, ensure_ascii=False, default=str, separators=(",", ":"))
    except Exception:
        raw = str(value)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]
