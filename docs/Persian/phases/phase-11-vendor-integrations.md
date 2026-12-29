---
title: "Phase 11: Vendor Integrations — یکپارچه‌سازی پروژه‌های Vendor"
version: v1
date: "2026-02-04"
status: pending
priority: high
---

# فاز ۱۱: Vendor Integrations (یکپارچه‌سازی Vendor)

## 🎯 هدف فاز

یکپارچه‌سازی واقعی پروژه‌های vendor که هم‌اکنون **کلون شده‌اند اما استفاده نمی‌شوند**:
- **AIHawk** → یکپارچه با `job_apply/service.py`
- **Skyvern** → یکپارچه با `browser/form_filler.py`
- **OpenAdapt** → یکپارچه با `learning/skill_extractor.py`
- **browser-use** → یکپارچه با `browser/adapter.py`

> ⚠️ **وضعیت فعلی:** همه این پروژه‌ها کلون شده‌اند و `aria_extensions` دارند، اما **هیچ کدام در کد اصلی استفاده نمی‌شوند**.

## 📋 پیش‌نیازها و Setup

### چک‌لیست قبل از شروع

```bash
# ✅ فاز ۱۰ (Safety) تکمیل شده باشد
python -c "from aria.core.safety import get_safety_gate; print('Safety OK')"

# ✅ Vendor projects موجود باشند
ls vendor/aihawk/aria_extensions/
ls vendor/skyvern/aria_extensions/
ls vendor/openadapt/aria_extensions/
ls vendor/browser-use/aria_extensions/

# ✅ فایل‌های UPSTREAM_VERSION.md موجود باشند
cat vendor/aihawk/UPSTREAM_VERSION.md
cat vendor/skyvern/UPSTREAM_VERSION.md
cat vendor/openadapt/UPSTREAM_VERSION.md
cat vendor/browser-use/UPSTREAM_VERSION.md
```

### بررسی aria_extensions موجود

```bash
# AIHawk extensions
# vendor/aihawk/aria_extensions/
#   ├── __init__.py
#   ├── event_hooks.py      → AIHawkEventHooks
#   ├── hitl_bridge.py      → AIHawkHITL
#   └── profile_adapter.py  → ProfileAdapter (اگر موجود نباشد، ایجاد می‌کنیم)

# Skyvern extensions
# vendor/skyvern/aria_extensions/
#   ├── __init__.py
#   └── form_filler.py      → SkyvernFormFiller

# OpenAdapt extensions
# vendor/openadapt/aria_extensions/
#   ├── __init__.py
#   ├── recording_bridge.py → RecordingBridge
#   └── skill_converter.py  → OpenAdaptSkillConverter

# browser-use extensions
# vendor/browser-use/aria_extensions/
#   ├── __init__.py
#   ├── event_emitter.py    → BrowserEventEmitter
#   └── hitl_hooks.py       → HITLHooks
```

### Environment Variables

```bash
# اضافه کنید به .env

# AIHawk
AIHAWK_ENABLED=true
AIHAWK_LINKEDIN_EMAIL=your_email@example.com
AIHAWK_LINKEDIN_PASSWORD=  # از HITL خواسته می‌شود

# Skyvern
SKYVERN_ENABLED=true
SKYVERN_VISION_MODEL=aria-eye

# OpenAdapt
OPENADAPT_ENABLED=true
OPENADAPT_RECORDINGS_DIR=data/recordings

# browser-use
BROWSER_USE_ENABLED=true
BROWSER_USE_HEADLESS=false
```

### فایل‌های config مورد نیاز

```yaml
# config/vendor.yaml
vendor:
  # AIHawk - LinkedIn automation
  aihawk:
    enabled: true
    auto_login: false  # همیشه از HITL برای login استفاده کن
    max_applications_per_session: 25
    apply_delay_seconds: 30  # تاخیر بین هر apply
    easy_apply_only: true
    
  # Skyvern - Vision-based form filling
  skyvern:
    enabled: true
    use_for_complex_forms: true
    vision_model: aria-eye
    confidence_threshold: 0.8
    fallback_to_dom: true
    
  # OpenAdapt - Learn by demonstration
  openadapt:
    enabled: true
    recordings_dir: data/recordings
    auto_learn: true
    min_recording_steps: 5
    
  # browser-use - Natural language browser
  browser_use:
    enabled: true
    headless: false
    use_for_navigation: true
    emit_events: true
```

### فایل‌هایی که باید تغییر کنند

```
WorkFinder/
├── src/aria/
│   ├── plugins/
│   │   └── job_apply/
│   │       └── service.py          # ← یکپارچه با AIHawk
│   ├── adapters/
│   │   └── browser/
│   │       ├── adapter.py          # ← یکپارچه با browser-use
│   │       └── form_filler.py      # ← یکپارچه با Skyvern
│   └── core/
│       └── learning/
│           └── skill_extractor.py  # ← یکپارچه با OpenAdapt
└── vendor/
    ├── aihawk/aria_extensions/     # ✅ موجود
    ├── skyvern/aria_extensions/    # ✅ موجود
    ├── openadapt/aria_extensions/  # ✅ موجود
    └── browser-use/aria_extensions/ # ✅ موجود
```

## 🔗 پروژه‌های مرجع این فاز

| پروژه | Stars | کاربرد |
|-------|-------|--------|
| **AIHawk** | 29k | LinkedIn job apply automation |
| **Skyvern** | 20k | Vision-based form filling |
| **OpenAdapt** | 1.5k | Desktop learn-by-demonstration |
| **browser-use** | 77k | Natural language browser automation |

---

## گام ۱: یکپارچه‌سازی AIHawk با Job Apply

### توضیح
AIHawk یک پروژه موفق برای اتوماسیون LinkedIn است. ما از آن برای Easy Apply استفاده می‌کنیم.

### کارها
1. تکمیل ProfileAdapter (اگر موجود نیست)
2. یکپارچه‌سازی در JobApplyService
3. اتصال EventHooks به Kafka

### پرامپت Codex

```
Integrate AIHawk into ARIA Job Apply Plugin:

Reference: vendor/aihawk/ source code and vendor/aihawk/aria_extensions/

AIHawk is a successful LinkedIn automation project (29k stars).
We use it for LinkedIn Easy Apply functionality.

1. First, ensure vendor/aihawk/aria_extensions/profile_adapter.py exists:

```python
"""
Profile Adapter for AIHawk integration.

Converts ARIA UserProfile to AIHawk's expected format.
"""

from typing import Any
from aria.plugins.job_apply.models.profile import UserProfile
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class ProfileAdapter:
    """
    Adapt ARIA UserProfile to AIHawk profile format.
    
    AIHawk expects a specific YAML-based profile format.
    This adapter converts our Pydantic model to that format.
    """
    
    def to_aihawk_profile(self, profile: UserProfile) -> dict[str, Any]:
        """
        Convert ARIA UserProfile to AIHawk format.
        
        AIHawk profile structure:
        - personal_information
        - self_identification
        - legal_authorization
        - work_preferences
        - education_details
        - experience_details
        - projects
        - skills
        """
        return {
            "personal_information": {
                "name": profile.name,
                "surname": profile.surname or "",
                "email": profile.email,
                "phone": profile.phone or "",
                "linkedin": profile.linkedin_url or "",
                "github": profile.github_url or "",
                "website": profile.portfolio_url or "",
                "city": profile.location.city if profile.location else "",
                "country": profile.location.country if profile.location else "",
            },
            
            "self_identification": {
                "gender": profile.demographics.get("gender") if profile.demographics else None,
                "pronouns": None,
                "veteran": profile.demographics.get("veteran", False) if profile.demographics else False,
                "disability": profile.demographics.get("disability", False) if profile.demographics else False,
                "ethnicity": profile.demographics.get("ethnicity") if profile.demographics else None,
            },
            
            "legal_authorization": {
                "eu_work_authorization": profile.preferences.requires_sponsorship is False,
                "us_work_authorization": profile.preferences.requires_sponsorship is False,
                "requires_visa": profile.preferences.requires_sponsorship or False,
                "legally_allowed_to_work": True,
                "requires_sponsorship": profile.preferences.requires_sponsorship or False,
            },
            
            "work_preferences": {
                "remote_work": profile.preferences.remote_ok,
                "in_person_work": profile.preferences.on_site_ok,
                "open_to_relocation": profile.location.willing_to_relocate if profile.location else False,
                "willing_to_complete_assessments": True,
                "willing_to_undergo_background_check": True,
            },
            
            "education_details": [
                {
                    "degree": edu.degree,
                    "university": edu.institution,
                    "field_of_study": edu.field,
                    "graduation_year": edu.graduation_year,
                    "gpa": str(edu.gpa) if edu.gpa else None,
                }
                for edu in profile.education
            ],
            
            "experience_details": [
                {
                    "position": exp.title,
                    "company": exp.company,
                    "start_date": exp.start_date.strftime("%Y-%m") if exp.start_date else "",
                    "end_date": exp.end_date.strftime("%Y-%m") if exp.end_date else "Present",
                    "description": exp.description,
                    "key_responsibilities": exp.achievements or [],
                }
                for exp in profile.experiences
            ],
            
            "projects": [],  # Can be extended
            
            "skills": [
                skill.name for skill in profile.skills
            ],
            
            "languages": [
                {"language": lang.name, "proficiency": lang.level}
                for lang in profile.languages
            ] if profile.languages else [],
        }
    
    def to_aihawk_config(self, preferences: "JobPreferences") -> dict[str, Any]:
        """
        Convert ARIA JobPreferences to AIHawk job search config.
        """
        return {
            "remote": preferences.remote_ok,
            "hybrid": preferences.hybrid_ok,
            "onsite": preferences.on_site_ok,
            "experience_level": self._map_experience_level(preferences.seniority_levels),
            "job_types": self._map_job_types(preferences.job_types),
            "date_posted": "month",  # Default to last month
            "positions": preferences.titles or [],
            "locations": preferences.locations or [],
            "distance": 50,  # km
            "company_blacklist": preferences.excluded_companies or [],
        }
    
    def _map_experience_level(self, levels: list[str] | None) -> list[str]:
        """Map ARIA experience levels to AIHawk format."""
        if not levels:
            return ["entry", "mid", "senior"]
        
        mapping = {
            "entry": "entry",
            "junior": "entry",
            "mid": "mid",
            "senior": "senior",
            "lead": "senior",
            "manager": "executive",
            "director": "executive",
        }
        
        return list(set(mapping.get(l.lower(), "mid") for l in levels))
    
    def _map_job_types(self, types: list[str] | None) -> list[str]:
        """Map ARIA job types to AIHawk format."""
        if not types:
            return ["full-time"]
        
        mapping = {
            "full_time": "full-time",
            "full-time": "full-time",
            "part_time": "part-time",
            "part-time": "part-time",
            "contract": "contract",
            "temporary": "temporary",
            "internship": "internship",
        }
        
        return [mapping.get(t.lower(), "full-time") for t in types]
```

2. Update src/aria/plugins/job_apply/service.py to use AIHawk:

```python
# Add imports at top
from aria.config import get_settings

# Try to import AIHawk extensions
try:
    from vendor.aihawk.aria_extensions import (
        AIHawkEventHooks,
        AIHawkHITL,
        ProfileAdapter,
    )
    AIHAWK_AVAILABLE = True
except ImportError:
    AIHAWK_AVAILABLE = False

# In JobApplyService class, add:

class JobApplyService:
    def __init__(self, ...):
        # ... existing init ...
        
        # AIHawk integration
        settings = get_settings()
        self._aihawk_enabled = (
            AIHAWK_AVAILABLE and 
            settings.vendor.aihawk.enabled
        )
        
        if self._aihawk_enabled:
            self._aihawk_profile_adapter = ProfileAdapter()
            self._aihawk_hitl = AIHawkHITL(
                event_bus=self._event_bus,
                hitl_callback=self._handle_aihawk_hitl
            )
            self._aihawk_hooks = AIHawkEventHooks(
                event_bus=self._event_bus
            )
            logger.info("AIHawk integration enabled")
    
    async def _apply_linkedin(
        self,
        job: Job,
        profile: UserProfile
    ) -> dict:
        """Apply to LinkedIn job using AIHawk."""
        
        if not self._aihawk_enabled:
            # Fallback to generic apply
            return await self._apply_generic(job, profile)
        
        logger.info(
            "Using AIHawk for LinkedIn apply",
            job_id=job.job_id,
            job_title=job.title
        )
        
        # Convert profile to AIHawk format
        aihawk_profile = self._aihawk_profile_adapter.to_aihawk_profile(profile)
        
        # Emit job_found event
        await self._aihawk_hooks.on_job_found(
            job_id=job.job_id,
            title=job.title,
            company=job.company,
            url=job.url
        )
        
        try:
            # Check if login is needed
            if await self._needs_linkedin_login():
                login_result = await self._aihawk_hitl.request_login(
                    platform="linkedin",
                    context={"job_url": job.url}
                )
                
                if not login_result.get("success"):
                    return {
                        "success": False,
                        "error": "LinkedIn login required but not completed"
                    }
            
            # Emit application_started
            await self._aihawk_hooks.on_application_started(
                job_id=job.job_id
            )
            
            # Use AIHawk's Easy Apply logic
            # This would call into AIHawk's actual implementation
            result = await self._execute_aihawk_apply(
                job=job,
                profile=aihawk_profile
            )
            
            # Emit application_completed
            await self._aihawk_hooks.on_application_completed(
                job_id=job.job_id,
                success=result.get("success", False),
                details=result
            )
            
            return result
            
        except Exception as e:
            logger.exception("AIHawk apply failed", job_id=job.job_id)
            await self._aihawk_hooks.on_application_completed(
                job_id=job.job_id,
                success=False,
                details={"error": str(e)}
            )
            
            # Fallback to generic
            return await self._apply_generic(job, profile)
    
    async def _execute_aihawk_apply(
        self,
        job: Job,
        profile: dict
    ) -> dict:
        """
        Execute the actual AIHawk Easy Apply flow.
        
        This interfaces with AIHawk's LinkedIn automation.
        """
        # Import AIHawk modules
        # Note: AIHawk's actual implementation details would go here
        # This is a simplified version
        
        from aria.adapters.browser import get_browser_adapter
        
        browser = await get_browser_adapter()
        
        # Navigate to job
        await browser.execute(
            "web.navigate",
            {"url": job.url}
        )
        
        # Find and click Easy Apply button
        easy_apply_button = await browser.execute(
            "web.find_element",
            {"selector": "[data-control-name='jobdetails_topcard_inapply']"}
        )
        
        if not easy_apply_button.success:
            return {
                "success": False,
                "error": "Easy Apply button not found",
                "apply_type": "external"
            }
        
        await browser.execute(
            "web.click",
            {"selector": "[data-control-name='jobdetails_topcard_inapply']"}
        )
        
        # Handle the Easy Apply modal
        # This would use AIHawk's form filling logic
        
        # For now, integrate with FormFiller
        from aria.adapters.browser.form_filler import get_form_filler
        
        form_filler = await get_form_filler()
        fill_result = await form_filler.fill_from_profile(
            profile=profile,
            context={"platform": "linkedin", "job": job}
        )
        
        if not fill_result.success:
            return {
                "success": False,
                "error": fill_result.error
            }
        
        # Request human confirmation before submit
        confirm_result = await self._aihawk_hitl.request_confirmation(
            action="submit_application",
            context={
                "job_title": job.title,
                "company": job.company,
                "filled_fields": fill_result.filled_fields
            }
        )
        
        if not confirm_result.get("approved"):
            return {
                "success": False,
                "error": "User cancelled submission"
            }
        
        # Submit
        submit_result = await browser.execute(
            "web.click",
            {"selector": "[aria-label='Submit application']"}
        )
        
        return {
            "success": submit_result.success,
            "apply_type": "easy_apply",
            "filled_fields": fill_result.filled_fields
        }
    
    async def _handle_aihawk_hitl(
        self,
        request_type: str,
        context: dict
    ) -> dict:
        """Handle HITL requests from AIHawk."""
        # This would emit to UI via HITL system
        from aria.core.brain.nodes.hitl import submit_hitl_response
        
        # Create HITL request
        # ... implementation
        pass
    
    async def _needs_linkedin_login(self) -> bool:
        """Check if LinkedIn login is needed."""
        from aria.adapters.browser import get_browser_adapter
        
        browser = await get_browser_adapter()
        
        # Check for login indicators
        result = await browser.execute(
            "web.find_element",
            {"selector": "[data-tracking-control-name='nav-header-signin']"}
        )
        
        return result.success  # If found, login is needed
```

3. Update vendor/aihawk/aria_extensions/event_hooks.py:

```python
"""
AIHawk Event Hooks for ARIA integration.

Emits ARIA events for AIHawk actions.
"""

from aria.utils.events import EventEmitter, EventType
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class AIHawkEventHooks:
    """
    Event hooks that emit ARIA events for AIHawk actions.
    
    Events emitted:
    - hand.execution.v1 for each action
    - learning.artifact.v1 for successful patterns
    """
    
    def __init__(self, event_bus=None):
        self._event_bus = event_bus
    
    async def on_job_found(
        self,
        job_id: str,
        title: str,
        company: str,
        url: str
    ) -> None:
        """Emit event when AIHawk finds a job."""
        await EventEmitter.emit(
            EventType.HAND_EXECUTION_COMPLETED,
            {
                "capability": "aihawk.job_found",
                "success": True,
                "data": {
                    "job_id": job_id,
                    "title": title,
                    "company": company,
                    "url": url,
                    "source": "aihawk"
                }
            }
        )
        logger.info(
            "AIHawk job found",
            job_id=job_id,
            title=title
        )
    
    async def on_application_started(self, job_id: str) -> None:
        """Emit event when application starts."""
        await EventEmitter.emit(
            EventType.HAND_EXECUTION_STARTED,
            {
                "capability": "aihawk.apply_started",
                "job_id": job_id,
            }
        )
    
    async def on_application_completed(
        self,
        job_id: str,
        success: bool,
        details: dict = None
    ) -> None:
        """Emit event when application completes."""
        event_type = (
            EventType.HAND_EXECUTION_COMPLETED
            if success
            else EventType.HAND_EXECUTION_FAILED
        )
        
        await EventEmitter.emit(
            event_type,
            {
                "capability": "aihawk.apply_completed",
                "success": success,
                "job_id": job_id,
                "details": details or {}
            }
        )
        
        logger.info(
            "AIHawk application completed",
            job_id=job_id,
            success=success
        )
    
    async def on_form_filled(
        self,
        job_id: str,
        fields: list[str]
    ) -> None:
        """Emit event when form is filled."""
        await EventEmitter.emit(
            EventType.HAND_EXECUTION_COMPLETED,
            {
                "capability": "aihawk.form_filled",
                "job_id": job_id,
                "fields_count": len(fields),
                "fields": fields
            }
        )
```
```

---

## گام ۲: یکپارچه‌سازی Skyvern با Form Filler

### توضیح
Skyvern یک پروژه vision-based form filling است. ما از آن برای فرم‌های پیچیده استفاده می‌کنیم.

### کارها
1. تکمیل SkyvernFormFiller
2. یکپارچه‌سازی در FormFiller اصلی
3. Fallback logic

### پرامپت Codex

```
Integrate Skyvern into ARIA Form Filler:

Reference: vendor/skyvern/ and vendor/skyvern/aria_extensions/

Skyvern uses computer vision to fill forms when DOM-based methods fail.
We use it as a fallback for complex forms.

1. Ensure vendor/skyvern/aria_extensions/form_filler.py is complete:

```python
"""
Skyvern Form Filler Bridge for ARIA.

Uses Skyvern's vision-based approach to fill forms
when DOM-based methods fail.
"""

from typing import Any
from aria.core.eye import get_eye
from aria.core.llm import get_llm_client, Message, ModelRole
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class SkyvernFormFiller:
    """
    Bridge to Skyvern's vision-based form filling.
    
    How it works:
    1. Takes screenshot of form
    2. Uses VLM to identify fields
    3. Maps profile data to fields
    4. Executes fills using coordinates
    """
    
    def __init__(self, confidence_threshold: float = 0.8):
        self.confidence_threshold = confidence_threshold
        self._eye = None
        self._llm = None
    
    async def initialize(self) -> None:
        """Initialize dependencies."""
        self._eye = await get_eye()
        self._llm = get_llm_client()
    
    async def fill_form(
        self,
        form_screenshot_ref: str,
        profile_data: dict[str, Any],
        context: dict[str, Any] | None = None
    ) -> "SkyvernFillResult":
        """
        Fill form using vision-based approach.
        
        Args:
            form_screenshot_ref: Reference to screenshot of form
            profile_data: Data to fill (key-value pairs)
            context: Additional context (form type, platform, etc.)
        
        Returns:
            SkyvernFillResult with filled fields and actions
        """
        if self._eye is None:
            await self.initialize()
        
        context = context or {}
        
        logger.info(
            "Skyvern form filling started",
            fields_to_fill=len(profile_data)
        )
        
        # Step 1: Analyze screenshot to find form fields
        field_analysis = await self._analyze_form_fields(
            form_screenshot_ref,
            context
        )
        
        if not field_analysis.get("fields"):
            return SkyvernFillResult(
                success=False,
                error="No form fields detected in screenshot",
                filled_fields=[],
                actions=[]
            )
        
        # Step 2: Map profile data to detected fields
        field_mapping = await self._map_fields_to_data(
            field_analysis["fields"],
            profile_data,
            context
        )
        
        # Step 3: Generate fill actions
        actions = []
        filled_fields = []
        
        for field_info, value in field_mapping.items():
            if value is None:
                continue
            
            field = field_analysis["fields"].get(field_info)
            if not field:
                continue
            
            # Create click action to focus
            actions.append({
                "type": "click",
                "x": field["center_x"],
                "y": field["center_y"],
                "confidence": field["confidence"]
            })
            
            # Create type action
            actions.append({
                "type": "type",
                "text": str(value),
                "field_name": field_info
            })
            
            filled_fields.append(field_info)
        
        return SkyvernFillResult(
            success=True,
            filled_fields=filled_fields,
            actions=actions,
            field_analysis=field_analysis
        )
    
    async def _analyze_form_fields(
        self,
        screenshot_ref: str,
        context: dict
    ) -> dict:
        """
        Analyze screenshot to detect form fields.
        
        Uses VLM to identify:
        - Input fields (text, email, phone, etc.)
        - Dropdowns/selects
        - Checkboxes
        - Radio buttons
        - Upload buttons
        """
        # Get VLM analysis
        observation = await self._eye.observe(
            screenshot_ref=screenshot_ref,
            analysis_type="form_fields"
        )
        
        if not observation or not observation.elements:
            return {"fields": {}}
        
        # Build field map
        fields = {}
        for element in observation.elements:
            if element.element_type in ["input", "textarea", "select"]:
                field_name = self._infer_field_name(element)
                fields[field_name] = {
                    "type": element.element_type,
                    "input_type": element.attributes.get("type", "text"),
                    "label": element.label or field_name,
                    "center_x": element.location.x + element.location.width // 2,
                    "center_y": element.location.y + element.location.height // 2,
                    "confidence": element.confidence,
                    "bbox": {
                        "x": element.location.x,
                        "y": element.location.y,
                        "width": element.location.width,
                        "height": element.location.height
                    }
                }
        
        return {"fields": fields}
    
    async def _map_fields_to_data(
        self,
        fields: dict,
        profile_data: dict,
        context: dict
    ) -> dict[str, Any]:
        """
        Map profile data to detected fields using LLM.
        """
        # Build prompt for LLM
        prompt = f"""Map the following profile data to form fields.

Form fields detected:
{list(fields.keys())}

Profile data available:
{list(profile_data.keys())}

Context: {context.get('form_type', 'job application')}

Return a JSON mapping of field_name -> profile_key.
Only map fields where there's a clear match.

Example output:
{{"first_name": "name", "email_address": "email", "phone_number": "phone"}}
"""
        
        response = await self._llm.generate(
            [Message(role="user", content=prompt)],
            role=ModelRole.BRAIN,
            temperature=0.2
        )
        
        try:
            import json
            mapping = json.loads(response.content)
            
            # Convert to actual values
            result = {}
            for field_name, profile_key in mapping.items():
                if profile_key in profile_data:
                    result[field_name] = profile_data[profile_key]
            
            return result
            
        except Exception as e:
            logger.warning("Failed to parse field mapping", error=str(e))
            return {}
    
    def _infer_field_name(self, element) -> str:
        """Infer field name from element attributes."""
        # Try various attributes
        for attr in ["name", "id", "placeholder", "aria-label"]:
            value = element.attributes.get(attr)
            if value:
                return value.lower().replace(" ", "_")
        
        # Fallback to label
        if element.label:
            return element.label.lower().replace(" ", "_")
        
        return f"field_{element.location.x}_{element.location.y}"


class SkyvernFillResult:
    """Result of Skyvern form filling."""
    
    def __init__(
        self,
        success: bool,
        filled_fields: list[str],
        actions: list[dict],
        error: str | None = None,
        field_analysis: dict | None = None
    ):
        self.success = success
        self.filled_fields = filled_fields
        self.actions = actions
        self.error = error
        self.field_analysis = field_analysis


# Singleton
_skyvern_filler: SkyvernFormFiller | None = None


async def get_skyvern_filler() -> SkyvernFormFiller:
    """Get Skyvern form filler singleton."""
    global _skyvern_filler
    if _skyvern_filler is None:
        _skyvern_filler = SkyvernFormFiller()
        await _skyvern_filler.initialize()
    return _skyvern_filler
```

2. Update src/aria/adapters/browser/form_filler.py to use Skyvern:

```python
# Add at top
from aria.config import get_settings

# Try to import Skyvern
try:
    from vendor.skyvern.aria_extensions.form_filler import (
        get_skyvern_filler,
        SkyvernFillResult
    )
    SKYVERN_AVAILABLE = True
except ImportError:
    SKYVERN_AVAILABLE = False

# In FormFiller class:

class FormFiller:
    def __init__(self):
        # ... existing init ...
        
        settings = get_settings()
        self._use_skyvern = (
            SKYVERN_AVAILABLE and
            settings.vendor.skyvern.enabled
        )
        self._skyvern_filler = None
    
    async def fill_form(
        self,
        form_schema: dict,
        profile_data: dict,
        context: dict | None = None
    ) -> FormFillResult:
        """
        Fill form using best available method.
        
        Priority:
        1. DOM-based filling (fastest, most reliable)
        2. Skyvern vision-based (fallback for complex forms)
        """
        context = context or {}
        
        # Try DOM-based first
        try:
            result = await self._fill_dom_based(form_schema, profile_data, context)
            
            if result.success:
                return result
            
            # Check if we should try Skyvern
            if self._use_skyvern and context.get("allow_vision_fallback", True):
                logger.info("DOM-based fill failed, trying Skyvern")
                return await self._fill_with_skyvern(profile_data, context)
            
            return result
            
        except Exception as e:
            logger.exception("Form filling failed")
            
            # Try Skyvern as last resort
            if self._use_skyvern:
                return await self._fill_with_skyvern(profile_data, context)
            
            return FormFillResult(
                success=False,
                error=str(e),
                filled_fields=[]
            )
    
    async def _fill_with_skyvern(
        self,
        profile_data: dict,
        context: dict
    ) -> FormFillResult:
        """Fill form using Skyvern vision-based approach."""
        try:
            if self._skyvern_filler is None:
                self._skyvern_filler = await get_skyvern_filler()
            
            # Take screenshot
            from aria.core.eye import get_eye
            eye = await get_eye()
            screenshot = await eye.screenshot_service.capture()
            
            # Use Skyvern
            result = await self._skyvern_filler.fill_form(
                form_screenshot_ref=screenshot.ref,
                profile_data=profile_data,
                context=context
            )
            
            if not result.success:
                return FormFillResult(
                    success=False,
                    error=result.error,
                    filled_fields=[]
                )
            
            # Execute the actions
            from aria.adapters.browser import get_browser_adapter
            browser = await get_browser_adapter()
            
            for action in result.actions:
                if action["type"] == "click":
                    await browser.execute(
                        "desktop.click",
                        {"x": action["x"], "y": action["y"]}
                    )
                elif action["type"] == "type":
                    await browser.execute(
                        "desktop.type",
                        {"text": action["text"]}
                    )
            
            return FormFillResult(
                success=True,
                filled_fields=result.filled_fields,
                method="skyvern_vision"
            )
            
        except Exception as e:
            logger.exception("Skyvern fill failed")
            return FormFillResult(
                success=False,
                error=f"Skyvern failed: {str(e)}",
                filled_fields=[]
            )
```
```

---

## گام ۳: یکپارچه‌سازی OpenAdapt با Learning

### توضیح
OpenAdapt یک پروژه learn-by-demonstration است. ما از آن برای یادگیری از رفتار کاربر استفاده می‌کنیم.

### کارها
1. اتصال RecordingBridge به SkillExtractor
2. پیاده‌سازی جریان Recording → Skill
3. تست یکپارچه‌سازی

### پرامپت Codex

```
Integrate OpenAdapt into ARIA Learning System:

Reference: vendor/openadapt/ and vendor/openadapt/aria_extensions/

OpenAdapt records user actions (mouse, keyboard) and can replay them.
We use it to learn new skills from user demonstrations.

1. Update src/aria/core/learning/skill_extractor.py:

```python
# Add at top
from aria.config import get_settings

# Try to import OpenAdapt
try:
    from vendor.openadapt.aria_extensions import (
        RecordingBridge,
        OpenAdaptSkillConverter
    )
    OPENADAPT_AVAILABLE = True
except ImportError:
    OPENADAPT_AVAILABLE = False

# Update SkillExtractor class:

class SkillExtractor:
    def __init__(self):
        self.semantic_memory = SemanticMemory()
        self.llm = get_llm_client()
        self._pending_traces: dict[str, list[EventEnvelope]] = {}
        
        # OpenAdapt integration
        settings = get_settings()
        self._openadapt_enabled = (
            OPENADAPT_AVAILABLE and
            settings.vendor.openadapt.enabled
        )
        
        if self._openadapt_enabled:
            self._recording_bridge = RecordingBridge()
            self._skill_converter = OpenAdaptSkillConverter()
            logger.info("OpenAdapt integration enabled")
    
    async def start_demonstration(
        self,
        skill_name: str,
        description: str,
        domain: str = "desktop"
    ) -> str:
        """
        Start recording a user demonstration.
        
        Returns recording_id that can be used to stop and convert.
        """
        if not self._openadapt_enabled:
            raise RuntimeError("OpenAdapt integration not enabled")
        
        recording_id = await self._recording_bridge.start_recording(
            name=skill_name,
            description=description
        )
        
        logger.info(
            "Demonstration recording started",
            recording_id=recording_id,
            skill_name=skill_name
        )
        
        # Emit event
        await EventEmitter.emit(
            EventType.HUMAN_ACTION_RECEIVED,
            {
                "type": "demonstration_started",
                "recording_id": recording_id,
                "skill_name": skill_name
            }
        )
        
        return recording_id
    
    async def stop_demonstration(
        self,
        recording_id: str
    ) -> Skill | None:
        """
        Stop recording and convert to skill.
        
        Returns the extracted Skill or None if conversion failed.
        """
        if not self._openadapt_enabled:
            raise RuntimeError("OpenAdapt integration not enabled")
        
        # Stop recording
        recording = await self._recording_bridge.stop_recording()
        
        if not recording:
            logger.warning("No recording data received")
            return None
        
        logger.info(
            "Demonstration recording stopped",
            recording_id=recording_id,
            actions_count=len(recording.get("actions", []))
        )
        
        # Check minimum steps
        settings = get_settings()
        min_steps = settings.vendor.openadapt.min_recording_steps
        
        if len(recording.get("actions", [])) < min_steps:
            logger.warning(
                "Recording too short",
                actions=len(recording.get("actions", [])),
                min_required=min_steps
            )
            return None
        
        # Convert to skill
        skill = self._skill_converter.convert_recording(
            recording=recording,
            skill_id=f"demo_{recording_id}",
            name=recording.get("name", "Demonstrated Skill"),
            description=recording.get("description", "Learned from user demonstration")
        )
        
        # Save to semantic memory
        await self.semantic_memory.add_skill(
            skill.skill_id,
            skill.to_dict(),
            skill.description
        )
        
        # Emit event
        await EventEmitter.emit(
            EventType.LEARNING_ARTIFACT,
            {
                "artifact_type": "skill",
                "artifact_id": skill.skill_id,
                "source": "openadapt_demonstration",
                "steps_count": len(skill.steps)
            }
        )
        
        logger.info(
            "Skill extracted from demonstration",
            skill_id=skill.skill_id,
            steps=len(skill.steps)
        )
        
        return skill
    
    async def learn_from_trace_similarity(
        self,
        session_id: str,
        min_similar_traces: int = 3
    ) -> Skill | None:
        """
        Learn skill from multiple similar traces.
        
        This implements the requirement for 3+ similar executions
        before extracting a skill.
        """
        events = self._pending_traces.get(session_id, [])
        
        if len(events) < 3:
            return None
        
        # Build trace signature
        current_trace = self._build_trace_summary(events)
        signature = self._compute_trace_signature(current_trace)
        
        # Find similar past traces
        similar_traces = await self._find_similar_traces(signature)
        
        if len(similar_traces) < min_similar_traces - 1:  # -1 for current
            # Store for future comparison
            await self._store_trace_for_comparison(signature, current_trace)
            return None
        
        logger.info(
            f"Found {len(similar_traces) + 1} similar traces, extracting skill"
        )
        
        # Extract skill from the common pattern
        return await self._extract_from_similar_traces(
            [current_trace] + similar_traces
        )
    
    def _compute_trace_signature(self, trace: dict) -> str:
        """Compute signature for trace comparison."""
        import hashlib
        
        # Create signature from capabilities sequence
        capabilities = [
            action.get("capability", "")
            for action in trace.get("actions", [])
        ]
        
        # Include domain and goal type
        sig_parts = [
            trace.get("domain", ""),
            self._normalize_goal(trace.get("goal", "")),
            "|".join(capabilities)
        ]
        
        return hashlib.md5(":".join(sig_parts).encode()).hexdigest()
    
    def _normalize_goal(self, goal: str) -> str:
        """Normalize goal for comparison (remove specific values)."""
        import re
        # Remove URLs, numbers, specific names
        normalized = re.sub(r'https?://[^\s]+', 'URL', goal)
        normalized = re.sub(r'\d+', 'N', normalized)
        return normalized.lower()
    
    async def _find_similar_traces(self, signature: str) -> list[dict]:
        """Find similar traces from storage."""
        # This would query semantic memory or a dedicated trace store
        # Simplified implementation
        similar = await self.semantic_memory.search(
            f"trace_signature:{signature[:8]}",
            limit=10
        )
        return [t.get("trace_data", {}) for t in similar]
    
    async def _store_trace_for_comparison(
        self,
        signature: str,
        trace: dict
    ) -> None:
        """Store trace for future similarity comparison."""
        await self.semantic_memory.add_knowledge(
            f"trace_{signature[:16]}",
            {
                "signature": signature,
                "trace_data": trace,
                "created_at": datetime.utcnow().isoformat()
            },
            f"Trace with signature {signature[:8]}..."
        )
    
    async def _extract_from_similar_traces(
        self,
        traces: list[dict]
    ) -> Skill | None:
        """Extract common skill from similar traces."""
        # Find common action sequence
        # Use LLM to generalize parameters
        
        prompt = f"""Analyze these {len(traces)} similar execution traces and extract a reusable skill.

Traces:
{traces}

Find the common pattern and create a generalized skill with:
1. Parameterized values (things that change between executions)
2. Fixed steps (actions that are always the same)
3. Conditions (when to use this skill)

Output JSON:
{{
    "skill_id": "...",
    "name": "...",
    "description": "...",
    "trigger": "...",
    "steps": [...],
    "parameters": [...]
}}
"""
        
        response = await self.llm.generate(
            [Message(role="user", content=prompt)],
            role=ModelRole.BRAIN,
            temperature=0.2
        )
        
        try:
            import json
            skill_def = json.loads(response.content)
            return Skill(**skill_def)
        except:
            return None
```

2. Update vendor/openadapt/aria_extensions/recording_bridge.py:

```python
"""
Recording Bridge for OpenAdapt integration.

Bridges OpenAdapt's recording functionality with ARIA.
"""

import asyncio
from datetime import datetime
from typing import Callable, Any
from pathlib import Path

from aria.utils.logging import get_logger
from aria.utils.events import EventEmitter, EventType
from aria.config import get_settings

logger = get_logger(__name__)


class RecordingBridge:
    """
    Bridge to OpenAdapt recording functionality.
    
    OpenAdapt can record:
    - Mouse movements and clicks
    - Keyboard inputs
    - Screenshots at each action
    - Window focus changes
    """
    
    def __init__(self):
        self._recording = False
        self._current_recording: dict | None = None
        self._recordings_dir = Path(get_settings().vendor.openadapt.recordings_dir)
        self._recordings_dir.mkdir(parents=True, exist_ok=True)
        
        # Action buffer
        self._action_buffer: list[dict] = []
        self._recording_start: datetime | None = None
    
    async def start_recording(
        self,
        name: str,
        description: str = ""
    ) -> str:
        """
        Start a new recording session.
        
        Returns recording_id for reference.
        """
        if self._recording:
            logger.warning("Recording already in progress")
            return self._current_recording.get("id", "")
        
        recording_id = f"rec_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
        
        self._current_recording = {
            "id": recording_id,
            "name": name,
            "description": description,
            "started_at": datetime.utcnow().isoformat(),
            "actions": []
        }
        
        self._recording = True
        self._recording_start = datetime.utcnow()
        self._action_buffer = []
        
        # Start OpenAdapt recording
        # This would interface with actual OpenAdapt
        await self._start_openadapt_capture()
        
        logger.info(
            "Recording started",
            recording_id=recording_id,
            name=name
        )
        
        return recording_id
    
    async def stop_recording(self) -> dict | None:
        """
        Stop current recording and return data.
        """
        if not self._recording:
            logger.warning("No recording in progress")
            return None
        
        self._recording = False
        
        # Stop OpenAdapt capture
        await self._stop_openadapt_capture()
        
        # Finalize recording
        self._current_recording["ended_at"] = datetime.utcnow().isoformat()
        self._current_recording["actions"] = self._action_buffer
        self._current_recording["duration_seconds"] = (
            datetime.utcnow() - self._recording_start
        ).total_seconds()
        
        # Save to disk
        recording_path = self._recordings_dir / f"{self._current_recording['id']}.json"
        import json
        with open(recording_path, "w") as f:
            json.dump(self._current_recording, f, indent=2)
        
        logger.info(
            "Recording stopped",
            recording_id=self._current_recording["id"],
            actions_count=len(self._action_buffer)
        )
        
        result = self._current_recording
        self._current_recording = None
        self._action_buffer = []
        
        return result
    
    async def _start_openadapt_capture(self) -> None:
        """Start the actual OpenAdapt capture."""
        # This would integrate with OpenAdapt's actual recording system
        # For now, we simulate with pynput or similar
        
        try:
            # Try to import OpenAdapt modules
            # from openadapt.record import record
            # record.start()
            pass
        except ImportError:
            logger.warning("OpenAdapt not fully installed, using fallback")
    
    async def _stop_openadapt_capture(self) -> None:
        """Stop the OpenAdapt capture."""
        try:
            # from openadapt.record import record
            # record.stop()
            pass
        except ImportError:
            pass
    
    def record_action(self, action: dict) -> None:
        """Record a single action (called by hooks)."""
        if not self._recording:
            return
        
        action["timestamp"] = datetime.utcnow().isoformat()
        action["relative_time"] = (
            datetime.utcnow() - self._recording_start
        ).total_seconds()
        
        self._action_buffer.append(action)
    
    @property
    def is_recording(self) -> bool:
        """Check if recording is in progress."""
        return self._recording
```
```

---

## گام ۴: یکپارچه‌سازی browser-use با Browser Adapter

### توضیح
browser-use یک پروژه اتوماسیون مرورگر با زبان طبیعی است. ما از آن برای navigation و اقدامات پیچیده استفاده می‌کنیم.

### کارها
1. تکمیل BrowserEventEmitter
2. یکپارچه‌سازی در BrowserAdapter
3. Natural language commands

### پرامپت Codex

```
Integrate browser-use into ARIA Browser Adapter:

Reference: vendor/browser-use/ (77k stars) and aria_extensions

browser-use allows controlling browsers with natural language.
We use it for complex navigation and when explicit selectors fail.

1. Update vendor/browser-use/aria_extensions/event_emitter.py:

```python
"""
Browser Event Emitter for ARIA integration.

Emits ARIA events for browser-use actions.
"""

from aria.utils.events import EventEmitter, EventType
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class BrowserEventEmitter:
    """
    Emit ARIA events for browser-use actions.
    
    Bridges browser-use's action stream to ARIA's event system.
    """
    
    async def on_navigation(
        self,
        url: str,
        source: str = "browser_use"
    ) -> None:
        """Emit navigation event."""
        await EventEmitter.emit(
            EventType.HAND_EXECUTION_COMPLETED,
            {
                "capability": "web.navigate",
                "success": True,
                "data": {
                    "url": url,
                    "source": source
                }
            }
        )
    
    async def on_click(
        self,
        element_description: str,
        coordinates: tuple[int, int] | None = None
    ) -> None:
        """Emit click event."""
        await EventEmitter.emit(
            EventType.HAND_EXECUTION_COMPLETED,
            {
                "capability": "web.click",
                "success": True,
                "data": {
                    "element": element_description,
                    "coordinates": coordinates,
                    "source": "browser_use"
                }
            }
        )
    
    async def on_type(
        self,
        element_description: str,
        text_length: int
    ) -> None:
        """Emit type event (without actual text for privacy)."""
        await EventEmitter.emit(
            EventType.HAND_EXECUTION_COMPLETED,
            {
                "capability": "web.type",
                "success": True,
                "data": {
                    "element": element_description,
                    "text_length": text_length,
                    "source": "browser_use"
                }
            }
        )
    
    async def on_action_failed(
        self,
        action: str,
        error: str
    ) -> None:
        """Emit action failure event."""
        await EventEmitter.emit(
            EventType.HAND_EXECUTION_FAILED,
            {
                "capability": f"browser_use.{action}",
                "success": False,
                "error": error,
                "source": "browser_use"
            }
        )
```

2. Update src/aria/adapters/browser/adapter.py:

```python
# Add at top
from aria.config import get_settings

# Try to import browser-use
try:
    from vendor.browser_use.aria_extensions import (
        BrowserEventEmitter,
        HITLHooks
    )
    # Also try to import browser-use itself
    # from browser_use import Agent as BrowserUseAgent
    BROWSER_USE_AVAILABLE = True
except ImportError:
    BROWSER_USE_AVAILABLE = False

# Update BrowserAdapter class:

class BrowserAdapter(CapabilityAdapter):
    def __init__(self):
        super().__init__()
        self._browser = None
        self._page = None
        
        # browser-use integration
        settings = get_settings()
        self._browser_use_enabled = (
            BROWSER_USE_AVAILABLE and
            settings.vendor.browser_use.enabled
        )
        
        if self._browser_use_enabled:
            self._browser_event_emitter = BrowserEventEmitter()
            self._browser_use_agent = None
            logger.info("browser-use integration enabled")
    
    async def execute_natural_language(
        self,
        instruction: str,
        context: dict | None = None
    ) -> CapabilityResult:
        """
        Execute browser action using natural language.
        
        Uses browser-use to interpret and execute instruction.
        
        Example:
            await adapter.execute_natural_language(
                "Click the 'Sign In' button"
            )
        """
        if not self._browser_use_enabled:
            return CapabilityResult(
                success=False,
                error="browser-use integration not enabled"
            )
        
        context = context or {}
        
        logger.info(
            "Executing natural language instruction",
            instruction=instruction[:100]
        )
        
        try:
            # Initialize browser-use agent if needed
            if self._browser_use_agent is None:
                await self._init_browser_use_agent()
            
            # Execute instruction
            # This would use browser-use's actual API
            result = await self._execute_with_browser_use(instruction, context)
            
            # Emit event
            if result.get("action_type"):
                if result["action_type"] == "navigate":
                    await self._browser_event_emitter.on_navigation(
                        result.get("url", "")
                    )
                elif result["action_type"] == "click":
                    await self._browser_event_emitter.on_click(
                        result.get("element", ""),
                        result.get("coordinates")
                    )
                elif result["action_type"] == "type":
                    await self._browser_event_emitter.on_type(
                        result.get("element", ""),
                        len(result.get("text", ""))
                    )
            
            return CapabilityResult(
                success=True,
                data=result
            )
            
        except Exception as e:
            logger.exception("browser-use execution failed")
            await self._browser_event_emitter.on_action_failed(
                "execute",
                str(e)
            )
            return CapabilityResult(
                success=False,
                error=str(e)
            )
    
    async def _init_browser_use_agent(self) -> None:
        """Initialize browser-use agent."""
        # This would initialize browser-use with our LLM
        # from browser_use import Agent, Browser
        # 
        # browser = Browser(headless=settings.vendor.browser_use.headless)
        # self._browser_use_agent = Agent(
        #     browser=browser,
        #     llm=our_llm_wrapper
        # )
        pass
    
    async def _execute_with_browser_use(
        self,
        instruction: str,
        context: dict
    ) -> dict:
        """Execute instruction with browser-use."""
        # Simplified implementation
        # In reality, would call browser-use Agent
        
        # Parse instruction to determine action type
        instruction_lower = instruction.lower()
        
        if "click" in instruction_lower:
            # Try to find and click element
            element_desc = instruction.replace("click", "").strip()
            
            # Use our existing methods
            result = await self.execute(
                "web.click",
                {"selector": f"text={element_desc}"},
                context
            )
            
            return {
                "action_type": "click",
                "element": element_desc,
                "success": result.success
            }
        
        elif "type" in instruction_lower or "enter" in instruction_lower:
            # Extract text and field
            # Simplified parsing
            return {
                "action_type": "type",
                "success": True
            }
        
        elif "go to" in instruction_lower or "navigate" in instruction_lower:
            # Extract URL
            import re
            url_match = re.search(r'https?://[^\s]+', instruction)
            if url_match:
                url = url_match.group()
                result = await self.execute(
                    "web.navigate",
                    {"url": url},
                    context
                )
                return {
                    "action_type": "navigate",
                    "url": url,
                    "success": result.success
                }
        
        return {"action_type": "unknown", "success": False}
    
    async def execute(
        self,
        capability: str,
        parameters: dict,
        context: dict
    ) -> CapabilityResult:
        """
        Execute capability with fallback to browser-use.
        """
        # Try standard execution first
        result = await self._execute_standard(capability, parameters, context)
        
        # If failed and browser-use is enabled, try natural language
        if not result.success and self._browser_use_enabled:
            nl_instruction = self._capability_to_nl(capability, parameters)
            if nl_instruction:
                logger.info("Falling back to browser-use")
                return await self.execute_natural_language(nl_instruction, context)
        
        return result
    
    def _capability_to_nl(self, capability: str, parameters: dict) -> str | None:
        """Convert capability call to natural language instruction."""
        if capability == "web.click":
            selector = parameters.get("selector", "")
            return f"Click the element: {selector}"
        
        elif capability == "web.fill":
            selector = parameters.get("selector", "")
            # Don't include actual value for privacy
            return f"Type into the field: {selector}"
        
        elif capability == "web.navigate":
            url = parameters.get("url", "")
            return f"Go to {url}"
        
        return None
```
```

---

## ✅ چک‌لیست تکمیل فاز ۱۱

- [ ] AIHawk یکپارچه با job_apply/service.py شده
- [ ] ProfileAdapter پروفایل را به فرمت AIHawk تبدیل می‌کند
- [ ] AIHawkEventHooks رویدادها را به Kafka می‌فرستد
- [ ] Skyvern یکپارچه با form_filler.py شده
- [ ] SkyvernFormFiller به عنوان fallback کار می‌کند
- [ ] OpenAdapt یکپارچه با skill_extractor.py شده
- [ ] RecordingBridge ضبط را مدیریت می‌کند
- [ ] browser-use یکپارچه با browser/adapter.py شده
- [ ] Natural language commands کار می‌کنند
- [ ] تمام Event hooks به Kafka متصل هستند
- [ ] تست‌های یکپارچه‌سازی پاس می‌شوند

---

## 📎 خروجی‌های فاز

تغییرات در:
```
src/aria/
├── plugins/job_apply/
│   └── service.py           # + AIHawk integration
├── adapters/browser/
│   ├── adapter.py           # + browser-use integration
│   └── form_filler.py       # + Skyvern integration
└── core/learning/
    └── skill_extractor.py   # + OpenAdapt integration

vendor/
├── aihawk/aria_extensions/
│   ├── profile_adapter.py   # تکمیل شده
│   ├── event_hooks.py       # به‌روز شده
│   └── hitl_bridge.py       # به‌روز شده
├── skyvern/aria_extensions/
│   └── form_filler.py       # تکمیل شده
├── openadapt/aria_extensions/
│   ├── recording_bridge.py  # تکمیل شده
│   └── skill_converter.py   # به‌روز شده
└── browser-use/aria_extensions/
    ├── event_emitter.py     # تکمیل شده
    └── hitl_hooks.py        # به‌روز شده

config/
└── vendor.yaml              # اضافه شده
```

---

## 📊 Metrics برای ارزیابی موفقیت

- **AIHawk Usage Rate:** چند درصد از LinkedIn applies از AIHawk استفاده می‌کنند (هدف: >90%)
- **Skyvern Fallback Rate:** چند درصد به Skyvern fallback می‌کنیم (هدف: <10%)
- **Demonstration-to-Skill Rate:** چند درصد از demonstrations به skill تبدیل می‌شوند (هدف: >70%)
- **browser-use Success Rate:** نرخ موفقیت natural language commands (هدف: >80%)

---

## ➡️ فاز بعدی

[Phase 12: Brain/Hand/Learning Completion](phase-12-completion.md)
