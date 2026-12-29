---
title: "Phase 3: Brain with LangGraph Orchestration"
version: v1
date: "2026-02-02"
status: pending
---

# Phase 3: Brain (LangGraph Orchestration)

## 🎯 Phase Goal

Implement Brain (core) of ARIA system:
- **State Graph** for flow management
- **Planner** for task decomposition into steps
- **Orchestrator** for coordinating Eye/Hand/Memory
- **HITL Integration** for human intervention

## 📋 Prerequisites and Setup

### Pre-start Checklist

```bash
# ✅ Phases 0, 1, 2 must be completed
python -c "from aria.adapters.kafka import get_event_bus; print('EventBus OK')"
python -c "from aria.adapters.redis import get_state_store; print('StateStore OK')"
python -c "from aria.core.memory import MemoryManager; print('Memory OK')"
```

### Docker Services That Must Be Running

```bash
# Check services
docker compose ps

# All of these should be running:
# - redpanda (Kafka)
# - redis
# - qdrant (Vector DB)
```

### Ollama and Required Models

> 📖 **Complete Reference:** `Docs/llm-models.md`

```bash
# Ollama must be running
ollama serve

# ✅ Available models (no download needed):
# Path: E:\Programs\.ollama\models

# Brain models:
# - qwen3-7b-instruct-q4_k_m.gguf        ← main (reasoning)
# - qwen2.5-7b-instruct-q4_k_m.gguf      ← alternative
# - DeepSeek-R1-Distill-Llama-8B-Persian ← Persian reasoning
# - aya-expanse-8b                       ← 🆕 Persian chat (best)

# Coder models:
# - qwen2.5-coder-7b-instruct-q4_k_m.gguf ← main
# - Qwen3-4B-MiniMax-M2.1-Coder.q4_k_m.gguf ← fast

# ⚠️ You must create Modelfiles to use them:
cat > Modelfile.aria-brain << 'EOF'
FROM E:/Programs/.ollama/models/qwen3-7b-instruct-q4_k_m.gguf
PARAMETER temperature 0.7
PARAMETER num_predict 2000
EOF
ollama create aria-brain -f Modelfile.aria-brain

cat > Modelfile.aria-coder << 'EOF'
FROM E:/Programs/.ollama/models/qwen2.5-coder-7b-instruct-q4_k_m.gguf
PARAMETER temperature 0.2
EOF
ollama create aria-coder -f Modelfile.aria-coder

# DeepSeek Persian for Persian reasoning
cat > Modelfile.aria-brain-persian << 'EOF'
FROM "E:/Programs/.ollama/models/DeepSeek-R1-Distill-Llama-8B-Persian .gguf"
PARAMETER temperature 0.7
EOF
ollama create aria-brain-persian -f Modelfile.aria-brain-persian

# List models
ollama list

# Test Brain model
ollama run aria-brain "What is 2+2? Think step by step."
ollama run aria-brain-persian "Hello, how are you?"
```

### 🔧 Convert Aya Expanse to GGUF (REQUIRED) 🆕

> ⚠️ **Important:** The `aya-expanse-8b` model is in `safetensors` format and **does not** work directly with Ollama.  
> It must be converted to GGUF format.

**Method A: Convert with llama.cpp (recommended)**

```bash
# 1. Clone llama.cpp
git clone https://github.com/ggerganov/llama.cpp.git
cd llama.cpp

# 2. Install requirements
pip install -r requirements.txt

# 3. Convert safetensors to GGUF (Q4_K_M quantization)
python convert_hf_to_gguf.py "E:/Programs/.ollama/models/aya-expanse-8b" \
    --outfile "E:/Programs/.ollama/models/aya-expanse-8b-Q4_K_M.gguf" \
    --outtype q4_k_m

# 4. Create Modelfile and register in Ollama
cat > Modelfile.aria-persian-chat << 'EOF'
FROM E:/Programs/.ollama/models/aya-expanse-8b-Q4_K_M.gguf
PARAMETER temperature 0.8
PARAMETER num_predict 2000
PARAMETER top_p 0.9
SYSTEM "You are a helpful assistant that speaks Persian fluently. Always respond in Persian unless asked otherwise."
EOF
ollama create aria-persian-chat -f Modelfile.aria-persian-chat

# 5. Test
ollama run aria-persian-chat "Hello! Write a Persian cover letter for a software developer."
```

**Method B: Use directly with transformers (no conversion)**

If GGUF conversion is problematic, you can use `transformers` directly:

```python
# src/aria/core/brain/persian_llm.py

from transformers import AutoModelForCausalLM, AutoTokenizer
import torch

class AyaExpansePersian:
    """
    Aya Expanse 8B for Persian text generation
    
    🔗 https://huggingface.co/CohereForAI/aya-expanse-8b
    ⚠️ This model is safetensors and does not work with Ollama
    """
    
    def __init__(
        self,
        model_path: str = "E:/Programs/.ollama/models/aya-expanse-8b",
        device: str = None
    ):
        self.model_path = model_path
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self._model = None
        self._tokenizer = None
    
    def load(self):
        """Load model (lazy loading)"""
        if self._model is not None:
            return
        
        self._tokenizer = AutoTokenizer.from_pretrained(self.model_path)
        self._model = AutoModelForCausalLM.from_pretrained(
            self.model_path,
            torch_dtype=torch.float16 if self.device == "cuda" else torch.float32,
            device_map="auto" if self.device == "cuda" else None
        )
    
    def generate(
        self,
        prompt: str,
        max_tokens: int = 2000,
        temperature: float = 0.8
    ) -> str:
        """Generate Persian text"""
        self.load()
        
        inputs = self._tokenizer(prompt, return_tensors="pt")
        if self.device == "cuda":
            inputs = inputs.to("cuda")
        
        with torch.no_grad():
            outputs = self._model.generate(
                **inputs,
                max_new_tokens=max_tokens,
                temperature=temperature,
                do_sample=True,
                top_p=0.9
            )
        
        response = self._tokenizer.decode(outputs[0], skip_special_tokens=True)
        return response[len(prompt):].strip()


# Usage:
# llm = AyaExpansePersian()
# result = llm.generate("Write a Persian cover letter")
```

### Python packages required for this phase

```bash
# LangGraph for orchestration
pip install langgraph>=0.2.0
pip install langchain>=0.3.0
pip install langchain-community>=0.3.0

# Ollama client
pip install ollama>=0.3.0

# Async support
pip install aiosqlite>=0.19.0  # for checkpointing
```

### Environment Variables

```bash
# Add to .env
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODELS_PATH=E:/Programs/.ollama/models

# Brain models
OLLAMA_MODEL_BRAIN=aria-brain
OLLAMA_MODEL_BRAIN_PERSIAN=aria-persian-chat  # aya-expanse-8b (default for Persian)
# OLLAMA_MODEL_BRAIN_PERSIAN_REASONING=aria-brain-persian  # DeepSeek (optional - for reasoning)
OLLAMA_MODEL_CODER=aria-coder

# Or if using OpenAI/Anthropic:
# OPENAI_API_KEY=sk-...
# ANTHROPIC_API_KEY=sk-ant-...
```

### Required config files

```yaml
# config/llm.yaml
llm:
  provider: ollama
  models_path: "E:/Programs/.ollama/models"
  
  ollama:
    base_url: http://localhost:11434
    
    # Brain models (from local files)
    models:
      brain: aria-brain                    # qwen3-7b-instruct
      brain_persian: aria-persian-chat     # aya-expanse-8b (default for Persian)
      brain_persian_reasoning: aria-brain-persian  # DeepSeek-R1-Persian (optional)
      coder: aria-coder                    # qwen2.5-coder-7b
      eye: aria-eye                        # Qwen3-VL-4B (Phase 4)
      embedding: Tooka-SBERT-V2-Large      # 🆕 upgraded (Phase 2)
    
    # Default settings
    options:
      temperature: 0.7
      num_predict: 2000
      top_p: 0.9
    
    # Per-model settings
    model_options:
      brain:
        temperature: 0.7
        num_predict: 2000
      coder:
        temperature: 0.2
        num_predict: 4000
      brain_persian:
        temperature: 0.7
        num_predict: 2000
      brain_persian_chat:  # 🆕
        temperature: 0.8
        num_predict: 2000
```

### Files that must exist from previous phases

```
WorkFinder/
├── src/aria/
│   ├── core/
│   │   ├── __init__.py
│   │   ├── memory/
│   │   │   ├── __init__.py
│   │   │   ├── working.py      # from Phase 2
│   │   │   ├── episodic.py     # from Phase 2
│   │   │   ├── semantic.py     # from Phase 2
│   │   │   └── manager.py      # from Phase 2
│   │   └── brain/
│   │       └── __init__.py     # ← we fill this
│   ├── adapters/
│   │   ├── kafka/              # from Phase 1
│   │   └── redis/              # from Phase 1
│   └── models/
│       └── events/             # from Phase 1
├── config/
│   ├── default.yaml
│   ├── memory.yaml             # from Phase 2
│   └── llm.yaml                # ← we create this
└── .env
```

### Quick LLM test

```python
# Verify Ollama is working
python -c "
import ollama
response = ollama.chat(
    model='aria-brain',  # qwen3-7b-instruct
    messages=[{'role': 'user', 'content': 'Hello'}]
)
print(response['message']['content'])
"
```

### System resource requirements

```
For aria-brain (qwen3-7b-instruct Q4_K_M):
- RAM: at least 8GB
- VRAM: at least 6GB (for GPU)
- Disk: ~5GB for model

For aria-eye (Qwen3-VL-4B-Thinking Q4_K_M):
- RAM: at least 6GB
- VRAM: at least 5GB
- Disk: ~3GB

For aria-persian-chat (aya-expanse-8b):
- RAM: at least 10GB
- VRAM: at least 8GB
- Disk: ~6GB (after GGUF conversion)
```

## 🔗 Reference Projects for This Phase

| Project | Type | Purpose |
|---------|------|---------|
| **LangGraph** | 📥 pip install | State Graph and orchestration (24k stars) |
| **AutoGen** | 💡 Idea | HITL patterns (NEVER/TERMINATE/ALWAYS) |
| **OpenClaw** | 💡 Idea | Skill-based agent architecture |
| **n8n** | 💡 Idea | Workflow guardrails |
| **ScreenAgent** | 💡 Idea | observe→think→act loop |

---

## Step 1: LLM Client Abstraction

### Description
An abstraction layer for connecting to different LLM providers.

### Tasks
1. LLMClient base class
2. OllamaClient implementation
3. OpenAI/Anthropic adapters
4. Role-based model selection

### Codex Prompt

```
Create LLM client abstraction for ARIA in src/aria/core/llm/:

Reference: Docs/runtime-models.md for model roles

Files to create:

1. src/aria/core/llm/__init__.py
   - Export LLMClient, get_llm_client

2. src/aria/core/llm/base.py
   ```python
   from abc import ABC, abstractmethod
   from typing import Any, AsyncIterator
   from pydantic import BaseModel
   from enum import Enum

   class ModelRole(str, Enum):
       """Role determines which model to use."""
       BRAIN = "brain"       # Planning, reasoning (aria-brain: qwen3-7b-instruct)
       BRAIN_PERSIAN = "brain_persian"  # Persian chat (aria-persian-chat: aya-expanse-8b)
       EYE = "eye"           # Vision understanding (aria-eye: Qwen3-VL-4B-Thinking)
       ML = "ml"             # Embeddings (Tooka-SBERT-V2-Large via sentence-transformers)
       CODER = "coder"       # Code generation (aria-coder: qwen2.5-coder-7b)
       AUDIO = "audio"       # Audio understanding (aria-audio: Qwen2-Audio-7B)

   class Message(BaseModel):
       role: str  # system, user, assistant
       content: str
       images: list[str] | None = None  # base64 encoded for vision

   class LLMResponse(BaseModel):
       content: str
       model: str
       tokens_used: int
       finish_reason: str

   class LLMClient(ABC):
       """Abstract base class for LLM clients."""
       
       @abstractmethod
       async def generate(
           self,
           messages: list[Message],
           role: ModelRole = ModelRole.BRAIN,
           temperature: float = 0.7,
           max_tokens: int = 2000,
           **kwargs
       ) -> LLMResponse:
           """Generate completion."""
           pass
       
       @abstractmethod
       async def generate_stream(
           self,
           messages: list[Message],
           role: ModelRole = ModelRole.BRAIN,
           **kwargs
       ) -> AsyncIterator[str]:
           """Stream completion."""
           pass
       
       @abstractmethod
       async def embed(self, text: str) -> list[float]:
           """Generate embeddings."""
           pass
   ```

3. src/aria/core/llm/ollama.py
   ```python
   import ollama
   from ollama import AsyncClient
   from aria.core.llm.base import LLMClient, Message, LLMResponse, ModelRole
   from aria.config import get_settings
   from aria.utils.logging import get_logger

   logger = get_logger(__name__)

   class OllamaClient(LLMClient):
       """Ollama LLM client implementation."""
       
       def __init__(self):
           settings = get_settings().llm
           self.base_url = settings.ollama_base_url
           self.models = {
               ModelRole.BRAIN: settings.ollama_model_brain,
               ModelRole.EYE: settings.ollama_model_eye,
               ModelRole.ML: settings.ollama_model_ml,
               ModelRole.CODER: settings.ollama_model_coder,
           }
           self._client = AsyncClient(host=self.base_url)
       
       def _get_model(self, role: ModelRole) -> str:
           return self.models.get(role, self.models[ModelRole.BRAIN])
       
       async def generate(
           self,
           messages: list[Message],
           role: ModelRole = ModelRole.BRAIN,
           temperature: float = 0.7,
           max_tokens: int = 2000,
           **kwargs
       ) -> LLMResponse:
           model = self._get_model(role)
           
           # Convert messages to Ollama format
           ollama_messages = []
           for msg in messages:
               ollama_msg = {"role": msg.role, "content": msg.content}
               if msg.images:
                   ollama_msg["images"] = msg.images
               ollama_messages.append(ollama_msg)
           
           response = await self._client.chat(
               model=model,
               messages=ollama_messages,
               options={
                   "temperature": temperature,
                   "num_predict": max_tokens,
               }
           )
           
           logger.debug(
               "LLM generation complete",
               model=model,
               tokens=response.get("eval_count", 0)
           )
           
           return LLMResponse(
               content=response["message"]["content"],
               model=model,
               tokens_used=response.get("eval_count", 0),
               finish_reason="stop"
           )
       
       async def generate_stream(
           self,
           messages: list[Message],
           role: ModelRole = ModelRole.BRAIN,
           **kwargs
       ) -> AsyncIterator[str]:
           model = self._get_model(role)
           
           ollama_messages = [
               {"role": msg.role, "content": msg.content}
               for msg in messages
           ]
           
           async for chunk in await self._client.chat(
               model=model,
               messages=ollama_messages,
               stream=True
           ):
               if chunk.get("message", {}).get("content"):
                   yield chunk["message"]["content"]
       
       async def embed(self, text: str) -> list[float]:
           model = self._get_model(ModelRole.ML)
           response = await self._client.embeddings(
               model=model,
               prompt=text
           )
           return response["embedding"]

   # Factory
   _llm_client: LLMClient | None = None

   def get_llm_client() -> LLMClient:
       global _llm_client
       if _llm_client is None:
           settings = get_settings().llm
           if settings.provider == "ollama":
               _llm_client = OllamaClient()
           # Add other providers as needed
       return _llm_client
   ```

4. src/aria/core/llm/openai.py (optional, for cloud fallback)
   - OpenAI API implementation
   - Same interface as OllamaClient

Include retry logic, rate limiting, and error handling.
```

---

## Step 2: Agent State Definition

### Description
Define State for LangGraph with all required fields.

### Tasks
1. AgentState TypedDict
2. State transitions
3. Checkpoint configuration

### Codex Prompt

```
Create Agent State for ARIA Brain in src/aria/core/brain/state.py:

Reference: Docs/architecture.md section 2 and LangGraph documentation

```python
from typing import TypedDict, Annotated, Sequence, Literal, Any
from langgraph.graph import add_messages
from pydantic import BaseModel
from datetime import datetime
from enum import Enum

class TaskStatus(str, Enum):
    PENDING = "pending"
    PLANNING = "planning"
    EXECUTING = "executing"
    WAITING_HUMAN = "waiting_human"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class StepStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"

class Step(BaseModel):
    """Single step in execution plan."""
    step_id: str
    action: str
    capability: str
    parameters: dict[str, Any]
    status: StepStatus = StepStatus.PENDING
    result: dict[str, Any] | None = None
    error: str | None = None
    retries: int = 0
    max_retries: int = 3

class Plan(BaseModel):
    """Execution plan with ordered steps."""
    plan_id: str
    goal: str
    steps: list[Step]
    current_step_index: int = 0
    created_at: datetime = datetime.utcnow()
    
    @property
    def current_step(self) -> Step | None:
        if 0 <= self.current_step_index < len(self.steps):
            return self.steps[self.current_step_index]
        return None
    
    @property
    def is_complete(self) -> bool:
        return all(s.status in [StepStatus.COMPLETED, StepStatus.SKIPPED] for s in self.steps)
    
    @property
    def has_failed(self) -> bool:
        return any(s.status == StepStatus.FAILED and s.retries >= s.max_retries for s in self.steps)

class HITLRequest(BaseModel):
    """Request for human intervention."""
    request_id: str
    reason: str  # captcha, login, confirmation, error
    context: dict[str, Any]
    options: list[str] | None = None  # For choice requests
    timeout_seconds: int = 300  # 5 min default
    created_at: datetime = datetime.utcnow()

class AgentState(TypedDict):
    """
    Main state for ARIA agent.
    
    This is passed through the LangGraph and updated at each node.
    """
    # Session info
    session_id: str
    user_id: str
    domain: str  # job_apply, cursor, desktop
    
    # Task info
    goal: str
    task_status: TaskStatus
    
    # Plan
    plan: Plan | None
    
    # Observations
    current_observation: dict[str, Any] | None  # Latest from Eye
    observations_history: Annotated[Sequence[dict], add_messages]
    
    # Memory context
    memory_context: dict[str, Any] | None
    
    # HITL
    hitl_request: HITLRequest | None
    hitl_response: dict[str, Any] | None
    
    # Execution
    last_action: dict[str, Any] | None
    last_result: dict[str, Any] | None
    
    # Error handling
    error: str | None
    retry_count: int
    
    # Metadata
    start_time: datetime
    last_update: datetime

def create_initial_state(
    session_id: str,
    user_id: str,
    goal: str,
    domain: str
) -> AgentState:
    """Create initial state for new task."""
    now = datetime.utcnow()
    return AgentState(
        session_id=session_id,
        user_id=user_id,
        domain=domain,
        goal=goal,
        task_status=TaskStatus.PENDING,
        plan=None,
        current_observation=None,
        observations_history=[],
        memory_context=None,
        hitl_request=None,
        hitl_response=None,
        last_action=None,
        last_result=None,
        error=None,
        retry_count=0,
        start_time=now,
        last_update=now,
    )
```

Include state validation and serialization methods.
```

---

## Step 3: Planner Node

### Description
Implement Planner that converts goal into steps.

### Tasks
1. PlannerNode class
2. Goal decomposition prompt
3. Plan validation

### Codex Prompt

```
Create Planner node for ARIA Brain in src/aria/core/brain/nodes/planner.py:

Reference: Docs/architecture.md section 2.2 and UI-TARS paper for task decomposition

```python
import json
from uuid import uuid4
from aria.core.brain.state import AgentState, Plan, Step, StepStatus, TaskStatus
from aria.core.llm import get_llm_client, Message, ModelRole
from aria.core.memory import MemoryManager
from aria.utils.logging import get_logger
from aria.utils.events import EventEmitter, EventType

logger = get_logger(__name__)

PLANNER_SYSTEM_PROMPT = """You are the planning component of ARIA, an AI assistant.
Your job is to decompose user goals into executable steps.

Available capabilities by domain:

JOB_APPLY domain:
- web.navigate(url): Open a URL
- web.click(selector): Click an element
- web.fill(selector, value): Fill a form field
- web.extract(selector): Extract text from element
- web.screenshot(): Take screenshot
- ml.match_job(job_data, profile): Check job match
- ml.generate_cover_letter(job_data, profile): Generate cover letter

CURSOR domain:
- cursor.open_file(path): Open file in editor
- cursor.edit(path, changes): Make code changes
- cursor.run_command(cmd): Run terminal command
- cursor.chat(message): Send message to Cursor AI

DESKTOP domain:
- desktop.click(x, y): Click at coordinates
- desktop.type(text): Type text
- desktop.hotkey(*keys): Press key combination
- desktop.screenshot(): Take screenshot

Guidelines:
1. Break down the goal into atomic, executable steps
2. Each step should use exactly one capability
3. Include observation steps (screenshots) when needed
4. Plan for potential failures (e.g., login required)
5. Keep steps independent where possible

Output format (JSON):
{
    "steps": [
        {
            "step_id": "step_1",
            "action": "Human-readable description",
            "capability": "web.navigate",
            "parameters": {"url": "https://example.com"}
        },
        ...
    ]
}
"""

class PlannerNode:
    """
    Planner node that creates execution plans from goals.
    
    Uses LLM to decompose goals into steps, considering:
    - Available capabilities for the domain
    - Past experiences (from episodic memory)
    - Existing skills (from semantic memory)
    """
    
    def __init__(self):
        self.llm = get_llm_client()
    
    async def __call__(self, state: AgentState) -> dict:
        """
        Plan execution steps for the goal.
        
        Returns partial state update with plan.
        """
        logger.info("Planning started", goal=state["goal"], domain=state["domain"])
        
        # Build context from memory
        memory = MemoryManager(state["session_id"], state["user_id"])
        context = await memory.build_context(
            state["goal"],
            state["domain"],
            max_tokens=4000
        )
        
        # Build prompt
        user_prompt = self._build_prompt(state, context)
        
        messages = [
            Message(role="system", content=PLANNER_SYSTEM_PROMPT),
            Message(role="user", content=user_prompt)
        ]
        
        # Generate plan
        response = await self.llm.generate(
            messages,
            role=ModelRole.BRAIN,
            temperature=0.3,  # Lower temp for planning
            max_tokens=2000
        )
        
        # Parse plan
        plan = self._parse_plan(response.content, state["goal"])
        
        # Emit event
        await EventEmitter.emit(
            EventType.BRAIN_PLAN_CREATED,
            {
                "plan_id": plan.plan_id,
                "goal": state["goal"],
                "step_count": len(plan.steps)
            }
        )
        
        logger.info(
            "Plan created",
            plan_id=plan.plan_id,
            steps=len(plan.steps)
        )
        
        return {
            "plan": plan,
            "task_status": TaskStatus.EXECUTING,
            "memory_context": context,
        }
    
    def _build_prompt(self, state: AgentState, context: dict) -> str:
        """Build planning prompt with context."""
        parts = [f"Goal: {state['goal']}", f"Domain: {state['domain']}", ""]
        
        # Add relevant experiences
        if context.get("episodic"):
            parts.append("Relevant past experiences:")
            for exp in context["episodic"][:3]:
                parts.append(f"- {exp.get('memory', '')}")
            parts.append("")
        
        # Add available skills
        if context.get("skills"):
            parts.append("Available learned skills:")
            for skill in context["skills"]:
                parts.append(f"- {skill['skill_id']}: {skill.get('definition', {}).get('description', '')}")
            parts.append("")
        
        # Add policies/constraints
        if context.get("policies"):
            parts.append("Applicable policies:")
            for policy in context["policies"]:
                parts.append(f"- {policy['policy_id']}")
            parts.append("")
        
        parts.append("Create a step-by-step plan to achieve this goal.")
        
        return "\n".join(parts)
    
    def _parse_plan(self, response: str, goal: str) -> Plan:
        """Parse LLM response into Plan object."""
        try:
            # Extract JSON from response
            json_start = response.find("{")
            json_end = response.rfind("}") + 1
            if json_start >= 0 and json_end > json_start:
                data = json.loads(response[json_start:json_end])
            else:
                raise ValueError("No JSON found in response")
            
            steps = []
            for i, step_data in enumerate(data.get("steps", [])):
                steps.append(Step(
                    step_id=step_data.get("step_id", f"step_{i+1}"),
                    action=step_data.get("action", "Unknown action"),
                    capability=step_data.get("capability", "unknown"),
                    parameters=step_data.get("parameters", {}),
                    status=StepStatus.PENDING
                ))
            
            return Plan(
                plan_id=str(uuid4()),
                goal=goal,
                steps=steps
            )
            
        except Exception as e:
            logger.error("Failed to parse plan", error=str(e))
            # Return minimal plan
            return Plan(
                plan_id=str(uuid4()),
                goal=goal,
                steps=[
                    Step(
                        step_id="step_1",
                        action="Execute goal directly",
                        capability="unknown",
                        parameters={"goal": goal}
                    )
                ]
            )
```

Also create src/aria/core/brain/nodes/__init__.py exporting all nodes.
```

---

## Step 4: Executor Node

### Description
Implement Executor that sends steps to Hand.

### Tasks
1. ExecutorNode class
2. Capability routing
3. Result handling

### Codex Prompt

```
Create Executor node for ARIA Brain in src/aria/core/brain/nodes/executor.py:

Reference: Docs/architecture.md section 2.3 and Docs/tool-adapter-contract.md

```python
from aria.core.brain.state import AgentState, StepStatus, TaskStatus
from aria.core.hand import get_hand, CapabilityResult
from aria.utils.logging import get_logger
from aria.utils.events import EventEmitter, EventType
from datetime import datetime

logger = get_logger(__name__)

class ExecutorNode:
    """
    Executor node that sends steps to Hand for execution.
    
    Handles:
    - Capability routing to appropriate adapter
    - Result processing
    - Error handling and retry logic
    """
    
    async def __call__(self, state: AgentState) -> dict:
        """
        Execute current step.
        
        Returns partial state update with results.
        """
        plan = state["plan"]
        if not plan or not plan.current_step:
            return {"error": "No step to execute"}
        
        step = plan.current_step
        
        logger.info(
            "Executing step",
            step_id=step.step_id,
            capability=step.capability
        )
        
        # Emit start event
        await EventEmitter.emit(
            EventType.BRAIN_STEP_STARTED,
            {
                "step_id": step.step_id,
                "capability": step.capability,
                "parameters": step.parameters
            }
        )
        
        try:
            # Get Hand and execute
            hand = await get_hand()
            result = await hand.execute(
                capability=step.capability,
                parameters=step.parameters,
                context={
                    "session_id": state["session_id"],
                    "domain": state["domain"],
                    "step_id": step.step_id
                }
            )
            
            # Update step based on result
            if result.success:
                step.status = StepStatus.COMPLETED
                step.result = result.data
                
                # Emit success event
                await EventEmitter.emit(
                    EventType.BRAIN_STEP_COMPLETED,
                    {
                        "step_id": step.step_id,
                        "success": True,
                        "result": result.data
                    }
                )
                
                # Move to next step
                plan.current_step_index += 1
                
                # Check if plan is complete
                if plan.is_complete:
                    return {
                        "plan": plan,
                        "task_status": TaskStatus.COMPLETED,
                        "last_action": {"capability": step.capability, "params": step.parameters},
                        "last_result": result.data,
                        "last_update": datetime.utcnow()
                    }
                
                return {
                    "plan": plan,
                    "last_action": {"capability": step.capability, "params": step.parameters},
                    "last_result": result.data,
                    "last_update": datetime.utcnow()
                }
            
            else:
                # Handle failure
                step.retries += 1
                
                if step.retries >= step.max_retries:
                    step.status = StepStatus.FAILED
                    step.error = result.error
                    
                    # Emit failure event
                    await EventEmitter.emit(
                        EventType.BRAIN_STEP_COMPLETED,
                        {
                            "step_id": step.step_id,
                            "success": False,
                            "error": result.error
                        }
                    )
                    
                    return {
                        "plan": plan,
                        "task_status": TaskStatus.FAILED,
                        "error": f"Step {step.step_id} failed: {result.error}",
                        "last_update": datetime.utcnow()
                    }
                
                # Will retry
                logger.warning(
                    "Step failed, will retry",
                    step_id=step.step_id,
                    retry=step.retries,
                    error=result.error
                )
                
                return {
                    "plan": plan,
                    "retry_count": state["retry_count"] + 1,
                    "last_update": datetime.utcnow()
                }
                
        except Exception as e:
            logger.exception("Execution error", step_id=step.step_id)
            step.status = StepStatus.FAILED
            step.error = str(e)
            
            return {
                "plan": plan,
                "task_status": TaskStatus.FAILED,
                "error": str(e),
                "last_update": datetime.utcnow()
            }
```

---

## Step 5: Observer Node

### Description
Implement Observer that gets observation from Eye.

### Tasks
1. ObserverNode class
2. Eye integration
3. Observation processing

### Codex Prompt

```
Create Observer node for ARIA Brain in src/aria/core/brain/nodes/observer.py:

Reference: Docs/architecture.md section 2.4 and ScreenAgent for observe→think→act pattern

```python
from aria.core.brain.state import AgentState
from aria.core.eye import get_eye, Observation
from aria.utils.logging import get_logger
from aria.utils.events import EventEmitter, EventType
from datetime import datetime

logger = get_logger(__name__)

class ObserverNode:
    """
    Observer node that gets observations from Eye.
    
    Handles:
    - Screenshot capture
    - UI element detection
    - State understanding
    """
    
    async def __call__(self, state: AgentState) -> dict:
        """
        Get current observation.
        
        Returns partial state update with observation.
        """
        logger.debug("Getting observation", session_id=state["session_id"])
        
        try:
            eye = await get_eye()
            observation = await eye.observe(
                domain=state["domain"],
                context={
                    "goal": state["goal"],
                    "current_step": state["plan"].current_step if state["plan"] else None
                }
            )
            
            # Emit observation event
            await EventEmitter.emit(
                EventType.EYE_PERCEPTION_COMPLETED,
                {
                    "observation_type": observation.type,
                    "elements_found": len(observation.elements),
                    "screenshot_ref": observation.screenshot_ref
                }
            )
            
            # Format for state
            observation_dict = {
                "type": observation.type,
                "timestamp": datetime.utcnow().isoformat(),
                "screenshot_ref": observation.screenshot_ref,
                "page_title": observation.page_title,
                "page_url": observation.page_url,
                "elements": [e.model_dump() for e in observation.elements],
                "text_content": observation.text_content[:1000] if observation.text_content else None,
            }
            
            # Check for special states requiring HITL
            hitl_request = self._check_hitl_needed(observation, state)
            
            return {
                "current_observation": observation_dict,
                "observations_history": [observation_dict],  # Will be appended by add_messages
                "hitl_request": hitl_request,
                "task_status": TaskStatus.WAITING_HUMAN if hitl_request else state["task_status"],
                "last_update": datetime.utcnow()
            }
            
        except Exception as e:
            logger.exception("Observation failed")
            return {
                "error": f"Observation failed: {str(e)}",
                "last_update": datetime.utcnow()
            }
    
    def _check_hitl_needed(self, observation: Observation, state: AgentState) -> HITLRequest | None:
        """Check if human intervention is needed."""
        from aria.core.brain.state import HITLRequest
        from uuid import uuid4
        
        # Check for CAPTCHA
        if observation.has_captcha:
            return HITLRequest(
                request_id=str(uuid4()),
                reason="captcha",
                context={
                    "screenshot_ref": observation.screenshot_ref,
                    "page_url": observation.page_url
                }
            )
        
        # Check for login required
        if observation.requires_login:
            return HITLRequest(
                request_id=str(uuid4()),
                reason="login",
                context={
                    "screenshot_ref": observation.screenshot_ref,
                    "page_url": observation.page_url,
                    "login_form": observation.login_form_ref
                }
            )
        
        # Check for confirmation needed (based on policies)
        # This would check policies from semantic memory
        
        return None
```

---

## Step 6: HITL Node

### Description
Implement HITL (Human-in-the-Loop) node for human intervention.

### Tasks
1. HITLNode class
2. Request/response handling
3. Timeout management

### Codex Prompt

```
Create HITL node for ARIA Brain in src/aria/core/brain/nodes/hitl.py:

Reference: Docs/architecture.md section 2.5 and AutoGen HITL patterns

💡 Idea from AutoGen: Use NEVER/TERMINATE/ALWAYS patterns for HITL

```python
import asyncio
from uuid import uuid4
from aria.core.brain.state import AgentState, TaskStatus, HITLRequest
from aria.adapters.redis import get_state_store
from aria.utils.logging import get_logger
from aria.utils.events import EventEmitter, EventType
from datetime import datetime

logger = get_logger(__name__)

class HITLNode:
    """
    Human-in-the-Loop node for requesting and processing human input.
    
    HITL Modes (inspired by AutoGen):
    - NEVER: Never ask human (for fully automated tasks)
    - ALWAYS: Always confirm before action
    - ON_ERROR: Ask on failures
    - ON_SENSITIVE: Ask for sensitive operations (payments, deletions)
    """
    
    def __init__(self, poll_interval: float = 1.0):
        self.poll_interval = poll_interval
    
    async def __call__(self, state: AgentState) -> dict:
        """
        Handle HITL request and wait for response.
        
        This node will:
        1. Publish HITL request to UI (via Redis/WebSocket)
        2. Wait for human response
        3. Process response and update state
        """
        hitl_request = state.get("hitl_request")
        if not hitl_request:
            return {}
        
        logger.info(
            "HITL request initiated",
            request_id=hitl_request.request_id,
            reason=hitl_request.reason
        )
        
        # Emit HITL request event (UI will pick this up)
        await EventEmitter.emit(
            EventType.HUMAN_ACTION_RECEIVED,
            {
                "request_id": hitl_request.request_id,
                "reason": hitl_request.reason,
                "context": hitl_request.context,
                "options": hitl_request.options
            }
        )
        
        # Store request in Redis for UI to find
        store = await get_state_store()
        await store.set_session_state(
            f"hitl:{state['session_id']}",
            {
                "request": hitl_request.model_dump(),
                "status": "pending",
                "created_at": datetime.utcnow().isoformat()
            }
        )
        
        # Wait for response
        response = await self._wait_for_response(
            state["session_id"],
            hitl_request.request_id,
            hitl_request.timeout_seconds
        )
        
        if response is None:
            # Timeout
            logger.warning("HITL request timed out", request_id=hitl_request.request_id)
            return {
                "hitl_request": None,
                "hitl_response": {"status": "timeout"},
                "task_status": TaskStatus.FAILED,
                "error": "Human response timeout"
            }
        
        # Process response
        logger.info(
            "HITL response received",
            request_id=hitl_request.request_id,
            action=response.get("action")
        )
        
        # Emit response event for learning
        await EventEmitter.emit(
            EventType.HUMAN_FEEDBACK_RECEIVED,
            {
                "request_id": hitl_request.request_id,
                "response": response
            }
        )
        
        # Determine next status based on response
        action = response.get("action")
        if action == "approve":
            return {
                "hitl_request": None,
                "hitl_response": response,
                "task_status": TaskStatus.EXECUTING,
            }
        elif action == "reject":
            return {
                "hitl_request": None,
                "hitl_response": response,
                "task_status": TaskStatus.CANCELLED,
                "error": response.get("reason", "User rejected")
            }
        elif action == "correct":
            # Human provided correction
            return {
                "hitl_request": None,
                "hitl_response": response,
                "task_status": TaskStatus.EXECUTING,
                # Correction will be processed by learning
            }
        elif action == "completed":
            # Human completed the action (e.g., solved CAPTCHA)
            return {
                "hitl_request": None,
                "hitl_response": response,
                "task_status": TaskStatus.EXECUTING,
            }
        
        return {
            "hitl_request": None,
            "hitl_response": response,
        }
    
    async def _wait_for_response(
        self,
        session_id: str,
        request_id: str,
        timeout: int
    ) -> dict | None:
        """Poll Redis for human response."""
        store = await get_state_store()
        key = f"hitl:{session_id}"
        
        elapsed = 0
        while elapsed < timeout:
            state = await store.get_session_state(key)
            
            if state and state.get("status") == "responded":
                return state.get("response")
            
            await asyncio.sleep(self.poll_interval)
            elapsed += self.poll_interval
        
        return None

# Helper to submit HITL response (called by UI)
async def submit_hitl_response(
    session_id: str,
    response: dict
) -> None:
    """Submit human response for HITL request."""
    store = await get_state_store()
    key = f"hitl:{session_id}"
    
    current = await store.get_session_state(key)
    if current:
        current["status"] = "responded"
        current["response"] = response
        current["responded_at"] = datetime.utcnow().isoformat()
        await store.set_session_state(key, current)
```

---

## Step 7: State Graph Assembly

### Description
Combine all nodes into a single LangGraph StateGraph.

### Tasks
1. Graph definition
2. Edge conditions
3. Checkpointer setup
4. Run interface

### Codex Prompt

```
Create the main Brain graph in src/aria/core/brain/graph.py:

Reference: LangGraph documentation and Docs/architecture.md

```python
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.checkpoint.aiosqlite import AsyncSqliteSaver

from aria.core.brain.state import AgentState, TaskStatus, create_initial_state
from aria.core.brain.nodes.planner import PlannerNode
from aria.core.brain.nodes.executor import ExecutorNode
from aria.core.brain.nodes.observer import ObserverNode
from aria.core.brain.nodes.hitl import HITLNode
from aria.utils.logging import get_logger

logger = get_logger(__name__)

def should_continue(state: AgentState) -> str:
    """Determine next node based on state."""
    status = state["task_status"]
    
    if status == TaskStatus.COMPLETED:
        return "end"
    
    if status == TaskStatus.FAILED:
        return "end"
    
    if status == TaskStatus.CANCELLED:
        return "end"
    
    if status == TaskStatus.WAITING_HUMAN:
        return "hitl"
    
    if state.get("hitl_request"):
        return "hitl"
    
    if state.get("plan") is None:
        return "planner"
    
    plan = state["plan"]
    if plan.is_complete:
        return "end"
    
    # Check if we need observation before execution
    if state.get("current_observation") is None:
        return "observer"
    
    return "executor"

def create_brain_graph(checkpointer=None):
    """
    Create the ARIA Brain graph.
    
    Flow:
    1. START → planner (create plan)
    2. planner → observer (get initial observation)
    3. observer → executor OR hitl (if HITL needed)
    4. executor → observer (get new observation after action)
    5. hitl → observer (continue after human input)
    6. Loop until complete/failed
    """
    
    # Initialize nodes
    planner = PlannerNode()
    executor = ExecutorNode()
    observer = ObserverNode()
    hitl = HITLNode()
    
    # Create graph
    graph = StateGraph(AgentState)
    
    # Add nodes
    graph.add_node("planner", planner)
    graph.add_node("executor", executor)
    graph.add_node("observer", observer)
    graph.add_node("hitl", hitl)
    
    # Add edges
    graph.set_entry_point("planner")
    
    graph.add_conditional_edges(
        "planner",
        should_continue,
        {
            "observer": "observer",
            "end": END,
        }
    )
    
    graph.add_conditional_edges(
        "observer",
        should_continue,
        {
            "executor": "executor",
            "hitl": "hitl",
            "end": END,
        }
    )
    
    graph.add_conditional_edges(
        "executor",
        should_continue,
        {
            "observer": "observer",
            "hitl": "hitl",
            "planner": "planner",  # Replan on certain failures
            "end": END,
        }
    )
    
    graph.add_conditional_edges(
        "hitl",
        should_continue,
        {
            "observer": "observer",
            "executor": "executor",
            "end": END,
        }
    )
    
    # Compile with checkpointer
    if checkpointer is None:
        checkpointer = MemorySaver()
    
    return graph.compile(checkpointer=checkpointer)

class Brain:
    """
    ARIA Brain - the orchestration engine.
    
    Usage:
        brain = Brain()
        result = await brain.run(goal="Apply to job at ...", domain="job_apply")
    """
    
    def __init__(self, checkpointer=None):
        self.graph = create_brain_graph(checkpointer)
    
    async def run(
        self,
        goal: str,
        domain: str,
        session_id: str,
        user_id: str = "default"
    ) -> AgentState:
        """
        Run the brain to achieve a goal.
        
        Args:
            goal: What to achieve
            domain: job_apply, cursor, desktop
            session_id: Session identifier
            user_id: User identifier
        
        Returns:
            Final agent state
        """
        # Create initial state
        initial_state = create_initial_state(
            session_id=session_id,
            user_id=user_id,
            goal=goal,
            domain=domain
        )
        
        logger.info("Brain starting", goal=goal, domain=domain, session_id=session_id)
        
        # Run graph
        config = {"configurable": {"thread_id": session_id}}
        
        final_state = None
        async for state in self.graph.astream(initial_state, config):
            final_state = state
            logger.debug(
                "State update",
                status=state.get("task_status"),
                step=state.get("plan", {}).current_step_index if state.get("plan") else 0
            )
        
        logger.info(
            "Brain completed",
            session_id=session_id,
            status=final_state.get("task_status") if final_state else "unknown"
        )
        
        return final_state
    
    async def resume(self, session_id: str) -> AgentState:
        """Resume a paused session."""
        config = {"configurable": {"thread_id": session_id}}
        
        final_state = None
        async for state in self.graph.astream(None, config):
            final_state = state
        
        return final_state

# Singleton
_brain: Brain | None = None

async def get_brain() -> Brain:
    global _brain
    if _brain is None:
        _brain = Brain()
    return _brain
```

Also update src/aria/core/brain/__init__.py to export:
- Brain, get_brain
- AgentState, create_initial_state
- All node classes
```

---

## ✅ Phase Completion Checklist 3

- [ ] LLM Client works (Ollama)
- [ ] AgentState defined
- [ ] PlannerNode produces plans
- [ ] ExecutorNode executes steps
- [ ] ObserverNode gets observations
- [ ] HITLNode works with UI
- [ ] Graph compiles and runs
- [ ] Checkpointing works
- [ ] Tests pass

---

## 📎 Phase Outputs

```
src/aria/core/
├── brain/
│   ├── __init__.py
│   ├── state.py
│   ├── graph.py
│   └── nodes/
│       ├── __init__.py
│       ├── planner.py
│       ├── executor.py
│       ├── observer.py
│       └── hitl.py
└── llm/
    ├── __init__.py
    ├── base.py
    └── ollama.py

tests/
├── unit/
│   ├── test_planner.py
│   ├── test_executor.py
│   └── test_state.py
└── integration/
    └── test_brain_graph.py
```

---

## ➡️ Next Phase

[Phase 4: Eye (Perception)](phase-04-eye.md)
