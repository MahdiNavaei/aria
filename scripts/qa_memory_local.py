"""Opt-in real Persian memory QA; requires pre-provisioned model and loopback Qdrant."""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import sys
import tempfile
import time
from unittest.mock import patch
from uuid import uuid4

EXPECTED_MODEL_SHA256 = "ff854522d2c2832786f73de918fb5147ed24f88c5b1a3145b9023d8b9bcc2acc"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", type=Path, required=True, help="Verified local Tooka snapshot")
    parser.add_argument("--qdrant-port", type=int, default=6333)
    args = parser.parse_args()
    if not 1 <= args.qdrant_port <= 65535:
        parser.error("Invalid Qdrant port")
    model_path = args.model_dir.resolve(strict=True)
    with (model_path / "model.safetensors").open("rb") as weights:
        if hashlib.file_digest(weights, "sha256").hexdigest() != EXPECTED_MODEL_SHA256:
            raise RuntimeError("Unexpected Tooka model digest")

    os.environ.update({
        "MEM0_TELEMETRY": "false", "ARIA_MEM0_ALLOW_DOWNLOAD": "false",
        "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1",
        "ARIA_ENV": "test", "ARIA_AUTO_DOCKER": "0",
    })
    blocked = []

    def local_network_only(event, audit_args):
        if event != "socket.connect":
            return
        target = audit_args[1]
        if not isinstance(target, tuple):
            return
        host = target[0]
        if host == "localhost":
            return
        try:
            if ipaddress.ip_address(host).is_loopback:
                return
        except ValueError:
            pass
        blocked.append(True)
        raise RuntimeError("QA external network denied")

    # The audit hook is process-wide; this standalone QA script owns the process.
    sys.addaudithook(local_network_only)
    with tempfile.TemporaryDirectory(prefix="aria-memory-qa-") as directory:
        os.environ["MEM0_DIR"] = str(Path(directory) / "mem0")
        asyncio.run(run(model_path, args.qdrant_port, Path(directory), blocked))


async def run(model_path: Path, port: int, root: Path, blocked: list[bool]) -> None:
    from aria.core.memory.episodic import EpisodicMemory
    from aria.core.memory.mem0_config import build_mem0_runtime_config, require_mem0_local_assets
    from aria.core.memory.scope import MemoryScope
    from aria.core.memory.semantic import SemanticMemory
    from mem0 import Memory
    from qdrant_client import QdrantClient

    class NoLLM:
        def generate_response(self, *args, **kwargs):
            raise AssertionError("Unexpected LLM inference in fixture")

    collection = "aria_qa_tooka_" + uuid4().hex
    config = build_mem0_runtime_config(collection_name=collection)
    config["history_db_path"] = str(root / "history.sqlite")
    config["vector_store"]["config"].update(host="127.0.0.1", port=port)
    config["embedder"]["config"]["model"] = str(model_path)
    config["embedder"]["config"]["model_kwargs"]["device"] = "cpu"
    require_mem0_local_assets()
    qdrant = QdrantClient(host="127.0.0.1", port=port)
    if qdrant.collection_exists(collection):
        raise RuntimeError("QA collection unexpectedly exists")
    try:
        started = time.monotonic()
        with patch("mem0.memory.main.LlmFactory.create", return_value=NoLLM()):
            memory = Memory.from_config(config)
        print(f"Actual Tooka CPU model initialized in {time.monotonic()-started:.2f}s")
        vector = memory.embedding_model.embed("پیش بینی آلودگی هوای تهران")
        assert len(vector) == 1024
        print("Actual model generated a 1024-dimensional Persian embedding")

        # Deliberately similar legacy-normalized identities exercise v2 isolation.
        scope_a = MemoryScope.create(tenant_id="qa", user_id="qa/a", run_id="run")
        scope_b = MemoryScope.create(tenant_id="qa", user_id="qa?a", run_id="run")
        a = SemanticMemory(root / "artifacts", memory, scope_id=scope_a.scoped_user_id("semantic"))
        b = SemanticMemory(root / "artifacts", memory, scope_id=scope_b.scoped_user_id("semantic"))
        for sem, label, content in (
            (a, "alpha", "مهارت دریافت گزارش آلودگی هوا"),
            (b, "beta", "مهارت تحلیل اطلاعات فروش"),
        ):
            sem._artifact_path("skills", "shared.skill").write_text(json.dumps({"label": label}))
            memory.add(content, user_id=sem._scope_id,
                       metadata={"type": "skill", "skill_id": "shared.skill", "domain": "shared"},
                       infer=False)
        ar = await a.find_skills("گزارش آلودگی هوا", domain="shared", limit=10)
        br = await b.find_skills("تحلیل اطلاعات فروش", domain="shared", limit=10)
        assert [x["definition"]["label"] for x in ar] == ["alpha"]
        assert [x["definition"]["label"] for x in br] == ["beta"]
        print("Real Persian semantic retrieval through ARIA, Mem0 and Qdrant: isolated results")

        ea = EpisodicMemory(scope_a.scoped_user_id("episodic"), memory)
        eb = EpisodicMemory(scope_b.scoped_user_id("episodic"), memory)
        id_a = memory.add("ثبت وضعیت گزارش هوا", user_id=ea.user_id,
                          metadata={"domain": "qa"}, infer=False)["results"][0]["id"]
        id_b = memory.add("ثبت وضعیت گزارش فروش", user_id=eb.user_id,
                          metadata={"domain": "qa"}, infer=False)["results"][0]["id"]
        assert [m["id"] for m in await ea.get_all()] == [id_a]
        assert [m["id"] for m in await eb.get_all()] == [id_b]
        assert [m["id"] for m in await ea.recall_similar("گزارش هوا", filters={"domain": "qa"})] == [id_a]
        try:
            await ea.update_experience(id_b, {"outcome": "must not update"})
        except PermissionError:
            pass
        else:
            raise AssertionError("Foreign update accepted")
        await ea.update_experience(id_a, {"outcome": "updated"})
        assert memory.get(id_b)["memory"] == "ثبت وضعیت گزارش فروش"
        assert json.loads(memory.get(id_a)["memory"]) == {"outcome": "updated"}
        assert qdrant.get_collection(collection).config.params.vectors.size == 1024
        assert not blocked
        print("Real episodic search/get/update and owner isolation; Qdrant dimension 1024")
        print("Zero blocked external connect attempts; no live LLM inference or model-quality benchmark")
    finally:
        if qdrant.collection_exists(collection):
            qdrant.delete_collection(collection)
        qdrant.close()


if __name__ == "__main__":
    main()
