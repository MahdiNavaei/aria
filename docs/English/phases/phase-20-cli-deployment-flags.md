---
title: "Phase 20: CLI, Deployment & Feature Flags"
version: v1
date: "2026-02-04"
status: pending
priority: high
---

# Phase 20: CLI, Deployment & Feature Flags

## 🎯 Phase Goal

- **Complete CLI Commands** — all aria commands
- **Feature Flags System** — runtime toggles
- **A/B Testing Support** — variant management
- **Deployment Scripts** — production ready

## 📋 Folder Structure

```bash
mkdir -p src/aria/cli/commands
mkdir -p src/aria/core/config
mkdir -p scripts

touch src/aria/cli/commands/apply.py
touch src/aria/cli/commands/match.py
touch src/aria/cli/commands/config_cmd.py
touch src/aria/cli/commands/plugin.py
touch src/aria/cli/commands/memory.py
touch src/aria/cli/commands/feature.py
touch src/aria/cli/commands/artifact.py

touch src/aria/core/config/feature_flags.py
touch src/aria/core/config/ab_testing.py
```

---

## Section 1: CLI Commands

### Step 1: Main CLI

```python
# src/aria/cli/main.py
"""
ARIA CLI - Command Line Interface.

Commands:
- aria apply --url <job_url>
- aria batch --jobs <csv> --profile <yaml>
- aria match --url <job_url>
- aria interactive
- aria outcome update/report
- aria config show/set
- aria plugin list/enable/disable
- aria memory search/clear
- aria feature list/enable/disable
- aria artifact rollback/promote
"""

import click

from aria.cli.commands.apply import apply
from aria.cli.commands.match import match
from aria.cli.commands.outcome import outcome
from aria.cli.commands.config_cmd import config
from aria.cli.commands.plugin import plugin
from aria.cli.commands.memory import memory
from aria.cli.commands.feature import feature
from aria.cli.commands.artifact import artifact


@click.group()
@click.version_option(version="0.1.0")
def cli():
    """ARIA - Adaptive Reasoning & Intelligent Automation"""
    pass


# Register commands
cli.add_command(apply)
cli.add_command(match)
cli.add_command(outcome)
cli.add_command(config)
cli.add_command(plugin)
cli.add_command(memory)
cli.add_command(feature)
cli.add_command(artifact)


@cli.command()
def interactive():
    """Start interactive mode."""
    click.echo("Starting ARIA interactive mode...")
    # Start interactive session
    import asyncio
    from aria.core.brain import get_brain
    
    async def run():
        brain = get_brain()
        while True:
            user_input = click.prompt("You", default="")
            if user_input.lower() in ["exit", "quit", "q"]:
                break
            response = await brain.process(user_input)
            click.echo(f"ARIA: {response}")
    
    asyncio.run(run())


if __name__ == "__main__":
    cli()
```

### Step 2: Apply Command

```python
# src/aria/cli/commands/apply.py
"""Apply command for ARIA CLI."""

import asyncio
import click


@click.command()
@click.option("--url", "-u", required=True, help="Job posting URL")
@click.option("--profile", "-p", help="Profile YAML file")
@click.option("--dry-run", is_flag=True, help="Don't actually apply")
def apply(url: str, profile: str | None, dry_run: bool):
    """Apply to a job posting."""
    click.echo(f"Applying to: {url}")
    
    if dry_run:
        click.echo("[DRY RUN] Would apply to this job")
        return
    
    asyncio.run(_apply_async(url, profile))


async def _apply_async(url: str, profile_path: str | None):
    from aria.plugins.job_apply import JobApplyPlugin
    from aria.core.user_context import get_loaded_context
    
    # Load context
    context = await get_loaded_context()
    
    # Initialize plugin
    plugin = JobApplyPlugin()
    await plugin.initialize({})
    
    # Execute
    result = await plugin.execute(
        "job_apply.apply_to_url",
        {"url": url}
    )
    
    if result.get("success"):
        click.echo(click.style("✓ Application submitted!", fg="green"))
    else:
        click.echo(click.style(f"✗ Failed: {result.get('error')}", fg="red"))
```

### Step 3: Feature Command

```python
# src/aria/cli/commands/feature.py
"""Feature flags CLI commands."""

import click


@click.group()
def feature():
    """Manage feature flags."""
    pass


@feature.command("list")
def feature_list():
    """List all feature flags."""
    from aria.core.config.feature_flags import get_feature_flag_manager
    
    manager = get_feature_flag_manager()
    flags = manager.list_all()
    
    click.echo("\n📋 Feature Flags:\n")
    for name, enabled in flags.items():
        status = click.style("✓ ON", fg="green") if enabled else click.style("✗ OFF", fg="red")
        click.echo(f"  {name}: {status}")


@feature.command("enable")
@click.argument("flag_name")
def feature_enable(flag_name: str):
    """Enable a feature flag."""
    from aria.core.config.feature_flags import get_feature_flag_manager
    
    manager = get_feature_flag_manager()
    manager.enable(flag_name)
    click.echo(f"✓ Enabled: {flag_name}")


@feature.command("disable")
@click.argument("flag_name")
def feature_disable(flag_name: str):
    """Disable a feature flag."""
    from aria.core.config.feature_flags import get_feature_flag_manager
    
    manager = get_feature_flag_manager()
    manager.disable(flag_name)
    click.echo(f"✓ Disabled: {flag_name}")
```

### Step 4: Artifact Command (Human Override)

```python
# src/aria/cli/commands/artifact.py
"""Artifact management CLI commands."""

import click


@click.group()
def artifact():
    """Manage learning artifacts."""
    pass


@artifact.command()
@click.argument("artifact_id")
@click.option("--to", "version", required=True, help="Version to rollback to")
def rollback(artifact_id: str, version: str):
    """Rollback artifact to previous version."""
    import asyncio
    from aria.core.learning.artifact_store import get_artifact_store
    
    async def _rollback():
        store = get_artifact_store()
        await store.restore_version(artifact_id, version)
        click.echo(f"✓ Rolled back {artifact_id} to version {version}")
    
    asyncio.run(_rollback())


@artifact.command()
@click.argument("artifact_id")
@click.option("--to", "tier", required=True, type=click.Choice(["stable", "experimental"]))
def promote(artifact_id: str, tier: str):
    """Promote artifact to tier."""
    import asyncio
    from aria.core.learning.artifact_store import get_artifact_store
    
    async def _promote():
        store = get_artifact_store()
        artifact = await store.get(artifact_id)
        if artifact:
            artifact.tier = tier
            await store.update(artifact)
            click.echo(f"✓ Promoted {artifact_id} to {tier}")
        else:
            click.echo(f"✗ Artifact not found: {artifact_id}")
    
    asyncio.run(_promote())


@artifact.command("list")
@click.option("--tier", help="Filter by tier")
@click.option("--domain", help="Filter by domain")
def artifact_list(tier: str | None, domain: str | None):
    """List artifacts."""
    from aria.core.learning.artifact_store import get_artifact_store
    
    store = get_artifact_store()
    artifacts = list(store.list_all())
    
    if tier:
        artifacts = [a for a in artifacts if getattr(a, 'tier', '') == tier]
    if domain:
        artifacts = [a for a in artifacts if getattr(a, 'domain', '') == domain]
    
    click.echo(f"\n📦 Artifacts ({len(artifacts)}):\n")
    for a in artifacts:
        click.echo(f"  {a.id}: {getattr(a, 'tier', 'unknown')} - conf: {getattr(a, 'confidence', 0):.2f}")
```

---

## Section 2: Feature Flags System

### Step 5: FeatureFlagManager

```python
# src/aria/core/config/feature_flags.py
"""
Feature Flags System for ARIA.

Supports:
- Runtime toggle without restart
- Redis persistence
- Default values
"""

from typing import Any
import redis.asyncio as redis

from aria.config import get_settings
from aria.utils.logging import get_logger

logger = get_logger(__name__)


# Supported flags with defaults
SUPPORTED_FLAGS = {
    "FEATURE_VISION_FALLBACK": True,      # Use Eye for fallback
    "FEATURE_SKILL_INDUCTION": True,      # Auto-learn skills
    "FEATURE_POLICY_INDUCTION": True,     # Auto-learn policies
    "FEATURE_BATCH_MODE": False,          # Batch apply mode
    "FEATURE_OUTCOME_TRACKING": True,     # Track outcomes
    "FEATURE_A_B_TESTING": False,         # A/B testing for matching
    "FEATURE_LLM_JUSTIFICATION": True,    # LLM matching layer
    "FEATURE_CONFIDENCE_DECAY": True,     # Decay artifact confidence
}


class FeatureFlagManager:
    """
    Manages feature flags.
    
    Features:
    - Runtime toggle
    - Redis persistence
    - Fallback to defaults
    """
    
    def __init__(self):
        settings = get_settings()
        self._redis_url = settings.redis.url
        self._redis: redis.Redis | None = None
        self._prefix = "aria:feature:"
        self._local_cache: dict[str, bool] = dict(SUPPORTED_FLAGS)
    
    async def _get_redis(self) -> redis.Redis:
        """Get Redis connection."""
        if self._redis is None:
            self._redis = redis.from_url(self._redis_url)
        return self._redis
    
    def is_enabled(self, flag_name: str) -> bool:
        """
        Check if flag is enabled.
        
        Args:
            flag_name: Feature flag name
        
        Returns:
            True if enabled
        """
        # Check local cache first
        if flag_name in self._local_cache:
            return self._local_cache[flag_name]
        
        # Default to False for unknown flags
        return False
    
    async def is_enabled_async(self, flag_name: str) -> bool:
        """Async version that checks Redis."""
        try:
            r = await self._get_redis()
            value = await r.get(f"{self._prefix}{flag_name}")
            
            if value is not None:
                return value.decode() == "true"
            
            # Fallback to default
            return SUPPORTED_FLAGS.get(flag_name, False)
            
        except Exception as e:
            logger.error(f"Redis error: {e}")
            return SUPPORTED_FLAGS.get(flag_name, False)
    
    def enable(self, flag_name: str) -> None:
        """Enable a flag."""
        if flag_name not in SUPPORTED_FLAGS:
            raise ValueError(f"Unknown flag: {flag_name}")
        
        self._local_cache[flag_name] = True
        self._persist_sync(flag_name, True)
        logger.info(f"Feature enabled: {flag_name}")
    
    def disable(self, flag_name: str) -> None:
        """Disable a flag."""
        if flag_name not in SUPPORTED_FLAGS:
            raise ValueError(f"Unknown flag: {flag_name}")
        
        self._local_cache[flag_name] = False
        self._persist_sync(flag_name, False)
        logger.info(f"Feature disabled: {flag_name}")
    
    def _persist_sync(self, flag_name: str, value: bool) -> None:
        """Persist to Redis (sync wrapper)."""
        import asyncio
        try:
            asyncio.get_event_loop().run_until_complete(
                self._persist(flag_name, value)
            )
        except RuntimeError:
            asyncio.run(self._persist(flag_name, value))
    
    async def _persist(self, flag_name: str, value: bool) -> None:
        """Persist to Redis."""
        try:
            r = await self._get_redis()
            await r.set(
                f"{self._prefix}{flag_name}",
                "true" if value else "false"
            )
        except Exception as e:
            logger.error(f"Failed to persist flag: {e}")
    
    def list_all(self) -> dict[str, bool]:
        """List all flags with current values."""
        return dict(self._local_cache)
    
    async def load_from_redis(self) -> None:
        """Load all flags from Redis."""
        try:
            r = await self._get_redis()
            for flag_name in SUPPORTED_FLAGS:
                value = await r.get(f"{self._prefix}{flag_name}")
                if value is not None:
                    self._local_cache[flag_name] = value.decode() == "true"
        except Exception as e:
            logger.error(f"Failed to load flags: {e}")


# Singleton
_manager: FeatureFlagManager | None = None


def get_feature_flag_manager() -> FeatureFlagManager:
    """Get feature flag manager singleton."""
    global _manager
    if _manager is None:
        _manager = FeatureFlagManager()
    return _manager


def is_feature_enabled(flag_name: str) -> bool:
    """Convenience function to check flag."""
    return get_feature_flag_manager().is_enabled(flag_name)
```

---

## Section 3: A/B Testing

### Step 6: ABTestManager

```python
# src/aria/core/config/ab_testing.py
"""
A/B Testing Support for ARIA.

Features:
- Variant assignment (user-based)
- Metrics collection per variant
- Statistical significance
"""

import hashlib
from datetime import datetime
from typing import Any
from dataclasses import dataclass, field

from aria.utils.logging import get_logger

logger = get_logger(__name__)


@dataclass
class Experiment:
    """A/B test experiment."""
    name: str
    variants: list[str]
    weights: list[float] | None = None  # e.g., [0.5, 0.5]
    started_at: datetime = field(default_factory=datetime.utcnow)
    ended_at: datetime | None = None
    
    def __post_init__(self):
        if self.weights is None:
            self.weights = [1.0 / len(self.variants)] * len(self.variants)


@dataclass
class ExperimentMetrics:
    """Metrics for an experiment variant."""
    variant: str
    conversions: int = 0
    total: int = 0
    
    @property
    def conversion_rate(self) -> float:
        return self.conversions / self.total if self.total > 0 else 0


class ABTestManager:
    """
    Manages A/B tests.
    
    Features:
    - Deterministic variant assignment
    - Per-variant metrics
    - Significance calculation
    """
    
    def __init__(self):
        self.experiments: dict[str, Experiment] = {}
        self.metrics: dict[str, dict[str, ExperimentMetrics]] = {}
    
    def create_experiment(
        self,
        name: str,
        variants: list[str],
        weights: list[float] | None = None
    ) -> Experiment:
        """Create new experiment."""
        exp = Experiment(name=name, variants=variants, weights=weights)
        self.experiments[name] = exp
        self.metrics[name] = {v: ExperimentMetrics(variant=v) for v in variants}
        
        logger.info(f"Created experiment: {name}", variants=variants)
        return exp
    
    def get_variant(self, experiment_name: str, user_id: str) -> str:
        """
        Get variant for user (deterministic).
        
        Args:
            experiment_name: Experiment name
            user_id: User identifier
        
        Returns:
            Assigned variant name
        """
        exp = self.experiments.get(experiment_name)
        if not exp:
            raise ValueError(f"Unknown experiment: {experiment_name}")
        
        # Deterministic hash-based assignment
        hash_input = f"{experiment_name}:{user_id}"
        hash_value = int(hashlib.md5(hash_input.encode()).hexdigest(), 16)
        bucket = (hash_value % 100) / 100
        
        # Find variant based on weights
        cumulative = 0
        for variant, weight in zip(exp.variants, exp.weights):
            cumulative += weight
            if bucket < cumulative:
                return variant
        
        return exp.variants[-1]  # Fallback
    
    def record_conversion(
        self,
        experiment_name: str,
        user_id: str,
        converted: bool = True
    ) -> None:
        """Record conversion for user."""
        variant = self.get_variant(experiment_name, user_id)
        metrics = self.metrics.get(experiment_name, {}).get(variant)
        
        if metrics:
            metrics.total += 1
            if converted:
                metrics.conversions += 1
    
    def get_results(self, experiment_name: str) -> dict[str, Any]:
        """Get experiment results."""
        exp = self.experiments.get(experiment_name)
        if not exp:
            return {}
        
        results = {
            "experiment": experiment_name,
            "started_at": exp.started_at.isoformat(),
            "variants": {}
        }
        
        for variant, metrics in self.metrics.get(experiment_name, {}).items():
            results["variants"][variant] = {
                "total": metrics.total,
                "conversions": metrics.conversions,
                "conversion_rate": round(metrics.conversion_rate * 100, 2)
            }
        
        # Calculate significance (simplified)
        results["significant"] = self._check_significance(experiment_name)
        
        return results
    
    def _check_significance(self, experiment_name: str) -> bool:
        """Check if results are statistically significant."""
        metrics = self.metrics.get(experiment_name, {})
        
        # Need at least 100 samples per variant
        min_samples = 100
        for m in metrics.values():
            if m.total < min_samples:
                return False
        
        # Simplified: significant if difference > 5%
        rates = [m.conversion_rate for m in metrics.values()]
        if len(rates) >= 2:
            diff = abs(rates[0] - rates[1])
            return diff > 0.05
        
        return False


_ab_manager: ABTestManager | None = None


def get_ab_test_manager() -> ABTestManager:
    global _ab_manager
    if _ab_manager is None:
        _ab_manager = ABTestManager()
    return _ab_manager
```

---

## Section 4: Deployment Scripts

### Step 7: Production Scripts

```bash
# scripts/setup_production.sh
#!/bin/bash
set -e

echo "🚀 Setting up ARIA for production..."

# Check dependencies
echo "Checking dependencies..."
python --version
docker --version
docker-compose --version

# Build Docker images
echo "Building Docker images..."
docker-compose -f docker-compose.prod.yml build

# Setup config
echo "Setting up configuration..."
cp config/production.yaml.example config/production.yaml
echo "⚠️  Please edit config/production.yaml with your settings"

# Create data directories
echo "Creating data directories..."
mkdir -p data/{profiles,preferences,history,outcomes,artifacts}
mkdir -p logs

# Initialize database
echo "Initializing databases..."
docker-compose -f docker-compose.prod.yml up -d redis qdrant

# Wait for services
echo "Waiting for services..."
sleep 10

# Run migrations
echo "Running setup..."
python -m aria.scripts.setup_db

echo "✅ Production setup complete!"
echo "Run: docker-compose -f docker-compose.prod.yml up -d"
```

```bash
# scripts/healthcheck.sh
#!/bin/bash

API_URL=${API_URL:-http://localhost:8000}

echo "🏥 Running health checks..."

# API health
if curl -sf "$API_URL/health" > /dev/null; then
    echo "✅ API: OK"
else
    echo "❌ API: FAILED"
    exit 1
fi

# Redis
if redis-cli ping > /dev/null 2>&1; then
    echo "✅ Redis: OK"
else
    echo "❌ Redis: FAILED"
    exit 1
fi

# Ollama
if curl -sf "http://localhost:11434/api/tags" > /dev/null; then
    echo "✅ Ollama: OK"
else
    echo "⚠️  Ollama: Not running (optional)"
fi

echo "✅ All health checks passed!"
```

---

## ✅ Phase Completion Checklist

### CLI Commands
- [ ] `src/aria/cli/main.py` — Main CLI
- [ ] `src/aria/cli/commands/apply.py`
- [ ] `src/aria/cli/commands/match.py`
- [ ] `src/aria/cli/commands/config_cmd.py`
- [ ] `src/aria/cli/commands/plugin.py`
- [ ] `src/aria/cli/commands/memory.py`
- [ ] `src/aria/cli/commands/feature.py`
- [ ] `src/aria/cli/commands/artifact.py`

### Feature Flags
- [ ] `src/aria/core/config/feature_flags.py`
- [ ] `src/aria/core/config/ab_testing.py`

### Deployment
- [ ] `scripts/setup_production.sh`
- [ ] `scripts/healthcheck.sh`
- [ ] `scripts/backup.sh`
- [ ] `docker-compose.prod.yml`

---

## 🔗 Next phase

[Phase 21: Brain↔Hand Contract & Core Schemas →](phase-21-brain-hand-contract.md)
