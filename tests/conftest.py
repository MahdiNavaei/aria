import asyncio
import uuid
import warnings
from pathlib import Path

import pytest
from dotenv import load_dotenv

load_dotenv(".env.test")

warnings.filterwarnings(
    "ignore",
    message="'aifc' is deprecated and slated for removal in Python 3.13",
    category=DeprecationWarning,
)
warnings.filterwarnings(
    "ignore",
    message="'audioop' is deprecated and slated for removal in Python 3.13",
    category=DeprecationWarning,
)


@pytest.fixture(scope="session")
def event_loop():
    """Create an event loop for async tests."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    yield loop
    loop.close()


@pytest.fixture(scope="session")
def project_root():
    """Return project root directory."""
    return Path(__file__).parent.parent


@pytest.fixture
def temp_dir(tmp_path):
    """Temporary directory for test files."""
    return tmp_path


@pytest.fixture
def mock_session_id():
    """Generate unique session ID for tests."""
    return f"test_{uuid.uuid4().hex[:8]}"


@pytest.fixture
def isolated_checkpoint_home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Keep checkpoint writes and singleton state inside the current test."""
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    monkeypatch.setattr("aria.core.resilience.checkpoint._checkpoint_manager", None)
    return home
