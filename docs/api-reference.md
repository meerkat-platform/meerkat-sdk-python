# API Reference

Complete API documentation for the Meerkat Python SDK.

## Table of Contents

- [Module-Level Functions](#module-level-functions)
  - [init()](#init)
  - [get_client()](#get_client)
  - [flush()](#flush)
  - [trace (decorator)](#trace-decorator)
- [MeerkatClient Class](#meerkatclient-class)
  - [Initialization](#initialization)
  - [Trace Management](#trace-management)
  - [Span Management](#span-management)
  - [Query Methods](#query-methods)
  - [Async Methods](#async-methods)
  - [Lifecycle Methods](#lifecycle-methods)
- [Evaluators](#evaluators)
  - [Base Classes](#base-classes)
  - [Built-in Evaluators](#built-in-evaluators)
- [Backend Classes](#backend-classes)

---

## Module-Level Functions

These functions are the main entry points for using Meerkat. Import them directly from the `meerkat` module.

### init()

Initialize the Meerkat SDK and return a configured client instance.

```python
def init(
    api_key: Optional[str] = None,
    project_id: Optional[str] = None,
    base_url: Optional[str] = None,
    local: bool = False,
    **kwargs: Any,
) -> MeerkatClient
```

**Parameters:**

| Name | Type | Default | Description |
|------|------|---------|-------------|
| `api_key` | `Optional[str]` | `None` | API key for cloud mode. If not provided, reads from `MEERKAT_API_KEY` environment variable. If still not found, uses local mode. |
| `project_id` | `Optional[str]` | `None` | Project ID for organizing traces. Defaults to `MEERKAT_PROJECT_ID` env var or `"default"`. |
| `base_url` | `Optional[str]` | `None` | Custom API base URL. Defaults to `MEERKAT_BASE_URL` env var or `"https://api.meerkat.dev"`. |
| `local` | `bool` | `False` | Force local mode even if API key is set. |
| `**kwargs` | `Any` | - | Additional backend-specific options (see below). |

**Additional kwargs (Local Mode):**

| Name | Type | Default | Description |
|------|------|---------|-------------|
| `db_path` | `str` | `"~/.meerkat/meerkat.db"` | Custom database file path. |
| `buffer_size` | `int` | `100` | Number of operations to buffer before flushing. |
| `flush_interval_ms` | `int` | `100` | Auto-flush interval in milliseconds. |

**Returns:**
- `MeerkatClient`: Configured client instance.

**Examples:**

```python
import meerkat

# Local mode (automatic)
client = meerkat.init()

# Cloud mode with API key
client = meerkat.init(api_key="mk_your_api_key")

# Custom project
client = meerkat.init(
    api_key="mk_...",
    project_id="my-production-app"
)

# Local mode with custom database
client = meerkat.init(
    local=True,
    db_path="/custom/path/traces.db"
)

# High-throughput configuration
client = meerkat.init(
    buffer_size=500,
    flush_interval_ms=200
)
```

**Notes:**
- Call `init()` once at application startup
- Subsequent calls return the same client instance (singleton pattern)
- Auto-enables instrumentation for detected frameworks (LangChain, LangGraph, OpenAI, Anthropic)

---

### get_client()

Get the global Meerkat client instance.

```python
def get_client() -> MeerkatClient
```

**Returns:**
- `MeerkatClient`: The global client instance.

**Raises:**
- `RuntimeError`: If `init()` has not been called yet.

**Examples:**

```python
import meerkat

# Initialize first
meerkat.init()

# Later, get the client
client = meerkat.get_client()
```

---

### flush()

Flush any pending traces to storage.

```python
def flush() -> None
```

**Description:**
Ensures all buffered operations are persisted to the database or sent to the API. Useful before application exit.

**Examples:**

```python
import meerkat

meerkat.init()
# ... your application code ...
meerkat.flush()  # Ensure all traces are saved
```

---

### trace (decorator)

Decorator for automatically tracing function execution.

```python
@trace(
    name: Optional[str] = None,
    tags: Optional[List[str]] = None,
    metadata: Optional[Dict[str, Any]] = None,
)
```

**Parameters:**

| Name | Type | Default | Description |
|------|------|---------|-------------|
| `name` | `Optional[str]` | `None` | Trace name. Defaults to function name. |
| `tags` | `Optional[List[str]]` | `None` | Tags for categorization. |
| `metadata` | `Optional[Dict[str, Any]]` | `None` | Additional metadata. |

**Examples:**

```python
from meerkat import trace

@trace(name="process-data", tags=["etl", "production"])
def process_data(file_path: str):
    # Your code here
    return result

# Async functions
@trace(name="async-operation")
async def fetch_data(url: str):
    # Async code
    return data
```

---

## MeerkatClient Class

Main client for interacting with Meerkat. Get an instance via `meerkat.init()` or `meerkat.get_client()`.

### Initialization

```python
class MeerkatClient:
    def __init__(
        self,
        api_key: Optional[str] = None,
        project_id: Optional[str] = None,
        base_url: Optional[str] = None,
        local: bool = False,
        **kwargs: Any,
    )
```

**Note:** Use `meerkat.init()` instead of direct instantiation.

---

### Trace Management

#### trace()

Create a new trace.

```python
def trace(
    self,
    name: str,
    input_data: Optional[Dict[str, Any]] = None,
    tags: Optional[List[str]] = None,
    metadata: Optional[Dict[str, Any]] = None,
) -> str
```

**Parameters:**

| Name | Type | Default | Description |
|------|------|---------|-------------|
| `name` | `str` | Required | Trace name/identifier. |
| `input_data` | `Optional[Dict[str, Any]]` | `None` | Input data for the trace. |
| `tags` | `Optional[List[str]]` | `None` | Tags for categorization and filtering. |
| `metadata` | `Optional[Dict[str, Any]]` | `None` | Additional metadata (project, environment, etc.). |

**Returns:**
- `str`: Trace ID (UUID).

**Examples:**

```python
import meerkat

client = meerkat.init()

# Simple trace
trace_id = client.trace(name="data-processing")

# With input data
trace_id = client.trace(
    name="user-query",
    input_data={"query": "What is AI?", "user_id": "123"},
    tags=["production", "llm"],
    metadata={"environment": "prod", "version": "1.2.0"}
)
```

---

#### update_trace()

Update an existing trace with output data or error information.

```python
def update_trace(
    self,
    trace_id: str,
    output_data: Optional[Dict[str, Any]] = None,
    error: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None,
) -> None
```

**Parameters:**

| Name | Type | Default | Description |
|------|------|---------|-------------|
| `trace_id` | `str` | Required | Trace ID to update. |
| `output_data` | `Optional[Dict[str, Any]]` | `None` | Output/result data. |
| `error` | `Optional[str]` | `None` | Error message if trace failed. |
| `metadata` | `Optional[Dict[str, Any]]` | `None` | Additional metadata to merge. |

**Examples:**

```python
# Success case
client.update_trace(
    trace_id=trace_id,
    output_data={"result": "AI is...", "tokens": 150},
    metadata={"cost": 0.002}
)

# Error case
client.update_trace(
    trace_id=trace_id,
    error="API timeout after 30s"
)
```

---

#### get_trace()

Retrieve a trace by ID.

```python
def get_trace(self, trace_id: str) -> Dict[str, Any]
```

**Parameters:**

| Name | Type | Default | Description |
|------|------|---------|-------------|
| `trace_id` | `str` | Required | Trace ID to retrieve. |

**Returns:**
- `Dict[str, Any]`: Trace object with all fields.

**Raises:**
- `ValueError`: If trace not found.

**Example:**

```python
trace = client.get_trace("trace-uuid-123")
print(trace["name"])
print(trace["input_data"])
print(trace["created_at"])
```

---

#### list_traces()

List traces with optional filtering.

```python
def list_traces(
    self,
    limit: int = 100,
    offset: int = 0,
    tags: Optional[List[str]] = None,
    name: Optional[str] = None,
    created_at_gte: Optional[str] = None,
    created_at_lte: Optional[str] = None,
) -> List[Dict[str, Any]]
```

**Parameters:**

| Name | Type | Default | Description |
|------|------|---------|-------------|
| `limit` | `int` | `100` | Maximum number of traces to return. |
| `offset` | `int` | `0` | Number of traces to skip (pagination). |
| `tags` | `Optional[List[str]]` | `None` | Filter by tags (matches if ANY tag matches). |
| `name` | `Optional[str]` | `None` | Filter by trace name (exact match). |
| `created_at_gte` | `Optional[str]` | `None` | Filter by creation time >= (ISO 8601 format). |
| `created_at_lte` | `Optional[str]` | `None` | Filter by creation time <= (ISO 8601 format). |

**Returns:**
- `List[Dict[str, Any]]`: List of trace objects.

**Examples:**

```python
# Get recent traces
traces = client.list_traces(limit=10)

# Filter by tags
prod_traces = client.list_traces(tags=["production"])

# Filter by name
llm_traces = client.list_traces(name="llm-call")

# Date range filter
from datetime import datetime, timedelta

yesterday = (datetime.now() - timedelta(days=1)).isoformat()
recent_traces = client.list_traces(created_at_gte=yesterday)

# Pagination
page1 = client.list_traces(limit=50, offset=0)
page2 = client.list_traces(limit=50, offset=50)
```

---

### Span Management

Spans represent sub-operations within a trace (e.g., individual LLM calls, database queries, API requests).

#### add_span()

Add a span to an existing trace.

```python
def add_span(
    self,
    trace_id: str,
    name: str,
    span_type: str,
    input_data: Optional[Dict[str, Any]] = None,
    parent_span_id: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None,
) -> str
```

**Parameters:**

| Name | Type | Default | Description |
|------|------|---------|-------------|
| `trace_id` | `str` | Required | Parent trace ID. |
| `name` | `str` | Required | Span name. |
| `span_type` | `str` | Required | Span type: `"llm"`, `"tool"`, `"retriever"`, `"agent"`, `"custom"`. |
| `input_data` | `Optional[Dict[str, Any]]` | `None` | Input data for this span. |
| `parent_span_id` | `Optional[str]` | `None` | Parent span ID for nested spans. |
| `metadata` | `Optional[Dict[str, Any]]` | `None` | Additional metadata. |

**Returns:**
- `str`: Span ID (UUID).

**Examples:**

```python
# Add a span
span_id = client.add_span(
    trace_id=trace_id,
    name="gpt-4-call",
    span_type="llm",
    input_data={"prompt": "Explain AI", "model": "gpt-4"},
    metadata={"temperature": 0.7}
)

# Nested span
child_span_id = client.add_span(
    trace_id=trace_id,
    name="token-counting",
    span_type="tool",
    parent_span_id=span_id,
    input_data={"text": "..."}
)
```

---

#### update_span()

Update an existing span with output or error.

```python
def update_span(
    self,
    span_id: str,
    output_data: Optional[Dict[str, Any]] = None,
    error: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None,
) -> None
```

**Parameters:**

| Name | Type | Default | Description |
|------|------|---------|-------------|
| `span_id` | `str` | Required | Span ID to update. |
| `output_data` | `Optional[Dict[str, Any]]` | `None` | Output/result data. |
| `error` | `Optional[str]` | `None` | Error message if span failed. |
| `metadata` | `Optional[Dict[str, Any]]` | `None` | Additional metadata to merge. |

**Examples:**

```python
# Success
client.update_span(
    span_id=span_id,
    output_data={"response": "AI is...", "tokens": 120},
    metadata={"latency_ms": 850, "cost": 0.0015}
)

# Error
client.update_span(
    span_id=span_id,
    error="Rate limit exceeded"
)
```

---

### Query Methods

#### count_traces()

Count traces matching filters.

```python
def count_traces(
    self,
    tags: Optional[List[str]] = None,
    name: Optional[str] = None,
    created_at_gte: Optional[str] = None,
    created_at_lte: Optional[str] = None,
) -> int
```

**Returns:**
- `int`: Number of matching traces.

**Example:**

```python
# Count all traces
total = client.count_traces()

# Count production traces
prod_count = client.count_traces(tags=["production"])
```

---

### Context Manager

Use traces as context managers for automatic completion.

```python
from meerkat import trace_context

with client.trace_context(name="data-pipeline") as trace_id:
    # Your code here
    data = fetch_data()
    process_data(data)
# Trace is automatically completed when exiting context
```

**Note:** See [tracing.py](../meerkat/tracing.py) for implementation details.

---

### Async Methods

All synchronous methods have async equivalents. Use these for async/await code to avoid blocking the event loop.

#### trace_async()

```python
async def trace_async(
    self,
    name: str,
    input_data: Optional[Dict[str, Any]] = None,
    tags: Optional[List[str]] = None,
    metadata: Optional[Dict[str, Any]] = None,
) -> str
```

**Example:**

```python
import asyncio
import meerkat

async def main():
    client = meerkat.init()

    trace_id = await client.trace_async(
        name="async-operation",
        input_data={"query": "test"}
    )

    await client.update_trace_async(
        trace_id=trace_id,
        output_data={"result": "success"}
    )

asyncio.run(main())
```

#### Other Async Methods

All sync methods have async equivalents:
- `update_trace_async()`
- `add_span_async()`
- `update_span_async()`
- `get_trace_async()`
- `list_traces_async()`
- `flush_async()`

---

### Lifecycle Methods

#### flush()

Force flush all buffered operations to storage.

```python
def flush(self) -> None
```

**Example:**

```python
# Before exiting
client.flush()
```

#### close()

Close the client and clean up resources.

```python
def close(self) -> None
```

**Example:**

```python
# At application shutdown
client.close()
```

---

## Evaluators

Evaluators test AI output quality. See [evaluators guide](../README.md#-evaluators) for detailed usage.

### Base Classes

#### Evaluator

Abstract base class for all evaluators.

```python
from meerkat.evaluators.base import Evaluator, EvaluationResult
```

**Methods:**
- `evaluate(test_case: Dict[str, Any], output: Dict[str, Any]) -> EvaluationResult`

#### EvaluationResult

```python
@dataclass
class EvaluationResult:
    score: float  # 0.0 to 1.0
    passed: bool
    reason: str
    metadata: Optional[Dict[str, Any]] = None
```

---

### Built-in Evaluators

#### ExactMatchEvaluator

Check if output exactly matches expected value.

```python
from meerkat.evaluators import ExactMatchEvaluator

evaluator = ExactMatchEvaluator(
    expected="Hello, World!",
    field=None  # Optional: extract from dict
)

result = evaluator.evaluate(
    test_case={},
    output="Hello, World!"
)
print(result.passed)  # True
print(result.score)   # 1.0
```

#### ContainsEvaluator

Check if output contains a substring or value.

```python
from meerkat.evaluators import ContainsEvaluator

evaluator = ContainsEvaluator(
    expected="error",
    case_sensitive=False
)

result = evaluator.evaluate(
    test_case={},
    output="System Error: Connection failed"
)
print(result.passed)  # True
```

#### RegexEvaluator

Match output against regex pattern.

```python
from meerkat.evaluators import RegexEvaluator

# Email validation
evaluator = RegexEvaluator(
    pattern=r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
)

result = evaluator.evaluate(
    test_case={},
    output="user@example.com"
)
print(result.passed)  # True
```

#### LatencyEvaluator

Check if execution time is within threshold.

```python
from meerkat.evaluators import LatencyEvaluator

evaluator = LatencyEvaluator(
    max_latency_ms=1000,  # 1 second
    field="latency_ms"
)

result = evaluator.evaluate(
    test_case={},
    output={"latency_ms": 750, "result": "..."}
)
print(result.passed)  # True
print(result.score)   # 1.0 (within budget)
```

#### CostEvaluator

Check if cost is within budget.

```python
from meerkat.evaluators import CostEvaluator

evaluator = CostEvaluator(
    max_cost=0.10,  # $0.10
    field="cost"
)

result = evaluator.evaluate(
    test_case={},
    output={"cost": 0.05}
)
print(result.passed)  # True
print(result.metadata["budget_percentage"])  # 50.0
```

---

## Backend Classes

Advanced users can implement custom backends.

### LocalBackend

SQLite-based local storage.

```python
from meerkat.local.backend import LocalBackend

backend = LocalBackend(
    db_path="custom.db",
    project_id="my-project",
    buffer_size=100,
    flush_interval_ms=100
)
```

### CloudBackend

HTTP API client for cloud mode.

```python
from meerkat.cloud.backend import CloudBackend

backend = CloudBackend(
    api_key="mk_...",
    project_id="my-project",
    base_url="https://api.meerkat.dev"
)
```

**Note:** Cloud infrastructure is under development.

---

## Type Annotations

All public APIs include complete type annotations. Use a type checker like `mypy` for compile-time validation:

```python
from typing import Dict, Any, List

import meerkat

client = meerkat.init()
trace_id: str = client.trace(name="test")
traces: List[Dict[str, Any]] = client.list_traces()
```

---

## Error Handling

Common exceptions:

```python
import meerkat

try:
    client = meerkat.get_client()
except RuntimeError as e:
    # Not initialized yet
    print("Call meerkat.init() first")

try:
    trace = client.get_trace("invalid-id")
except ValueError as e:
    # Trace not found
    print(f"Trace not found: {e}")
```

---

## Next Steps

- **[Getting Started Guide](./getting-started.md)**: Quick start tutorial
- **[Auto-Instrumentation](./auto-instrumentation.md)**: Framework-specific setup
- **[Configuration](./configuration.md)**: Advanced configuration options
- **[Examples](../examples/)**: Working code examples

---

**Version:** 0.1.0
**Last Updated:** 2025-01-31
