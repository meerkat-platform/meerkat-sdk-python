# CLAUDE.md - Meerkat Python SDK

This file provides guidance to Claude Code when working with the Meerkat Python SDK.

## 📦 Repository: meerkat-sdk-python

**Purpose**: Official Python SDK for Meerkat platform with auto-instrumentation for LangChain, LangGraph, OpenAI, and Anthropic.

**GitHub**: https://github.com/meerkat-platform/meerkat-sdk-python

## 🛠️ Technology Stack

| Component | Technology | Version |
|-----------|------------|---------|
| **Language** | Python | 3.9+ |
| **Package Manager** | pip/setuptools | - |
| **Testing** | pytest | 7.4+ |
| **Linting** | ruff | 0.1+ |
| **Formatting** | black | 23+ |
| **Type Checking** | mypy | 1.7+ |
| **Local Storage** | SQLite | 3.x |
| **HTTP Client** | httpx | 0.25+ |
| **Data Validation** | pydantic | 2.0+ |

## 📁 Project Structure

```
meerkat-sdk-python/
├── meerkat/                    # Main package
│   ├── __init__.py            # Public API: init(), trace(), get_client()
│   ├── client.py              # MeerkatClient (dual backend)
│   ├── tracing.py             # @trace decorator, trace_context()
│   ├── cli.py                 # CLI commands
│   ├── auto/                  # Auto-instrumentation modules
│   │   ├── __init__.py
│   │   ├── langchain.py       # LangChain callback handler
│   │   ├── langgraph.py       # LangGraph monkey patching
│   │   ├── openai.py          # OpenAI SDK interceptors
│   │   └── anthropic.py       # Anthropic/Claude interceptors
│   ├── local/                 # Local mode (SQLite)
│   │   ├── __init__.py
│   │   └── backend.py         # LocalBackend implementation
│   ├── cloud/                 # Cloud mode (HTTP API)
│   │   ├── __init__.py
│   │   └── backend.py         # CloudBackend implementation
│   ├── evaluators/            # Built-in evaluators
│   │   └── __init__.py
│   └── utils/                 # Utility functions
│       └── __init__.py
├── tests/                     # Test suite
│   ├── conftest.py           # Pytest fixtures
│   ├── test_client.py        # Client tests
│   ├── test_tracing.py       # Tracing tests
│   └── auto/                 # Auto-instrumentation tests
├── examples/                  # Usage examples
│   └── basic_usage.py
├── docs/                      # Additional documentation
├── pyproject.toml            # Project configuration
├── Makefile                   # Development commands
├── .gitignore
├── .pre-commit-config.yaml
├── LICENSE
├── README.md
├── CONTRIBUTING.md
└── CLAUDE.md                  # This file
```

## 🌿 Git Workflow

### Branches

- **master**: Stable, production-ready code
- **develop**: Integration branch, latest development
- **feature/**: New features (e.g., `feature/llama-index-support`)
- **fix/**: Bug fixes (e.g., `fix/memory-leak-in-tracing`)
- **docs/**: Documentation updates

### Workflow

```bash
# Start new feature
git checkout develop
git pull origin develop
git checkout -b feature/my-feature

# Develop, commit, push
git add .
git commit -m "feat(auto): add LlamaIndex auto-instrumentation"
git push -u origin feature/my-feature

# Create PR to develop
# After merge, delete branch
git checkout develop
git pull origin develop
git branch -d feature/my-feature
```

### Commit Conventions

```
feat(scope): add new feature
fix(scope): fix bug
docs(scope): update documentation
test(scope): add tests
refactor(scope): refactor code
chore(scope): maintenance tasks
```

**Scopes**: `auto`, `client`, `tracing`, `local`, `cloud`, `cli`, `tests`, `docs`

## 🚀 Development Setup

### Quick Start

```bash
# Clone repository
git clone https://github.com/meerkat-platform/meerkat-sdk-python.git
cd meerkat-sdk-python

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install with dev dependencies
pip install -e ".[dev,all]"

# Install pre-commit hooks
pre-commit install

# Run tests
make test

# Run linter
make lint
```

### Makefile Commands

```bash
make install          # Install package
make install-dev      # Install with dev dependencies
make test             # Run tests
make test-cov         # Run tests with coverage
make lint             # Run linter (ruff)
make format           # Format code (black + isort)
make type-check       # Run type checker (mypy)
make check-all        # Run all checks
make clean            # Clean build artifacts
make build            # Build distribution
make publish          # Publish to PyPI
```

## 🧪 Testing Guidelines

### Running Tests

```bash
# All tests
pytest

# With coverage
pytest --cov=meerkat --cov-report=html

# Specific file
pytest tests/test_client.py

# Specific test
pytest tests/test_client.py::test_create_trace

# Verbose mode
pytest -v -s
```

### Writing Tests

```python
# tests/test_my_feature.py

import pytest
from meerkat import init, trace

def test_my_feature(local_client):
    """Test description."""
    # Arrange
    client = local_client

    # Act
    result = client.some_method()

    # Assert
    assert result is not None
```

### Test Coverage Requirements

- **Minimum coverage**: 90%
- **Critical paths**: 100% coverage
- Test both success and error cases
- Mock external APIs (OpenAI, Anthropic, etc.)

### Available Fixtures

- `local_client`: Meerkat client with temporary SQLite database
- `temp_db_path`: Temporary database path
- `clean_meerkat_env`: Clean environment variables

## 🎯 Common Development Tasks

### Adding Auto-Instrumentation for New Framework

**Example**: Adding LlamaIndex support

```bash
# 1. Create new file
touch meerkat/auto/llamaindex.py

# 2. Implement setup() function
# See meerkat/auto/langchain.py as example

# 3. Add to client.py detection
# In client._setup_auto_instrumentation():
try:
    from meerkat.auto import llamaindex
    llamaindex.setup(self)
    print("   ✓ LlamaIndex auto-instrumentation enabled")
except ImportError:
    pass

# 4. Write tests
touch tests/auto/test_llamaindex.py

# 5. Update documentation
# Update README.md with new framework in supported list

# 6. Add optional dependency
# In pyproject.toml:
llamaindex = ["llama-index>=0.9.0"]
```

**Template for auto-instrumentation**:

```python
# meerkat/auto/framework_name.py

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from meerkat.client import MeerkatClient


def setup(client: "MeerkatClient") -> None:
    """
    Setup auto-instrumentation for FrameworkName.

    Args:
        client: Meerkat client instance.
    """
    try:
        import framework_name

        # Store original method
        original_method = framework_name.SomeClass.method

        def traced_method(*args: Any, **kwargs: Any) -> Any:
            """Traced wrapper."""
            trace_id = client.trace(
                name=f"framework.operation",
                input_data={"args": args, "kwargs": kwargs},
                metadata={"framework": "framework_name"},
            )

            try:
                result = original_method(*args, **kwargs)
                client.update_trace(trace_id=trace_id, output_data=result)
                return result
            except Exception as e:
                client.update_trace(trace_id=trace_id, error=str(e))
                raise

        # Monkey patch
        framework_name.SomeClass.method = traced_method

    except ImportError as e:
        raise ImportError(
            f"Failed to setup: {e}. "
            "Install with: pip install 'meerkat-ai[framework_name]'"
        )
```

### Adding New Backend Method

**Example**: Adding `delete_trace()` method

```bash
# 1. Add to LocalBackend
# In meerkat/local/backend.py:

def delete_trace(self, trace_id: str) -> None:
    """Delete a trace by ID."""
    cursor = self.conn.cursor()
    cursor.execute("DELETE FROM traces WHERE id = ?", (trace_id,))
    cursor.execute("DELETE FROM spans WHERE trace_id = ?", (trace_id,))
    self.conn.commit()

# 2. Add to CloudBackend
# In meerkat/cloud/backend.py:

def delete_trace(self, trace_id: str) -> None:
    """Delete a trace via API."""
    # TODO: Implement HTTP DELETE to /v1/traces/{trace_id}
    raise NotImplementedError("Cloud backend not yet implemented")

# 3. Add to MeerkatClient
# In meerkat/client.py:

def delete_trace(self, trace_id: str) -> None:
    """Delete a trace by ID."""
    self.backend.delete_trace(trace_id)

# 4. Write tests
# In tests/test_client.py:

def test_delete_trace(local_client):
    """Test deleting a trace."""
    trace_id = local_client.trace(name="test")
    local_client.delete_trace(trace_id)

    with pytest.raises(ValueError):
        local_client.get_trace(trace_id)
```

### Adding CLI Command

```bash
# In meerkat/cli.py:

def cmd_export() -> None:
    """Export traces to JSON."""
    # Implementation
    pass

def main() -> None:
    """Main CLI entry point."""
    # Add to command dispatch
    elif command == "export":
        cmd_export()
```

## 📝 Code Style Guidelines

### Python Style

- **Formatting**: Black (line length 100)
- **Imports**: isort with black profile
- **Linting**: Ruff
- **Type hints**: Required for all public APIs
- **Docstrings**: Google style

### Example Code

```python
from typing import Any, Dict, List, Optional


def create_trace(
    name: str,
    input_data: Optional[Dict[str, Any]] = None,
    tags: Optional[List[str]] = None,
) -> str:
    """
    Create a new trace.

    This function creates a trace and stores it in the backend.

    Args:
        name: Trace name/identifier.
        input_data: Optional input data dictionary.
        tags: Optional list of tags for categorization.

    Returns:
        Trace ID (UUID string).

    Raises:
        ValueError: If name is empty.

    Examples:
        >>> trace_id = create_trace("my-operation")
        >>> trace_id = create_trace(
        ...     name="data-processing",
        ...     input_data={"file": "data.csv"},
        ...     tags=["etl", "production"]
        ... )
    """
    if not name:
        raise ValueError("Trace name cannot be empty")

    # Implementation
    pass
```

## 🔍 Debugging Tips

### Enable Debug Logging

```python
import logging

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger("meerkat")
logger.setLevel(logging.DEBUG)
```

### Inspect SQLite Database

```bash
# Open database
sqlite3 ~/.meerkat/meerkat.db

# Useful queries
SELECT COUNT(*) FROM traces;
SELECT * FROM traces ORDER BY created_at DESC LIMIT 10;
SELECT * FROM spans WHERE trace_id = 'abc-123';

# Schema inspection
.schema traces
.schema spans
```

### Common Issues

**Issue**: Tests failing with "database is locked"
**Solution**: Ensure each test uses `temp_db_path` fixture

**Issue**: Import errors when running tests
**Solution**: Install package in editable mode: `pip install -e .`

**Issue**: Pre-commit hooks failing
**Solution**: Run `make format` before committing

## 📚 Key Files to Understand

1. **`meerkat/__init__.py`**: Public API surface
2. **`meerkat/client.py`**: Core client implementation
3. **`meerkat/tracing.py`**: Decorator and context manager logic
4. **`meerkat/local/backend.py`**: SQLite storage implementation
5. **`meerkat/auto/langchain.py`**: Example auto-instrumentation

## 🚢 Release Process

```bash
# 1. Update version in pyproject.toml
# 2. Update CHANGELOG.md
# 3. Commit and tag
git checkout master
git merge develop
git commit -m "chore: bump version to 0.2.0"
git tag v0.2.0
git push && git push --tags

# 4. GitHub Action will auto-build and publish to PyPI
```

## ⚠️ Important Notes

1. **Backward compatibility**: SDK must maintain semver compatibility
2. **Performance**: Local mode overhead must be <1ms per trace
3. **Privacy**: Local data never leaves user's machine
4. **Dependencies**: Keep optional dependencies truly optional
5. **Error handling**: Fail gracefully if not initialized

## 📞 Getting Help

- **Issues**: https://github.com/meerkat-platform/meerkat-sdk-python/issues
- **Discussions**: https://github.com/meerkat-platform/meerkat-sdk-python/discussions
- **Contributing**: See CONTRIBUTING.md

---

**Repository Owner**: meerkat-platform
**Primary Language**: Python
**License**: MIT
**Status**: Active Development (Phase 1 MVP)
