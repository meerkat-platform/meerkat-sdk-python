"""
Pytest configuration and fixtures for Meerkat tests.
"""

import os
import tempfile
from collections.abc import Generator

import pytest


@pytest.fixture
def temp_db_path() -> Generator[str, None, None]:
    """Provide a temporary database path for testing."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name

    yield db_path

    # Cleanup
    try:
        os.unlink(db_path)
    except OSError:
        pass


@pytest.fixture
def clean_meerkat_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Clean Meerkat environment variables and set dummy API keys for testing."""
    monkeypatch.delenv("MEERKAT_API_KEY", raising=False)
    monkeypatch.delenv("MEERKAT_PROJECT_ID", raising=False)
    monkeypatch.delenv("MEERKAT_BASE_URL", raising=False)

    # Set dummy API keys for auto-instrumentation setup
    monkeypatch.setenv("OPENAI_API_KEY", "test-dummy-key-for-testing")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-dummy-key-for-testing")


@pytest.fixture(autouse=True)
def reset_global_client() -> Generator[None, None, None]:
    """Reset global client between tests."""
    import meerkat

    # Store original client
    original_client = meerkat._client

    yield

    # Restore and cleanup
    if meerkat._client is not None:
        try:
            meerkat._client.close()
        except Exception:
            pass
    meerkat._client = original_client


@pytest.fixture
def local_client(temp_db_path: str, clean_meerkat_env: None):
    """Provide a local Meerkat client with temporary database."""
    import meerkat

    client = meerkat.init(local=True, db_path=temp_db_path)

    yield client

    client.close()
