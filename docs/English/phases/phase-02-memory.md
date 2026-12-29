---
title: "Phase 2: Memory System with Mem0"
version: v1
date: "2026-02-02"
status: pending
---

# Phase 2: Memory System (Mem0)

## 🎯 Phase Goal

Implement Unified Memory System with three tiers:
- **Working Memory**: Current task context (Redis-backed)
- **Episodic Memory**: Past experiences (Mem0)
- **Semantic Memory**: General knowledge and skills (Mem0 + Vector DB)

## 📋 Prerequisites and Setup

### Pre-start Checklist

```bash
# ✅ Phases 0 and 1 must be completed
ls src/aria/models/events/    # Must exist
ls src/aria/adapters/kafka/   # Must exist
ls src/aria/adapters/redis/   # Must exist

# Test Event Bus
python -c "from aria.adapters.kafka import EventBus; print('OK')"

# Test State Store
python -c "from aria.adapters.redis import StateStore; print('OK')"
```

### Docker Services That Must Be Running

```bash
# Start services (if not already running)
docker compose up -d redpanda redis qdrant

# Check status
docker compose ps

# These should be running:
# - redpanda (port 9092)
# - redis (port 6379)
# - qdrant (port 6333) ← New for Mem0

# Test Qdrant
curl http://localhost:6333/health
```

### Python Packages Required for This Phase

```bash
# Install Mem0 and dependencies
pip install mem0ai>=0.1.0
pip install qdrant-client>=1.7.0

# Or ChromaDB instead of Qdrant (simpler for development):
pip install chromadb>=0.4.0
```

### Adding Qdrant to docker-compose.yml

If you didn't add it in Phase 0:

```yaml
# Add to docker-compose.yml
  qdrant:
    image: qdrant/qdrant:v1.7.4
    ports:
      - "6333:6333"
      - "6334:6334"
    volumes:
      - qdrant_data:/qdrant/storage
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:6333/health"]
      interval: 10s
      timeout: 5s
      retries: 5

volumes:
  qdrant_data:
```

### Required Config Files

> 📖 **Complete Reference:** `Docs/llm-models.md`

```yaml
# config/memory.yaml
memory:
  provider: mem0
  
  mem0:
    vector_store:
      provider: qdrant
      config:
        host: localhost
        port: 6333
        collection_name: aria_memories
    
    embedder:
      # ✅ Persian Embedding Model: Tooka-SBERT-V2-Large (Enhanced)
      # 🔗 https://huggingface.co/PartAI/Tooka-SBERT-V2-Large
      provider: sentence_transformers
      config:
        model_name: PartAI/Tooka-SBERT-V2-Large  # 🆕 V2-Large version
        embedding_dims: 1024  # ✅ Confirmed
        max_sequence_length: 512
        persian_support: true
      
      # Alternative (if V2-Large is too heavy):
      fallback:
        provider: sentence_transformers
        model_name: PartAI/Tooka-SBERT  # V1 version
```

### Available Embedding Model

### Embedding Model: Tooka-SBERT-V2-Large 🆕

> 🔗 **HuggingFace:** [PartAI/Tooka-SBERT-V2-Large](https://huggingface.co/PartAI/Tooka-SBERT-V2-Large)  
> 📁 **Available File:** `Tooka-SBERT-V2-Large.safetensors`

```bash
# Install sentence-transformers
pip install sentence-transformers>=2.2.0

# Test model loading (V2-Large version - better and newer):
python -c "
from sentence_transformers import SentenceTransformer

# ✅ V2-Large version (recommended)
model = SentenceTransformer('PartAI/Tooka-SBERT-V2-Large')

# Test
sentences = ['Hello world', 'Greetings to you']
embeddings = model.encode(sentences)
print(f'Shape: {embeddings.shape}')  # [2, 1024]
print('Tooka-SBERT-V2-Large loaded successfully!')
"
```

**Tooka-SBERT-V2-Large Features:**
- 🇮🇷 **Best Persian SBERT** - V2-Large version
- **1024 dimensions** (high quality)
- Max 512 tokens
- Improved over V1
- Suitable for: Semantic search, Skill matching, Job matching

**Alternative (V1):**
```python
# If V2-Large is too heavy:
model = SentenceTransformer('PartAI/Tooka-SBERT')  # V1 version
```

### 🔧 Embedder Class Implementation (REQUIRED CODE) 🆕

> ⚠️ **Important:** Tooka-SBERT model does **not** work with Ollama. Must use `sentence-transformers`.

**File:** `src/aria/core/memory/embedder.py`

```python
"""
Persian Embedder using Tooka-SBERT-V2-Large

⚠️ This model is safetensors format and does not work with Ollama
🔗 https://huggingface.co/PartAI/Tooka-SBERT-V2-Large
"""

from __future__ import annotations
import logging
from typing import Optional, Union
import numpy as np

logger = logging.getLogger(__name__)


class PersianEmbedder:
    """
    Persian text embeddings using Tooka-SBERT-V2-Large
    
    Dimensions: 1024
    Max sequence: 512 tokens
    Best for: Semantic search, skill matching, job matching
    """
    
    def __init__(
        self,
        model_name: str = "PartAI/Tooka-SBERT-V2-Large",
        fallback_model: str = "PartAI/Tooka-SBERT"
    ):
        self.model_name = model_name
        self.fallback_model = fallback_model
        self.dimensions = 1024
        
        self._model = None
        self._loaded = False
    
    def load(self) -> None:
        """Load model into memory (lazy loading)"""
        if self._loaded:
            return
        
        from sentence_transformers import SentenceTransformer
        
        try:
            logger.info(f"Loading embedder: {self.model_name}")
            self._model = SentenceTransformer(self.model_name)
            self._loaded = True
            logger.info(f"Embedder loaded: {self.model_name}")
        except Exception as e:
            logger.warning(f"Failed to load {self.model_name}: {e}, trying fallback")
            self._model = SentenceTransformer(self.fallback_model)
            self._loaded = True
            logger.info(f"Fallback embedder loaded: {self.fallback_model}")
    
    def unload(self) -> None:
        """Unload model to free memory"""
        self._model = None
        self._loaded = False
    
    def embed(
        self,
        texts: Union[str, list[str]],
        normalize: bool = True
    ) -> np.ndarray:
        """
        Generate embeddings for text(s)
        
        Args:
            texts: Single text or list of texts
            normalize: Normalize vectors to unit length
            
        Returns:
            numpy array of shape [N, 1024]
        """
        self.load()
        
        if isinstance(texts, str):
            texts = [texts]
        
        embeddings = self._model.encode(
            texts,
            normalize_embeddings=normalize,
            show_progress_bar=False
        )
        
        return embeddings
    
    def embed_single(self, text: str) -> list[float]:
        """Generate embedding for single text (returns list)"""
        return self.embed(text)[0].tolist()
    
    def similarity(self, text1: str, text2: str) -> float:
        """Calculate cosine similarity between two texts"""
        from sentence_transformers.util import cos_sim
        
        emb1 = self.embed(text1)
        emb2 = self.embed(text2)
        
        return float(cos_sim(emb1, emb2)[0][0])
    
    def find_most_similar(
        self,
        query: str,
        candidates: list[str],
        top_k: int = 5
    ) -> list[tuple[int, str, float]]:
        """
        Find most similar texts to query
        
        Returns:
            List of (index, text, score) tuples
        """
        from sentence_transformers.util import cos_sim
        
        query_emb = self.embed(query)
        candidate_embs = self.embed(candidates)
        
        scores = cos_sim(query_emb, candidate_embs)[0]
        
        # Sort by score descending
        indices = scores.argsort(descending=True)[:top_k]
        
        return [
            (int(idx), candidates[idx], float(scores[idx]))
            for idx in indices
        ]


# Singleton instance
_embedder_instance: Optional[PersianEmbedder] = None


def get_embedder() -> PersianEmbedder:
    """Get singleton embedder instance"""
    global _embedder_instance
    if _embedder_instance is None:
        _embedder_instance = PersianEmbedder()
    return _embedder_instance


# Quick test
if __name__ == "__main__":
    embedder = PersianEmbedder()
    
    texts = ["Python developer", "Python developer", "Web developer"]
    embeddings = embedder.embed(texts)
    
    print(f"Shape: {embeddings.shape}")  # [3, 1024]
    
    # Similarity
    sim = embedder.similarity("developer", "developer")
    print(f"Similarity: {sim:.4f}")
    
    # Search
    results = embedder.find_most_similar(
        "Python programmer",
        texts
    )
    for idx, text, score in results:
        print(f"  {score:.4f}: {text}")
```

**Required packages:**
```bash
pip install sentence-transformers>=2.2.0
```

### Alternative (only if Tooka does not work)

```bash
# If Tooka-SBERT does not work:
ollama pull nomic-embed-text  # 768 dimensions (English)
```

### Environment Variables

```bash
# Add to .env
QDRANT_HOST=localhost
QDRANT_PORT=6333
EMBEDDING_MODEL=PartAI/Tooka-SBERT-V2-Large  # V2-Large version (preferred)
EMBEDDING_DIMS=1024
```

### Files that must exist from previous phases

```
WorkFinder/
├── src/aria/
│   ├── adapters/
│   │   ├── kafka/
│   │   │   ├── __init__.py
│   │   │   └── event_bus.py      # from Phase 1
│   │   └── redis/
│   │       ├── __init__.py
│   │       └── state_store.py    # from Phase 1
│   └── models/
│       └── events/
│           ├── __init__.py
│           └── envelope.py       # from Phase 1
├── config/
│   ├── default.yaml
│   └── memory.yaml               # ← we create this
└── docker-compose.yml            # updated with qdrant
```

## 🔗 Reference Projects for This Phase

| Project | Type | Purpose |
|---------|------|---------|
| **Mem0** | 📥 pip install | Main memory system (46k stars) |
| **OpenClaw** | 💡 Idea | Memory persistence patterns |

---

## Step 1: Install and Setup Mem0

### Description
Install Mem0 and initial setup with vector store.

### Tasks
1. Install mem0ai
2. Configure vector store (Qdrant/ChromaDB)
3. Configuration

### Codex Prompt

```
Setup Mem0 for ARIA memory system:

Reference: Docs/unified-memory.md for memory architecture

1. Add to pyproject.toml dependencies:
   - mem0ai>=0.1.0
   - qdrant-client>=1.7.0 (or chromadb>=0.4.0 for local)

2. Update docker-compose.yml to add Qdrant:
   ```yaml
   qdrant:
     image: qdrant/qdrant:v1.7.4
     ports:
       - "6333:6333"
       - "6334:6334"
     volumes:
       - qdrant_data:/qdrant/storage
     environment:
       QDRANT__SERVICE__GRPC_PORT: 6334
   ```

3. Create config/memory.yaml:
   ```yaml
   memory:
     provider: mem0
     
     mem0:
       # Vector store
       vector_store:
         provider: qdrant
         config:
           host: localhost
           port: 6333
           collection_name: aria_memories
       
       # Embedding model (sentence-transformers, NOT Ollama)
       # ⚠️ Tooka-SBERT does not work with Ollama!
       embedder:
         provider: sentence_transformers
         config:
           model_name: PartAI/Tooka-SBERT-V2-Large
           embedding_dims: 1024
       
       # LLM for memory operations
       llm:
         provider: ollama
         config:
           model: aria-brain  # qwen3-7b-instruct
           temperature: 0.1
     
     # Memory tiers
     tiers:
       working:
         backend: redis
         ttl: 3600  # 1 hour
         max_items: 100
       
       episodic:
         backend: mem0
         retention_days: 90
       
       semantic:
         backend: mem0
         retention_days: -1  # permanent
   ```

4. Update src/aria/config/memory.py with MemoryConfig class
```

---

## Step 2: Working Memory (Redis-based)

### Description
Implement Working Memory for current task context.

### Tasks
1. WorkingMemory class
2. Context window management
3. Automatic summarization

### Codex Prompt

```
Create Working Memory implementation in src/aria/core/memory/working.py:

Reference: Docs/unified-memory.md section 2.1

```python
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional
from aria.adapters.redis import get_state_store
from aria.utils.logging import get_logger

logger = get_logger(__name__)

@dataclass
class MemoryItem:
    """Single item in working memory."""
    content: dict[str, Any]
    timestamp: datetime = field(default_factory=datetime.utcnow)
    source: str = "unknown"  # brain, eye, hand, human
    importance: float = 0.5  # 0-1 scale
    
    def to_dict(self) -> dict:
        return {
            "content": self.content,
            "timestamp": self.timestamp.isoformat(),
            "source": self.source,
            "importance": self.importance,
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> "MemoryItem":
        return cls(
            content=data["content"],
            timestamp=datetime.fromisoformat(data["timestamp"]),
            source=data["source"],
            importance=data["importance"],
        )

class WorkingMemory:
    """
    Short-term memory for current task context.
    
    Backed by Redis for fast access.
    Implements a sliding window with importance-based retention.
    """
    
    def __init__(self, session_id: str, max_items: int = 100):
        self.session_id = session_id
        self.max_items = max_items
        self._store = None
    
    async def _get_store(self):
        if self._store is None:
            self._store = await get_state_store()
        return self._store
    
    async def add(
        self,
        content: dict[str, Any],
        source: str = "unknown",
        importance: float = 0.5
    ) -> None:
        """Add item to working memory."""
        store = await self._get_store()
        item = MemoryItem(
            content=content,
            source=source,
            importance=importance
        )
        await store.push_to_memory(
            self.session_id,
            item.to_dict(),
            max_items=self.max_items
        )
        logger.debug(
            "Added to working memory",
            session_id=self.session_id,
            source=source
        )
    
    async def get_recent(self, limit: int = 10) -> list[MemoryItem]:
        """Get most recent items."""
        store = await self._get_store()
        items = await store.get_memory(self.session_id, limit=limit)
        return [MemoryItem.from_dict(item) for item in items]
    
    async def get_by_source(self, source: str, limit: int = 5) -> list[MemoryItem]:
        """Get items from specific source."""
        all_items = await self.get_recent(limit=self.max_items)
        return [item for item in all_items if item.source == source][:limit]
    
    async def get_context_window(self, max_tokens: int = 4000) -> str:
        """
        Get formatted context for LLM prompt.
        Prioritizes by importance and recency.
        """
        items = await self.get_recent(limit=50)
        
        # Sort by importance * recency
        now = datetime.utcnow()
        scored = []
        for item in items:
            age_hours = (now - item.timestamp).total_seconds() / 3600
            recency_score = 1 / (1 + age_hours)  # Decay over time
            score = item.importance * 0.7 + recency_score * 0.3
            scored.append((score, item))
        
        scored.sort(key=lambda x: x[0], reverse=True)
        
        # Build context string
        context_parts = []
        estimated_tokens = 0
        
        for _, item in scored:
            part = f"[{item.source}] {item.content}"
            part_tokens = len(part) // 4  # Rough estimate
            
            if estimated_tokens + part_tokens > max_tokens:
                break
            
            context_parts.append(part)
            estimated_tokens += part_tokens
        
        return "\n".join(context_parts)
    
    async def clear(self) -> None:
        """Clear all working memory for session."""
        store = await self._get_store()
        # Implementation depends on Redis adapter
        await store._client.delete(f"aria:memory:{self.session_id}")

    async def summarize_and_archive(self, llm_client) -> str:
        """
        Summarize current context and prepare for archival.
        Called when task completes or context gets too large.
        """
        context = await self.get_context_window(max_tokens=8000)
        
        prompt = f"""Summarize this task context concisely:

{context}

Provide a brief summary (2-3 sentences) capturing:
1. What was the goal
2. Key actions taken
3. Final outcome
"""
        summary = await llm_client.generate(prompt)
        return summary
```

Also create:
- src/aria/core/memory/__init__.py exporting all memory classes
- Unit tests in tests/unit/test_working_memory.py
```

---

## Step 3: Episodic Memory (Mem0)

### Description
Implement Episodic Memory for storing experiences and recall.

### Tasks
1. EpisodicMemory class wrapping Mem0
2. Experience storage
3. Similarity search

### Codex Prompt

```
Create Episodic Memory implementation in src/aria/core/memory/episodic.py:

Reference: Docs/unified-memory.md section 2.2 and Mem0 documentation

```python
from mem0 import Memory
from typing import Any, Optional
from datetime import datetime
from aria.config import get_settings
from aria.utils.logging import get_logger

logger = get_logger(__name__)

class EpisodicMemory:
    """
    Long-term memory for past experiences and interactions.
    
    Backed by Mem0 for intelligent storage and retrieval.
    Stores task executions, user interactions, successes/failures.
    """
    
    def __init__(self, user_id: str = "default"):
        self.user_id = user_id
        self._mem0: Memory | None = None
    
    def _get_mem0(self) -> Memory:
        """Lazy initialization of Mem0 client."""
        if self._mem0 is None:
            settings = get_settings().memory.mem0
            
            config = {
                "vector_store": {
                    "provider": settings.vector_store.provider,
                    "config": settings.vector_store.config.model_dump(),
                },
                "embedder": {
                    "provider": settings.embedder.provider,
                    "config": settings.embedder.config.model_dump(),
                },
                "llm": {
                    "provider": settings.llm.provider,
                    "config": settings.llm.config.model_dump(),
                },
            }
            
            self._mem0 = Memory.from_config(config)
            logger.info("Mem0 initialized", user_id=self.user_id)
        
        return self._mem0
    
    async def add_experience(
        self,
        experience: dict[str, Any],
        metadata: dict[str, Any] | None = None
    ) -> str:
        """
        Store a new experience.
        
        Args:
            experience: Dict with keys like:
                - goal: What was attempted
                - actions: List of actions taken
                - outcome: success/failure/partial
                - context: Relevant context
            metadata: Additional metadata (domain, timestamp, etc.)
        """
        mem0 = self._get_mem0()
        
        # Format for Mem0
        messages = [
            {
                "role": "user",
                "content": f"Task goal: {experience.get('goal', 'Unknown')}"
            },
            {
                "role": "assistant", 
                "content": f"Actions: {experience.get('actions', [])}. Outcome: {experience.get('outcome', 'unknown')}"
            }
        ]
        
        result = mem0.add(
            messages,
            user_id=self.user_id,
            metadata={
                **(metadata or {}),
                "timestamp": datetime.utcnow().isoformat(),
                "type": "experience",
            }
        )
        
        logger.debug(
            "Experience stored",
            user_id=self.user_id,
            outcome=experience.get('outcome')
        )
        
        return result.get("id", "")
    
    async def recall_similar(
        self,
        query: str,
        limit: int = 5,
        filters: dict[str, Any] | None = None
    ) -> list[dict]:
        """
        Recall experiences similar to query.
        
        Args:
            query: Natural language query describing situation
            limit: Max results to return
            filters: Optional metadata filters
        """
        mem0 = self._get_mem0()
        
        results = mem0.search(
            query,
            user_id=self.user_id,
            limit=limit,
        )
        
        # Filter by metadata if provided
        if filters:
            results = [
                r for r in results
                if all(r.get("metadata", {}).get(k) == v for k, v in filters.items())
            ]
        
        logger.debug(
            "Recalled experiences",
            query=query[:50],
            count=len(results)
        )
        
        return results
    
    async def recall_for_goal(self, goal: str, domain: str | None = None) -> list[dict]:
        """Recall relevant experiences for a goal."""
        query = f"Previous attempts at: {goal}"
        filters = {"domain": domain} if domain else None
        return await self.recall_similar(query, limit=5, filters=filters)
    
    async def get_success_patterns(self, domain: str, limit: int = 10) -> list[dict]:
        """Get successful experiences in a domain."""
        return await self.recall_similar(
            f"Successful task completion in {domain}",
            limit=limit,
            filters={"outcome": "success", "domain": domain}
        )
    
    async def get_failure_patterns(self, domain: str, limit: int = 5) -> list[dict]:
        """Get failed experiences to learn from."""
        return await self.recall_similar(
            f"Failed attempts in {domain} and what went wrong",
            limit=limit,
            filters={"outcome": "failure", "domain": domain}
        )
    
    async def update_experience(self, memory_id: str, updates: dict) -> None:
        """Update an existing memory with new information."""
        mem0 = self._get_mem0()
        mem0.update(memory_id, data=updates)
    
    async def get_all(self, limit: int = 100) -> list[dict]:
        """Get all memories for user."""
        mem0 = self._get_mem0()
        return mem0.get_all(user_id=self.user_id, limit=limit)
```

Include error handling and reconnection logic.
```

---

## Step 4: Semantic Memory (Knowledge Base)

### Description
Implement Semantic Memory for general knowledge, skills, and policies.

### Tasks
1. SemanticMemory class
2. Skill storage and retrieval
3. Policy and UIRef storage

### Codex Prompt

```
Create Semantic Memory implementation in src/aria/core/memory/semantic.py:

Reference: Docs/unified-memory.md section 2.3 and Docs/artifact-store.md

```python
from mem0 import Memory
from typing import Any, Optional
from pathlib import Path
import json
from aria.config import get_settings
from aria.utils.logging import get_logger

logger = get_logger(__name__)

class SemanticMemory:
    """
    Long-term knowledge storage for skills, policies, and domain knowledge.
    
    Combines:
    - Mem0 for semantic search
    - File-based storage for structured artifacts (skills, policies)
    """
    
    def __init__(self):
        self._mem0: Memory | None = None
        self.artifact_dir = Path(get_settings().storage.artifact_dir)
    
    def _get_mem0(self) -> Memory:
        if self._mem0 is None:
            settings = get_settings().memory.mem0
            config = {
                "vector_store": {
                    "provider": settings.vector_store.provider,
                    "config": {
                        **settings.vector_store.config.model_dump(),
                        "collection_name": "aria_semantic"
                    },
                },
                "embedder": settings.embedder.model_dump(),
                "llm": settings.llm.model_dump(),
            }
            self._mem0 = Memory.from_config(config)
        return self._mem0
    
    # === Skills ===
    
    async def add_skill(
        self,
        skill_id: str,
        skill_def: dict[str, Any],
        description: str
    ) -> None:
        """
        Store a reusable skill.
        
        Args:
            skill_id: Unique identifier (e.g., "linkedin.fill_experience")
            skill_def: Skill definition with steps, parameters, etc.
            description: Human-readable description for search
        """
        # Store in file system
        skill_path = self.artifact_dir / "skills" / f"{skill_id}.json"
        skill_path.parent.mkdir(parents=True, exist_ok=True)
        skill_path.write_text(json.dumps(skill_def, indent=2))
        
        # Index in Mem0 for search
        mem0 = self._get_mem0()
        mem0.add(
            [{"role": "user", "content": f"Skill: {skill_id}\n{description}"}],
            user_id="system",
            metadata={
                "type": "skill",
                "skill_id": skill_id,
                "domain": skill_id.split(".")[0],
            }
        )
        
        logger.info("Skill stored", skill_id=skill_id)
    
    async def get_skill(self, skill_id: str) -> Optional[dict]:
        """Get skill definition by ID."""
        skill_path = self.artifact_dir / "skills" / f"{skill_id}.json"
        if skill_path.exists():
            return json.loads(skill_path.read_text())
        return None
    
    async def find_skills(self, query: str, domain: str | None = None, limit: int = 5) -> list[dict]:
        """Find relevant skills by semantic search."""
        mem0 = self._get_mem0()
        results = mem0.search(
            f"skill for: {query}",
            user_id="system",
            limit=limit
        )
        
        skills = []
        for r in results:
            if r.get("metadata", {}).get("type") == "skill":
                skill_id = r["metadata"]["skill_id"]
                if domain is None or skill_id.startswith(domain):
                    skill_def = await self.get_skill(skill_id)
                    if skill_def:
                        skills.append({
                            "skill_id": skill_id,
                            "definition": skill_def,
                            "score": r.get("score", 0)
                        })
        
        return skills
    
    # === Policies ===
    
    async def add_policy(
        self,
        policy_id: str,
        policy_def: dict[str, Any],
        description: str
    ) -> None:
        """Store a decision policy."""
        policy_path = self.artifact_dir / "policies" / f"{policy_id}.json"
        policy_path.parent.mkdir(parents=True, exist_ok=True)
        policy_path.write_text(json.dumps(policy_def, indent=2))
        
        mem0 = self._get_mem0()
        mem0.add(
            [{"role": "user", "content": f"Policy: {policy_id}\n{description}"}],
            user_id="system",
            metadata={"type": "policy", "policy_id": policy_id}
        )
        
        logger.info("Policy stored", policy_id=policy_id)
    
    async def get_policy(self, policy_id: str) -> Optional[dict]:
        """Get policy by ID."""
        policy_path = self.artifact_dir / "policies" / f"{policy_id}.json"
        if policy_path.exists():
            return json.loads(policy_path.read_text())
        return None
    
    async def find_policies(self, context: str, limit: int = 3) -> list[dict]:
        """Find applicable policies for context."""
        mem0 = self._get_mem0()
        results = mem0.search(
            f"policy for: {context}",
            user_id="system",
            limit=limit
        )
        
        policies = []
        for r in results:
            if r.get("metadata", {}).get("type") == "policy":
                policy_id = r["metadata"]["policy_id"]
                policy_def = await self.get_policy(policy_id)
                if policy_def:
                    policies.append({
                        "policy_id": policy_id,
                        "definition": policy_def,
                        "score": r.get("score", 0)
                    })
        
        return policies
    
    # === UIRefs ===
    
    async def add_uiref(
        self,
        uiref_id: str,
        uiref_def: dict[str, Any],
        description: str
    ) -> None:
        """Store a UI reference for element location."""
        uiref_path = self.artifact_dir / "uirefs" / f"{uiref_id}.json"
        uiref_path.parent.mkdir(parents=True, exist_ok=True)
        uiref_path.write_text(json.dumps(uiref_def, indent=2))
        
        mem0 = self._get_mem0()
        mem0.add(
            [{"role": "user", "content": f"UIRef: {uiref_id}\n{description}"}],
            user_id="system",
            metadata={"type": "uiref", "uiref_id": uiref_id}
        )
    
    async def get_uiref(self, uiref_id: str) -> Optional[dict]:
        """Get UIRef by ID."""
        uiref_path = self.artifact_dir / "uirefs" / f"{uiref_id}.json"
        if uiref_path.exists():
            return json.loads(uiref_path.read_text())
        return None
    
    # === Domain Knowledge ===
    
    async def add_knowledge(
        self,
        topic: str,
        content: str,
        domain: str,
        source: str = "manual"
    ) -> None:
        """Add domain knowledge."""
        mem0 = self._get_mem0()
        mem0.add(
            [{"role": "user", "content": f"Topic: {topic}\n{content}"}],
            user_id="system",
            metadata={
                "type": "knowledge",
                "domain": domain,
                "source": source,
                "topic": topic
            }
        )
    
    async def search_knowledge(
        self,
        query: str,
        domain: str | None = None,
        limit: int = 5
    ) -> list[dict]:
        """Search domain knowledge."""
        mem0 = self._get_mem0()
        results = mem0.search(query, user_id="system", limit=limit)
        
        if domain:
            results = [
                r for r in results
                if r.get("metadata", {}).get("domain") == domain
            ]
        
        return results
```

Include file watching for hot-reload of artifacts during development.
```

---

## Step 5: Unified Memory Manager

### Description
Create a single interface for accessing all memory tiers.

### Tasks
1. MemoryManager class
2. Cross-tier operations
3. Memory consolidation

### Codex Prompt

```
Create Unified Memory Manager in src/aria/core/memory/manager.py:

Reference: Docs/unified-memory.md section 3

```python
from typing import Any, Optional
from aria.core.memory.working import WorkingMemory
from aria.core.memory.episodic import EpisodicMemory
from aria.core.memory.semantic import SemanticMemory
from aria.utils.logging import get_logger
from aria.utils.events import EventEmitter, EventType

logger = get_logger(__name__)

class MemoryManager:
    """
    Unified interface for all memory tiers.
    
    Handles:
    - Memory tier selection based on operation
    - Cross-tier promotion/consolidation
    - Context building for Brain
    """
    
    def __init__(self, session_id: str, user_id: str = "default"):
        self.session_id = session_id
        self.user_id = user_id
        
        # Initialize memory tiers
        self.working = WorkingMemory(session_id)
        self.episodic = EpisodicMemory(user_id)
        self.semantic = SemanticMemory()
    
    # === Context Building ===
    
    async def build_context(
        self,
        goal: str,
        domain: str,
        max_tokens: int = 4000
    ) -> dict[str, Any]:
        """
        Build comprehensive context for Brain planning.
        
        Combines:
        - Recent working memory
        - Relevant episodic experiences
        - Applicable skills and policies
        """
        context = {
            "working": {},
            "episodic": [],
            "skills": [],
            "policies": [],
            "knowledge": []
        }
        
        # 1. Working memory (most recent)
        context["working"]["recent"] = await self.working.get_context_window(
            max_tokens=max_tokens // 4
        )
        
        # 2. Episodic - similar past experiences
        context["episodic"] = await self.episodic.recall_for_goal(goal, domain)
        
        # 3. Semantic - relevant skills
        context["skills"] = await self.semantic.find_skills(goal, domain, limit=3)
        
        # 4. Semantic - applicable policies
        context["policies"] = await self.semantic.find_policies(
            f"{domain}: {goal}", limit=3
        )
        
        # 5. Domain knowledge
        context["knowledge"] = await self.semantic.search_knowledge(
            goal, domain=domain, limit=3
        )
        
        logger.debug(
            "Context built",
            working_len=len(context["working"]["recent"]),
            episodic_count=len(context["episodic"]),
            skills_count=len(context["skills"])
        )
        
        return context
    
    # === Recording Operations ===
    
    async def record_observation(
        self,
        content: dict[str, Any],
        source: str,
        importance: float = 0.5
    ) -> None:
        """Record observation in working memory."""
        await self.working.add(content, source=source, importance=importance)
    
    async def record_action(
        self,
        action: dict[str, Any],
        result: dict[str, Any],
        success: bool
    ) -> None:
        """Record action and result."""
        await self.working.add(
            {"action": action, "result": result, "success": success},
            source="hand",
            importance=0.8 if not success else 0.6
        )
    
    async def record_human_input(
        self,
        input_type: str,
        content: dict[str, Any]
    ) -> None:
        """Record human interaction."""
        await self.working.add(
            {"type": input_type, **content},
            source="human",
            importance=0.9  # Human input is high importance
        )
    
    # === Experience Management ===
    
    async def save_experience(
        self,
        goal: str,
        actions: list[dict],
        outcome: str,
        domain: str
    ) -> str:
        """Save completed task as experience."""
        # Summarize working memory
        summary = await self.working.get_context_window(max_tokens=2000)
        
        experience = {
            "goal": goal,
            "actions": actions,
            "outcome": outcome,
            "context_summary": summary
        }
        
        memory_id = await self.episodic.add_experience(
            experience,
            metadata={"domain": domain}
        )
        
        # Emit event
        await EventEmitter.emit(
            EventType.LEARNING_SKILL_CREATED,
            {"memory_id": memory_id, "outcome": outcome}
        )
        
        return memory_id
    
    # === Skill Management ===
    
    async def get_skill_for_action(
        self,
        action: str,
        context: str,
        domain: str
    ) -> Optional[dict]:
        """Find best skill for an action."""
        skills = await self.semantic.find_skills(
            f"{action} in {context}",
            domain=domain,
            limit=1
        )
        return skills[0] if skills else None
    
    async def learn_skill(
        self,
        skill_id: str,
        skill_def: dict,
        description: str
    ) -> None:
        """Store a learned skill."""
        await self.semantic.add_skill(skill_id, skill_def, description)
    
    # === Session Lifecycle ===
    
    async def start_session(self, goal: str, domain: str) -> dict:
        """Initialize memory for new session."""
        await self.working.add(
            {"goal": goal, "domain": domain, "status": "started"},
            source="brain",
            importance=1.0
        )
        
        # Pre-load relevant context
        return await self.build_context(goal, domain)
    
    async def end_session(
        self,
        outcome: str,
        actions: list[dict]
    ) -> None:
        """Clean up and archive session memory."""
        # Get goal from working memory
        recent = await self.working.get_recent(limit=1)
        goal = recent[0].content.get("goal", "Unknown") if recent else "Unknown"
        domain = recent[0].content.get("domain", "unknown") if recent else "unknown"
        
        # Save experience
        await self.save_experience(goal, actions, outcome, domain)
        
        # Clear working memory
        await self.working.clear()
        
        logger.info(
            "Session ended",
            session_id=self.session_id,
            outcome=outcome
        )

# Factory function
def create_memory_manager(session_id: str, user_id: str = "default") -> MemoryManager:
    return MemoryManager(session_id, user_id)
```

Also update src/aria/core/memory/__init__.py to export:
- WorkingMemory
- EpisodicMemory
- SemanticMemory
- MemoryManager
- create_memory_manager
```

---

## ✅ Phase Completion Checklist 2

- [ ] Mem0 installed and configured
- [ ] Qdrant/ChromaDB runs in Docker
- [ ] WorkingMemory works
- [ ] EpisodicMemory stores experiences
- [ ] SemanticMemory manages skills/policies
- [ ] MemoryManager unifies all tiers
- [ ] Tests pass

---

## 📎 Phase Outputs

```
src/aria/core/memory/
├── __init__.py
├── working.py
├── episodic.py
├── semantic.py
└── manager.py

config/
└── memory.yaml

docker-compose.yml (updated with qdrant)

tests/
├── unit/
│   ├── test_working_memory.py
│   ├── test_episodic_memory.py
│   └── test_semantic_memory.py
└── integration/
    └── test_memory_manager.py
```

---

## ➡️ Next Phase

[Phase 3: Brain (LangGraph Orchestration)](phase-03-brain.md)
