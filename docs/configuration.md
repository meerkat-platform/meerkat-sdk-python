# Configuration Guide

Advanced configuration options for Meerkat SDK.

## Table of Contents

- [Overview](#overview)
- [Local Mode Configuration](#local-mode-configuration)
- [Cloud Mode Configuration](#cloud-mode-configuration)
- [Performance Tuning](#performance-tuning)
- [Environment Variables](#environment-variables)
- [Database Configuration](#database-configuration)
- [Best Practices](#best-practices)

---

## Overview

Meerkat supports two operation modes:

1. **Local Mode** (default): Data stored locally in SQLite
2. **Cloud Mode**: Data sent to Meerkat API (coming soon)

Configuration happens at initialization via `meerkat.init()`.

---

## Local Mode Configuration

Local mode stores all data on your machine using SQLite.

### Basic Configuration

```python
import meerkat

# Default local mode
client = meerkat.init()
```

### Custom Database Path

```python
client = meerkat.init(
    local=True,
    db_path="/custom/path/traces.db"
)
```

**Default path:** `~/.meerkat/meerkat.db`

### Buffer Configuration

Control write performance with buffering:

```python
client = meerkat.init(
    buffer_size=500,        # Buffer up to 500 operations
    flush_interval_ms=200   # Auto-flush every 200ms
)
```

**Parameters:**

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `buffer_size` | int | 100 | Max operations to buffer before flush |
| `flush_interval_ms` | int | 100 | Auto-flush interval in milliseconds |

**Impact:**

- **Larger buffer** = Faster writes, more memory, longer time to visibility
- **Smaller buffer** = Slower writes, less memory, immediate visibility

### Performance Profiles

```python
# High-throughput (100+ traces/sec)
client = meerkat.init(
    buffer_size=1000,
    flush_interval_ms=500
)

# Balanced (10-50 traces/sec) - DEFAULT
client = meerkat.init(
    buffer_size=100,
    flush_interval_ms=100
)

# Immediate visibility (debugging)
client = meerkat.init(
    buffer_size=1,
    flush_interval_ms=10
)
```

---

## Cloud Mode Configuration

**Status:** Coming soon in v0.2.0

Cloud mode will send data to Meerkat API for team collaboration.

### API Key Setup

```python
# Via parameter
client = meerkat.init(api_key="mk_your_api_key_here")

# Via environment variable
export MEERKAT_API_KEY=mk_your_api_key_here
client = meerkat.init()  # Automatically uses env var
```

### Project Configuration

```python
client = meerkat.init(
    api_key="mk_...",
    project_id="my-production-app"
)
```

### Custom API Endpoint

For self-hosted deployments:

```python
client = meerkat.init(
    api_key="mk_...",
    base_url="https://meerkat.yourcompany.com"
)
```

---

## Performance Tuning

### Write Performance

**Problem:** Application slow due to frequent database writes.

**Solution:** Increase buffer size and flush interval.

```python
client = meerkat.init(
    buffer_size=1000,
    flush_interval_ms=500
)
```

**Trade-off:** Data may not be immediately visible in UI.

### Read Performance

**Problem:** Slow trace queries in UI.

**Solution:** SQLite indexes are automatically created. For large datasets:

```python
# Use limits and filters
traces = client.list_traces(
    limit=50,  # Paginate
    tags=["production"]  # Filter
)
```

### Memory Usage

**Problem:** High memory consumption.

**Solution:**

1. **Reduce buffer size:**
   ```python
   client = meerkat.init(buffer_size=50)
   ```

2. **Flush frequently:**
   ```python
   client.flush()  # Manual flush after large operations
   ```

3. **Clean old data:**
   ```bash
   meerkat clean --days 7  # Delete old traces
   ```

---

## Environment Variables

Meerkat respects these environment variables:

| Variable | Description | Default |
|----------|-------------|---------|
| `MEERKAT_API_KEY` | API key for cloud mode | None (local mode) |
| `MEERKAT_PROJECT_ID` | Default project ID | `"default"` |
| `MEERKAT_BASE_URL` | API base URL | `"https://api.meerkat.dev"` |
| `MEERKAT_DB_PATH` | Local database path | `"~/.meerkat/meerkat.db"` |
| `MEERKAT_LOG_LEVEL` | Logging level | `"INFO"` |

### Setting Environment Variables

**Linux/macOS:**

```bash
export MEERKAT_API_KEY=mk_your_key
export MEERKAT_PROJECT_ID=my-project
python your_app.py
```

**Windows (PowerShell):**

```powershell
$env:MEERKAT_API_KEY = "mk_your_key"
$env:MEERKAT_PROJECT_ID = "my-project"
python your_app.py
```

**Python (.env file):**

```python
# Install python-dotenv
# pip install python-dotenv

from dotenv import load_dotenv
load_dotenv()

import meerkat
meerkat.init()  # Reads from .env
```

`.env` file:
```
MEERKAT_API_KEY=mk_your_key
MEERKAT_PROJECT_ID=production
```

---

## Database Configuration

### SQLite Settings

Meerkat uses optimized SQLite settings:

- **WAL mode:** Concurrent reads during writes
- **PRAGMA synchronous = NORMAL:** Balance safety/speed
- **Indexes:** Automatic on `created_at`, `tags`, `name`

### Custom SQLite Configuration

Advanced users can configure SQLite directly:

```python
from meerkat.local.backend import LocalBackend

backend = LocalBackend(
    db_path="custom.db",
    buffer_size=100,
    flush_interval_ms=100
)

# Access underlying connection
conn = backend.conn
conn.execute("PRAGMA cache_size = -64000")  # 64MB cache
```

**Warning:** Only modify settings if you understand SQLite internals.

### Database Backup

```bash
# Stop UI first
pkill -f "meerkat ui"

# Copy database
cp ~/.meerkat/meerkat.db ~/backups/meerkat_$(date +%Y%m%d).db

# Or use SQLite backup
sqlite3 ~/.meerkat/meerkat.db ".backup ~/backups/meerkat.db"
```

### Database Migration

Moving to a new machine:

```bash
# Old machine
tar -czf meerkat-data.tar.gz ~/.meerkat/

# New machine
tar -xzf meerkat-data.tar.gz -C ~/
```

---

## Best Practices

### Development vs Production

**Development:**
```python
# Immediate visibility for debugging
meerkat.init(
    buffer_size=1,
    flush_interval_ms=10,
    db_path="./dev-traces.db"  # Local to project
)
```

**Production:**
```python
# High performance
meerkat.init(
    api_key=os.environ["MEERKAT_API_KEY"],  # Cloud mode
    project_id="production",
    buffer_size=500,
    flush_interval_ms=200
)
```

### Multiple Environments

```python
import os

env = os.getenv("ENVIRONMENT", "development")

if env == "production":
    client = meerkat.init(
        api_key=os.environ["MEERKAT_API_KEY"],
        project_id="prod",
        tags=["production"]
    )
elif env == "staging":
    client = meerkat.init(
        api_key=os.environ["MEERKAT_API_KEY"],
        project_id="staging"
    )
else:
    # Development: local mode
    client = meerkat.init(
        local=True,
        db_path="./dev-traces.db"
    )
```

### Cleanup Strategy

```python
import schedule

def cleanup_old_traces():
    """Delete traces older than 30 days."""
    import subprocess
    subprocess.run(["meerkat", "clean", "--days", "30"])

# Run daily at 2 AM
schedule.every().day.at("02:00").do(cleanup_old_traces)
```

### Error Handling

```python
import meerkat
import logging

try:
    client = meerkat.init(api_key=os.environ.get("MEERKAT_API_KEY"))
except Exception as e:
    logging.error(f"Failed to initialize Meerkat: {e}")
    # Fallback: continue without tracing
    client = None

# Safe usage
if client:
    client.trace(name="operation")
```

### Testing Configuration

```python
import pytest
import meerkat

@pytest.fixture
def meerkat_client():
    """Provide isolated Meerkat client for tests."""
    import tempfile

    with tempfile.NamedTemporaryFile(suffix=".db") as tmp:
        client = meerkat.init(
            local=True,
            db_path=tmp.name,
            buffer_size=1  # Immediate flush for tests
        )
        yield client
        client.close()

def test_my_function(meerkat_client):
    # Test with tracing
    trace_id = meerkat_client.trace(name="test")
    assert trace_id
```

---

## Logging Configuration

Enable debug logging to troubleshoot issues:

```python
import logging

logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

import meerkat
meerkat.init()
```

**Log levels:**
- `DEBUG`: Detailed tracing information
- `INFO`: Initialization messages (default)
- `WARNING`: Potential issues
- `ERROR`: Errors and exceptions

---

## Advanced Configuration

### Custom Backend

Implement a custom storage backend:

```python
from meerkat.client import MeerkatClient
from meerkat.local.backend import LocalBackend

class CustomBackend(LocalBackend):
    def create_trace(self, **kwargs):
        # Custom logic before creating trace
        print(f"Creating trace: {kwargs['name']}")
        return super().create_trace(**kwargs)

client = MeerkatClient()
client.backend = CustomBackend()
```

### Async Configuration

For async applications:

```python
import asyncio
import meerkat

async def main():
    client = meerkat.init()

    # Use async methods
    trace_id = await client.trace_async(name="async-op")
    await client.update_trace_async(
        trace_id=trace_id,
        output_data={"result": "success"}
    )

asyncio.run(main())
```

---

## Troubleshooting

### Issue: "Database is locked"

**Cause:** Multiple processes accessing database simultaneously.

**Solutions:**

1. **Stop other Meerkat processes:**
   ```bash
   pkill -f "meerkat ui"
   ```

2. **Increase timeout (advanced):**
   ```python
   from meerkat.local.backend import LocalBackend
   backend = LocalBackend(db_path="custom.db")
   backend.conn.execute("PRAGMA busy_timeout = 5000")  # 5 seconds
   ```

3. **Use separate databases:**
   ```python
   # Process 1
   client1 = meerkat.init(db_path="./db1.db")

   # Process 2
   client2 = meerkat.init(db_path="./db2.db")
   ```

### Issue: High memory usage

**Solutions:**

1. **Reduce buffer size:**
   ```python
   meerkat.init(buffer_size=50)
   ```

2. **Flush frequently:**
   ```python
   client.flush()
   ```

3. **Clean old data:**
   ```bash
   meerkat clean --days 7
   ```

---

## Next Steps

- **[Getting Started](./getting-started.md)**: Quick start guide
- **[API Reference](./api-reference.md)**: Complete API documentation
- **[Auto-Instrumentation](./auto-instrumentation.md)**: Framework integration
- **[CLI Reference](./cli-reference.md)**: Command-line tools

---

**Version:** 0.1.0
**Last Updated:** 2025-01-31
