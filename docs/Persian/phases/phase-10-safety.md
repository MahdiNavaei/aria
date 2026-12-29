---
title: "Phase 10: Safety Module — ماژول ایمنی و محافظت"
version: v1
date: "2026-02-04"
status: pending
priority: critical
---

# فاز ۱۰: Safety Module (ماژول ایمنی)

## 🎯 هدف فاز

پیاده‌سازی کامل سیستم ایمنی ARIA که **کاملاً مفقود** است:
- **Domain Policy Engine** برای allowlist/denylist دامنه‌ها
- **Risk Detector** برای تشخیص اعمال پرریسک
- **Captcha Handler** با سیاست require_human (نه bypass)
- **Rate Limiter** برای محدودیت نرخ درخواست
- **PII Handler** برای ماسک کردن اطلاعات حساس
- **Safety Gate** برای یکپارچه‌سازی با Brain و Hand

> ⚠️ **اولویت بحرانی:** بدون این ماژول، سیستم ARIA ناامن است و نباید در production استفاده شود.

## 📋 پیش‌نیازها و Setup

### چک‌لیست قبل از شروع

```bash
# ✅ فاز ۰ تا ۹ تکمیل شده باشند
python -c "from aria.core.brain import Brain; print('Brain OK')"
python -c "from aria.core.hand import get_hand; print('Hand OK')"
python -c "from aria.core.memory import MemoryManager; print('Memory OK')"
python -c "from aria.adapters.redis import get_state_store; print('Redis OK')"
```

### ایجاد ساختار فولدرها

```bash
# ایجاد دایرکتوری safety
mkdir -p src/aria/core/safety
touch src/aria/core/safety/__init__.py
touch src/aria/core/safety/domain_policy.py
touch src/aria/core/safety/risk_detector.py
touch src/aria/core/safety/captcha_handler.py
touch src/aria/core/safety/rate_limiter.py
touch src/aria/core/safety/pii_handler.py
touch src/aria/core/safety/safety_gate.py
```

### پکیج‌های Python مورد نیاز

```bash
# Rate limiting
pip install limits>=3.0.0
pip install redis-py-cluster>=2.1.0  # برای distributed rate limiting

# PII detection
pip install presidio-analyzer>=2.2.0
pip install presidio-anonymizer>=2.2.0

# یا جایگزین سبک‌تر:
pip install scrubadub>=2.0.0
```

### Environment Variables

```bash
# اضافه کنید به .env
SAFETY_ENABLED=true
SAFETY_STRICT_MODE=false  # در production باید true باشد

# Domain Policy
DOMAIN_ALLOWLIST_PATH=config/domains/allowlist.yaml
DOMAIN_DENYLIST_PATH=config/domains/denylist.yaml

# Rate Limiting
RATE_LIMIT_ENABLED=true
RATE_LIMIT_DEFAULT=100/minute
RATE_LIMIT_SUBMIT=10/hour

# PII Handling
PII_DETECTION_ENABLED=true
PII_LOG_REDACTION=true
```

### فایل‌های config مورد نیاز

```yaml
# config/safety.yaml
safety:
  enabled: true
  strict_mode: false  # در production: true
  
  # Domain Policy
  domain_policy:
    mode: allowlist  # allowlist یا denylist
    default_action: block  # block یا allow
    
  # Risk Levels
  risk_levels:
    high_risk_capabilities:
      - web.submit_application
      - web.upload_file
      - web.click_submit
      - desktop.run_command
      - desktop.delete_file
    medium_risk_capabilities:
      - web.fill_form
      - web.click
      - desktop.type
    
  # Rate Limits (per user per time window)
  rate_limits:
    default: "100/minute"
    submit: "10/hour"
    apply: "50/day"
    api_call: "1000/hour"
    
  # PII Handling
  pii:
    detect: true
    redact_in_logs: true
    redact_in_events: false  # برای learning نیاز داریم
    entities:
      - EMAIL
      - PHONE_NUMBER
      - CREDIT_CARD
      - IBAN
      - NATIONAL_ID
      - PASSWORD
```

```yaml
# config/domains/allowlist.yaml
# دامنه‌های مجاز برای job_apply
job_apply:
  allowed:
    # LinkedIn
    - "*.linkedin.com"
    - "www.linkedin.com"
    - "jobs.linkedin.com"
    
    # Indeed
    - "*.indeed.com"
    - "www.indeed.com"
    - "secure.indeed.com"
    
    # Glassdoor
    - "*.glassdoor.com"
    - "www.glassdoor.com"
    
    # Greenhouse
    - "boards.greenhouse.io"
    - "*.greenhouse.io"
    
    # Lever
    - "jobs.lever.co"
    - "*.lever.co"
    
    # Workday
    - "*.myworkdayjobs.com"
    - "*.wd5.myworkdayjobs.com"
    
    # Taleo
    - "*.taleo.net"
    
    # SmartRecruiters
    - "jobs.smartrecruiters.com"
    - "*.smartrecruiters.com"
    
    # Jobinja (ایران)
    - "jobinja.ir"
    - "www.jobinja.ir"
    
    # IranTalent
    - "irantalent.com"
    - "www.irantalent.com"
    
  # دامنه‌هایی که فقط خواندنی هستند
  read_only:
    - "*.google.com"
    - "*.bing.com"

# دامنه‌های ممنوع (همیشه block)
global_denylist:
  - "*.bank.*"
  - "*.payment.*"
  - "paypal.com"
  - "stripe.com"
  - "*admin*"
  - "*login*password*"
```

### فایل‌هایی که از فازهای قبل باید موجود باشند

```
WorkFinder/
├── src/aria/
│   ├── core/
│   │   ├── brain/          # از فاز ۳
│   │   │   └── nodes/
│   │   │       ├── planner.py    # ← اضافه می‌کنیم safety check
│   │   │       └── executor.py   # ← اضافه می‌کنیم safety check
│   │   ├── hand/           # از فاز ۵
│   │   │   └── hand.py     # ← اضافه می‌کنیم safety gate
│   │   └── safety/         # ← ایجاد می‌کنیم (کاملاً جدید)
│   │       ├── __init__.py
│   │       ├── domain_policy.py
│   │       ├── risk_detector.py
│   │       ├── captcha_handler.py
│   │       ├── rate_limiter.py
│   │       ├── pii_handler.py
│   │       └── safety_gate.py
│   ├── adapters/
│   │   └── redis/          # از فاز ۱ (برای rate limiting)
│   └── utils/
│       └── logging.py      # ← اضافه می‌کنیم PII redaction
├── config/
│   ├── safety.yaml         # ← ایجاد می‌کنیم
│   └── domains/
│       ├── allowlist.yaml  # ← ایجاد می‌کنیم
│       └── denylist.yaml   # ← ایجاد می‌کنیم
└── .env
```

## 🔗 پروژه‌های مرجع این فاز

| پروژه | نوع | کاربرد |
|-------|-----|--------|
| **Guardrails AI** | 💡 Idea | Input/Output validation patterns |
| **LangChain Safety** | 💡 Idea | LLM safety patterns |
| **Amazon Bedrock Guardrails** | 💡 Idea | Model-independent safety |
| **Presidio** | 📥 pip install | PII detection and anonymization |
| **limits** | 📥 pip install | Rate limiting library |

---

## گام ۱: Domain Policy Engine

### توضیح
موتور سیاست دامنه که allowlist/denylist را مدیریت می‌کند و تصمیم می‌گیرد آیا یک URL مجاز است یا نه.

### کارها
1. DomainPolicy class
2. Allowlist/Denylist loading
3. URL matching with wildcards
4. Domain categorization

### پرامپت Codex

```
Create Domain Policy Engine for ARIA Safety in src/aria/core/safety/domain_policy.py:

Reference: Docs/safety-and-guardrails.md section 2.2

The domain policy engine controls which URLs the agent can access.
This is critical for preventing the agent from accessing sensitive sites.

```python
"""
Domain Policy Engine for ARIA Safety.

Controls which URLs the agent can access based on:
- Allowlist: Only these domains are permitted
- Denylist: These domains are always blocked
- Read-only: Can view but not interact

Example:
    policy = DomainPolicy()
    result = policy.check("https://linkedin.com/jobs/123")
    if result.allowed:
        # proceed
    else:
        # block with reason
"""

import re
import fnmatch
from enum import Enum
from pathlib import Path
from typing import NamedTuple
from urllib.parse import urlparse

import yaml
from pydantic import BaseModel

from aria.utils.logging import get_logger

logger = get_logger(__name__)


class DomainAction(str, Enum):
    """Action to take for a domain."""
    ALLOW = "allow"           # Full access
    READ_ONLY = "read_only"   # Can view, cannot interact
    BLOCK = "block"           # No access
    REQUIRE_HUMAN = "require_human"  # Needs human approval


class DomainCheckResult(NamedTuple):
    """Result of domain policy check."""
    allowed: bool
    action: DomainAction
    reason: str
    domain: str
    matched_rule: str | None


class DomainPolicy:
    """
    Domain policy engine for URL access control.
    
    Implements defense-in-depth:
    1. Check global denylist (always blocked)
    2. Check domain-specific allowlist
    3. Check read-only list
    4. Apply default action
    """
    
    def __init__(
        self,
        allowlist_path: str = "config/domains/allowlist.yaml",
        denylist_path: str = "config/domains/denylist.yaml",
        default_action: DomainAction = DomainAction.BLOCK
    ):
        self.default_action = default_action
        self._allowlist: dict[str, list[str]] = {}
        self._denylist: list[str] = []
        self._read_only: dict[str, list[str]] = {}
        
        self._load_policies(allowlist_path, denylist_path)
    
    def _load_policies(self, allowlist_path: str, denylist_path: str) -> None:
        """Load policy files."""
        # Load allowlist
        allowlist_file = Path(allowlist_path)
        if allowlist_file.exists():
            with open(allowlist_file) as f:
                data = yaml.safe_load(f)
                for domain_group, config in data.items():
                    if domain_group == "global_denylist":
                        self._denylist.extend(config)
                    elif isinstance(config, dict):
                        self._allowlist[domain_group] = config.get("allowed", [])
                        self._read_only[domain_group] = config.get("read_only", [])
            logger.info(
                "Domain policy loaded",
                allowlist_groups=len(self._allowlist),
                denylist_count=len(self._denylist)
            )
        
        # Load additional denylist
        denylist_file = Path(denylist_path)
        if denylist_file.exists():
            with open(denylist_file) as f:
                data = yaml.safe_load(f)
                self._denylist.extend(data.get("domains", []))
    
    def check(
        self,
        url: str,
        domain_context: str = "job_apply"
    ) -> DomainCheckResult:
        """
        Check if URL is allowed.
        
        Args:
            url: The URL to check
            domain_context: The ARIA domain (job_apply, cursor, desktop)
        
        Returns:
            DomainCheckResult with allowed status and reason
        """
        try:
            parsed = urlparse(url)
            host = parsed.netloc.lower()
            
            # Remove port if present
            if ":" in host:
                host = host.split(":")[0]
            
        except Exception as e:
            return DomainCheckResult(
                allowed=False,
                action=DomainAction.BLOCK,
                reason=f"Invalid URL: {e}",
                domain="",
                matched_rule=None
            )
        
        # Step 1: Check global denylist (highest priority)
        for pattern in self._denylist:
            if self._matches(host, pattern) or self._matches(url, pattern):
                logger.warning(
                    "URL blocked by denylist",
                    url=url,
                    pattern=pattern
                )
                return DomainCheckResult(
                    allowed=False,
                    action=DomainAction.BLOCK,
                    reason=f"Domain is in denylist (matched: {pattern})",
                    domain=host,
                    matched_rule=pattern
                )
        
        # Step 2: Check domain-specific allowlist
        allowed_patterns = self._allowlist.get(domain_context, [])
        for pattern in allowed_patterns:
            if self._matches(host, pattern):
                return DomainCheckResult(
                    allowed=True,
                    action=DomainAction.ALLOW,
                    reason=f"Domain is in allowlist for {domain_context}",
                    domain=host,
                    matched_rule=pattern
                )
        
        # Step 3: Check read-only list
        read_only_patterns = self._read_only.get(domain_context, [])
        for pattern in read_only_patterns:
            if self._matches(host, pattern):
                return DomainCheckResult(
                    allowed=True,
                    action=DomainAction.READ_ONLY,
                    reason=f"Domain is read-only for {domain_context}",
                    domain=host,
                    matched_rule=pattern
                )
        
        # Step 4: Apply default action
        logger.info(
            "URL not in any list, applying default",
            url=url,
            default=self.default_action
        )
        
        return DomainCheckResult(
            allowed=self.default_action == DomainAction.ALLOW,
            action=self.default_action,
            reason=f"Domain not in allowlist, default action: {self.default_action}",
            domain=host,
            matched_rule=None
        )
    
    def _matches(self, value: str, pattern: str) -> bool:
        """Check if value matches pattern (supports wildcards)."""
        # Convert glob pattern to regex
        # *.example.com matches sub.example.com
        # example.* matches example.com, example.org
        regex_pattern = fnmatch.translate(pattern)
        return bool(re.match(regex_pattern, value, re.IGNORECASE))
    
    def add_to_allowlist(
        self,
        domain: str,
        domain_context: str = "job_apply"
    ) -> None:
        """Dynamically add domain to allowlist."""
        if domain_context not in self._allowlist:
            self._allowlist[domain_context] = []
        self._allowlist[domain_context].append(domain)
        logger.info("Domain added to allowlist", domain=domain, context=domain_context)
    
    def add_to_denylist(self, domain: str) -> None:
        """Dynamically add domain to denylist."""
        self._denylist.append(domain)
        logger.info("Domain added to denylist", domain=domain)


# Singleton
_domain_policy: DomainPolicy | None = None


def get_domain_policy() -> DomainPolicy:
    """Get domain policy singleton."""
    global _domain_policy
    if _domain_policy is None:
        from aria.config import get_settings
        settings = get_settings()
        _domain_policy = DomainPolicy(
            allowlist_path=settings.safety.domain_policy.allowlist_path,
            denylist_path=settings.safety.domain_policy.denylist_path,
            default_action=DomainAction(settings.safety.domain_policy.default_action)
        )
    return _domain_policy
```

Also create tests/unit/test_domain_policy.py with comprehensive tests.
```

---

## گام ۲: Risk Detector

### توضیح
تشخیص‌دهنده اعمال پرریسک که قبل از اجرای هر capability، سطح ریسک را بررسی می‌کند.

### کارها
1. RiskDetector class
2. Risk level classification
3. Context-aware risk assessment
4. Action recommendations

### پرامپت Codex

```
Create Risk Detector for ARIA Safety in src/aria/core/safety/risk_detector.py:

Reference: Docs/safety-and-guardrails.md section 2.1 and capability-catalog.md

```python
"""
Risk Detector for ARIA Safety.

Classifies capabilities into risk levels and determines
appropriate safety measures.

Risk Levels:
- HIGH: Irreversible actions (submit, upload, delete) → require_human
- MEDIUM: Reversible but impactful (fill form, click) → log + optional confirm
- LOW: Read-only actions (browse, extract, screenshot) → allow

Example:
    detector = RiskDetector()
    assessment = detector.assess("web.submit_application", context)
    if assessment.level == RiskLevel.HIGH:
        # Request human confirmation
"""

from enum import Enum
from typing import Any, NamedTuple
from pydantic import BaseModel

from aria.utils.logging import get_logger

logger = get_logger(__name__)


class RiskLevel(str, Enum):
    """Risk level classification."""
    LOW = "low"           # Read-only, no side effects
    MEDIUM = "medium"     # Reversible side effects
    HIGH = "high"         # Irreversible or sensitive
    CRITICAL = "critical" # System-level or financial


class RiskAction(str, Enum):
    """Recommended action for risk level."""
    ALLOW = "allow"                    # Proceed without confirmation
    LOG = "log"                        # Log but proceed
    CONFIRM = "confirm"                # Request confirmation
    REQUIRE_HUMAN = "require_human"    # Human must perform
    BLOCK = "block"                    # Do not allow


class RiskAssessment(NamedTuple):
    """Result of risk assessment."""
    level: RiskLevel
    action: RiskAction
    reason: str
    capability: str
    factors: list[str]
    evidence_required: bool


class RiskDetector:
    """
    Detect and classify risk levels for capabilities.
    
    Uses multiple factors:
    1. Capability classification (predefined)
    2. Context (domain, page type, user history)
    3. Parameters (sensitive data involved?)
    4. Cumulative risk (too many actions in short time?)
    """
    
    # Predefined risk classifications
    HIGH_RISK_CAPABILITIES = {
        # Job Apply - Submission
        "web.submit_application",
        "web.click_submit",
        "web.final_submit",
        
        # File operations
        "web.upload_file",
        "web.upload_resume",
        "web.upload_cover_letter",
        
        # Authentication
        "web.login",
        "web.enter_credentials",
        "web.enter_password",
        
        # Desktop - Dangerous
        "desktop.run_command",
        "desktop.delete_file",
        "desktop.modify_system",
        
        # Financial
        "web.click_payment",
        "web.enter_card_info",
    }
    
    MEDIUM_RISK_CAPABILITIES = {
        # Form filling
        "web.fill_form",
        "web.fill",
        "web.type",
        "web.select",
        
        # Clicking
        "web.click",
        "desktop.click",
        
        # Typing
        "desktop.type",
        "desktop.hotkey",
        
        # Navigation that might trigger actions
        "web.navigate",
    }
    
    LOW_RISK_CAPABILITIES = {
        # Read-only
        "web.extract",
        "web.screenshot",
        "web.get_text",
        "web.scroll",
        "web.wait",
        
        # Desktop read
        "desktop.screenshot",
        "desktop.read_screen",
        
        # ML operations
        "ml.match_job",
        "ml.extract_job_info",
        "ml.generate_cover_letter",
    }
    
    # Context factors that increase risk
    RISK_INCREASING_FACTORS = {
        "contains_pii": 0.2,
        "financial_context": 0.3,
        "first_time_domain": 0.1,
        "unusual_time": 0.1,
        "rapid_succession": 0.15,
        "no_prior_observation": 0.1,
    }
    
    def __init__(self):
        self._action_history: list[dict] = []
    
    def assess(
        self,
        capability: str,
        context: dict[str, Any] | None = None
    ) -> RiskAssessment:
        """
        Assess risk level for a capability.
        
        Args:
            capability: The capability to assess (e.g., "web.submit_application")
            context: Additional context for assessment
        
        Returns:
            RiskAssessment with level, action, and reasoning
        """
        context = context or {}
        factors = []
        
        # Step 1: Base classification
        base_level = self._get_base_level(capability)
        
        # Step 2: Context-based adjustments
        adjusted_level, context_factors = self._adjust_for_context(
            base_level, capability, context
        )
        factors.extend(context_factors)
        
        # Step 3: Determine action
        action = self._determine_action(adjusted_level, context)
        
        # Step 4: Determine if evidence is required
        evidence_required = adjusted_level in [RiskLevel.HIGH, RiskLevel.CRITICAL]
        
        # Step 5: Build reason
        reason = self._build_reason(capability, adjusted_level, factors)
        
        assessment = RiskAssessment(
            level=adjusted_level,
            action=action,
            reason=reason,
            capability=capability,
            factors=factors,
            evidence_required=evidence_required
        )
        
        logger.debug(
            "Risk assessment completed",
            capability=capability,
            level=adjusted_level,
            action=action
        )
        
        return assessment
    
    def _get_base_level(self, capability: str) -> RiskLevel:
        """Get base risk level from classification."""
        if capability in self.HIGH_RISK_CAPABILITIES:
            return RiskLevel.HIGH
        elif capability in self.MEDIUM_RISK_CAPABILITIES:
            return RiskLevel.MEDIUM
        elif capability in self.LOW_RISK_CAPABILITIES:
            return RiskLevel.LOW
        else:
            # Unknown capability - treat as medium risk
            return RiskLevel.MEDIUM
    
    def _adjust_for_context(
        self,
        base_level: RiskLevel,
        capability: str,
        context: dict
    ) -> tuple[RiskLevel, list[str]]:
        """Adjust risk level based on context."""
        factors = []
        risk_score = {"low": 0, "medium": 1, "high": 2, "critical": 3}[base_level]
        
        # Check for PII in parameters
        params = context.get("parameters", {})
        if self._contains_pii(params):
            risk_score += 0.5
            factors.append("contains_pii")
        
        # Check financial context
        url = context.get("url", "")
        if any(word in url.lower() for word in ["payment", "checkout", "billing"]):
            risk_score += 0.5
            factors.append("financial_context")
        
        # Check if first time on this domain
        if context.get("first_visit", False):
            risk_score += 0.3
            factors.append("first_time_domain")
        
        # Check for rapid succession of actions
        if self._is_rapid_succession():
            risk_score += 0.3
            factors.append("rapid_succession")
        
        # Check if no prior observation
        if not context.get("has_observation", True):
            risk_score += 0.2
            factors.append("no_prior_observation")
        
        # Convert score back to level
        if risk_score >= 3:
            return RiskLevel.CRITICAL, factors
        elif risk_score >= 2:
            return RiskLevel.HIGH, factors
        elif risk_score >= 1:
            return RiskLevel.MEDIUM, factors
        else:
            return RiskLevel.LOW, factors
    
    def _determine_action(
        self,
        level: RiskLevel,
        context: dict
    ) -> RiskAction:
        """Determine recommended action based on risk level."""
        # Check if user has opted for auto-approve
        auto_approve = context.get("user_preferences", {}).get("auto_approve", False)
        
        if level == RiskLevel.CRITICAL:
            return RiskAction.BLOCK
        
        elif level == RiskLevel.HIGH:
            if auto_approve and context.get("domain") == "job_apply":
                return RiskAction.CONFIRM
            return RiskAction.REQUIRE_HUMAN
        
        elif level == RiskLevel.MEDIUM:
            if auto_approve:
                return RiskAction.LOG
            return RiskAction.CONFIRM
        
        else:  # LOW
            return RiskAction.ALLOW
    
    def _contains_pii(self, params: dict) -> bool:
        """Check if parameters contain PII indicators."""
        pii_keywords = {
            "password", "ssn", "social_security", "credit_card", "card_number",
            "cvv", "pin", "national_id", "passport"
        }
        
        def check_value(v):
            if isinstance(v, str):
                return any(kw in v.lower() for kw in pii_keywords)
            elif isinstance(v, dict):
                return any(check_value(val) for val in v.values())
            return False
        
        return any(
            key.lower() in pii_keywords or check_value(value)
            for key, value in params.items()
        )
    
    def _is_rapid_succession(self) -> bool:
        """Check if actions are happening too quickly."""
        # Implementation would check action history timing
        return False
    
    def _build_reason(
        self,
        capability: str,
        level: RiskLevel,
        factors: list[str]
    ) -> str:
        """Build human-readable reason."""
        if level == RiskLevel.CRITICAL:
            return f"Capability '{capability}' is blocked: {', '.join(factors) or 'critical risk'}"
        elif level == RiskLevel.HIGH:
            return f"High-risk action '{capability}' requires human confirmation: {', '.join(factors) or 'irreversible action'}"
        elif level == RiskLevel.MEDIUM:
            return f"Medium-risk action '{capability}': {', '.join(factors) or 'may have side effects'}"
        else:
            return f"Low-risk action '{capability}': safe to proceed"
    
    def record_action(self, capability: str, context: dict) -> None:
        """Record action for history tracking."""
        from datetime import datetime
        self._action_history.append({
            "capability": capability,
            "context": context,
            "timestamp": datetime.utcnow().isoformat()
        })
        # Keep only last 100 actions
        if len(self._action_history) > 100:
            self._action_history = self._action_history[-100:]


# Singleton
_risk_detector: RiskDetector | None = None


def get_risk_detector() -> RiskDetector:
    """Get risk detector singleton."""
    global _risk_detector
    if _risk_detector is None:
        _risk_detector = RiskDetector()
    return _risk_detector
```

Include comprehensive tests covering all risk levels and context factors.
```

---

## گام ۳: Captcha Handler

### توضیح
مدیریت Captcha با سیاست require_human - هرگز bypass نمی‌کنیم.

### کارها
1. CaptchaHandler class
2. Detection logic
3. HITL integration
4. Policy enforcement

### پرامپت Codex

```
Create Captcha Handler for ARIA Safety in src/aria/core/safety/captcha_handler.py:

Reference: Docs/safety-and-guardrails.md section 2.3

CRITICAL: We NEVER bypass captchas. We always pause and request human intervention.

```python
"""
Captcha Handler for ARIA Safety.

POLICY: We NEVER attempt to bypass captchas.
When a captcha is detected:
1. Pause execution
2. Request human intervention via HITL
3. Wait for human to solve
4. Continue after human confirmation

This is a safety AND ethical requirement.
"""

from enum import Enum
from typing import Any, NamedTuple
from datetime import datetime

from aria.utils.logging import get_logger
from aria.utils.events import EventEmitter, EventType

logger = get_logger(__name__)


class CaptchaType(str, Enum):
    """Types of captcha we can detect."""
    RECAPTCHA_V2 = "recaptcha_v2"      # "I'm not a robot" checkbox
    RECAPTCHA_V3 = "recaptcha_v3"      # Invisible scoring
    HCAPTCHA = "hcaptcha"              # hCaptcha
    FUNCAPTCHA = "funcaptcha"          # Arkose Labs
    IMAGE_CAPTCHA = "image_captcha"    # Traditional image selection
    TEXT_CAPTCHA = "text_captcha"      # Type distorted text
    SLIDER_CAPTCHA = "slider_captcha"  # Slide to unlock
    UNKNOWN = "unknown"


class CaptchaDetection(NamedTuple):
    """Result of captcha detection."""
    detected: bool
    captcha_type: CaptchaType | None
    confidence: float
    element_info: dict | None
    screenshot_ref: str | None


class CaptchaPolicy(str, Enum):
    """Policy for handling captchas."""
    REQUIRE_HUMAN = "require_human"  # Always (default)
    SKIP_PAGE = "skip_page"          # Skip this page/job
    ABORT_TASK = "abort_task"        # Stop the entire task


class CaptchaHandler:
    """
    Handle captcha detection and human intervention.
    
    NEVER bypasses captchas - always requests human help.
    """
    
    # Detection patterns for various captcha types
    DETECTION_PATTERNS = {
        CaptchaType.RECAPTCHA_V2: [
            "g-recaptcha",
            "recaptcha-anchor",
            "rc-anchor",
            "data-sitekey",
            "grecaptcha",
        ],
        CaptchaType.RECAPTCHA_V3: [
            "grecaptcha.execute",
            "recaptcha/api.js?render=",
        ],
        CaptchaType.HCAPTCHA: [
            "h-captcha",
            "hcaptcha.com",
            "data-hcaptcha-",
        ],
        CaptchaType.FUNCAPTCHA: [
            "funcaptcha",
            "arkoselabs.com",
            "fc-iframe",
        ],
        CaptchaType.SLIDER_CAPTCHA: [
            "slider-captcha",
            "slide-verify",
            "drag-verify",
        ],
    }
    
    def __init__(self, default_policy: CaptchaPolicy = CaptchaPolicy.REQUIRE_HUMAN):
        self.default_policy = default_policy
        self._detection_count = 0
        self._last_detection: datetime | None = None
    
    async def detect_captcha(
        self,
        page_source: str | None = None,
        screenshot_ref: str | None = None,
        elements: list[dict] | None = None
    ) -> CaptchaDetection:
        """
        Detect if page contains a captcha.
        
        Uses multiple detection methods:
        1. HTML pattern matching
        2. Element attribute scanning
        3. (Future) VLM-based image analysis
        """
        detected = False
        captcha_type = None
        confidence = 0.0
        element_info = None
        
        # Method 1: HTML pattern matching
        if page_source:
            for ctype, patterns in self.DETECTION_PATTERNS.items():
                for pattern in patterns:
                    if pattern.lower() in page_source.lower():
                        detected = True
                        captcha_type = ctype
                        confidence = 0.9
                        break
                if detected:
                    break
        
        # Method 2: Element attribute scanning
        if not detected and elements:
            for element in elements:
                attrs = element.get("attributes", {})
                class_name = attrs.get("class", "").lower()
                element_id = attrs.get("id", "").lower()
                
                # Check for captcha-related classes/ids
                captcha_indicators = [
                    "captcha", "recaptcha", "hcaptcha", "challenge",
                    "cf-turnstile", "arkose"
                ]
                
                if any(ind in class_name or ind in element_id for ind in captcha_indicators):
                    detected = True
                    captcha_type = CaptchaType.UNKNOWN
                    confidence = 0.8
                    element_info = element
                    break
        
        if detected:
            self._detection_count += 1
            self._last_detection = datetime.utcnow()
            
            logger.warning(
                "Captcha detected",
                captcha_type=captcha_type,
                confidence=confidence,
                detection_count=self._detection_count
            )
        
        return CaptchaDetection(
            detected=detected,
            captcha_type=captcha_type,
            confidence=confidence,
            element_info=element_info,
            screenshot_ref=screenshot_ref
        )
    
    async def handle_captcha(
        self,
        detection: CaptchaDetection,
        session_id: str,
        context: dict[str, Any] | None = None
    ) -> dict:
        """
        Handle detected captcha according to policy.
        
        Always requests human intervention - NEVER bypasses.
        
        Returns:
            dict with 'action' and 'hitl_request' if human needed
        """
        context = context or {}
        policy = self.default_policy
        
        # Check for user preference override
        user_policy = context.get("user_preferences", {}).get("captcha_policy")
        if user_policy:
            policy = CaptchaPolicy(user_policy)
        
        if policy == CaptchaPolicy.SKIP_PAGE:
            logger.info("Captcha policy: skip page", session_id=session_id)
            return {
                "action": "skip",
                "reason": "Captcha detected, skipping page per user policy"
            }
        
        elif policy == CaptchaPolicy.ABORT_TASK:
            logger.info("Captcha policy: abort task", session_id=session_id)
            return {
                "action": "abort",
                "reason": "Captcha detected, aborting task per user policy"
            }
        
        else:  # REQUIRE_HUMAN (default)
            # Create HITL request
            hitl_request = {
                "request_id": f"captcha_{session_id}_{self._detection_count}",
                "reason": "captcha",
                "captcha_type": detection.captcha_type.value if detection.captcha_type else "unknown",
                "context": {
                    "screenshot_ref": detection.screenshot_ref,
                    "element_info": detection.element_info,
                    "page_url": context.get("page_url"),
                    "instruction": self._get_instruction(detection.captcha_type)
                },
                "timeout_seconds": 300  # 5 minutes
            }
            
            # Emit event for UI
            await EventEmitter.emit(
                EventType.HUMAN_ACTION_RECEIVED,
                {
                    "type": "captcha_request",
                    "session_id": session_id,
                    **hitl_request
                }
            )
            
            logger.info(
                "Captcha HITL request created",
                session_id=session_id,
                captcha_type=detection.captcha_type
            )
            
            return {
                "action": "require_human",
                "hitl_request": hitl_request,
                "reason": f"Captcha detected ({detection.captcha_type}), human intervention required"
            }
    
    def _get_instruction(self, captcha_type: CaptchaType | None) -> str:
        """Get human-readable instruction for captcha type."""
        instructions = {
            CaptchaType.RECAPTCHA_V2: "لطفاً چک‌باکس 'من ربات نیستم' را کلیک کنید و چالش را حل کنید.",
            CaptchaType.HCAPTCHA: "لطفاً چالش hCaptcha را حل کنید.",
            CaptchaType.IMAGE_CAPTCHA: "لطفاً تصاویر صحیح را انتخاب کنید.",
            CaptchaType.TEXT_CAPTCHA: "لطفاً متن نمایش داده شده را تایپ کنید.",
            CaptchaType.SLIDER_CAPTCHA: "لطفاً اسلایدر را به سمت راست بکشید.",
        }
        return instructions.get(
            captcha_type,
            "لطفاً چالش امنیتی نمایش داده شده را حل کنید."
        )


# Singleton
_captcha_handler: CaptchaHandler | None = None


def get_captcha_handler() -> CaptchaHandler:
    """Get captcha handler singleton."""
    global _captcha_handler
    if _captcha_handler is None:
        _captcha_handler = CaptchaHandler()
    return _captcha_handler
```
```

---

## گام ۴: Rate Limiter

### توضیح
محدودیت نرخ درخواست برای جلوگیری از abuse و bot detection.

### کارها
1. RateLimiter class
2. Redis-backed distributed limiting
3. Per-user and per-action limits
4. Sliding window implementation

### پرامپت Codex

```
Create Rate Limiter for ARIA Safety in src/aria/core/safety/rate_limiter.py:

Reference: limits library documentation

```python
"""
Rate Limiter for ARIA Safety.

Prevents:
- Too many applications in short time (bot detection)
- API abuse
- Runaway automation

Uses sliding window algorithm with Redis backend.
"""

import asyncio
from datetime import datetime, timedelta
from typing import NamedTuple

from aria.adapters.redis import get_state_store
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class RateLimitResult(NamedTuple):
    """Result of rate limit check."""
    allowed: bool
    limit: int
    remaining: int
    reset_at: datetime
    retry_after: float | None  # seconds until can retry


class RateLimitConfig:
    """Configuration for a rate limit."""
    
    def __init__(
        self,
        limit: int,
        window_seconds: int,
        name: str = "default"
    ):
        self.limit = limit
        self.window_seconds = window_seconds
        self.name = name
    
    @classmethod
    def from_string(cls, spec: str, name: str = "default") -> "RateLimitConfig":
        """
        Parse rate limit from string like "100/minute" or "10/hour".
        
        Supported units: second, minute, hour, day
        """
        parts = spec.lower().split("/")
        if len(parts) != 2:
            raise ValueError(f"Invalid rate limit spec: {spec}")
        
        limit = int(parts[0])
        unit = parts[1].strip()
        
        unit_seconds = {
            "second": 1,
            "seconds": 1,
            "minute": 60,
            "minutes": 60,
            "hour": 3600,
            "hours": 3600,
            "day": 86400,
            "days": 86400,
        }
        
        if unit not in unit_seconds:
            raise ValueError(f"Unknown time unit: {unit}")
        
        return cls(limit=limit, window_seconds=unit_seconds[unit], name=name)


class RateLimiter:
    """
    Distributed rate limiter using Redis.
    
    Uses sliding window algorithm for smooth limiting.
    """
    
    # Default limits
    DEFAULT_LIMITS = {
        "default": RateLimitConfig.from_string("100/minute", "default"),
        "submit": RateLimitConfig.from_string("10/hour", "submit"),
        "apply": RateLimitConfig.from_string("50/day", "apply"),
        "api_call": RateLimitConfig.from_string("1000/hour", "api_call"),
        "login": RateLimitConfig.from_string("5/minute", "login"),
    }
    
    def __init__(self):
        self._custom_limits: dict[str, RateLimitConfig] = {}
    
    def configure(self, action: str, limit_spec: str) -> None:
        """Configure custom limit for an action."""
        self._custom_limits[action] = RateLimitConfig.from_string(limit_spec, action)
    
    async def check(
        self,
        user_id: str,
        action: str = "default"
    ) -> RateLimitResult:
        """
        Check if action is allowed under rate limit.
        
        Does NOT consume the limit - use `consume` for that.
        """
        config = self._get_config(action)
        key = self._make_key(user_id, action)
        
        store = await get_state_store()
        
        # Get current count in window
        count = await self._get_count(store, key, config.window_seconds)
        
        remaining = max(0, config.limit - count)
        reset_at = datetime.utcnow() + timedelta(seconds=config.window_seconds)
        
        if count >= config.limit:
            # Calculate retry after
            oldest_entry = await self._get_oldest_entry(store, key)
            if oldest_entry:
                retry_after = (oldest_entry + timedelta(seconds=config.window_seconds) - datetime.utcnow()).total_seconds()
                retry_after = max(0, retry_after)
            else:
                retry_after = float(config.window_seconds)
            
            logger.warning(
                "Rate limit exceeded",
                user_id=user_id,
                action=action,
                limit=config.limit,
                window=config.window_seconds
            )
            
            return RateLimitResult(
                allowed=False,
                limit=config.limit,
                remaining=0,
                reset_at=reset_at,
                retry_after=retry_after
            )
        
        return RateLimitResult(
            allowed=True,
            limit=config.limit,
            remaining=remaining,
            reset_at=reset_at,
            retry_after=None
        )
    
    async def consume(
        self,
        user_id: str,
        action: str = "default",
        cost: int = 1
    ) -> RateLimitResult:
        """
        Consume rate limit quota.
        
        Returns result indicating if action was allowed.
        """
        # First check
        result = await self.check(user_id, action)
        
        if not result.allowed:
            return result
        
        config = self._get_config(action)
        key = self._make_key(user_id, action)
        
        store = await get_state_store()
        
        # Add entry with timestamp
        timestamp = datetime.utcnow().timestamp()
        await store.cache_set(
            f"{key}:{timestamp}",
            "1",
            ttl=config.window_seconds
        )
        
        # Re-check after consuming
        return await self.check(user_id, action)
    
    async def reset(self, user_id: str, action: str = "default") -> None:
        """Reset rate limit for user/action (admin function)."""
        key = self._make_key(user_id, action)
        store = await get_state_store()
        # Would need pattern delete - simplified here
        logger.info("Rate limit reset", user_id=user_id, action=action)
    
    def _get_config(self, action: str) -> RateLimitConfig:
        """Get rate limit config for action."""
        if action in self._custom_limits:
            return self._custom_limits[action]
        return self.DEFAULT_LIMITS.get(action, self.DEFAULT_LIMITS["default"])
    
    def _make_key(self, user_id: str, action: str) -> str:
        """Make Redis key for rate limit."""
        return f"ratelimit:{user_id}:{action}"
    
    async def _get_count(
        self,
        store,
        key: str,
        window_seconds: int
    ) -> int:
        """Get count of entries in current window."""
        # Simplified implementation
        # In production, would use Redis sorted sets with timestamps
        count_key = f"{key}:count"
        count = await store.cache_get(count_key)
        return int(count) if count else 0
    
    async def _get_oldest_entry(self, store, key: str) -> datetime | None:
        """Get timestamp of oldest entry in window."""
        # Simplified - would use sorted set in production
        return None


# Singleton
_rate_limiter: RateLimiter | None = None


def get_rate_limiter() -> RateLimiter:
    """Get rate limiter singleton."""
    global _rate_limiter
    if _rate_limiter is None:
        _rate_limiter = RateLimiter()
        
        # Load custom limits from config
        from aria.config import get_settings
        settings = get_settings()
        for action, spec in settings.safety.rate_limits.items():
            _rate_limiter.configure(action, spec)
    
    return _rate_limiter
```
```

---

## گام ۵: PII Handler

### توضیح
مدیریت اطلاعات شخصی حساس (PII) - تشخیص و ماسک کردن در لاگ‌ها.

### کارها
1. PIIHandler class
2. Entity detection
3. Redaction in logs
4. Safe logging wrapper

### پرامپت Codex

```
Create PII Handler for ARIA Safety in src/aria/core/safety/pii_handler.py:

Reference: Microsoft Presidio patterns

```python
"""
PII Handler for ARIA Safety.

Detects and redacts Personally Identifiable Information (PII):
- Email addresses
- Phone numbers
- Credit card numbers
- National IDs
- Passwords in text
- Bank account numbers

Used to:
- Redact PII in logs
- Warn before sending PII in events
- Mask PII in UI display
"""

import re
from enum import Enum
from typing import NamedTuple

from aria.utils.logging import get_logger

logger = get_logger(__name__)


class PIIType(str, Enum):
    """Types of PII we detect."""
    EMAIL = "email"
    PHONE = "phone"
    CREDIT_CARD = "credit_card"
    IBAN = "iban"
    NATIONAL_ID = "national_id"
    SSN = "ssn"
    PASSWORD = "password"
    API_KEY = "api_key"
    IP_ADDRESS = "ip_address"
    PERSIAN_NATIONAL_ID = "persian_national_id"
    PERSIAN_PHONE = "persian_phone"


class PIIMatch(NamedTuple):
    """A detected PII match."""
    pii_type: PIIType
    value: str
    start: int
    end: int
    confidence: float


class PIIHandler:
    """
    Detect and redact PII in text.
    
    Supports both English and Persian PII patterns.
    """
    
    # Regex patterns for PII detection
    PATTERNS = {
        PIIType.EMAIL: r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
        
        PIIType.PHONE: r'\b(?:\+?1[-.\s]?)?\(?[0-9]{3}\)?[-.\s]?[0-9]{3}[-.\s]?[0-9]{4}\b',
        
        PIIType.CREDIT_CARD: r'\b(?:4[0-9]{12}(?:[0-9]{3})?|5[1-5][0-9]{14}|3[47][0-9]{13}|6(?:011|5[0-9]{2})[0-9]{12})\b',
        
        PIIType.IBAN: r'\b[A-Z]{2}[0-9]{2}[A-Z0-9]{4}[0-9]{7}(?:[A-Z0-9]?){0,16}\b',
        
        PIIType.SSN: r'\b[0-9]{3}-[0-9]{2}-[0-9]{4}\b',
        
        PIIType.API_KEY: r'\b(?:sk-|pk_|api[_-]?key[=:]\s*)[A-Za-z0-9_-]{20,}\b',
        
        PIIType.IP_ADDRESS: r'\b(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\b',
        
        # Persian patterns
        PIIType.PERSIAN_NATIONAL_ID: r'\b[0-9]{10}\b',  # 10-digit national ID
        
        PIIType.PERSIAN_PHONE: r'\b(?:0|\+98)?9[0-9]{9}\b',  # Iranian mobile
    }
    
    # Keywords that indicate password fields
    PASSWORD_KEYWORDS = {
        "password", "passwd", "pwd", "secret", "token",
        "رمز", "گذرواژه", "کلمه عبور"
    }
    
    def __init__(self, redact_char: str = "*"):
        self.redact_char = redact_char
        self._compiled_patterns = {
            pii_type: re.compile(pattern, re.IGNORECASE)
            for pii_type, pattern in self.PATTERNS.items()
        }
    
    def detect(self, text: str) -> list[PIIMatch]:
        """
        Detect all PII in text.
        
        Returns list of matches with type, value, and position.
        """
        matches = []
        
        for pii_type, pattern in self._compiled_patterns.items():
            for match in pattern.finditer(text):
                matches.append(PIIMatch(
                    pii_type=pii_type,
                    value=match.group(),
                    start=match.start(),
                    end=match.end(),
                    confidence=0.9 if pii_type != PIIType.PERSIAN_NATIONAL_ID else 0.7
                ))
        
        # Check for password-like content
        matches.extend(self._detect_passwords(text))
        
        return sorted(matches, key=lambda m: m.start)
    
    def _detect_passwords(self, text: str) -> list[PIIMatch]:
        """Detect password fields in text."""
        matches = []
        text_lower = text.lower()
        
        for keyword in self.PASSWORD_KEYWORDS:
            idx = text_lower.find(keyword)
            while idx != -1:
                # Look for value after keyword
                after = text[idx + len(keyword):idx + len(keyword) + 100]
                
                # Pattern: keyword followed by = or : and value
                value_match = re.search(r'[=:]\s*["\']?([^"\'\s,}\]]+)', after)
                if value_match:
                    start = idx + len(keyword) + value_match.start(1)
                    value = value_match.group(1)
                    matches.append(PIIMatch(
                        pii_type=PIIType.PASSWORD,
                        value=value,
                        start=start,
                        end=start + len(value),
                        confidence=0.95
                    ))
                
                idx = text_lower.find(keyword, idx + 1)
        
        return matches
    
    def redact(
        self,
        text: str,
        pii_types: list[PIIType] | None = None
    ) -> str:
        """
        Redact PII from text.
        
        Args:
            text: Text to redact
            pii_types: Specific types to redact (None = all)
        
        Returns:
            Text with PII replaced by redaction characters
        """
        matches = self.detect(text)
        
        if pii_types:
            matches = [m for m in matches if m.pii_type in pii_types]
        
        # Sort by position (reverse) to avoid index shifting
        matches = sorted(matches, key=lambda m: m.start, reverse=True)
        
        result = text
        for match in matches:
            redacted = self._redact_value(match.value, match.pii_type)
            result = result[:match.start] + redacted + result[match.end:]
        
        return result
    
    def _redact_value(self, value: str, pii_type: PIIType) -> str:
        """Redact a single value based on type."""
        if pii_type == PIIType.EMAIL:
            # Show first char and domain
            parts = value.split("@")
            if len(parts) == 2:
                return f"{parts[0][0]}{self.redact_char * 5}@{parts[1]}"
        
        elif pii_type == PIIType.CREDIT_CARD:
            # Show last 4 digits
            return f"{self.redact_char * 12}{value[-4:]}"
        
        elif pii_type == PIIType.PHONE or pii_type == PIIType.PERSIAN_PHONE:
            # Show last 4 digits
            return f"{self.redact_char * (len(value) - 4)}{value[-4:]}"
        
        elif pii_type == PIIType.PASSWORD or pii_type == PIIType.API_KEY:
            # Full redaction
            return f"[REDACTED_{pii_type.value.upper()}]"
        
        # Default: show first and last char
        if len(value) > 2:
            return f"{value[0]}{self.redact_char * (len(value) - 2)}{value[-1]}"
        
        return self.redact_char * len(value)
    
    def mask_dict(
        self,
        data: dict,
        sensitive_keys: list[str] | None = None
    ) -> dict:
        """
        Mask sensitive values in a dictionary.
        
        Args:
            data: Dictionary to mask
            sensitive_keys: Keys to always mask (in addition to detected PII)
        
        Returns:
            Dictionary with masked values
        """
        sensitive_keys = set(sensitive_keys or [])
        sensitive_keys.update({
            "password", "secret", "token", "api_key", "apikey",
            "credit_card", "ssn", "national_id"
        })
        
        def mask_value(key: str, value):
            key_lower = key.lower()
            
            # Check if key is sensitive
            if any(sk in key_lower for sk in sensitive_keys):
                if isinstance(value, str):
                    return f"[REDACTED_{key.upper()}]"
                return "[REDACTED]"
            
            # Check value for PII
            if isinstance(value, str):
                return self.redact(value)
            elif isinstance(value, dict):
                return self.mask_dict(value, list(sensitive_keys))
            elif isinstance(value, list):
                return [mask_value(key, v) for v in value]
            
            return value
        
        return {k: mask_value(k, v) for k, v in data.items()}


# Singleton
_pii_handler: PIIHandler | None = None


def get_pii_handler() -> PIIHandler:
    """Get PII handler singleton."""
    global _pii_handler
    if _pii_handler is None:
        _pii_handler = PIIHandler()
    return _pii_handler


def redact_pii(text: str) -> str:
    """Convenience function to redact PII from text."""
    return get_pii_handler().redact(text)


def mask_sensitive_data(data: dict) -> dict:
    """Convenience function to mask sensitive data in dict."""
    return get_pii_handler().mask_dict(data)
```
```

---

## گام ۶: Safety Gate (یکپارچه‌سازی)

### توضیح
Safety Gate که همه بررسی‌های ایمنی را ترکیب می‌کند و با Brain و Hand یکپارچه می‌شود.

### کارها
1. SafetyGate class
2. Pre-execution checks
3. Post-execution validation
4. Integration with Brain/Hand

### پرامپت Codex

```
Create Safety Gate for ARIA in src/aria/core/safety/safety_gate.py:

This is the main integration point that combines all safety checks.

```python
"""
Safety Gate for ARIA.

Central integration point for all safety checks.
Called before and after capability execution.

Pre-execution checks:
1. Domain policy
2. Risk assessment
3. Rate limiting
4. Captcha detection

Post-execution checks:
1. PII in output
2. Unexpected navigation
3. Error patterns
"""

from typing import Any, NamedTuple
from enum import Enum

from aria.core.safety.domain_policy import get_domain_policy, DomainCheckResult, DomainAction
from aria.core.safety.risk_detector import get_risk_detector, RiskAssessment, RiskLevel, RiskAction
from aria.core.safety.rate_limiter import get_rate_limiter, RateLimitResult
from aria.core.safety.captcha_handler import get_captcha_handler, CaptchaDetection
from aria.core.safety.pii_handler import get_pii_handler
from aria.utils.logging import get_logger
from aria.utils.events import EventEmitter, EventType

logger = get_logger(__name__)


class SafetyDecision(str, Enum):
    """Final safety decision."""
    ALLOW = "allow"
    REQUIRE_HUMAN = "require_human"
    BLOCK = "block"
    RATE_LIMITED = "rate_limited"


class SafetyCheckResult(NamedTuple):
    """Result of complete safety check."""
    decision: SafetyDecision
    reason: str
    domain_check: DomainCheckResult | None
    risk_assessment: RiskAssessment | None
    rate_limit: RateLimitResult | None
    captcha_detection: CaptchaDetection | None
    hitl_request: dict | None


class SafetyGate:
    """
    Central safety gate for ARIA.
    
    All capability executions pass through this gate.
    """
    
    def __init__(self):
        self.domain_policy = get_domain_policy()
        self.risk_detector = get_risk_detector()
        self.rate_limiter = get_rate_limiter()
        self.captcha_handler = get_captcha_handler()
        self.pii_handler = get_pii_handler()
        
        self._enabled = True
    
    async def pre_check(
        self,
        capability: str,
        parameters: dict[str, Any],
        context: dict[str, Any]
    ) -> SafetyCheckResult:
        """
        Perform all pre-execution safety checks.
        
        Args:
            capability: The capability to execute
            parameters: Capability parameters
            context: Execution context (session_id, user_id, domain, url, etc.)
        
        Returns:
            SafetyCheckResult with decision and details
        """
        if not self._enabled:
            return SafetyCheckResult(
                decision=SafetyDecision.ALLOW,
                reason="Safety checks disabled",
                domain_check=None,
                risk_assessment=None,
                rate_limit=None,
                captcha_detection=None,
                hitl_request=None
            )
        
        user_id = context.get("user_id", "unknown")
        session_id = context.get("session_id", "unknown")
        url = context.get("url") or parameters.get("url")
        domain_context = context.get("domain", "job_apply")
        
        # 1. Domain Policy Check
        domain_check = None
        if url:
            domain_check = self.domain_policy.check(url, domain_context)
            
            if not domain_check.allowed:
                logger.warning(
                    "Domain blocked by policy",
                    url=url,
                    reason=domain_check.reason
                )
                return SafetyCheckResult(
                    decision=SafetyDecision.BLOCK,
                    reason=domain_check.reason,
                    domain_check=domain_check,
                    risk_assessment=None,
                    rate_limit=None,
                    captcha_detection=None,
                    hitl_request=None
                )
            
            # Read-only check
            if domain_check.action == DomainAction.READ_ONLY:
                if capability not in ["web.extract", "web.screenshot", "web.get_text"]:
                    return SafetyCheckResult(
                        decision=SafetyDecision.BLOCK,
                        reason=f"Domain is read-only, capability '{capability}' not allowed",
                        domain_check=domain_check,
                        risk_assessment=None,
                        rate_limit=None,
                        captcha_detection=None,
                        hitl_request=None
                    )
        
        # 2. Risk Assessment
        risk_assessment = self.risk_detector.assess(
            capability,
            {
                "parameters": parameters,
                "url": url,
                "user_preferences": context.get("user_preferences", {}),
                "has_observation": context.get("has_observation", False),
            }
        )
        
        # 3. Rate Limiting
        rate_action = self._get_rate_action(capability)
        rate_limit = await self.rate_limiter.check(user_id, rate_action)
        
        if not rate_limit.allowed:
            logger.warning(
                "Rate limit exceeded",
                user_id=user_id,
                action=rate_action
            )
            return SafetyCheckResult(
                decision=SafetyDecision.RATE_LIMITED,
                reason=f"Rate limit exceeded. Retry after {rate_limit.retry_after:.0f} seconds.",
                domain_check=domain_check,
                risk_assessment=risk_assessment,
                rate_limit=rate_limit,
                captcha_detection=None,
                hitl_request=None
            )
        
        # 4. Captcha Check (from context/observation)
        captcha_detection = None
        if context.get("page_source") or context.get("elements"):
            captcha_detection = await self.captcha_handler.detect_captcha(
                page_source=context.get("page_source"),
                elements=context.get("elements"),
                screenshot_ref=context.get("screenshot_ref")
            )
            
            if captcha_detection.detected:
                captcha_result = await self.captcha_handler.handle_captcha(
                    captcha_detection,
                    session_id,
                    context
                )
                
                if captcha_result.get("action") == "require_human":
                    return SafetyCheckResult(
                        decision=SafetyDecision.REQUIRE_HUMAN,
                        reason=captcha_result.get("reason"),
                        domain_check=domain_check,
                        risk_assessment=risk_assessment,
                        rate_limit=rate_limit,
                        captcha_detection=captcha_detection,
                        hitl_request=captcha_result.get("hitl_request")
                    )
        
        # 5. Final Decision Based on Risk
        if risk_assessment.action == RiskAction.BLOCK:
            return SafetyCheckResult(
                decision=SafetyDecision.BLOCK,
                reason=risk_assessment.reason,
                domain_check=domain_check,
                risk_assessment=risk_assessment,
                rate_limit=rate_limit,
                captcha_detection=captcha_detection,
                hitl_request=None
            )
        
        if risk_assessment.action == RiskAction.REQUIRE_HUMAN:
            hitl_request = {
                "request_id": f"risk_{session_id}_{capability}",
                "reason": "high_risk_action",
                "context": {
                    "capability": capability,
                    "parameters": self.pii_handler.mask_dict(parameters),
                    "risk_level": risk_assessment.level.value,
                    "risk_factors": risk_assessment.factors,
                },
                "timeout_seconds": 300
            }
            
            return SafetyCheckResult(
                decision=SafetyDecision.REQUIRE_HUMAN,
                reason=risk_assessment.reason,
                domain_check=domain_check,
                risk_assessment=risk_assessment,
                rate_limit=rate_limit,
                captcha_detection=captcha_detection,
                hitl_request=hitl_request
            )
        
        # Consume rate limit on allow
        await self.rate_limiter.consume(user_id, rate_action)
        
        return SafetyCheckResult(
            decision=SafetyDecision.ALLOW,
            reason="All safety checks passed",
            domain_check=domain_check,
            risk_assessment=risk_assessment,
            rate_limit=rate_limit,
            captcha_detection=captcha_detection,
            hitl_request=None
        )
    
    async def post_check(
        self,
        capability: str,
        result: dict[str, Any],
        context: dict[str, Any]
    ) -> dict:
        """
        Perform post-execution safety checks.
        
        Checks for:
        - PII in output
        - Unexpected navigation
        - Error patterns indicating blocked
        """
        warnings = []
        
        # Check for PII in result
        if isinstance(result, dict):
            result_str = str(result)
            pii_matches = self.pii_handler.detect(result_str)
            
            if pii_matches:
                warnings.append({
                    "type": "pii_detected",
                    "count": len(pii_matches),
                    "types": list(set(m.pii_type.value for m in pii_matches))
                })
        
        # Check for unexpected navigation
        new_url = result.get("url") or result.get("current_url")
        expected_url = context.get("expected_url")
        
        if new_url and expected_url:
            if not new_url.startswith(expected_url.split("?")[0]):
                # Check if new URL is allowed
                domain_check = self.domain_policy.check(new_url, context.get("domain", "job_apply"))
                if not domain_check.allowed:
                    warnings.append({
                        "type": "unexpected_navigation_blocked",
                        "url": new_url,
                        "reason": domain_check.reason
                    })
        
        if warnings:
            logger.warning(
                "Post-check warnings",
                capability=capability,
                warnings=warnings
            )
        
        return {"warnings": warnings}
    
    def _get_rate_action(self, capability: str) -> str:
        """Map capability to rate limit action."""
        if "submit" in capability.lower():
            return "submit"
        elif "apply" in capability.lower():
            return "apply"
        elif "login" in capability.lower():
            return "login"
        return "default"
    
    def disable(self) -> None:
        """Disable safety checks (for testing only)."""
        logger.warning("Safety checks DISABLED")
        self._enabled = False
    
    def enable(self) -> None:
        """Enable safety checks."""
        logger.info("Safety checks enabled")
        self._enabled = True


# Singleton
_safety_gate: SafetyGate | None = None


def get_safety_gate() -> SafetyGate:
    """Get safety gate singleton."""
    global _safety_gate
    if _safety_gate is None:
        _safety_gate = SafetyGate()
    return _safety_gate
```

Also update:
1. src/aria/core/hand/hand.py - Add safety gate check before execute
2. src/aria/core/brain/nodes/executor.py - Add safety gate check
3. src/aria/core/brain/nodes/planner.py - Add domain policy check for URLs in plan
```

---

## گام ۷: یکپارچه‌سازی با Brain و Hand

### توضیح
اضافه کردن safety checks به Brain و Hand موجود.

### کارها
1. Update Hand.execute()
2. Update ExecutorNode
3. Update PlannerNode

### پرامپت Codex

```
Integrate Safety Gate with existing Brain and Hand components:

1. Update src/aria/core/hand/hand.py:

Add safety check before executing any capability:

```python
# At the top, add import
from aria.core.safety import get_safety_gate, SafetyDecision

# In Hand.execute() method, add at the beginning:
async def execute(
    self,
    capability: str,
    parameters: dict,
    context: dict
) -> CapabilityResult:
    """Execute capability with safety checks."""
    
    # Safety Gate Pre-check
    safety_gate = get_safety_gate()
    safety_result = await safety_gate.pre_check(capability, parameters, context)
    
    if safety_result.decision == SafetyDecision.BLOCK:
        logger.warning(
            "Capability blocked by safety",
            capability=capability,
            reason=safety_result.reason
        )
        return CapabilityResult(
            success=False,
            error=f"Blocked: {safety_result.reason}",
            data={"safety_decision": safety_result.decision.value}
        )
    
    if safety_result.decision == SafetyDecision.RATE_LIMITED:
        return CapabilityResult(
            success=False,
            error=f"Rate limited: {safety_result.reason}",
            data={
                "safety_decision": safety_result.decision.value,
                "retry_after": safety_result.rate_limit.retry_after
            }
        )
    
    if safety_result.decision == SafetyDecision.REQUIRE_HUMAN:
        # This will be handled by Brain's HITL node
        return CapabilityResult(
            success=False,
            error="Human confirmation required",
            data={
                "safety_decision": safety_result.decision.value,
                "hitl_request": safety_result.hitl_request
            }
        )
    
    # Proceed with execution...
    # (rest of existing execute code)
    
    # After execution, run post-check
    post_result = await safety_gate.post_check(capability, result.data or {}, context)
    if post_result.get("warnings"):
        result.metadata["safety_warnings"] = post_result["warnings"]
    
    return result
```

2. Update src/aria/core/brain/nodes/executor.py:

Handle safety-related results:

```python
# Add handling for safety decisions in ExecutorNode.__call__():

result = await hand.execute(...)

# Check for safety-related failures
if not result.success:
    safety_decision = result.data.get("safety_decision")
    
    if safety_decision == "require_human":
        # Transition to HITL
        return {
            "task_status": TaskStatus.WAITING_HUMAN,
            "hitl_request": HITLRequest(
                request_id=result.data.get("hitl_request", {}).get("request_id", str(uuid4())),
                reason=result.data.get("hitl_request", {}).get("reason", "safety"),
                context=result.data.get("hitl_request", {}).get("context", {}),
            ),
            "last_result": result.data,
        }
    
    if safety_decision == "block":
        step.status = StepStatus.FAILED
        step.error = result.error
        # Don't retry blocked actions
        return {
            "plan": plan,
            "task_status": TaskStatus.FAILED,
            "error": result.error,
        }
    
    if safety_decision == "rate_limited":
        # Could implement wait-and-retry
        step.error = result.error
        return {
            "plan": plan,
            "error": result.error,
            "retry_after": result.data.get("retry_after"),
        }
```

3. Update src/aria/core/safety/__init__.py:

```python
"""
ARIA Safety Module.

Provides defense-in-depth safety for the ARIA agent:
- Domain Policy: URL access control
- Risk Detector: Action risk assessment
- Captcha Handler: Human-required challenges
- Rate Limiter: Abuse prevention
- PII Handler: Sensitive data protection
- Safety Gate: Central integration point
"""

from aria.core.safety.domain_policy import (
    DomainPolicy,
    DomainAction,
    DomainCheckResult,
    get_domain_policy,
)
from aria.core.safety.risk_detector import (
    RiskDetector,
    RiskLevel,
    RiskAction,
    RiskAssessment,
    get_risk_detector,
)
from aria.core.safety.captcha_handler import (
    CaptchaHandler,
    CaptchaType,
    CaptchaPolicy,
    get_captcha_handler,
)
from aria.core.safety.rate_limiter import (
    RateLimiter,
    RateLimitConfig,
    RateLimitResult,
    get_rate_limiter,
)
from aria.core.safety.pii_handler import (
    PIIHandler,
    PIIType,
    get_pii_handler,
    redact_pii,
    mask_sensitive_data,
)
from aria.core.safety.safety_gate import (
    SafetyGate,
    SafetyDecision,
    SafetyCheckResult,
    get_safety_gate,
)

__all__ = [
    # Domain Policy
    "DomainPolicy",
    "DomainAction",
    "DomainCheckResult",
    "get_domain_policy",
    # Risk Detector
    "RiskDetector",
    "RiskLevel",
    "RiskAction",
    "RiskAssessment",
    "get_risk_detector",
    # Captcha Handler
    "CaptchaHandler",
    "CaptchaType",
    "CaptchaPolicy",
    "get_captcha_handler",
    # Rate Limiter
    "RateLimiter",
    "RateLimitConfig",
    "RateLimitResult",
    "get_rate_limiter",
    # PII Handler
    "PIIHandler",
    "PIIType",
    "get_pii_handler",
    "redact_pii",
    "mask_sensitive_data",
    # Safety Gate
    "SafetyGate",
    "SafetyDecision",
    "SafetyCheckResult",
    "get_safety_gate",
]
```
```

---

## ✅ چک‌لیست تکمیل فاز ۱۰

- [ ] دایرکتوری `src/aria/core/safety/` ایجاد شده
- [ ] DomainPolicy با allowlist/denylist کار می‌کند
- [ ] RiskDetector سطح ریسک را درست تشخیص می‌دهد
- [ ] CaptchaHandler به HITL متصل است
- [ ] RateLimiter با Redis کار می‌کند
- [ ] PIIHandler در لاگ‌ها ماسک می‌کند
- [ ] SafetyGate با Brain و Hand یکپارچه شده
- [ ] فایل‌های config ایجاد شده (safety.yaml, domains/)
- [ ] تست‌های unit پاس می‌شوند
- [ ] تست‌های integration با Brain/Hand پاس می‌شوند

---

## 📎 خروجی‌های فاز

```
src/aria/core/safety/
├── __init__.py
├── domain_policy.py
├── risk_detector.py
├── captcha_handler.py
├── rate_limiter.py
├── pii_handler.py
└── safety_gate.py

config/
├── safety.yaml
└── domains/
    ├── allowlist.yaml
    └── denylist.yaml

tests/
├── unit/
│   ├── test_domain_policy.py
│   ├── test_risk_detector.py
│   ├── test_captcha_handler.py
│   ├── test_rate_limiter.py
│   ├── test_pii_handler.py
│   └── test_safety_gate.py
└── integration/
    └── test_safety_integration.py
```

---

## 📊 Metrics برای ارزیابی موفقیت

- **Block Rate:** چند درصد از درخواست‌ها block می‌شوند (هدف: <5% برای کاربران عادی)
- **False Positive Rate:** چند block اشتباه داریم (هدف: <1%)
- **HITL Trigger Rate:** چند بار به HITL نیاز پیدا می‌کنیم (هدف: <10%)
- **PII Detection Rate:** چند PII را شناسایی می‌کنیم در تست‌ها (هدف: >95%)

---

## 🔧 تغییرات Dynamic Domain Approval & Automation Mode (2026-02-10)

### Dynamic Domain Approval از Goal
- **Safety Gate:** `_is_user_approved_domain()` - تشخیص دامنه‌های approved از goal
- **روش:** Extract `approved_domains` از context metadata، normalize host، match با current URL
- **استفاده:** در `pre_check()` - اگر domain blocked باشد ولی user-approved باشد → allow

### Automation Mode Auto-Approval
- **قابلیت:** `_can_auto_confirm()` - تشخیص auto-approval در automation mode
- **منطق:** Check `user_preferences.auto_approve` و `automation_mode` flag
- **استفاده:** Auto-approve high-risk actions در automation scenarios

### Context-Aware Domain Policy
- **تغییرات:** `pre_check()` حالا `approved_domains` از context می‌گیرد
- **رفتار:** اگر domain blocked باشد ولی user-approved باشد → log و allow
- **Automation:** اگر `REQUIRE_HUMAN` باشد ولی automation mode → auto-approve

### Executor Integration
- **Executor:** Extract `approved_domains` از goal با `extract_domains()`
- **Pass:** به context metadata
- **Handle:** `safety_block` در automation mode → retry با backoff + screenshot

### Trust Gate Integration
- **Trust Gate:** Check `user_preferences.auto_approve` و `automation_mode`
- **رفتار:** اگر true باشد → auto-approve HITL requirements

---

## ➡️ فاز بعدی

[Phase 11: Vendor Integrations](phase-11-vendor-integrations.md)

---

## Reality Findings (Phase 1 Sync - 2026-02-21)

- Hard safety برای HITL terminal transitions فقط policy-level نیست؛ در state layer هم stale owner با fencing رد می‌شود.
- lock release/renew اکنون token-safe است؛ owner-string به‌تنهایی authority کامل ندارد.
- recovery sweep bounded اضافه شده تا ghost/pending drift در indexها کنترل شود.

## What changed in Phase 1

- مسیر lock/lease + fencing:
  - `src/aria/adapters/redis/state_store.py` (`acquire_lock_lease`, `renew_lock_lease`, `release_lock_lease`)
  - `src/aria/adapters/redis/types.py` (`LockLeaseResult`, `TransitionOutcome`)
- مسیر HITL atomic:
  - `src/aria/adapters/redis/state_store.py` (`hitl_expire_if_pending`, `hitl_respond_if_waiting`, `apply_transition_cas`)
  - `src/aria/core/brain/nodes/hitl.py` (ارسال `transition_id` به مسیر atomic)
  - `src/aria/hitl/timeout_worker.py` (leader fencing wiring)

## New Risks / Mitigations

- ریسک: misuse پارامترهای transition_id/fencing_token توسط callerهای جدید.
  - Mitigation: defaults deterministic + skip reasonهای صریح (`stale_fencing`, `transition_duplicate`) + unit/integration coverage.
- ریسک: ناسازگاری با call-siteهای legacy.
  - Mitigation: امضای قبلی متدهای lock حفظ شده و fallback behavior شکسته نشده است.

---

## Reality Findings (Phase 2 Reliability)
- مسیر worker Kafka اکنون reliability semantics کامل برای run/step/action دارد: src/aria/adapters/kafka/consumer.py.
- idempotency توزیع‌شده با stateهای IN_PROGRESS/COMPLETE/EXPIRED در src/aria/core/reliability/idempotency.py اعمال شده و duplicate delivery را no-op می‌کند.
- retry policy bounded و jittered از config/retry_policy.yml توسط src/aria/core/reliability/retry_policy.py enforce می‌شود.

## What changed in Phase 2
- افزودن هسته reliability: src/aria/core/reliability/{idempotency.py,retry_policy.py,circuit_bulkhead.py,backpressure.py,dlq_router.py}.
- افزودن کانفیگ‌ها: config/retry_policy.yml, config/rate_limits.yml.
- مسیر DLQ/replay: scripts/replay_cli.py + ساختار DLQ enriched در uild_dlq_event.

## Evidence
- 	ests/integration/test_slice_brain_kafka_worker_redis_idempotent.py (جلوگیری از side-effect تکراری)
- 	ests/integration/test_slice_dlq_replay_no_double_effect.py (DLQ + replay بدون duplicate effect)
- 	ests/integration/test_slice_backpressure_pause_resume.py (pause/resume under saturation)

## Reality Findings — Phase 2.5 Reliability Add-On (1404-12-02 15:42:57 +03:30)
- برای actionهای irreversible در مرز Hand، idempotency propagation اجباری شد و duplicate اثرگذار block/short-circuit می‌شود.
- اثرات با planned/observed effect_fingerprint ثبت می‌شوند تا replay و audit بدون ابهام باشد.

## What Changed in Phase 2.5
- مسیرهای کد: src/aria/core/reliability/effect_ledger.py, src/aria/core/hand/executor.py
- گیت ایمنی: scripts/ci/check_phase2_5_reliability_gates.py

## Risks / Recommendations
- هر capability جدید با side-effect باید در safety class درست ثبت شود.
- bypass هرگونه idempotency key در مسیر irreversible باید CI را fail کند.

## Reality Findings — Phase 2.5 A+ Polish (1404-12-02 16:26:58 +03:30)
- fingerprint DLQ با payload digest نرمال‌شده تقویت شد تا grouping با cardinality بالا خراب نشود.
- مسیر کد: src/aria/core/reliability/dlq_router.py.
- تست شواهد: 	ests/unit/core/reliability/test_dlq_router.py.

## Reality Findings - Phase 3 Safety Enforcement
- Connector policy `Stub-first + Real Opt-in` enforce شد (`ARIA_TJ_REAL_CONNECTOR=1` برای real path).
- redaction fail-closed برای outbound teacher/judge request اضافه شد.
- مسیرها: `src/aria/core/teacher_judge/pipeline.py`, `src/aria/core/teacher_judge/adapters.py`, `contracts/teacher_judge/redaction_rules.yml`.

## What Changed in Phase 3
- اگر redaction validation fail شود، pipeline به مسیر safe fallback (`ask_user_redaction_validation_failed`) می‌رود.
- Connector idempotency cache برای جلوگیری از emission تکراری اضافه شد.

## New Risks / Mitigations
- ریسک: وابستگی connector واقعی به SLA بیرونی.
- کاهش ریسک: default stub + fallback reject در خطا/timeout (`verdict_safe`).

## Reality Findings (Phase 4)
- دیوار امنیت/ایمنی در دو نقطه enforce شد: Input Firewall و Output/Action Firewall.
- redaction از حالت best-effort به fail-closed در مرز Kafka/logging ارتقا یافت.

## What Changed in Phase 4
- مسیرهای کد: `src/aria/core/policy_wall/**`, `src/aria/core/security/redaction.py`, `src/aria/adapters/kafka/event_bus.py`, `src/aria/utils/logging.py`, `src/aria/core/teacher_judge/redaction.py`.
- قراردادها: `contracts/policy_wall/rules.yml`, `contracts/policy_wall/allowlists.yml`.

## Risks / Mitigations
- ریسک: over-redaction برای debug.
- کنترل: نگه‌داشت evidence ساختاریافته غیرحساس + reason_codeهای کم‌کاردینال.

## Reality Findings (Phase 5)
- دیوار ایمنی execution برای tooling خارجی کامل‌تر شد: policy wall + sandbox + trust score + evidence contract همزمان enforce می‌شوند.
- sandbox violationها به‌صورت fail-closed block می‌شوند و مسیر execution unsafe جلو نمی‌رود.
- حتی روی failure/block هم evidence pack تولید می‌شود تا audit trail کامل بماند.

## What changed in Phase 5
- مسیرهای کد:
  - `src/aria/core/hand/sandbox.py`
  - `src/aria/core/hand/evidence_pack.py`
  - `src/aria/core/hand/adapter_contract.py`
  - `src/aria/core/hand/trust_score.py`
  - `src/aria/core/hand/executor.py`
  - `src/aria/config/tooling_execution.py`
  - `config/tooling_execution.yaml`
- قراردادهای امنیتی:
  - `contracts/security/redteam_corpus.yml`
  - `contracts/security/semgrep-rules.yml`
  - `contracts/security/nist_ai_rmf_mapping.yml`
  - `contracts/execution_evidence/v1/schema.json`

## Risks / Mitigations (Phase 5)
- ریسک: تنظیمات sandbox ناسازگار با محیط runtime.
  - کنترل: fail-closed + gate script + runbook deployment برای seccomp/apparmor.
- ریسک: score پایین ابزارهای ناشناخته باعث توقف زیاد flow.
  - کنترل: trust registry persisted + judge/confirmation policy + audit cadence.

## Test Evidence (Phase 5)
- `tests/integration/test_phase5_sandbox_block_and_evidence.py`
- `tests/integration/test_phase5_high_risk_confirmation_gate.py`
- `tests/e2e/test_phase5_unsafe_action_blocked.py`
- `tests/e2e/test_phase5_ci_gate_simulation.py`

## Reality Findings (Phase 6)
- «No auto-apply in production» به‌عنوان hard gate enforce شد.
- canary ورود مستقیم ندارد و باید از judge/eval/signing/sandbox عبور کند.

## What changed in Phase 6
- `src/aria/core/learning_artifacts/governance.py`
- `src/aria/core/learning_artifacts/promotion.py`
- `config/learning_artifacts.yaml`
- `scripts/ci/check_learning_auto_apply_defaults.py`

## Risks / Mitigations
- ریسک: misconfig production باعث auto-apply ناخواسته.
  - کنترل: CI gate `check_learning_auto_apply_defaults.py` + strict signing gate.

## Evidence
- `scripts/ci/check_phase6_learning_gates.py` (strict بدون env => fail expected، strict با env => pass)

## Reality Findings (Phase 6.1)
- production hardening gates برای یادگیری fail-closed و چندلایه enforce می‌شوند: allowlist runner، strict signing، sandbox probe، break-glass audit trail، rollout attribution completeness.

## What changed in Phase 6.1
- گیت‌ها:
  - `scripts/ci/check_phase6_1_learning_prod_hardening.py`
  - `scripts/ci/check_phase6_learning_gates.py`
- runbookها:
  - `Docs/learning-signing-rotation-break-glass.md`
  - `Docs/learning-sandbox-enforcement-probe.md`

## Risks / Mitigations (Phase 6.1)
- ریسک: فعال‌سازی break-glass بدون trail کافی.
  - کنترل: هم audit log و هم evidence manifest اجباری شد.

## Evidence (Phase 6.1)
- `tests/integration/test_phase6_1_signing_break_glass_audit.py`
- `tests/integration/test_phase6_1_canary_blocked_on_probe_failure.py`
- gate output: `check_phase6_1_learning_prod_hardening.py` -> `pass=true`

## به‌روزرسانی هم‌راستا با Phase 9 (Safety Degraded Modes)
### Reality Findings
- kill-switchهای ایمنی برای Quarantine New Runs، Disable Hand، Disable Teacher/Judge، Disable Learning Apply و Force Safe Confirm اضافه شد.

### What changed in Phase 9
- `src/aria/api/routes/tasks.py`
- `src/aria/core/hand/executor.py`
- `src/aria/core/teacher_judge/pipeline.py`
- `src/aria/core/learning_artifacts/promotion.py`
- `scripts/drills/run_kill_switch_drill.py`

### Risks / Mitigations
- Risk: فعال‌سازی اشتباه kill-switch در production.
- Mitigation: inventory مستند + drill اتوماتیک + readiness gate.

### Code/Test References
- `Docs/ops/kill_switches.md`
- `Docs/ops/kill_switch_drills.md`
- `scripts/ci/check_phase9_kill_switch_readiness.py`

### Recommendations
- drill kill-switch را در release rehearsal هفتگی نگه دارید تا drift بین flag semantics و runtime behavior سریع کشف شود.
- برای `force_safe_mode_confirm` یک alert با severity بالا تعریف کنید تا activation ناخواسته در production قابل مشاهده باشد.

## به‌روزرسانی هم‌راستا با Phase 10 (Containment Extensions)
### Reality Findings
- kill-switchهای جدید برای containment اضافه شد:
  - `PHASE10_KILL_SWITCH_DISABLE_RETRY_ESCALATION`
  - `PHASE10_KILL_SWITCH_DISABLE_ORDERED_RETRY`
  - `PHASE10_KILL_SWITCH_DISABLE_REMOTE_RUNNER`
- enforcement در runtime مسیرهای واقعی اعمال شد (retry routing, ordered retry toggle, remote runner delegation).

### What changed in Phase 10
- `src/aria/core/config/feature_flags.py`
- `src/aria/core/reliability/retry_stream.py`
- `src/aria/adapters/kafka/consumer.py`
- `src/aria/core/hand/remote_runner.py`
- `feature_flags/phase10_flags.yml`
- `scripts/drills/run_phase10_incident_drills.py`

### Risks / Mitigations
- Risk: فعال‌سازی همزمان چند kill-switch می‌تواند رفتار degraded پیچیده ایجاد کند.
- Mitigation: drill summary استاندارد (`D8_drills_summary.json`) + runbook incident برای ترتیب اجرای containment.

### Recommendations
- policy precedence بین kill-switchها (retry vs quarantine vs hand-disable) در یک جدول تصمیم operational ثبت شود.

### Code/Test References
- `tests/unit/core/reliability/test_phase10_retry_kill_switch.py`
- `tests/unit/core/hand/test_phase10_remote_runner_kill_switch.py`
- `evidence/phase10/D8_drills_summary.json`
