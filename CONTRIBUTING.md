# Contributing to Meerkat Python SDK

Thank you for your interest in contributing to Meerkat! 🦊

## 🚀 Getting Started

### Prerequisites

- Python 3.9 or higher
- Git
- pip or poetry

### Setup Development Environment

```bash
# Clone the repository
git clone https://github.com/meerkat-ai/meerkat-sdk-python.git
cd meerkat-sdk-python

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install with dev dependencies
pip install -e ".[dev,all]"

# Install pre-commit hooks
pre-commit install
```

## 🧪 Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=meerkat --cov-report=html

# Run specific test file
pytest tests/test_client.py

# Run with verbose output
pytest -v -s
```

## ✨ Code Style

We use automated tools to maintain code quality:

### Formatting

```bash
# Format code with Black
black meerkat tests examples

# Check formatting
black --check meerkat tests
```

### Linting

```bash
# Lint with Ruff
ruff check meerkat tests

# Fix auto-fixable issues
ruff check --fix meerkat tests
```

### Type Checking

```bash
# Type check with mypy
mypy meerkat
```

### Pre-commit Hooks

All checks run automatically on commit:

```bash
# Run manually
pre-commit run --all-files
```

## 📝 Commit Messages

We follow [Conventional Commits](https://www.conventionalcommits.org/):

```
<type>(<scope>): <description>

[optional body]

[optional footer]
```

**Types:**
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `style`: Code style changes (formatting, etc.)
- `refactor`: Code refactoring
- `test`: Adding or updating tests
- `chore`: Maintenance tasks

**Examples:**
```
feat(auto): add LlamaIndex auto-instrumentation
fix(client): handle connection errors gracefully
docs: update installation instructions
test(tracing): add async decorator tests
```

## 🌿 Branching Strategy

- `main` - Stable, production-ready code
- `develop` - Development branch for integration
- `feature/*` - New features
- `fix/*` - Bug fixes
- `docs/*` - Documentation updates

**Workflow:**
1. Create feature branch from `develop`
2. Make changes and commit
3. Push and open PR to `develop`
4. After review and approval, merge to `develop`
5. Periodically merge `develop` to `main` for releases

## 🔧 Making Changes

### Adding a New Feature

1. **Create an issue** describing the feature
2. **Create a branch**: `git checkout -b feature/your-feature`
3. **Implement the feature** with tests
4. **Update documentation** if needed
5. **Run tests and linters**
6. **Commit and push**
7. **Open a Pull Request**

### Fixing a Bug

1. **Create an issue** describing the bug (if not exists)
2. **Create a branch**: `git checkout -b fix/bug-description`
3. **Write a failing test** that reproduces the bug
4. **Fix the bug**
5. **Verify tests pass**
6. **Commit and push**
7. **Open a Pull Request**

### Adding Auto-instrumentation for a New Framework

1. Create `meerkat/auto/framework_name.py`
2. Implement `setup(client)` function
3. Add framework detection in `client.py`
4. Write tests in `tests/auto/test_framework_name.py`
5. Update documentation
6. Add optional dependency to `pyproject.toml`

Example structure:
```python
# meerkat/auto/framework_name.py

def setup(client):
    """Setup auto-instrumentation for FrameworkName."""
    try:
        import framework_name

        # Monkey patch framework
        original_method = framework_name.SomeClass.method

        def traced_method(*args, **kwargs):
            trace_id = client.trace(...)
            try:
                result = original_method(*args, **kwargs)
                client.update_trace(trace_id, output_data=result)
                return result
            except Exception as e:
                client.update_trace(trace_id, error=str(e))
                raise

        framework_name.SomeClass.method = traced_method

    except ImportError as e:
        raise ImportError(f"Failed to setup: {e}")
```

## 📚 Documentation

- Update docstrings for all public APIs
- Follow Google style docstrings
- Update README.md if adding major features
- Add examples in `examples/` directory
- Update type hints

Example docstring:
```python
def trace(
    name: str,
    metadata: Optional[Dict[str, Any]] = None,
) -> str:
    """
    Create a new trace.

    Args:
        name: Trace name/identifier.
        metadata: Optional metadata dictionary.

    Returns:
        Trace ID.

    Raises:
        ValueError: If name is empty.

    Examples:
        >>> client = meerkat.init()
        >>> trace_id = client.trace("my-operation")
        >>> print(trace_id)
        'abc-123'
    """
```

## 🧪 Testing Guidelines

### Test Structure

```
tests/
├── __init__.py
├── conftest.py              # Pytest fixtures
├── test_client.py           # Client tests
├── test_tracing.py          # Tracing tests
├── auto/
│   ├── test_langchain.py
│   ├── test_langgraph.py
│   └── test_openai.py
└── integration/             # Integration tests
```

### Writing Tests

```python
import pytest
from meerkat import init, trace

def test_trace_decorator():
    """Test that @trace decorator captures function execution."""
    client = init()

    @trace
    def sample_function(x: int) -> int:
        return x * 2

    result = sample_function(5)

    assert result == 10

    # Verify trace was created
    traces = client.list_traces()
    assert len(traces) == 1
    assert traces[0]["name"] == "sample_function"
```

### Test Coverage

- Aim for >90% code coverage
- Test happy paths and error cases
- Test async and sync functions
- Mock external APIs (OpenAI, Anthropic, etc.)

## 🔍 Code Review

When reviewing PRs, check for:

- [ ] Code follows style guidelines
- [ ] Tests are included and passing
- [ ] Documentation is updated
- [ ] No breaking changes (or clearly documented)
- [ ] Type hints are correct
- [ ] Error handling is appropriate
- [ ] Performance considerations

## 📦 Release Process

Releases are automated via GitHub Actions:

1. Update version in `pyproject.toml`
2. Update CHANGELOG.md
3. Commit: `chore: bump version to X.Y.Z`
4. Tag: `git tag vX.Y.Z`
5. Push: `git push && git push --tags`
6. GitHub Action builds and publishes to PyPI

## 🤝 Community

- **GitHub Issues**: Bug reports and feature requests
- **GitHub Discussions**: Questions and ideas
- **Discord**: Real-time chat (link TBD)
- **Twitter**: [@meerkat_ai](https://twitter.com/meerkat_ai)

## 📜 Code of Conduct

Be respectful, inclusive, and professional. We follow the [Contributor Covenant](https://www.contributor-covenant.org/).

## ❓ Questions?

- Check existing [Issues](https://github.com/meerkat-ai/meerkat-sdk-python/issues)
- Ask in [Discussions](https://github.com/meerkat-ai/meerkat-sdk-python/discussions)
- Reach out on Discord

---

Thank you for contributing to Meerkat! 🦊
