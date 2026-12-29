---
title: "Code Standards — استانداردهای کیفیت کد"
version: v1
date: "2026-02-02"
---

# Code Standards

این سند **استانداردهای کیفیت کد** را تعریف می‌کند که جلوی **spaghetti code** را می‌گیرد و کد را **خوانا**، **قابل نگهداری** و **قابل گسترش** نگه می‌دارد.

**قانون طلایی:** کد باید مثل یک داستان خوانده شود — هر function یک paragraph، هر class یک chapter.

---

## 1) اصول SOLID

### 1.1 Single Responsibility Principle (SRP)

هر class/function فقط **یک کار** انجام می‌دهد.

```python
# ❌ Bad - چند مسئولیت
class JobApplyHandler:
    def apply_to_job(self, job_url):
        # Parse resume
        # Extract JD
        # Match
        # Fill form
        # Submit
        # Send email notification
        # Log to database
        pass

# ✅ Good - تفکیک مسئولیت‌ها
class ResumeParser:
    def parse(self, file_path: Path) -> CandidateProfile: ...

class JobExtractor:
    def extract(self, url: str) -> JobDescription: ...

class Matcher:
    def match(self, profile: CandidateProfile, jd: JobDescription) -> MatchResult: ...

class FormFiller:
    def fill(self, form: FormSchema, profile: CandidateProfile) -> None: ...

class JobApplyOrchestrator:
    """فقط orchestration — نه implementation"""
    def __init__(self, parser, extractor, matcher, filler):
        self.parser = parser
        self.extractor = extractor
        self.matcher = matcher
        self.filler = filler
    
    async def apply(self, job_url: str, resume_path: Path) -> ApplyResult:
        profile = self.parser.parse(resume_path)
        jd = await self.extractor.extract(job_url)
        match = self.matcher.match(profile, jd)
        if match.should_apply:
            await self.filler.fill(...)
```

### 1.2 Open/Closed Principle (OCP)

کد باید برای **extension باز** و برای **modification بسته** باشد.

```python
# ❌ Bad - برای هر domain جدید باید کد را تغییر دهیم
class TaskHandler:
    def handle(self, task_type: str, params: dict):
        if task_type == "job_apply":
            # ...
        elif task_type == "cursor":
            # ...
        elif task_type == "desktop":  # هر بار اضافه می‌شود
            # ...

# ✅ Good - extension بدون modification
class DomainPlugin(ABC):
    @abstractmethod
    async def handle(self, params: dict) -> Result: ...

class JobApplyPlugin(DomainPlugin):
    async def handle(self, params: dict) -> Result: ...

class CursorPlugin(DomainPlugin):
    async def handle(self, params: dict) -> Result: ...

class TaskHandler:
    def __init__(self, plugins: dict[str, DomainPlugin]):
        self.plugins = plugins
    
    async def handle(self, task_type: str, params: dict) -> Result:
        plugin = self.plugins.get(task_type)
        if not plugin:
            raise UnknownDomainError(task_type)
        return await plugin.handle(params)
```

### 1.3 Liskov Substitution Principle (LSP)

Subclassها باید جایگزین parent بدون شکستن رفتار شوند.

```python
# ❌ Bad - subclass رفتار متفاوت دارد
class Bird:
    def fly(self): ...

class Penguin(Bird):
    def fly(self):
        raise Exception("Penguins can't fly!")  # LSP violation

# ✅ Good - abstraction صحیح
class Bird:
    def move(self): ...

class FlyingBird(Bird):
    def move(self):
        self.fly()
    def fly(self): ...

class SwimmingBird(Bird):
    def move(self):
        self.swim()
    def swim(self): ...
```

### 1.4 Interface Segregation Principle (ISP)

Interface‌ها باید **کوچک و متمرکز** باشند.

```python
# ❌ Bad - interface خیلی بزرگ
class AllInOneAdapter(ABC):
    @abstractmethod
    def open_browser(self): ...
    @abstractmethod
    def click(self): ...
    @abstractmethod
    def send_llm_request(self): ...
    @abstractmethod
    def read_file(self): ...
    @abstractmethod
    def write_database(self): ...

# ✅ Good - interface‌های کوچک
class BrowserAdapter(ABC):
    @abstractmethod
    async def open_page(self, url: str): ...
    @abstractmethod
    async def click(self, selector: str): ...

class LLMAdapter(ABC):
    @abstractmethod
    async def generate(self, prompt: str) -> str: ...

class FileAdapter(ABC):
    @abstractmethod
    def read(self, path: Path) -> str: ...
    @abstractmethod
    def write(self, path: Path, content: str): ...
```

### 1.5 Dependency Inversion Principle (DIP)

به **abstraction** وابسته باش، نه **concrete implementation**.

```python
# ❌ Bad - وابستگی به concrete
class Brain:
    def __init__(self):
        self.llm = OllamaAdapter()  # Concrete dependency

# ✅ Good - وابستگی به abstraction
class Brain:
    def __init__(self, llm: LLMAdapter):  # Abstract dependency
        self.llm = llm

# Usage
brain = Brain(llm=OllamaAdapter())  # یا هر implementation دیگر
brain = Brain(llm=OpenAIAdapter())
brain = Brain(llm=MockLLMAdapter())  # برای تست
```

---

## 2) Clean Code Principles

### 2.1 Meaningful Names

```python
# ❌ Bad
def p(x, y):
    return x * y + d

# ✅ Good
def calculate_total_price(quantity: int, unit_price: float) -> float:
    return quantity * unit_price + delivery_fee
```

### 2.2 Small Functions

```python
# ❌ Bad - function خیلی بزرگ
async def apply_to_job(job_url: str):
    # 200 lines of code...
    pass

# ✅ Good - تفکیک به functions کوچک
async def apply_to_job(job_url: str) -> ApplyResult:
    jd = await extract_job_description(job_url)
    match = evaluate_match(jd)
    
    if not match.should_apply:
        return ApplyResult.skipped(reason=match.reason)
    
    await navigate_to_apply_page(job_url)
    await fill_application_form(match.profile)
    await submit_application()
    
    return ApplyResult.success()
```

### 2.3 Avoid Deep Nesting

```python
# ❌ Bad - nesting عمیق
def process(data):
    if data:
        if data.is_valid:
            if data.has_items:
                for item in data.items:
                    if item.is_active:
                        if item.value > 0:
                            # do something
                            pass

# ✅ Good - early return و guard clauses
def process(data):
    if not data or not data.is_valid or not data.has_items:
        return
    
    active_items = [item for item in data.items if item.is_active and item.value > 0]
    
    for item in active_items:
        # do something
        pass
```

### 2.4 Avoid Magic Numbers

```python
# ❌ Bad
if score > 75:
    return "apply"
elif score > 60:
    return "review"

# ✅ Good
MIN_SCORE_TO_APPLY = 75
REVIEW_BAND_LOW = 60

if score >= MIN_SCORE_TO_APPLY:
    return Decision.APPLY
elif score >= REVIEW_BAND_LOW:
    return Decision.REVIEW
```

### 2.5 Comments: Why, Not What

```python
# ❌ Bad - what (کد خودش می‌گوید)
# Increment counter by 1
counter += 1

# ✅ Good - why
# Rate limit: wait 1 second between requests to avoid being blocked
await asyncio.sleep(1)

# ✅ Good - complex logic explanation
# Using Ebbinghaus forgetting curve: decay = e^(-t/S)
# where t is time since last review, S is memory strength
decay_factor = math.exp(-days_since_review / memory_strength)
```

---

## 3) Error Handling

### 3.1 Custom Exceptions

```python
# aria/core/exceptions.py

class AriaError(Exception):
    """Base exception for all ARIA errors"""
    pass

class ConfigurationError(AriaError):
    """Configuration-related errors"""
    pass

class PluginError(AriaError):
    """Plugin-related errors"""
    pass

class ExecutionError(AriaError):
    """Execution-related errors"""
    def __init__(self, message: str, code: str, recoverable: bool = True):
        super().__init__(message)
        self.code = code
        self.recoverable = recoverable

class UINotFoundError(ExecutionError):
    def __init__(self, ui_ref_id: str, tried_locators: list[str]):
        super().__init__(
            message=f"Could not find UI element: {ui_ref_id}",
            code="UI_NOT_FOUND",
            recoverable=True
        )
        self.ui_ref_id = ui_ref_id
        self.tried_locators = tried_locators
```

### 3.2 Exception Handling

```python
# ❌ Bad - catch-all
try:
    result = await do_something()
except Exception:
    pass  # Silent failure

# ❌ Bad - too broad
try:
    result = await do_something()
except Exception as e:
    logger.error(f"Error: {e}")
    raise

# ✅ Good - specific handling
try:
    result = await do_something()
except UINotFoundError as e:
    logger.warning(f"UI element not found: {e.ui_ref_id}")
    return await vision_fallback(e.ui_ref_id)
except TimeoutError:
    logger.warning("Operation timed out, retrying...")
    return await retry_with_backoff()
except AriaError as e:
    logger.error(f"ARIA error: {e}")
    raise
except Exception as e:
    logger.exception(f"Unexpected error: {e}")
    raise AriaError(f"Unexpected error: {e}") from e
```

### 3.3 Result Pattern (Alternative to Exceptions)

```python
from dataclasses import dataclass
from typing import TypeVar, Generic

T = TypeVar('T')

@dataclass
class Result(Generic[T]):
    success: bool
    value: T | None = None
    error: str | None = None
    
    @classmethod
    def ok(cls, value: T) -> "Result[T]":
        return cls(success=True, value=value)
    
    @classmethod
    def fail(cls, error: str) -> "Result[T]":
        return cls(success=False, error=error)

# Usage
async def match_job(jd: JobDescription) -> Result[MatchResult]:
    try:
        result = await matcher.match(jd)
        return Result.ok(result)
    except MatchingError as e:
        return Result.fail(str(e))

# Handling
result = await match_job(jd)
if result.success:
    print(f"Match score: {result.value.score}")
else:
    print(f"Matching failed: {result.error}")
```

---

## 4) Async Best Practices

### 4.1 Async All the Way

```python
# ❌ Bad - mixing sync and async
async def process():
    data = requests.get(url)  # Blocking!
    return data

# ✅ Good - async throughout
async def process():
    async with httpx.AsyncClient() as client:
        response = await client.get(url)
        return response.json()
```

### 4.2 Concurrent Execution

```python
# ❌ Bad - sequential when can be parallel
async def fetch_all(urls: list[str]):
    results = []
    for url in urls:
        result = await fetch(url)  # One at a time
        results.append(result)
    return results

# ✅ Good - parallel execution
async def fetch_all(urls: list[str]):
    tasks = [fetch(url) for url in urls]
    results = await asyncio.gather(*tasks)
    return results

# ✅ Better - with concurrency limit
async def fetch_all(urls: list[str], max_concurrent: int = 10):
    semaphore = asyncio.Semaphore(max_concurrent)
    
    async def fetch_with_limit(url: str):
        async with semaphore:
            return await fetch(url)
    
    tasks = [fetch_with_limit(url) for url in urls]
    return await asyncio.gather(*tasks)
```

### 4.3 Proper Cleanup

```python
# ❌ Bad - no cleanup
async def run():
    browser = await playwright.chromium.launch()
    page = await browser.new_page()
    # If exception here, browser stays open!
    await page.goto(url)

# ✅ Good - context manager cleanup
async def run():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        try:
            page = await browser.new_page()
            await page.goto(url)
        finally:
            await browser.close()
```

---

## 5) Type Hints

### 5.1 Always Use Type Hints

```python
# ❌ Bad
def process(data, options):
    ...

# ✅ Good
def process(
    data: list[dict[str, Any]],
    options: ProcessOptions | None = None
) -> ProcessResult:
    ...
```

### 5.2 Use Type Aliases

```python
# Complex types
UIRefId = str
CapabilityName = str
DomainId = str

SkillMap = dict[DomainId, list[Skill]]
PolicyMap = dict[DomainId, list[Policy]]

# Function signature is now readable
def load_skills(domain: DomainId) -> SkillMap:
    ...
```

### 5.3 Use Generics

```python
from typing import TypeVar, Generic

T = TypeVar('T')
E = TypeVar('E')

class Repository(Generic[T]):
    async def get(self, id: str) -> T | None: ...
    async def save(self, entity: T) -> None: ...
    async def delete(self, id: str) -> None: ...

class SkillRepository(Repository[Skill]):
    ...

class PolicyRepository(Repository[Policy]):
    ...
```

---

## 6) Testing Standards

### 6.1 Test Naming

```python
# Pattern: test_{method}_{scenario}_{expected_result}

def test_match_score_returns_100_when_all_skills_match():
    ...

def test_match_score_returns_0_when_no_skills_match():
    ...

def test_apply_raises_error_when_profile_is_none():
    ...
```

### 6.2 Arrange-Act-Assert

```python
def test_matcher_calculates_correct_score():
    # Arrange
    matcher = SkillMatcher()
    job_skills = ["Python", "Django", "PostgreSQL"]
    candidate_skills = ["Python", "Django"]
    
    # Act
    result = matcher.match(job_skills, candidate_skills)
    
    # Assert
    assert result.score == pytest.approx(66.7, rel=0.1)
    assert result.missing == ["PostgreSQL"]
```

### 6.3 Use Fixtures

```python
# conftest.py
import pytest

@pytest.fixture
def sample_profile():
    return CandidateProfile(
        name="John Doe",
        skills=[Skill(name="Python", level="expert")]
    )

@pytest.fixture
def sample_jd():
    return JobDescription(
        title="Software Engineer",
        required_skills=["Python", "Django"]
    )

# test file
def test_match(sample_profile, sample_jd):
    result = match(sample_profile, sample_jd)
    assert result.score > 0
```

### 6.4 Mock External Dependencies

```python
from unittest.mock import AsyncMock, patch

@pytest.mark.asyncio
async def test_brain_uses_llm_for_planning():
    # Mock LLM
    mock_llm = AsyncMock()
    mock_llm.generate.return_value = '{"steps": [...]}'
    
    brain = Brain(llm=mock_llm)
    
    await brain.generate_plan("Apply to job")
    
    mock_llm.generate.assert_called_once()
```

---

## 7) Documentation

### 7.1 Docstrings (Google Style)

```python
def calculate_match_score(
    job_skills: list[str],
    candidate_skills: list[str],
    weights: dict[str, float] | None = None
) -> MatchResult:
    """Calculate match score between job requirements and candidate skills.
    
    Uses a weighted overlap algorithm with optional semantic matching
    for related skills.
    
    Args:
        job_skills: List of required skills from job description.
        candidate_skills: List of candidate's skills from resume.
        weights: Optional skill category weights. Defaults to equal weights.
    
    Returns:
        MatchResult containing:
            - score: Float between 0-100
            - matched: List of matched skills
            - missing: List of unmatched required skills
    
    Raises:
        ValueError: If job_skills is empty.
        MatchingError: If semantic matching fails.
    
    Example:
        >>> result = calculate_match_score(
        ...     job_skills=["Python", "Django"],
        ...     candidate_skills=["Python", "FastAPI"]
        ... )
        >>> result.score
        75.0
    """
```

### 7.2 Module-Level Docstrings

```python
"""Brain module - Planning and reasoning for ARIA.

This module contains the core decision-making components:
- Brain: Main orchestrator for planning and execution
- Planner: Generates action plans from goals
- PolicyEngine: Evaluates safety policies

Example:
    brain = Brain(llm=ollama, memory=memory)
    plan = await brain.generate_plan("Apply to software engineer jobs")
    
See Also:
    - docs/architecture.md for system overview
    - docs/contracts-and-schemas.md for data models
"""
```

---

## 8) Code Review Checklist

قبل از merge، این موارد را چک کنید:

### 8.1 Functionality
- [ ] کد کاری که باید انجام دهد را انجام می‌دهد
- [ ] Edge cases handle شده‌اند
- [ ] Error handling مناسب است

### 8.2 Design
- [ ] از اصول SOLID پیروی شده
- [ ] Dependencies inject شده‌اند
- [ ] No god classes/functions

### 8.3 Readability
- [ ] نام‌گذاری معنادار
- [ ] Functions کوچک هستند (< 50 lines)
- [ ] Nesting کم است (< 3 levels)
- [ ] Comments توضیح "why" می‌دهند

### 8.4 Testing
- [ ] Unit tests اضافه شده‌اند
- [ ] Edge cases تست شده‌اند
- [ ] Mocks برای external dependencies

### 8.5 Types
- [ ] Type hints همه جا
- [ ] No `Any` بدون دلیل
- [ ] mypy بدون error

### 8.6 Documentation
- [ ] Docstrings برای public APIs
- [ ] README اگر لازم آپدیت شده
- [ ] CHANGELOG اگر لازم آپدیت شده

---

## 9) Tools

### 9.1 Linting & Formatting

```toml
# pyproject.toml
[tool.ruff]
line-length = 100
target-version = "py311"
select = [
    "E",    # pycodestyle errors
    "W",    # pycodestyle warnings
    "F",    # pyflakes
    "I",    # isort
    "B",    # flake8-bugbear
    "C4",   # flake8-comprehensions
    "UP",   # pyupgrade
]
ignore = [
    "E501",  # line too long (handled by formatter)
]

[tool.ruff.format]
quote-style = "double"
indent-style = "space"

[tool.mypy]
python_version = "3.11"
strict = true
warn_return_any = true
disallow_untyped_defs = true
```

### 9.2 Pre-commit Hooks

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.1.6
    hooks:
      - id: ruff
        args: [--fix]
      - id: ruff-format
  
  - repo: https://github.com/pre-commit/mirrors-mypy
    rev: v1.7.1
    hooks:
      - id: mypy
        additional_dependencies: [types-all]
  
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v4.5.0
    hooks:
      - id: trailing-whitespace
      - id: end-of-file-fixer
      - id: check-yaml
      - id: check-added-large-files
```

---

## 10) وابستگی به سندهای دیگر

- **Project Structure:** [project-structure.md](project-structure.md) — ساختار پوشه‌ها
- **Testing Strategy:** [testing-strategy.md](testing-strategy.md) — استراتژی تست

---

**خلاصه:**

> **SOLID** برای design، **Clean Code** برای readability، **Type Hints** همه جا، **Tests** برای اطمینان، **Tools** برای enforcement. هدف: کدی که ۶ ماه بعد هم قابل فهم باشد.
