# Auto-Instrumentation Guide

**Auto-instrumentation** is Meerkat's killer feature: add two lines of code and get complete observability for your LLM applications.

## Table of Contents

- [Overview](#overview)
- [How It Works](#how-it-works)
- [Supported Frameworks](#supported-frameworks)
  - [LangChain](#langchain)
  - [LangGraph](#langgraph)
  - [OpenAI](#openai)
  - [Anthropic](#anthropic)
- [Configuration](#configuration)
- [Troubleshooting](#troubleshooting)
- [Adding New Framework Support](#adding-new-framework-support)

---

## Overview

Auto-instrumentation automatically traces operations from supported frameworks **without modifying your existing code**. Simply initialize Meerkat before importing your framework:

```python
import meerkat
meerkat.init()  # Must be first!

# Your existing code works unchanged
from langchain import ...
```

Meerkat uses **monkey patching** to intercept framework calls and automatically create traces and spans.

---

## How It Works

When you call `meerkat.init()`, it:

1. **Detects installed frameworks** by attempting to import them
2. **Patches key functions/methods** with tracing wrappers
3. **Preserves original behavior** while adding observability

**Example: LangChain Patching**

```python
# Original LangChain code
chain.run("query")  # No tracing

# After meerkat.init()
meerkat.init()
chain.run("query")  # Automatically traced!
```

Under the hood, Meerkat wraps `chain.run()` to:
1. Create a trace before execution
2. Call the original `run()` method
3. Update the trace with results
4. Handle errors gracefully

---

## Supported Frameworks

### LangChain

**Status:** ✅ Full Support

**Auto-traced operations:**
- LLM calls (`llm.predict()`, `llm.generate()`)
- Chain execution (`chain.run()`, `chain.invoke()`)
- Agent runs (`agent.run()`)
- Custom callbacks (via `MeerkatCallbackHandler`)

**Installation:**

```bash
pip install meerkat-ai[langchain]
```

**Usage:**

```python
import meerkat
meerkat.init()  # Initialize before importing LangChain

from langchain.llms import OpenAI
from langchain.chains import LLMChain
from langchain.prompts import PromptTemplate

llm = OpenAI(temperature=0.7)
prompt = PromptTemplate(
    input_variables=["topic"],
    template="Write a haiku about {topic}"
)
chain = LLMChain(llm=llm, prompt=prompt)

# Automatically traced!
result = chain.run("sunrise")
```

**What gets captured:**
- Input prompt and variables
- LLM model and parameters
- Output text
- Token usage (if available)
- Latency
- Errors

**Callback Handler (Alternative Approach):**

For more control, use the explicit callback handler:

```python
from meerkat.auto.langchain import MeerkatCallbackHandler

client = meerkat.init()
callback = MeerkatCallbackHandler(client)

chain.run("query", callbacks=[callback])
```

---

### LangGraph

**Status:** ✅ Full Support

**Auto-traced operations:**
- Graph compilation
- Node execution
- State transitions
- Edge traversal

**Installation:**

```bash
pip install meerkat-ai[langchain]  # LangGraph is included
```

**Usage:**

```python
import meerkat
meerkat.init()

from langgraph.graph import StateGraph, END

# Define your graph
workflow = StateGraph(AgentState)
workflow.add_node("agent", agent_node)
workflow.add_node("action", action_node)
workflow.add_edge("agent", "action")
workflow.add_conditional_edges("action", should_continue)

app = workflow.compile()

# Automatically traced!
result = app.invoke({"messages": [HumanMessage(content="Hello")]})
```

**What gets captured:**
- Graph structure
- Node inputs and outputs
- State changes
- Execution path
- Duration per node
- Errors and retries

---

### OpenAI

**Status:** ✅ Full Support

**Auto-traced operations:**
- Chat completions (`client.chat.completions.create()`)
- Text completions (legacy)
- Streaming responses
- Function/tool calls

**Installation:**

```bash
pip install meerkat-ai[all]
```

**Usage:**

```python
import meerkat
meerkat.init()

from openai import OpenAI

client = OpenAI()

# Automatically traced!
response = client.chat.completions.create(
    model="gpt-4",
    messages=[{"role": "user", "content": "Hello!"}]
)
```

**What gets captured:**
- Model name
- Messages (input)
- Response content
- Token usage (prompt + completion)
- Finish reason
- Function/tool calls
- Cost estimation
- Latency

**Streaming Support:**

```python
# Streaming is also traced
stream = client.chat.completions.create(
    model="gpt-4",
    messages=[{"role": "user", "content": "Count to 10"}],
    stream=True
)

for chunk in stream:
    print(chunk.choices[0].delta.content, end="")
# Complete response captured in trace
```

---

### Anthropic

**Status:** ✅ Full Support

**Auto-traced operations:**
- Message API (`client.messages.create()`)
- Streaming messages
- Tool use

**Installation:**

```bash
pip install meerkat-ai[all]
```

**Usage:**

```python
import meerkat
meerkat.init()

from anthropic import Anthropic

client = Anthropic()

# Automatically traced!
message = client.messages.create(
    model="claude-3-5-sonnet-20241022",
    max_tokens=1024,
    messages=[{"role": "user", "content": "Hello, Claude!"}]
)
```

**What gets captured:**
- Model name
- Messages (input)
- Response content
- Token usage
- Stop reason
- Tool use (if applicable)
- Cost estimation
- Latency

---

## Configuration

### Initialization Order

**CRITICAL:** Call `meerkat.init()` **before** importing frameworks:

```python
# ✅ CORRECT
import meerkat
meerkat.init()

from langchain import ...
from openai import OpenAI

# ❌ WRONG
from langchain import ...
import meerkat
meerkat.init()  # Too late! LangChain already imported
```

### Disabling Auto-Instrumentation

To disable auto-instrumentation for specific frameworks:

```python
# Currently not supported - all detected frameworks are instrumented
# Workaround: Use manual tracing instead
```

### Selective Instrumentation

If you only want to trace specific operations:

```python
# Don't call init() - use manual tracing
client = meerkat.MeerkatClient(...)

@client.trace(name="my-operation")
def my_function():
    # Only this is traced
    pass
```

---

## Troubleshooting

### Issue: Auto-instrumentation not working

**Symptoms:**
- No traces appearing in UI
- `meerkat.init()` runs but nothing gets traced

**Solutions:**

1. **Check initialization order:**
   ```python
   import meerkat
   meerkat.init()  # MUST be before framework imports
   from langchain import ...
   ```

2. **Verify framework installation:**
   ```bash
   pip install meerkat-ai[langchain]  # or [all]
   ```

3. **Check console output:**
   ```python
   meerkat.init()
   # Should print:
   # ✓ LangChain auto-instrumentation enabled
   # ✓ OpenAI auto-instrumentation enabled
   ```

4. **Verify trace creation:**
   ```bash
   meerkat list  # Should show traces
   ```

---

### Issue: Import errors

**Symptoms:**
```
ImportError: cannot import name 'MeerkatCallbackHandler' from 'meerkat.auto.langchain'
```

**Solutions:**

Install the framework-specific extra:
```bash
pip install meerkat-ai[langchain]
# or
pip install meerkat-ai[all]
```

---

### Issue: Traces missing data

**Symptoms:**
- Traces created but missing input/output
- Token counts showing as 0

**Causes:**
- Framework not returning expected data structure
- Streaming responses not being aggregated

**Solutions:**

1. **Use latest SDK version:**
   ```bash
   pip install --upgrade meerkat-ai
   ```

2. **Report missing data:** File an issue with example code

---

### Issue: Performance degradation

**Symptoms:**
- Application slower after enabling tracing
- High memory usage

**Solutions:**

1. **Increase buffer size:**
   ```python
   meerkat.init(buffer_size=500, flush_interval_ms=200)
   ```

2. **Disable for performance-critical sections:**
   ```python
   # Temporarily disable (future feature)
   # with meerkat.disable_tracing():
   #     # High-performance code
   #     pass
   ```

---

## Adding New Framework Support

Want to add auto-instrumentation for a new framework? Follow this guide.

### Step 1: Create Instrumentation Module

Create `meerkat/auto/your_framework.py`:

```python
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from meerkat.client import MeerkatClient


def setup(client: "MeerkatClient") -> None:
    """
    Setup auto-instrumentation for YourFramework.

    Args:
        client: Meerkat client instance.
    """
    try:
        import your_framework

        # Store original method
        original_method = your_framework.SomeClass.method

        def traced_method(*args: Any, **kwargs: Any) -> Any:
            """Traced wrapper."""
            trace_id = client.trace(
                name=f"your_framework.{method_name}",
                input_data={"args": args, "kwargs": kwargs},
                metadata={"framework": "your_framework"},
            )

            try:
                result = original_method(*args, **kwargs)
                client.update_trace(trace_id=trace_id, output_data={"result": result})
                return result
            except Exception as e:
                client.update_trace(trace_id=trace_id, error=str(e))
                raise

        # Monkey patch
        your_framework.SomeClass.method = traced_method

    except ImportError as e:
        raise ImportError(
            f"Failed to setup: {e}. "
            "Install with: pip install 'meerkat-ai[your_framework]'"
        )
```

### Step 2: Update Client

Add to `meerkat/client.py` in `_setup_auto_instrumentation()`:

```python
try:
    from meerkat.auto import your_framework
    your_framework.setup(self)
    print("   ✓ YourFramework auto-instrumentation enabled")
except ImportError:
    pass
```

### Step 3: Add Dependencies

Update `pyproject.toml`:

```toml
[project.optional-dependencies]
your_framework = ["your-framework>=1.0.0"]
all = [
    "langchain>=0.1.0",
    "openai>=1.0.0",
    "anthropic>=0.18.0",
    "your-framework>=1.0.0",
]
```

### Step 4: Write Tests

Create `tests/auto/test_your_framework.py`:

```python
import pytest
from meerkat import init

def test_your_framework_auto_instrumentation():
    client = init()

    from your_framework import SomeClass

    obj = SomeClass()
    result = obj.method("test")

    # Verify trace was created
    traces = client.list_traces()
    assert len(traces) > 0
    assert traces[0]["name"] == "your_framework.method"
```

### Step 5: Update Documentation

Add your framework to:
- `README.md` supported frameworks table
- This guide (auto-instrumentation.md)
- Getting started examples

---

## Performance Considerations

### Overhead

Auto-instrumentation adds minimal overhead:
- **Per trace:** ~0.5-1ms (local mode)
- **Memory:** ~1-2 KB per trace (buffered)
- **Storage:** ~5-10 KB per trace (SQLite)

### Optimization Tips

1. **Increase buffer size** for high-throughput applications:
   ```python
   meerkat.init(buffer_size=1000, flush_interval_ms=500)
   ```

2. **Use async methods** for async applications:
   ```python
   await client.trace_async(...)
   ```

3. **Selective tracing** for critical paths only (coming soon)

---

## Next Steps

- **[Configuration Guide](./configuration.md)**: Advanced configuration options
- **[API Reference](./api-reference.md)**: Complete API documentation
- **[Examples](../examples/)**: Working code examples
- **[CLI Reference](./cli-reference.md)**: View traces via command line

---

**Version:** 0.1.0
**Last Updated:** 2025-01-31
