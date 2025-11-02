# CLI Reference

Complete reference for the Meerkat command-line interface.

## Table of Contents

- [Overview](#overview)
- [Installation](#installation)
- [Commands](#commands)
  - [ui](#ui)
  - [list](#list)
  - [show](#show)
  - [stats](#stats)
  - [clean](#clean)
  - [help](#help)
- [Global Options](#global-options)
- [Examples](#examples)

---

## Overview

The Meerkat CLI provides commands for interacting with your local Meerkat database and starting the web UI.

```bash
meerkat [command] [options]
```

---

## Installation

The CLI is automatically available after installing Meerkat:

```bash
pip install meerkat-ai
```

For the web UI, install with server dependencies:

```bash
pip install meerkat-ai[server]
```

---

## Commands

### ui

Start the embedded web UI server.

```bash
meerkat ui [--host HOST] [--port PORT] [--db DB_PATH]
```

**Options:**

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `--host` | string | `127.0.0.1` | Host to bind the server to |
| `--port` | integer | `3333` | Port to run the server on |
| `--db` | path | `~/.meerkat/meerkat.db` | Custom database path |

**Examples:**

```bash
# Start UI on default port (3333)
meerkat ui

# Custom port
meerkat ui --port 8080

# Bind to all interfaces (accessible from network)
meerkat ui --host 0.0.0.0

# Custom database
meerkat ui --db /path/to/custom.db
```

**Output:**

```
🦊 Starting Meerkat UI...

Server running at:
  Local:   http://localhost:3333
  Network: http://192.168.1.100:3333

Database: /Users/you/.meerkat/meerkat.db
Press Ctrl+C to stop
```

**Notes:**
- Server runs in foreground (blocking)
- Press `Ctrl+C` to stop
- Requires `pip install meerkat-ai[server]`

---

### list

List recent traces from the database.

```bash
meerkat list [--limit LIMIT]
```

**Options:**

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `--limit` | integer | `20` | Maximum number of traces to display |

**Examples:**

```bash
# List 20 most recent traces
meerkat list

# List 50 most recent traces
meerkat list --limit 50
```

**Output:**

```
🦊 Recent Traces:

┏━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━┓
┃ Trace ID    ┃ Name            ┃ Created            ┃ Status ┃
┡━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━┩
│ abc-123...  │ user-query      │ 2025-01-31 10:30   │ ✓      │
│ def-456...  │ data-processing │ 2025-01-31 10:25   │ ✓      │
│ ghi-789...  │ llm-call        │ 2025-01-31 10:20   │ ✗      │
└─────────────┴─────────────────┴────────────────────┴────────┘
```

**Legend:**
- ✓ = Success
- ✗ = Error

**Notes:**
- Sorted by creation time (newest first)
- Shows truncated trace IDs
- Use `meerkat show <id>` for full details

---

### show

Display detailed information about a specific trace.

```bash
meerkat show <trace-id>
```

**Arguments:**

| Argument | Type | Required | Description |
|----------|------|----------|-------------|
| `trace-id` | string | Yes | Full or partial trace ID |

**Examples:**

```bash
# Full trace ID
meerkat show abc123-def456-ghi789

# Partial ID (if unique)
meerkat show abc123
```

**Output:**

```
🦊 Trace Details:

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Trace ID:    abc-123-def-456-ghi-789
Name:        user-query
Status:      Success
Created:     2025-01-31 10:30:45
Duration:    1.2s
Project:     default
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Input:
{
  "query": "What is AI?",
  "user_id": "123"
}

Output:
{
  "response": "Artificial Intelligence is...",
  "tokens": 150,
  "cost": 0.002
}

Tags: [production, llm]

Metadata:
  environment: production
  version: 1.2.0

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Spans: 3
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

1. llm-call (llm) - 950ms
   Input:  { prompt: "What is AI?" }
   Output: { response: "...", tokens: 120 }

2. vector-search (retriever) - 150ms
   Input:  { query: "AI definition" }
   Output: { results: [...] }

3. post-process (tool) - 100ms
   Input:  { text: "..." }
   Output: { formatted: "..." }
```

**Error Handling:**

```bash
# Trace not found
$ meerkat show invalid-id
Error: Trace 'invalid-id' not found

# Multiple matches (ambiguous partial ID)
$ meerkat show abc
Error: Multiple traces match 'abc'. Please provide more characters.
```

---

### stats

Display database statistics.

```bash
meerkat stats
```

**Examples:**

```bash
meerkat stats
```

**Output:**

```
🦊 Meerkat Statistics:

Database:   /Users/you/.meerkat/meerkat.db
Size:       12.5 MB
Projects:   3
Traces:     1,247
Spans:      4,892

Recent Activity (Last 7 days):
  Traces:   342
  Errors:   12 (3.5%)

Top Projects:
  1. production    - 850 traces
  2. staging       - 297 traces
  3. development   - 100 traces

Average Trace Duration: 1.8s
```

**Notes:**
- Shows total counts across all projects
- Displays database file size
- Recent activity metrics
- Project breakdown

---

### clean

Delete old traces from the database.

```bash
meerkat clean [--days DAYS]
```

**Options:**

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `--days` | integer | `30` | Delete traces older than N days |

**Examples:**

```bash
# Delete traces older than 30 days (default)
meerkat clean

# Delete traces older than 60 days
meerkat clean --days 60

# Delete traces older than 7 days
meerkat clean --days 7
```

**Output:**

```
🦊 Cleaning traces older than 30 days...

✅ Deleted 127 traces and 456 spans
   Database: /Users/you/.meerkat/meerkat.db
```

**Safety:**

```bash
# If no old traces found
$ meerkat clean --days 30
🦊 Cleaning traces older than 30 days...
✅ No traces older than 30 days found.
```

**Warning:** This operation is **permanent** and cannot be undone. The traces are deleted from the database.

---

### help

Show help information.

```bash
meerkat help
# or
meerkat --help
# or
meerkat -h
```

**Output:**

```
🦊 Meerkat CLI - Always watching your agents

Usage: meerkat [command] [options]

Commands:
  ui      Start web UI
  list    List recent traces
  show    Show trace details
  stats   Display statistics
  clean   Clean old traces
  help    Show this help

Examples:
  meerkat ui
  meerkat list --limit 50
  meerkat show abc-123-def
  meerkat stats
  meerkat clean --days 30

For more help: https://docs.meerkat.dev
```

---

## Global Options

These options work with any command:

| Option | Description |
|--------|-------------|
| `--help`, `-h` | Show help for command |
| `--version`, `-v` | Show version number |

**Examples:**

```bash
# Show version
meerkat --version
# Output: Meerkat CLI v0.1.0

# Command-specific help
meerkat ui --help
```

---

## Examples

### Daily Workflow

```bash
# Morning: Start UI and check overnight traces
meerkat ui &
open http://localhost:3333

# List recent traces
meerkat list

# Investigate an error
meerkat show abc-123-def

# Check stats
meerkat stats

# Evening: Clean old data
meerkat clean --days 90
```

### CI/CD Integration

```bash
#!/bin/bash
# Post-deployment script

# Check if any errors in last hour
recent_count=$(meerkat list --limit 100 | grep "✗" | wc -l)

if [ $recent_count -gt 10 ]; then
    echo "Warning: $recent_count errors detected"
    exit 1
fi
```

### Development

```bash
# Use custom database for testing
meerkat ui --db ./test-traces.db --port 8080

# In another terminal
export MEERKAT_DB_PATH=./test-traces.db
meerkat list
```

---

## Environment Variables

The CLI respects these environment variables:

| Variable | Description | Default |
|----------|-------------|---------|
| `MEERKAT_DB_PATH` | Default database path | `~/.meerkat/meerkat.db` |
| `MEERKAT_UI_PORT` | Default UI port | `3333` |
| `MEERKAT_UI_HOST` | Default UI host | `127.0.0.1` |

**Example:**

```bash
export MEERKAT_DB_PATH=/custom/traces.db
meerkat list  # Uses /custom/traces.db
```

---

## Troubleshooting

### Issue: "Database locked" error

**Cause:** Another process is accessing the database.

**Solution:**
```bash
# Check for running UI server
ps aux | grep "meerkat ui"

# Kill if needed
kill <PID>
```

### Issue: UI not accessible from network

**Cause:** Server bound to localhost only.

**Solution:**
```bash
# Bind to all interfaces
meerkat ui --host 0.0.0.0
```

### Issue: Port already in use

**Cause:** Another process using port 3333.

**Solution:**
```bash
# Use different port
meerkat ui --port 8080
```

---

## Next Steps

- **[Getting Started](./getting-started.md)**: Quick start guide
- **[API Reference](./api-reference.md)**: Programmatic access
- **[Configuration](./configuration.md)**: Advanced configuration

---

**Version:** 0.1.0
**Last Updated:** 2025-01-31
