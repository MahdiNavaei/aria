---
title: "Unified Memory System — سیستم حافظهٔ یکپارچه"
version: v2
date: "2026-02-02"
---

# Unified Memory System

این سند **سیستم حافظهٔ یکپارچه** را تعریف می‌کند که امکان **یادگیری cross-domain** و **انتقال دانش** بین domainها را فراهم می‌کند.

**هدف:** وقتی سیستم در job_apply چیزی یاد می‌گیرد (مثلاً نحوهٔ پر کردن فرم)، باید بتواند در desktop هم استفاده کند.

---

## 1) چرا Unified Memory؟

### 1.1 مشکل حافظهٔ جدا

```
❌ بدون Unified Memory:
   job_apply → یاد گرفت فرم پر کنه → فقط در job_apply استفاده می‌شه
   desktop → باید دوباره همون چیز رو یاد بگیره

✅ با Unified Memory:
   job_apply → یاد گرفت فرم پر کنه → ذخیره در memory
   desktop → نیاز به پر کردن فرم → memory رو query می‌کنه → استفاده می‌کنه
```

### 1.2 انواع دانش قابل انتقال

| نوع | مثال | قابل انتقال به |
|-----|------|---------------|
| **UI Patterns** | دکمه "Submit" معمولاً آبی است | همهٔ domainها |
| **User Preferences** | کاربر ترجیح می‌دهد فارسی صحبت کند | همهٔ domainها |
| **Error Recovery** | وقتی timeout شد، retry کن | همهٔ domainها |
| **Form Filling** | نحوهٔ پر کردن فیلد تاریخ | job_apply, desktop |
| **Coding Patterns** | ترجیح کاربر برای naming convention | cursor |

---

## 2) Memory Architecture

### 2.1 Three-Tier Memory

```
┌─────────────────────────────────────────────────────────────────────┐
│                         Unified Memory                              │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │                    Tier 1: Working Memory                    │   │
│  │                    (Short-term, Session)                     │   │
│  │                                                              │   │
│  │  • Current task context                                      │   │
│  │  • Active conversation history                               │   │
│  │  • Recent actions & results                                  │   │
│  │  • Temp variables                                            │   │
│  │                                                              │   │
│  │  Storage: In-memory (Redis)    TTL: Session                  │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                              │                                      │
│                              ▼ promote                              │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │                   Tier 2: Episodic Memory                    │   │
│  │                   (Medium-term, Experiences)                 │   │
│  │                                                              │   │
│  │  • Past task executions (success/failure)                    │   │
│  │  • Human corrections & feedback                              │   │
│  │  • Error encounters & resolutions                            │   │
│  │  • Domain-specific experiences                               │   │
│  │                                                              │   │
│  │  Storage: SQLite/PostgreSQL    TTL: 90 days (configurable)   │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                              │                                      │
│                              ▼ consolidate                          │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │                   Tier 3: Semantic Memory                    │   │
│  │                   (Long-term, Knowledge)                     │   │
│  │                                                              │   │
│  │  • Learned rules & patterns                                  │   │
│  │  • Skills & policies (artifacts)                             │   │
│  │  • User preferences & persona                                │   │
│  │  • Cross-domain knowledge                                    │   │
│  │                                                              │   │
│  │  Storage: Vector DB + Artifact Store    TTL: Permanent       │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

### 2.2 Memory Flow

```
Input (user action/system event)
        │
        ▼
   ┌─────────┐
   │ Encode  │  ← Convert to memory-friendly format
   └────┬────┘
        │
        ▼
   ┌─────────┐
   │ Working │  ← Store in session
   │ Memory  │
   └────┬────┘
        │ (session end or importance threshold)
        ▼
   ┌─────────┐
   │Episodic │  ← Store as experience
   │ Memory  │
   └────┬────┘
        │ (consolidation - async)
        ▼
   ┌─────────┐
   │Semantic │  ← Extract knowledge
   │ Memory  │
   └─────────┘
```

---

## 3) Memory Schemas

### 3.1 Working Memory Entry

```python
@dataclass
class WorkingMemoryEntry:
    entry_id: str
    session_id: str
    domain: str
    entry_type: str  # "context", "action", "result", "user_input"
    content: dict
    timestamp: datetime
    ttl_seconds: int = 3600  # 1 hour default
    
    # Context links
    trace_id: str | None = None
    step_id: str | None = None
    parent_entry_id: str | None = None
```

### 3.2 Episodic Memory Entry

```python
@dataclass
class EpisodicMemoryEntry:
    episode_id: str
    domain: str
    episode_type: str  # "task_execution", "human_correction", "error_recovery"
    
    # What happened
    goal: str
    actions: list[dict]
    outcome: str  # "success", "failure", "partial"
    
    # Context
    context_snapshot: dict
    error_if_any: dict | None
    human_feedback: str | None
    
    # Metadata
    timestamp: datetime
    duration_ms: int
    importance_score: float  # 0.0-1.0, for consolidation priority
    
    # Embeddings for retrieval
    embedding: list[float] | None = None
```

### 3.3 Semantic Memory Entry

```python
@dataclass
class SemanticMemoryEntry:
    knowledge_id: str
    knowledge_type: str  # "rule", "pattern", "preference", "skill", "policy"
    
    # Content
    description: str
    content: dict  # Structured knowledge
    
    # Scope
    domains: list[str]  # ["*"] for cross-domain, ["job_apply"] for specific
    conditions: list[dict]  # When this knowledge applies
    
    # Quality
    confidence: float
    source_episodes: list[str]  # Episode IDs that contributed
    validation_status: str  # "learned", "validated", "stable"
    
    # Embeddings
    embedding: list[float]
    
    # Metadata
    created_at: datetime
    last_used_at: datetime
    use_count: int
```

---

## 4) Memory Operations

### 4.1 Store (Write)

```python
class UnifiedMemory:
    async def store_working(self, entry: WorkingMemoryEntry):
        """Store in working memory (fast, session-scoped)"""
        await self.redis.setex(
            f"working:{entry.session_id}:{entry.entry_id}",
            entry.ttl_seconds,
            entry.to_json()
        )
    
    async def store_episodic(self, entry: EpisodicMemoryEntry):
        """Store in episodic memory (medium-term)"""
        # Generate embedding
        entry.embedding = await self.embedder.embed(entry.to_text())
        
        # Store in DB
        await self.db.episodes.insert(entry)
        
        # Trigger async consolidation if important
        if entry.importance_score > CONSOLIDATION_THRESHOLD:
            await self.consolidation_queue.push(entry.episode_id)
    
    async def store_semantic(self, entry: SemanticMemoryEntry):
        """Store in semantic memory (long-term)"""
        entry.embedding = await self.embedder.embed(entry.description)
        
        # Store in vector DB for retrieval
        await self.vector_db.upsert(
            id=entry.knowledge_id,
            vector=entry.embedding,
            metadata=entry.to_metadata()
        )
        
        # Also store structured content
        await self.db.knowledge.insert(entry)
```

### 4.2 Retrieve (Read)

```python
class UnifiedMemory:
    async def recall_relevant(
        self,
        query: str,
        domain: str | None = None,
        memory_types: list[str] = ["episodic", "semantic"],
        top_k: int = 5
    ) -> list[MemoryEntry]:
        """
        Retrieve relevant memories for a query
        """
        query_embedding = await self.embedder.embed(query)
        results = []
        
        if "working" in memory_types:
            # Exact session context
            working = await self.redis.get_session_entries(self.session_id)
            results.extend(working)
        
        if "episodic" in memory_types:
            # Similar past experiences
            episodes = await self.vector_db.search(
                collection="episodes",
                vector=query_embedding,
                filter={"domain": domain} if domain else None,
                top_k=top_k
            )
            results.extend(episodes)
        
        if "semantic" in memory_types:
            # Relevant knowledge
            knowledge = await self.vector_db.search(
                collection="knowledge",
                vector=query_embedding,
                filter={"domains": {"$in": [domain, "*"]}} if domain else None,
                top_k=top_k
            )
            results.extend(knowledge)
        
        # Rank by relevance + recency
        return self._rank_results(results, query)
    
    async def recall_for_task(self, task: str, domain: str) -> MemoryContext:
        """
        Get all relevant memory for executing a task
        """
        return MemoryContext(
            working=await self.get_working_context(),
            similar_episodes=await self.recall_relevant(task, domain, ["episodic"]),
            applicable_knowledge=await self.recall_relevant(task, domain, ["semantic"]),
            user_preferences=await self.get_user_preferences(),
        )
```

### 4.3 Consolidate (Learn)

```python
class MemoryConsolidator:
    """Async process that extracts knowledge from episodes"""
    
    async def consolidate(self, episode: EpisodicMemoryEntry):
        """
        Extract semantic knowledge from an episode
        """
        # 1. Find similar past episodes
        similar = await self.memory.recall_relevant(
            episode.goal, 
            memory_types=["episodic"],
            top_k=10
        )
        
        # 2. If pattern emerges (N similar successes), extract rule
        if len(similar) >= MIN_PATTERN_OCCURRENCES:
            pattern = await self._extract_pattern(episode, similar)
            if pattern:
                await self._store_as_knowledge(pattern)
        
        # 3. If error recovery worked, store as knowledge
        if episode.error_if_any and episode.outcome == "success":
            recovery = await self._extract_recovery_pattern(episode)
            await self._store_as_knowledge(recovery)
        
        # 4. If human feedback, update preferences
        if episode.human_feedback:
            await self._update_preferences(episode)
    
    async def _extract_pattern(self, episode, similar) -> SemanticMemoryEntry | None:
        """Use LLM to extract generalizable pattern"""
        prompt = f"""
        Analyze these {len(similar)+1} similar task executions:
        
        Current: {episode.to_summary()}
        Similar: {[e.to_summary() for e in similar]}
        
        Extract a generalizable rule or pattern that can help in future similar tasks.
        Focus on what actions led to success.
        
        Output JSON:
        {{
            "pattern_found": true/false,
            "description": "...",
            "rule": {{
                "when": "condition description",
                "then": "action description"
            }},
            "applicable_domains": ["*" or specific domains],
            "confidence": 0.0-1.0
        }}
        """
        
        result = await self.brain.reason(prompt)
        
        if result["pattern_found"] and result["confidence"] > 0.7:
            return SemanticMemoryEntry(
                knowledge_id=f"rule_{uuid4().hex[:8]}",
                knowledge_type="rule",
                description=result["description"],
                content=result["rule"],
                domains=result["applicable_domains"],
                confidence=result["confidence"],
                source_episodes=[episode.episode_id] + [e.episode_id for e in similar]
            )
        
        return None
```

---

## 5) Cross-Domain Knowledge Transfer

### 5.1 Transfer Mechanism

```python
class KnowledgeTransfer:
    """Enables learning in one domain to help another"""
    
    async def find_transferable(
        self, 
        source_domain: str, 
        target_domain: str,
        task: str
    ) -> list[SemanticMemoryEntry]:
        """
        Find knowledge from source_domain that might help target_domain
        """
        # Get target task embedding
        task_embedding = await self.embedder.embed(task)
        
        # Search in source domain's knowledge
        candidates = await self.vector_db.search(
            collection="knowledge",
            vector=task_embedding,
            filter={"domains": {"$in": [source_domain, "*"]}},
            top_k=20
        )
        
        # Filter for transferability
        transferable = []
        for knowledge in candidates:
            if await self._is_transferable(knowledge, source_domain, target_domain):
                transferable.append(knowledge)
        
        return transferable
    
    async def _is_transferable(
        self, 
        knowledge: SemanticMemoryEntry,
        source: str,
        target: str
    ) -> bool:
        """Check if knowledge can transfer between domains"""
        
        # Already cross-domain
        if "*" in knowledge.domains:
            return True
        
        # Ask LLM to assess transferability
        prompt = f"""
        Knowledge: {knowledge.description}
        Source domain: {source}
        Target domain: {target}
        
        Can this knowledge be useful in the target domain?
        Consider if the underlying principle is general enough.
        
        Output JSON: {{"transferable": true/false, "reason": "..."}}
        """
        
        result = await self.brain.reason(prompt)
        return result["transferable"]
```

### 5.2 Transfer Examples

| Source | Target | Knowledge | Transfer |
|--------|--------|-----------|----------|
| job_apply | desktop | "فرم‌ها معمولاً دکمهٔ Submit در پایین دارند" | ✅ Yes |
| job_apply | desktop | "Greenhouse فرم‌هایش modal است" | ❌ No (domain-specific) |
| cursor | desktop | "قبل از تغییر، backup بگیر" | ✅ Yes |
| cursor | job_apply | "pytest برای تست استفاده می‌شود" | ❌ No |
| * | * | "کاربر ترجیح می‌دهد confirm قبل از action مهم" | ✅ Yes |

---

## 6) User Profile Integration

Memory سیستم با User Profile یکپارچه است:

```python
class UnifiedMemory:
    async def get_user_preferences(self) -> dict:
        """Get user preferences from semantic memory"""
        prefs = await self.vector_db.search(
            collection="knowledge",
            filter={"knowledge_type": "preference"},
            top_k=100
        )
        return self._compile_preferences(prefs)
    
    async def update_preference(self, key: str, value: Any, source: str):
        """Update a user preference"""
        existing = await self.db.knowledge.find_one(
            {"knowledge_type": "preference", "content.key": key}
        )
        
        if existing:
            # Update
            existing.content["value"] = value
            existing.last_used_at = datetime.utcnow()
            await self.db.knowledge.update(existing)
        else:
            # Create
            pref = SemanticMemoryEntry(
                knowledge_id=f"pref_{key}",
                knowledge_type="preference",
                description=f"User preference: {key}",
                content={"key": key, "value": value},
                domains=["*"],
                confidence=1.0,
                source_episodes=[source]
            )
            await self.store_semantic(pref)
```

---

## 7) Memory-Augmented Planning

Brain از memory برای planning استفاده می‌کند:

```python
class Brain:
    async def generate_plan(self, goal: str, context: dict) -> Plan:
        # 1. Recall relevant memory
        memory_context = await self.memory.recall_for_task(goal, context["domain"])
        
        # 2. Augment prompt with memory
        prompt = f"""
        Goal: {goal}
        
        ## Relevant Past Experiences:
        {memory_context.similar_episodes}
        
        ## Applicable Knowledge/Rules:
        {memory_context.applicable_knowledge}
        
        ## User Preferences:
        {memory_context.user_preferences}
        
        ## Current Context:
        {context}
        
        Generate a plan considering:
        1. What worked in similar past experiences
        2. Rules/patterns that apply
        3. User preferences
        
        Output plan as JSON...
        """
        
        plan = await self.llm.generate(prompt)
        return Plan.from_json(plan)
```

---

## 8) Memory Maintenance

### 8.1 Forgetting (Ebbinghaus-inspired)

```python
class MemoryMaintenance:
    async def decay_memories(self):
        """Apply forgetting curve to old, unused memories"""
        
        # Episodic: Decay importance over time
        old_episodes = await self.db.episodes.find({
            "last_accessed_at": {"$lt": datetime.utcnow() - timedelta(days=30)}
        })
        
        for episode in old_episodes:
            # Reduce importance
            new_importance = episode.importance_score * DECAY_RATE
            
            if new_importance < MIN_IMPORTANCE:
                # Archive or delete
                await self.archive_episode(episode)
            else:
                episode.importance_score = new_importance
                await self.db.episodes.update(episode)
    
    async def strengthen_memory(self, entry_id: str):
        """Strengthen a memory when it's used (spaced repetition)"""
        entry = await self.db.find(entry_id)
        entry.use_count += 1
        entry.last_used_at = datetime.utcnow()
        entry.confidence = min(1.0, entry.confidence * STRENGTHEN_RATE)
        await self.db.update(entry)
```

### 8.2 Garbage Collection

```python
async def garbage_collect(self):
    """Clean up old/unused memories"""
    
    # Working memory: automatic TTL in Redis
    
    # Episodic: Archive old, low-importance
    await self.db.episodes.delete_many({
        "importance_score": {"$lt": 0.1},
        "timestamp": {"$lt": datetime.utcnow() - timedelta(days=90)}
    })
    
    # Semantic: Never auto-delete, but mark as stale
    await self.db.knowledge.update_many(
        {"last_used_at": {"$lt": datetime.utcnow() - timedelta(days=180)}},
        {"$set": {"stale": True}}
    )
```

---

## 9) Storage Backend

### 9.1 Recommended Stack

| Tier | Storage | Why |
|------|---------|-----|
| Working | Redis | Fast, TTL support, session-scoped |
| Episodic | PostgreSQL + pgvector | Structured + vector search |
| Semantic | Qdrant / Milvus | Optimized vector search |

### 9.2 MVP Stack (Single Machine)

| Tier | Storage | Why |
|------|---------|-----|
| Working | In-memory dict | Simple |
| Episodic | SQLite + sqlite-vss | Single file |
| Semantic | SQLite + sqlite-vss | Single file |

---

## 10) Mem0 Integration Option

### 10.1 چرا Mem0؟

**[Mem0](https://github.com/mem0ai/mem0)** یک کتابخانهٔ open-source برای memory management در AI applications است با **۴۶k+ stars** و production-ready.

| Feature | Custom Implementation | Mem0 |
|---------|----------------------|------|
| Development Time | هفته‌ها | ساعت‌ها |
| Three-tier Memory | باید پیاده شود | ✅ Built-in |
| Vector Search | باید پیاده شود | ✅ Built-in |
| User/Agent Memory | باید پیاده شود | ✅ Built-in |
| Cross-session | باید پیاده شود | ✅ Built-in |
| Ollama Support | ✅ | ✅ |
| Customization | ✅ Full | ⚠️ Limited |
| Control | ✅ Full | ⚠️ API-dependent |

### 10.2 معماری با Mem0

```
┌─────────────────────────────────────────────────────────────────────┐
│                      ARIA Memory Layer                              │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │                  UnifiedMemory (Interface)                   │   │
│  │                                                              │   │
│  │  • store(entry)    • recall(query)    • consolidate()       │   │
│  └──────────────────────────┬──────────────────────────────────┘   │
│                             │                                       │
│              ┌──────────────┼──────────────┐                       │
│              ▼              ▼              ▼                        │
│       ┌──────────┐   ┌──────────┐   ┌──────────┐                   │
│       │  Custom  │   │   Mem0   │   │  Hybrid  │                   │
│       │ Backend  │   │ Backend  │   │ Backend  │                   │
│       └──────────┘   └──────────┘   └──────────┘                   │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

### 10.3 Mem0 Backend Implementation

```python
# core/memory/backends/mem0_backend.py
from mem0 import Memory

class Mem0Backend:
    """Memory backend using Mem0"""
    
    def __init__(self, config: dict):
        self.config = {
            "llm": {
                "provider": "ollama",
                "config": {
                    "model": config.get("llm_model", "aria-brain"),  # qwen3-7b-instruct
                    "ollama_base_url": config.get("ollama_url", "http://localhost:11434"),
                }
            },
            # ⚠️ Tooka-SBERT uses sentence-transformers, not Ollama
            "embedder": {
                "provider": "huggingface",  # sentence-transformers compatible
                "config": {
                    "model": config.get("embed_model", "PartAI/Tooka-SBERT-V2-Large"),
                    "embedding_dims": 1024,
                }
            },
            "vector_store": {
                "provider": "qdrant",
                "config": {
                    "collection_name": "aria_memory",
                    "path": config.get("qdrant_path", "./data/qdrant"),
                }
            },
        }
        self.memory = Memory.from_config(self.config)
    
    async def store(self, content: str, user_id: str, metadata: dict = None):
        """Store a memory"""
        result = self.memory.add(
            content,
            user_id=user_id,
            metadata=metadata or {}
        )
        return result
    
    async def recall(
        self, 
        query: str, 
        user_id: str, 
        top_k: int = 5
    ) -> list[dict]:
        """Recall relevant memories"""
        results = self.memory.search(
            query,
            user_id=user_id,
            limit=top_k
        )
        return results
    
    async def get_all(self, user_id: str) -> list[dict]:
        """Get all memories for a user"""
        return self.memory.get_all(user_id=user_id)
    
    async def update(self, memory_id: str, content: str):
        """Update a memory"""
        return self.memory.update(memory_id, content)
    
    async def delete(self, memory_id: str):
        """Delete a memory"""
        return self.memory.delete(memory_id)
```

### 10.4 Adapter برای ARIA Memory Interface

```python
# core/memory/unified_memory.py
from abc import ABC, abstractmethod

class MemoryBackend(ABC):
    """Abstract interface for memory backends"""
    
    @abstractmethod
    async def store(self, content: str, user_id: str, metadata: dict) -> str:
        pass
    
    @abstractmethod
    async def recall(self, query: str, user_id: str, top_k: int) -> list[dict]:
        pass


class UnifiedMemory:
    """
    Unified memory interface that can use different backends
    """
    
    def __init__(self, backend: str = "mem0", config: dict = None):
        if backend == "mem0":
            from .backends.mem0_backend import Mem0Backend
            self.backend = Mem0Backend(config or {})
        elif backend == "custom":
            from .backends.custom_backend import CustomBackend
            self.backend = CustomBackend(config or {})
        else:
            raise ValueError(f"Unknown backend: {backend}")
    
    # ─── Working Memory (Session-scoped) ────────────────────────────
    
    async def store_working(self, entry: WorkingMemoryEntry):
        """Store in working memory"""
        metadata = {
            "tier": "working",
            "domain": entry.domain,
            "session_id": entry.session_id,
            "entry_type": entry.entry_type,
        }
        return await self.backend.store(
            str(entry.content),
            user_id=f"session:{entry.session_id}",
            metadata=metadata
        )
    
    # ─── Episodic Memory (Experiences) ──────────────────────────────
    
    async def store_episodic(self, entry: EpisodicMemoryEntry):
        """Store an experience"""
        content = f"""
        Goal: {entry.goal}
        Actions: {entry.actions}
        Outcome: {entry.outcome}
        Domain: {entry.domain}
        """
        metadata = {
            "tier": "episodic",
            "domain": entry.domain,
            "outcome": entry.outcome,
            "importance": entry.importance_score,
        }
        return await self.backend.store(
            content,
            user_id="agent",  # Agent's experiences
            metadata=metadata
        )
    
    # ─── Semantic Memory (Knowledge) ────────────────────────────────
    
    async def store_semantic(self, entry: SemanticMemoryEntry):
        """Store knowledge"""
        content = f"""
        Type: {entry.knowledge_type}
        Description: {entry.description}
        Content: {entry.content}
        Domains: {entry.domains}
        """
        metadata = {
            "tier": "semantic",
            "knowledge_type": entry.knowledge_type,
            "domains": entry.domains,
            "confidence": entry.confidence,
        }
        return await self.backend.store(
            content,
            user_id="knowledge",  # Shared knowledge
            metadata=metadata
        )
    
    # ─── Recall ─────────────────────────────────────────────────────
    
    async def recall_for_task(
        self, 
        task: str, 
        domain: str,
        user_id: str = "agent"
    ) -> MemoryContext:
        """Get all relevant memory for a task"""
        
        # 1. Recall similar experiences
        experiences = await self.backend.recall(
            query=f"How to: {task}",
            user_id="agent",
            top_k=5
        )
        
        # 2. Recall applicable knowledge
        knowledge = await self.backend.recall(
            query=f"Knowledge about: {task}",
            user_id="knowledge",
            top_k=5
        )
        
        # 3. Recall user preferences
        preferences = await self.backend.recall(
            query="User preferences",
            user_id=user_id,
            top_k=10
        )
        
        return MemoryContext(
            similar_episodes=experiences,
            applicable_knowledge=knowledge,
            user_preferences=preferences
        )
```

### 10.5 تصمیم‌گیری: Custom vs Mem0

```
┌─────────────────────────────────────────────────────────────────────┐
│                    Memory Backend Decision Tree                     │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  آیا نیاز به custom consolidation logic دارید؟                     │
│         │                                                           │
│         ├── بله ──→ Custom Backend                                  │
│         │                                                           │
│         └── نه                                                      │
│              │                                                      │
│              ▼                                                      │
│  آیا time-to-market مهم‌تر است؟                                     │
│         │                                                           │
│         ├── بله ──→ Mem0 Backend                                    │
│         │                                                           │
│         └── نه                                                      │
│              │                                                      │
│              ▼                                                      │
│  آیا full control روی data نیاز دارید؟                              │
│         │                                                           │
│         ├── بله ──→ Custom Backend                                  │
│         │                                                           │
│         └── نه ──→ Mem0 Backend                                     │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

### 10.6 پیشنهاد برای ARIA

| Phase | Backend | دلیل |
|-------|---------|------|
| **MVP (Phase 1)** | Mem0 | سرعت توسعه، کمتر از یک روز setup |
| **Scale (Phase 2+)** | Hybrid | Custom consolidation + Mem0 for storage |
| **Production** | Custom | Full control، performance optimization |

### 10.7 Configuration برای Mem0

```yaml
# config/memory.yaml
memory:
  backend: mem0  # or "custom" or "hybrid"
  
  mem0:
    llm:
      provider: ollama
      model: aria-brain  # qwen3-7b-instruct
      ollama_url: http://localhost:11434
    
    # ⚠️ Tooka-SBERT uses sentence-transformers, not Ollama
    embedder:
      provider: huggingface  # sentence-transformers compatible
      model: PartAI/Tooka-SBERT-V2-Large
      embedding_dims: 1024
    
    vector_store:
      provider: qdrant
      collection_name: aria_memory
      path: ./data/qdrant
  
  # Custom settings (used when backend is "custom" or "hybrid")
  custom:
    working:
      backend: redis
      ttl_default_seconds: 3600
    
    episodic:
      backend: postgresql
      retention_days: 90
    
    semantic:
      backend: qdrant
```

---

## 11) Configuration (Custom Backend)

این تنظیمات برای زمانی است که از backend کاملاً custom استفاده می‌کنید:

```yaml
# config/memory.yaml
memory:
  working:
    backend: redis
    ttl_default_seconds: 3600
    max_entries_per_session: 1000
  
  episodic:
    backend: postgresql
    retention_days: 90
    consolidation_threshold: 0.7
    max_episodes: 100000
  
  semantic:
    backend: qdrant
    embedding_model: "PartAI/Tooka-SBERT-V2-Large"  # Persian SBERT
    embedding_dim: 1024
    
  consolidation:
    enabled: true
    interval_minutes: 60
    min_pattern_occurrences: 3
  
  decay:
    enabled: true
    rate_per_week: 0.1
    min_importance: 0.05
  
  transfer:
    enabled: true
    confidence_threshold: 0.6
```

---

## 12) وابستگی به سندهای دیگر

- **Extensibility Architecture:** [extensibility-architecture.md](extensibility-architecture.md) — domain plugins
- **Learning Loop:** [learning-loop.md](learning-loop.md) — artifact induction
- **User Context:** [user-context.md](user-context.md) — user preferences
- **References:** [references-and-tools.md](references-and-tools.md) — Mem0 و سایر ابزارها

---

**خلاصه:**

> **Working Memory** برای session فعلی. **Episodic Memory** برای تجربیات گذشته. **Semantic Memory** برای دانش پایدار. **Consolidation** دانش را از تجربه استخراج می‌کند. **Transfer** دانش را بین domainها منتقل می‌کند. **Mem0** به‌عنوان backend آماده برای MVP پیشنهاد می‌شود.
