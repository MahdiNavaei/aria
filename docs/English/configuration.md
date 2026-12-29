---
title: "Configuration Management"
version: v2
date: "2026-02-02"
---

# Configuration Management

This document defines management of **configuration**, **environment variables**, **secrets**, and **feature flags**.

---

## 1) Configuration Layers

```
┌─────────────────────────────────────────┐
│           Runtime Override              │  ← CLI args, API
├─────────────────────────────────────────┤
│         Environment Variables           │  ← .env, system env
├─────────────────────────────────────────┤
│         Config Files (YAML)             │  ← config/*.yaml
├─────────────────────────────────────────┤
│              Defaults                   │  ← hardcoded
└─────────────────────────────────────────┘
       Priority: Top overrides Bottom
```

---

## 2) Environment Variables

### 2.1 Complete Reference

```bash
# ═══════════════════════════════════════════════════════════════
# WorkFinder Environment Variables - Complete Reference
# ═══════════════════════════════════════════════════════════════

# ── Application ──────────────────────────────────────────────────
APP_ENV=development              # development | staging | production
APP_DEBUG=true                   # Enable debug mode
APP_NAME=WorkFinder
APP_VERSION=1.0.0

# ── Logging ──────────────────────────────────────────────────────
LOG_LEVEL=INFO                   # DEBUG | INFO | WARNING | ERROR | CRITICAL
LOG_FORMAT=json                  # json | text
LOG_FILE=logs/workfinder.log
LOG_MAX_SIZE_MB=100
LOG_BACKUP_COUNT=5

# ── Ollama / Models ──────────────────────────────────────────────
OLLAMA_HOST=http://localhost:11434
OLLAMA_MODELS_PATH=E:\Programs\.ollama\models
OLLAMA_KEEP_ALIVE=5m            # How long to keep models loaded
OLLAMA_MAX_LOADED_MODELS=2       # Max concurrent models
OLLAMA_NUM_PARALLEL=4            # Parallel requests per model

# Model assignments (ARIA naming convention)
BRAIN_MODEL=aria-brain                    # qwen3-7b-instruct
BRAIN_PERSIAN_MODEL=aria-persian-chat     # aya-expanse-8b
BRAIN_TEMPERATURE=0.3
BRAIN_MAX_TOKENS=4096
BRAIN_TIMEOUT_MS=60000

EYE_MODEL=aria-eye                        # Qwen3-VL-4B-Thinking
EYE_ENABLED=true
EYE_FALLBACK_ONLY=true

CODER_MODEL=aria-coder                    # qwen2.5-coder-7b
CODER_ENABLED=false              # Enable on-demand

ML_MODEL=aria-brain              # Usually same as BRAIN
# Embedding uses sentence-transformers (NOT Ollama)
EMBEDDING_MODEL=PartAI/Tooka-SBERT-V2-Large
EMBEDDING_DIMS=1024

# ── Browser / Playwright ─────────────────────────────────────────
BROWSER_TYPE=chromium            # chromium | firefox | webkit
BROWSER_HEADLESS=false           # Run without UI
BROWSER_SLOW_MO=0                # Slow down actions (ms)
BROWSER_VIEWPORT_WIDTH=1920
BROWSER_VIEWPORT_HEIGHT=1080
BROWSER_TIMEOUT_MS=30000
BROWSER_USER_AGENT=               # Custom user agent (empty = default)

# ── Redis (Cache/State) ──────────────────────────────────────────
REDIS_URL=redis://localhost:6379/0
REDIS_PASSWORD=                   # Empty if no auth
REDIS_MAX_CONNECTIONS=10
REDIS_SOCKET_TIMEOUT=5

# ── Kafka / Redpanda (Events) ────────────────────────────────────
KAFKA_ENABLED=false              # Disable for MVP
KAFKA_BOOTSTRAP_SERVERS=localhost:9092
KAFKA_CONSUMER_GROUP=workfinder
KAFKA_AUTO_OFFSET_RESET=earliest

# ── Matching ─────────────────────────────────────────────────────
MATCHING_MIN_SCORE_TO_APPLY=75
MATCHING_REVIEW_BAND_LOW=60
MATCHING_REVIEW_BAND_HIGH=74
MATCHING_AUTO_SKIP_BELOW=60
MATCHING_ENABLE_SEMANTIC=true

# ── Safety ───────────────────────────────────────────────────────
SAFETY_ENABLED=true
DOMAIN_ALLOWLIST=boards.greenhouse.io,jobs.lever.co,*.workday.com
DOMAIN_DENYLIST=*.bank.com,*.gov
REQUIRE_HUMAN_FOR_SUBMIT=true
REQUIRE_HUMAN_FOR_UPLOAD=true
MAX_RETRIES=3
MAX_APPLIES_PER_DAY=50
RATE_LIMIT_REQUESTS_PER_MINUTE=60

# ── Artifacts ────────────────────────────────────────────────────
ARTIFACTS_PATH=./artifacts
ARTIFACTS_GIT_ENABLED=true       # Version artifacts in Git
SNAPSHOTS_PATH=./artifacts/snapshots
SNAPSHOTS_RETENTION_DAYS=7
SNAPSHOTS_MAX_SIZE_MB=500

# ── API Server ───────────────────────────────────────────────────
API_HOST=0.0.0.0
API_PORT=8000
API_WORKERS=1
API_CORS_ORIGINS=http://localhost:3000

# ── Feature Flags ────────────────────────────────────────────────
FEATURE_VISION_FALLBACK=true
FEATURE_SKILL_INDUCTION=false    # MVP: manual skills only
FEATURE_POLICY_INDUCTION=false   # MVP: manual policies only
FEATURE_BATCH_MODE=true
FEATURE_OUTCOME_TRACKING=false   # Enable after MVP

# ── External Services (Future) ───────────────────────────────────
# OPENAI_API_KEY=                 # If using OpenAI fallback
# ANTHROPIC_API_KEY=              # If using Claude fallback
```

### 2.2 Required vs Optional

| Variable | Required | Default | Notes |
|----------|----------|---------|-------|
| `APP_ENV` | ✅ | — | Must be set |
| `OLLAMA_HOST` | ✅ | — | Must be reachable |
| `BRAIN_MODEL` | ✅ | — | Must be pulled |
| `ARTIFACTS_PATH` | ❌ | `./artifacts` | Auto-created |
| `REDIS_URL` | ❌ | — | Optional for MVP |
| `KAFKA_ENABLED` | ❌ | `false` | Optional for MVP |

---

## 3) Config Files

### 3.1 Default Configuration

```yaml
# config/default.yaml
app:
  name: ${APP_NAME:WorkFinder}
  version: ${APP_VERSION:1.0.0}
  env: ${APP_ENV:development}
  debug: ${APP_DEBUG:false}

logging:
  level: ${LOG_LEVEL:INFO}
  format: ${LOG_FORMAT:json}
  file: ${LOG_FILE:logs/workfinder.log}
  max_size_mb: ${LOG_MAX_SIZE_MB:100}
  backup_count: ${LOG_BACKUP_COUNT:5}

ollama:
  host: ${OLLAMA_HOST:http://localhost:11434}
  keep_alive: ${OLLAMA_KEEP_ALIVE:5m}
  max_loaded_models: ${OLLAMA_MAX_LOADED_MODELS:2}
  num_parallel: ${OLLAMA_NUM_PARALLEL:4}

models:
  brain:
    model: ${BRAIN_MODEL}
    temperature: ${BRAIN_TEMPERATURE:0.3}
    max_tokens: ${BRAIN_MAX_TOKENS:4096}
    timeout_ms: ${BRAIN_TIMEOUT_MS:60000}
  
  eye:
    model: ${EYE_MODEL}
    enabled: ${EYE_ENABLED:true}
    fallback_only: ${EYE_FALLBACK_ONLY:true}
  
  coder:
    model: ${CODER_MODEL}
    enabled: ${CODER_ENABLED:false}

browser:
  type: ${BROWSER_TYPE:chromium}
  headless: ${BROWSER_HEADLESS:true}
  slow_mo: ${BROWSER_SLOW_MO:0}
  viewport:
    width: ${BROWSER_VIEWPORT_WIDTH:1920}
    height: ${BROWSER_VIEWPORT_HEIGHT:1080}
  timeout_ms: ${BROWSER_TIMEOUT_MS:30000}

matching:
  min_score_to_apply: ${MATCHING_MIN_SCORE_TO_APPLY:75}
  review_band:
    low: ${MATCHING_REVIEW_BAND_LOW:60}
    high: ${MATCHING_REVIEW_BAND_HIGH:74}
  auto_skip_below: ${MATCHING_AUTO_SKIP_BELOW:60}
  enable_semantic: ${MATCHING_ENABLE_SEMANTIC:true}

safety:
  enabled: ${SAFETY_ENABLED:true}
  domain_allowlist: ${DOMAIN_ALLOWLIST:}
  domain_denylist: ${DOMAIN_DENYLIST:}
  require_human_for_submit: ${REQUIRE_HUMAN_FOR_SUBMIT:true}
  require_human_for_upload: ${REQUIRE_HUMAN_FOR_UPLOAD:true}
  max_retries: ${MAX_RETRIES:3}
  max_applies_per_day: ${MAX_APPLIES_PER_DAY:50}

artifacts:
  path: ${ARTIFACTS_PATH:./artifacts}
  git_enabled: ${ARTIFACTS_GIT_ENABLED:true}
  snapshots:
    path: ${SNAPSHOTS_PATH:./artifacts/snapshots}
    retention_days: ${SNAPSHOTS_RETENTION_DAYS:7}
    max_size_mb: ${SNAPSHOTS_MAX_SIZE_MB:500}

features:
  vision_fallback: ${FEATURE_VISION_FALLBACK:true}
  skill_induction: ${FEATURE_SKILL_INDUCTION:false}
  policy_induction: ${FEATURE_POLICY_INDUCTION:false}
  batch_mode: ${FEATURE_BATCH_MODE:true}
  outcome_tracking: ${FEATURE_OUTCOME_TRACKING:false}
```

### 3.2 Environment-Specific Overrides

```yaml
# config/development.yaml
app:
  debug: true

logging:
  level: DEBUG

browser:
  headless: false
  slow_mo: 100

safety:
  require_human_for_submit: true
  max_applies_per_day: 5
```

```yaml
# config/production.yaml
app:
  debug: false

logging:
  level: INFO
  format: json

browser:
  headless: true
  slow_mo: 0

safety:
  require_human_for_submit: true
  max_applies_per_day: 100
```

### 3.3 Kafka Configuration

```yaml
# config/kafka.yaml
kafka:
  bootstrap_servers:
    - ${KAFKA_BOOTSTRAP_SERVERS:localhost:9092}
  
  topics:
    agent.command.v1:
      partitions: 1
      replication_factor: 1
      retention_ms: 604800000  # 7 days
    
    hand.execution.v1:
      partitions: 6  # Higher throughput
      replication_factor: 1
      retention_ms: 2592000000  # 30 days (for learning)
    
    hand.observation.v1:
      partitions: 6
      replication_factor: 1
      retention_ms: 2592000000  # 30 days
    
    human.action.v1:
      partitions: 3
      replication_factor: 1
      retention_ms: 7776000000  # 90 days (important for learning)
    
    learning.artifact.v1:
      partitions: 3
      replication_factor: 1
      retention_ms: -1  # infinite (permanent)
  
  consumer_groups:
    brain: 
      topics: [agent.command.v1, hand.execution.v1, hand.observation.v1, human.action.v1]
    learning:
      topics: [hand.execution.v1, hand.observation.v1, human.action.v1]
    ui:
      topics: [agent.plan.v1, hand.execution.v1, hand.observation.v1, learning.artifact.v1]
```

**Full details:** [data-infrastructure.md](data-infrastructure.md)

### 3.4 Redis Configuration

```yaml
# config/redis.yaml
redis:
  host: ${REDIS_HOST:localhost}
  port: ${REDIS_PORT:6379}
  db: ${REDIS_DB:0}
  password: ${REDIS_PASSWORD:}
  
  pool:
    max_connections: 50
    timeout: 5
  
  # Default TTLs (seconds)
  ttl:
    session_state: 86400      # 24 hours
    working_memory: 14400     # 4 hours
    selector_cache: 3600      # 1 hour
    llm_cache: 900            # 15 minutes
    page_cache: 1800          # 30 minutes
    hitl_flag: 600            # 10 minutes
    lock: 30                  # 30 seconds
    rate_limit: 86400         # 24 hours
  
  prefixes:
    session: "session"
    memory: "memory"
    cache: "cache"
    flag: "flag"
    lock: "lock"
    ratelimit: "ratelimit"
```

**Full details:** [data-infrastructure.md](data-infrastructure.md)

### 3.3 Config Loading

```python
# workfinder/utils/config.py
import os
import yaml
from pathlib import Path
from typing import Any

class Config:
    def __init__(self):
        self._config = {}
        self._load()
    
    def _load(self):
        # 1. Load defaults
        self._config = self._load_yaml("config/default.yaml")
        
        # 2. Load environment-specific
        env = os.getenv("APP_ENV", "development")
        env_config = self._load_yaml(f"config/{env}.yaml")
        self._deep_merge(self._config, env_config)
        
        # 3. Apply environment variables
        self._apply_env_vars(self._config)
    
    def _load_yaml(self, path: str) -> dict:
        if Path(path).exists():
            with open(path) as f:
                return yaml.safe_load(f) or {}
        return {}
    
    def _deep_merge(self, base: dict, override: dict):
        for key, value in override.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                self._deep_merge(base[key], value)
            else:
                base[key] = value
    
    def _apply_env_vars(self, config: dict, prefix: str = ""):
        for key, value in config.items():
            if isinstance(value, dict):
                self._apply_env_vars(value, f"{prefix}{key}_")
            elif isinstance(value, str) and value.startswith("${"):
                # Parse ${VAR:default}
                var_spec = value[2:-1]
                if ":" in var_spec:
                    var_name, default = var_spec.split(":", 1)
                else:
                    var_name, default = var_spec, None
                config[key] = os.getenv(var_name, default)
    
    def get(self, path: str, default: Any = None) -> Any:
        """Get config value by dot-separated path"""
        keys = path.split(".")
        value = self._config
        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return default
        return value

# Global instance
config = Config()
```

---

## 4) Secrets Management

### 4.1 What Counts as Secret

| Secret | Storage | Notes |
|--------|---------|-------|
| API keys | `.env` (not committed) | OPENAI_API_KEY, etc. |
| Database passwords | `.env` or vault | REDIS_PASSWORD |
| OAuth tokens | Secure storage | User credentials |
| Encryption keys | Vault/KMS | For PII encryption |

### 4.2 Secret Storage Options

| Option | When to Use | Setup |
|--------|-------------|-------|
| **`.env` file** | Local development | Add to `.gitignore` |
| **Environment variables** | Docker/CI | Set in runtime |
| **HashiCorp Vault** | Production | External service |
| **AWS Secrets Manager** | AWS deployment | IAM integration |

### 4.3 .env.example

```bash
# .env.example - Copy to .env and fill in values
# DO NOT commit .env to Git!

# Required
APP_ENV=development
OLLAMA_HOST=http://localhost:11434
BRAIN_MODEL=aria-brain                    # qwen3-7b-instruct
BRAIN_PERSIAN_MODEL=aria-persian-chat     # aya-expanse-8b

# Optional - Secrets (fill if needed)
# REDIS_PASSWORD=
# OPENAI_API_KEY=
# ANTHROPIC_API_KEY=
```

### 4.4 .gitignore

```gitignore
# Secrets
.env
.env.local
.env.*.local
*.pem
*.key
credentials.json

# But keep example
!.env.example
```

---

## 5) Feature Flags

### 5.1 Feature Flag System

```python
# workfinder/utils/features.py
from workfinder.utils.config import config

class FeatureFlags:
    @property
    def vision_fallback(self) -> bool:
        return config.get("features.vision_fallback", True)
    
    @property
    def skill_induction(self) -> bool:
        return config.get("features.skill_induction", False)
    
    @property
    def policy_induction(self) -> bool:
        return config.get("features.policy_induction", False)
    
    @property
    def batch_mode(self) -> bool:
        return config.get("features.batch_mode", True)
    
    @property
    def outcome_tracking(self) -> bool:
        return config.get("features.outcome_tracking", False)

features = FeatureFlags()

# Usage
if features.vision_fallback:
    result = await eye.locate(screenshot_ref, semantic_label)
```

### 5.2 Feature Flag Reference

| Flag | Default | Description |
|------|---------|-------------|
| `FEATURE_VISION_FALLBACK` | `true` | Enable Eye for UI recovery |
| `FEATURE_SKILL_INDUCTION` | `false` | Auto-create skills from traces |
| `FEATURE_POLICY_INDUCTION` | `false` | Auto-create policies from failures |
| `FEATURE_BATCH_MODE` | `true` | Allow batch job processing |
| `FEATURE_OUTCOME_TRACKING` | `false` | Track apply → interview outcomes |

### 5.3 Gradual Rollout

```python
# For percentage-based rollout
import hashlib

def is_feature_enabled_for_user(feature: str, user_id: str, percentage: int) -> bool:
    """Enable feature for percentage of users"""
    hash_input = f"{feature}:{user_id}".encode()
    hash_value = int(hashlib.md5(hash_input).hexdigest(), 16)
    return (hash_value % 100) < percentage
```

---

## 6) Profile Configuration

### 6.1 User Profile

```yaml
# config/profile.yaml
profile_id: user_001
version: v1

personal:
  name: "John Doe"
  email: "john@example.com"
  phone: "+1-555-0123"
  
location:
  city: "San Francisco"
  country: "USA"
  willing_to_relocate: true
  acceptable_locations:
    - "San Francisco, CA"
    - "New York, NY"
    - "Remote"
  remote_preference: flexible  # remote_only | hybrid | on_site | flexible

skills:
  - name: Python
    level: expert
    years: 5
    category: programming
  - name: Django
    level: advanced
    years: 3
    category: framework
  - name: PostgreSQL
    level: advanced
    years: 4
    category: database

experience:
  total_years: 5
  positions:
    - title: "Senior Software Engineer"
      company: "TechCorp"
      start_date: "2022-01"
      current: true
    - title: "Software Engineer"
      company: "StartupXYZ"
      start_date: "2019-06"
      end_date: "2021-12"

education:
  highest_level: masters
  field: "Computer Science"
  degrees:
    - level: masters
      field: "Computer Science"
      institution: "Stanford University"
      year: 2019

preferences:
  acceptable_seniority_levels:
    - mid
    - senior
    - lead
  salary_expectation:
    min: 150000
    max: 200000
    currency: USD
  exclude_keywords:
    - "clearance required"
    - "on-site only"
    - "no remote"
  preferred_industries:
    - "SaaS"
    - "FinTech"
    - "AI/ML"
  needs_sponsorship: false

files:
  resume: "./data/resume.pdf"
  cover_letter_template: "./data/cover_letter.md"
```

---

## 7) Validation

### 7.1 Config Validation

```python
# workfinder/utils/config_validator.py
from pydantic import BaseModel, validator
from typing import Optional, List

class OllamaConfig(BaseModel):
    host: str
    keep_alive: str
    max_loaded_models: int
    
    @validator("host")
    def validate_host(cls, v):
        if not v.startswith("http"):
            raise ValueError("OLLAMA_HOST must start with http:// or https://")
        return v

class SafetyConfig(BaseModel):
    enabled: bool
    domain_allowlist: List[str]
    max_retries: int
    
    @validator("max_retries")
    def validate_retries(cls, v):
        if v < 1 or v > 10:
            raise ValueError("max_retries must be between 1 and 10")
        return v

def validate_config(config: dict) -> bool:
    """Validate configuration at startup"""
    try:
        OllamaConfig(**config.get("ollama", {}))
        SafetyConfig(**config.get("safety", {}))
        return True
    except Exception as e:
        raise ConfigurationError(f"Invalid configuration: {e}")
```

### 7.2 Startup Validation

```python
# workfinder/main.py
from workfinder.utils.config import config
from workfinder.utils.config_validator import validate_config

def main():
    # Validate config
    validate_config(config._config)
    
    # Check required services
    check_ollama_connection()
    check_models_available()
    
    # Start application
    ...
```

---

## 8) Dependencies on other documents

- **Data Infrastructure:** [data-infrastructure.md](data-infrastructure.md) — Kafka/Redis architecture
- **Deployment Guide:** [deployment-guide.md](deployment-guide.md) — setup instructions
- **Model Management:** [model-management-strategy.md](model-management-strategy.md) — model configs

---

**Summary:**

> **Layers:** defaults → config files → env vars → runtime. **Secrets:** in `.env` (not committed). **Feature flags:** for gradual rollout. **Validation:** at startup.
