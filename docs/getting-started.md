# Getting Started with Meerkat

**Welcome to Meerkat!** This guide will get you up and running in less than 5 minutes.

## What is Meerkat?

Meerkat is an observability and evaluation platform for LLM applications and AI agents. Like the vigilant meerkat animal, our platform watches over your AI agents 24/7, providing:

- **Auto-instrumentation**: Zero-config tracing for LangChain, LangGraph, OpenAI, and Anthropic
- **Local-first**: 100% private, data stays on your machine (SQLite backend)
- **Beautiful UI**: Embedded web interface for visualizing traces
- **Evaluations**: Built-in evaluators for testing AI quality
- **Production-ready**: Cloud deployment option for team collaboration

## Installation

### Basic Installation

```bash
pip install meerkat-ai
```

### With Framework Support

For LangChain/LangGraph:
```bash
pip install meerkat-ai[langchain]
```

For all frameworks (LangChain, LangGraph, OpenAI, Anthropic):
```bash
pip install meerkat-ai[all]
```

### With Web UI (Recommended)

To use the local web UI for visualizing traces:
```bash
pip install meerkat-ai[all,server]
```

## Your First Trace (Auto-Instrumentation)

The easiest way to get started is with auto-instrumentation. Add **two lines** to your existing code:

```python
import meerkat
meerkat.init()  # That's it!

# Your existing LangChain code works unchanged
from langchain.llms import OpenAI
from langchain.chains import LLMChain
from langchain.prompts import PromptTemplate

llm = OpenAI(temperature=0.7)
prompt = PromptTemplate(
    input_variables=["product"],
    template="What is a good name for a company that makes {product}?",
)
chain = LLMChain(llm=llm, prompt=prompt)

# Automatically traced!
result = chain.run("eco-friendly water bottles")
print(result)
```

That's it! Your LangChain operations are now automatically traced.

## View Your Traces

### Option 1: Web UI (Recommended)

Start the embedded web UI:

```bash
meerkat ui
```

Then open your browser to **http://localhost:3333**

You'll see a beautiful dashboard showing:
- All traces with timestamps
- Execution times and costs
- Input/output data
- Span details and hierarchy

### Option 2: Command Line

List recent traces:
```bash
meerkat list
```

Show detailed trace information:
```bash
meerkat show <trace-id>
```

Get statistics:
```bash
meerkat stats
```

## Manual Tracing (Without Auto-Instrumentation)

If you're not using supported frameworks, you can trace manually:

### Using Decorator

```python
import meerkat

client = meerkat.init()

@client.trace(name="my-operation")
def process_data(query: str):
    # Your custom code
    result = f"Processed: {query}"
    return result

result = process_data("hello world")
```

### Using Context Manager

```python
import meerkat

client = meerkat.init()

with client.trace_context(name="data-pipeline"):
    # Your code here
    data = fetch_data()
    processed = transform(data)
    save_results(processed)
```

## Local vs Cloud Mode

### Local Mode (Default)

By default, Meerkat runs in **local mode**:
- Data stored in `~/.meerkat/meerkat.db` (SQLite)
- 100% private, never leaves your machine
- No API key required
- Perfect for development and single-user scenarios

```python
import meerkat

# Local mode (default)
meerkat.init()
```

### Cloud Mode (For Teams)

For production and team collaboration, use cloud mode:

```python
import meerkat

# Cloud mode with API key
meerkat.init(api_key="mk_your_api_key_here")
```

**Note**: Cloud infrastructure is coming soon. For now, use local mode.

## Next Steps

Now that you have Meerkat running, explore:

### 📚 Documentation

- **[API Reference](./api-reference.md)**: Complete API documentation
- **[Auto-Instrumentation Guide](./auto-instrumentation.md)**: Deep dive into framework support
- **[Configuration](./configuration.md)**: Advanced configuration options
- **[CLI Reference](./cli-reference.md)**: Complete CLI command documentation

### 🧪 Evaluations

Test your AI agents with built-in evaluators:

```python
from meerkat.evaluators import ExactMatchEvaluator, LatencyEvaluator

# Test output quality
evaluator = ExactMatchEvaluator(expected="Hello, World!")
result = evaluator.evaluate(
    test_case={},
    output="Hello, World!"
)
print(result.passed)  # True

# Test performance
perf_evaluator = LatencyEvaluator(max_latency_ms=1000)
# ... (see Evaluators documentation)
```

### 🎨 Examples

Check out working examples in the `examples/` directory:

- `basic_usage.py`: Core tracing patterns
- `langchain_integration.py`: LangChain-specific examples
- `langgraph_agent.py`: LangGraph agent tracing
- `openai_direct_api.py`: Direct OpenAI SDK usage
- `anthropic_direct_api.py`: Direct Anthropic/Claude usage
- `custom_evaluators.py`: Custom evaluator creation

### 🔧 Advanced Features

- **Async Support**: Use `trace_async()` for async/await code
- **Custom Backends**: Implement custom storage backends
- **Performance Tuning**: Configure buffering and flush intervals
- **Dataset Management**: Create test datasets for evaluation

## Troubleshooting

### Database Locked Error

If you see "database is locked" errors:
```python
meerkat.init(
    buffer_size=500,        # Increase buffer
    flush_interval_ms=200   # Reduce flush frequency
)
```

### Auto-Instrumentation Not Working

1. Make sure you call `meerkat.init()` **before** importing frameworks:
   ```python
   import meerkat
   meerkat.init()  # Must be first!

   # Then import frameworks
   from langchain import ...
   ```

2. Install framework support:
   ```bash
   pip install meerkat-ai[langchain]  # or [all]
   ```

### UI Not Loading

1. Install server dependencies:
   ```bash
   pip install meerkat-ai[server]
   ```

2. Check if port 3333 is available:
   ```bash
   meerkat ui --port 8080  # Use different port
   ```

## Getting Help

- **Issues**: [GitHub Issues](https://github.com/meerkat-platform/meerkat-sdk-python/issues)
- **Discussions**: [GitHub Discussions](https://github.com/meerkat-platform/meerkat-sdk-python/discussions)
- **Contributing**: See [CONTRIBUTING.md](../CONTRIBUTING.md)

## What's Next?

You're ready to start using Meerkat! Here are recommended next steps:

1. **Try the examples** in `examples/` directory
2. **Explore the Web UI** at http://localhost:3333
3. **Read the [API Reference](./api-reference.md)** for detailed API docs
4. **Learn about [evaluators](../README.md#-evaluators)** for testing AI quality
5. **Check out [auto-instrumentation](./auto-instrumentation.md)** for framework-specific features

Happy tracing! 🦊
