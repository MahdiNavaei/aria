"""Memory component for storing and retrieving context."""

from aria.utils.mem0_environment import configure_mem0_environment

# Mem0 reads these settings and initializes storage at import time.
configure_mem0_environment()

from aria.core.memory.embedder import PersianEmbedder, get_embedder  # noqa: E402
from aria.core.memory.episodic import EpisodicMemory  # noqa: E402
from aria.core.memory.manager import MemoryManager, create_memory_manager  # noqa: E402
from aria.core.memory.semantic import SemanticMemory  # noqa: E402
from aria.core.memory.working import MemoryItem, WorkingMemory  # noqa: E402

__all__ = [
    "EpisodicMemory",
    "MemoryItem",
    "MemoryManager",
    "PersianEmbedder",
    "SemanticMemory",
    "WorkingMemory",
    "create_memory_manager",
    "get_embedder",
]
