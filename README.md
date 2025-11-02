# Meerkat Python SDK

> **Always watching your agents** 🦊

Official Python SDK for [Meerkat](https://meerkat.dev) - an observability, evaluation, and optimization platform for LLM applications and AI agents.

## ✨ Features

- 🔥 **Zero-config auto-instrumentation** - Works with LangChain, LangGraph, OpenAI, Anthropic
- 🏠 **Local-first development** - SQLite backend, runs offline, 100% private
- ☁️ **Cloud-ready production** - Seamless switch to cloud with API key
- 📊 **Complete observability** - Traces, spans, tokens, costs, errors
- 🎯 **Built-in evaluators** - Test your agents systematically
- ⚡ **High performance** - Buffered writes, 10-50x faster than immediate commits
- 🔒 **Production-ready** - WAL mode, background flushing, automatic cleanup

## 🚀 Quick Start

### Installation

```bash
# Basic installation (local mode only)
pip install meerkat-ai

# With LangChain support
pip install meerkat-ai[langchain]

# With LangGraph support
pip install meerkat-ai[langgraph]

# With all integrations
pip install meerkat-ai[all]
```

### Usage

**That's literally it:**

```python
import meerkat
meerkat.init()  # No config needed for local mode!

# Your existing code works exactly the same
from langchain.chains import LLMChain
chain = LLMChain(...)
result = chain.run("What is the capital of France?")

# Meerkat automatically captured everything ✨
```

**View your traces:**

```bash
meerkat ui  # Opens web UI at http://localhost:3333
```

### Cloud Mode (Production)

```python
import meerkat
meerkat.init(api_key="mk_...")  # Get key from https://meerkat.dev

# Same code, but now data syncs to cloud for team collaboration
```

---

## 📖 Usage Examples

### Auto-instrumentation (Recommended)

The SDK automatically instruments popular frameworks:

```python
import meerkat
meerkat.init()

# LangChain - works automatically
from langchain.chains import LLMChain
chain = LLMChain(llm=llm, prompt=prompt)
chain.run("input")  # Automatically traced!

# LangGraph - works automatically
from langgraph.graph import StateGraph
graph = StateGraph(...)
graph.invoke({"query": "..."})  # Automatically traced!

# OpenAI - works automatically
from openai import OpenAI
client = OpenAI()
client.chat.completions.create(...)  # Automatically traced!

# Anthropic - works automatically
from anthropic import Anthropic
client = Anthropic()
client.messages.create(...)  # Automatically traced!
```

### Manual Tracing

For custom code or unsupported frameworks:

```python
import meerkat
meerkat.init()

# Using decorator
@meerkat.trace
def my_agent_function(query: str):
    # Your custom logic
    return process_query(query)

# Using context manager
with meerkat.trace_context("my-operation") as trace_id:
    result = complex_operation()
    print(f"Trace ID: {trace_id}")
```

### Advanced Configuration

```python
import meerkat

# Local mode with custom database path
meerkat.init(
    local=True,
    db_path="/path/to/custom/meerkat.db"
)

# Cloud mode with project
meerkat.init(
    api_key="mk_...",
    project_id="my-project",
    base_url="https://api.meerkat.dev"  # Optional custom endpoint
)

# Access client directly
client = meerkat.get_client()
traces = client.list_traces(limit=10)
```

### Performance Configuration

For high-throughput scenarios, configure buffering parameters:

```python
import meerkat

# Optimize for write performance
meerkat.init(
    local=True,
    buffer_size=500,           # Batch up to 500 operations (default: 100)
    flush_interval_ms=200      # Auto-flush every 200ms (default: 100ms)
)

# Explicit flush when needed
client = meerkat.get_client()
client.flush()  # Ensures all buffered writes complete
```

**Buffering Benefits:**
- **10-50x faster writes** - Batches multiple operations into single database transaction
- **Non-blocking** - Writes append to buffer and return immediately (<1ms)
- **Automatic flushing** - Background thread flushes on interval or buffer full
- **Read consistency** - Automatic flush before reads ensures data visibility

**Configuration Guidelines:**
- **High frequency (100+ traces/sec)**: `buffer_size=500, flush_interval_ms=200`
- **Default (10-50 traces/sec)**: `buffer_size=100, flush_interval_ms=100`
- **Immediate writes (debugging)**: `buffer_size=1, flush_interval_ms=10`

### Async Support

For async/await code, use async methods to avoid blocking the event loop:

```python
import meerkat
import asyncio

client = meerkat.init()

async def my_async_workflow():
    # Create trace asynchronously
    trace_id = await client.trace_async(
        name="async-operation",
        input_data={"query": "test"},
        tags=["async"]
    )

    # Add spans
    span_id = await client.add_span_async(
        trace_id=trace_id,
        name="llm-call",
        span_type="llm",
        input_data={"prompt": "..."}
    )

    # Update asynchronously
    await client.update_span_async(
        span_id=span_id,
        output_data={"response": "..."}
    )

    await client.update_trace_async(
        trace_id=trace_id,
        output_data={"result": "success"}
    )

    # Flush asynchronously
    await client.flush_async()

# Async context manager
async with client as c:
    trace_id = await c.trace_async("context-test")
```

**Async Benefits:**
- **Non-blocking** - Operations execute in thread pool, don't block event loop
- **Concurrent** - Create multiple traces in parallel with `asyncio.gather()`
- **Compatible** - Mix sync and async methods freely

---

## 🏗️ Architecture

### Hybrid Local + Cloud

```
meerkat.init()
    ↓
┌───────────────┐
│ Auto-detect   │
│ API key?      │
└───────┬───────┘
        │
    ┌───┴───┐
    NO     YES
    ↓       ↓
LOCAL     CLOUD
MODE      MODE
```

**Local Mode:**
- Storage: SQLite (`~/.meerkat/meerkat.db`)
- UI: Embedded FastAPI server (localhost:3333)
- Latency: <1ms (in-process)
- Privacy: 100% local, data never leaves machine
- Cost: $0

**Cloud Mode:**
- Storage: PostgreSQL + ClickHouse
- UI: https://app.meerkat.dev
- Features: Team collaboration, ML analytics, alerting
- Requires: API key

---

## 📊 What Gets Captured?

For every trace, Meerkat captures:

✅ **Prompts** - Full system and user prompts
✅ **Responses** - Complete LLM outputs
✅ **Tool calls** - Function name, args, results
✅ **Timing** - Microsecond precision
✅ **Tokens** - Input, output, cached counts
✅ **Costs** - Automatically calculated
✅ **States** - LangGraph intermediate states
✅ **Errors** - Full stack traces
✅ **Metadata** - Custom tags and annotations

---

## 🎯 Supported Frameworks

| Framework | Status | Auto-instrumentation |
|-----------|--------|---------------------|
| **LangChain** | ✅ Supported | ✅ Yes |
| **LangGraph** | ✅ Supported | ✅ Yes |
| **OpenAI SDK** | ✅ Supported | ✅ Yes |
| **Anthropic SDK** | ✅ Supported | ✅ Yes |
| **LlamaIndex** | 🚧 Coming Soon | - |
| **CrewAI** | 🚧 Coming Soon | - |
| **Haystack** | 🔮 Planned | - |
| **AutoGen** | 🔮 Planned | - |

---

## 📁 Project Structure

```
meerkat-sdk-python/
├── meerkat/
│   ├── __init__.py          # Main API: init(), trace(), get_client()
│   ├── client.py            # MeerkatClient (dual backend)
│   ├── tracing.py           # @trace decorator, trace_context()
│   ├── cli.py               # CLI commands (meerkat ui, list, etc.)
│   ├── auto/                # Auto-instrumentation
│   │   ├── langchain.py     # LangChain hooks
│   │   ├── langgraph.py     # LangGraph hooks
│   │   ├── openai.py        # OpenAI interceptors
│   │   └── anthropic.py     # Anthropic interceptors
│   ├── local/               # Local backend (SQLite)
│   │   ├── backend.py       # LocalBackend implementation
│   │   ├── server.py        # Embedded FastAPI UI server
│   │   └── ui/              # Built React UI (served by server.py)
│   │       └── dist/        # Production build output
│   ├── cloud/               # Cloud backend (HTTP API)
│   │   └── backend.py       # CloudBackend implementation
│   └── evaluators/          # Built-in evaluators
├── frontend/                # React + TypeScript UI source
│   ├── src/
│   │   ├── pages/           # Dashboard, TraceList, TraceDetail
│   │   ├── components/      # Reusable UI components
│   │   ├── api/             # API client for FastAPI
│   │   └── utils/           # Utilities and formatters
│   ├── package.json
│   ├── vite.config.ts       # Vite build config
│   └── tailwind.config.js   # Tailwind CSS config
├── tests/                   # Pytest test suite
├── examples/                # Example projects
└── docs/                    # Additional documentation
```

---

## 🧪 CLI Commands

```bash
# Open local web UI
meerkat ui

# List recent traces
meerkat list

# Show trace details
meerkat show <trace-id>

# Get statistics
meerkat stats

# Clean old data
meerkat clean --days 30
```

---

## 🌐 Local Web UI

Meerkat includes a beautiful embedded web UI for visualizing traces locally. No external services required!

### Installation

To use the web UI, install with server dependencies:

```bash
pip install meerkat-ai[server]
# or
pip install meerkat-ai[all]  # Includes everything
```

This installs:
- **FastAPI** - Fast, modern web framework
- **Uvicorn** - ASGI server with auto-reload

### Starting the UI

```bash
# Start on default port (3333)
meerkat ui

# Custom port
meerkat ui --port 8000
```

The UI automatically opens in your browser at `http://localhost:3333`

**Press CTRL+C to stop the server.**

### UI Features

**📊 Dashboard**
- Real-time metrics: total traces, success rate, avg duration
- Recent traces preview with quick navigation
- Database statistics and local mode indicator

**📋 Trace List**
- Sortable table with status, name, duration, spans, timestamp
- Advanced filters:
  - Search by name (debounced)
  - Filter by status (all/success/error)
- Pagination with configurable page size (10/25/50/100)

**🔍 Trace Detail**
- Comprehensive trace overview with status and metadata
- Interactive JSON viewers for input/output data
- Timeline waterfall visualization showing span execution
- Expandable span list with full details:
  - Input/output data per span
  - Token usage and costs
  - Error messages with highlighting
  - Metadata inspection

**🎨 Design**
- Dark/light mode support (follows system preference)
- Responsive layout (works on mobile/tablet)
- Color-coded span types:
  - 🔵 LLM (blue)
  - 🟢 Tool (green)
  - 🟣 Agent (purple)
  - 🟠 Chain (orange)
  - 🔴 Error (red)

### Architecture

The UI is a single-page application (SPA) built with:
- **React 19** + **TypeScript** - Modern, type-safe UI
- **Vite** - Lightning-fast build tool
- **Tailwind CSS** - Utility-first styling
- **React Router** - Client-side navigation

The server serves both:
1. **REST API** (`/api/*`) - FastAPI endpoints for data
2. **Static UI** (`/`) - Pre-built React bundle

**Bundle size:** 95KB gzipped (fast initial load)

### Development Mode

For UI development with hot reload:

```bash
# Terminal 1: Start frontend dev server
cd frontend
npm install
npm run dev  # Runs on http://localhost:5173

# Terminal 2: Start backend API (optional)
meerkat ui  # API available at http://localhost:3333/api
```

The frontend dev server proxies API requests to the backend automatically.

### Building the UI

The UI is pre-built and included in the package. To rebuild:

```bash
cd frontend
npm install
npm run build  # Outputs to meerkat/local/ui/dist/
```

---

## 🛠️ Development

### Setup

```bash
git clone https://github.com/meerkat-ai/meerkat-sdk-python.git
cd meerkat-sdk-python

# Install with dev dependencies
pip install -e ".[dev]"

# Install pre-commit hooks
pre-commit install
```

### Run Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=meerkat --cov-report=html

# Run specific test file
pytest tests/test_client.py

# Run with verbose output
pytest -v
```

### Code Quality

```bash
# Format code
black meerkat tests

# Lint
ruff check meerkat tests

# Type checking
mypy meerkat
```

---

## 📚 Documentation

- **Getting Started**: [docs/getting-started.md](./docs/getting-started.md)
- **API Reference**: [docs/api-reference.md](./docs/api-reference.md)
- **Auto-instrumentation**: [docs/auto-instrumentation.md](./docs/auto-instrumentation.md)
- **Examples**: [examples/](./examples/)

---

## 🤝 Contributing

We welcome contributions! See [CONTRIBUTING.md](./CONTRIBUTING.md) for guidelines.

**Quick contributions:**
- 🐛 Report bugs via GitHub Issues
- 💡 Suggest features via GitHub Discussions
- 📝 Improve documentation
- ✨ Add new auto-instrumentations
- 🧪 Write tests

---

## 📄 License

MIT License - see [LICENSE](./LICENSE) for details.

---

## 🔗 Links

- **Main Repository**: [meerkat](../)
- **Website**: https://meerkat.dev
- **Documentation**: https://docs.meerkat.dev
- **Community**: Discord (link TBD)

---

## 🦊 Why Meerkat?

Like meerkats that stand guard watching for threats, Meerkat watches over your AI agents - catching issues before they become problems.

**Always watching. Always vigilant. Always helpful.**

---

Built with ❤️ by the Meerkat team.
