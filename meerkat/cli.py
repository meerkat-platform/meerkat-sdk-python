"""
Meerkat CLI - Command line interface for Meerkat.

Commands:
- meerkat ui       - Open web UI
- meerkat list     - List recent traces
- meerkat show     - Show trace details
- meerkat stats    - Get statistics
- meerkat clean    - Clean old data
"""

import sys
from pathlib import Path


def main() -> None:
    """Main CLI entry point."""
    if len(sys.argv) < 2:
        show_help()
        sys.exit(0)

    command = sys.argv[1]

    if command == "ui":
        cmd_ui()
    elif command == "list":
        cmd_list()
    elif command == "show":
        cmd_show()
    elif command == "stats":
        cmd_stats()
    elif command == "clean":
        cmd_clean()
    elif command in ["help", "-h", "--help"]:
        show_help()
    else:
        print(f"Unknown command: {command}")
        show_help()
        sys.exit(1)


def show_help() -> None:
    """Show help message."""
    print(
        """
🦊 Meerkat CLI - Always watching your agents

Usage:
    meerkat <command> [options]

Commands:
    ui              Open local web UI
    list            List recent traces
    show <id>       Show trace details
    stats           Get database statistics
    clean [--days]  Clean old traces (default: 30 days)
    help            Show this help message

Examples:
    meerkat ui
    meerkat list
    meerkat show abc-123-def
    meerkat stats
    meerkat clean --days 30

For more information, visit: https://docs.meerkat.dev
"""
    )


def cmd_ui() -> None:
    """Open web UI."""
    try:
        from meerkat.local.server import start_server

        # Parse optional arguments
        host = "127.0.0.1"
        port = 3333
        db_path = None

        for i, arg in enumerate(sys.argv[2:], start=2):
            if arg.startswith("--host="):
                host = arg.split("=", 1)[1]
            elif arg.startswith("--port="):
                port = int(arg.split("=", 1)[1])
            elif arg.startswith("--db="):
                db_path = arg.split("=", 1)[1]

        # Start server (blocking)
        start_server(db_path=db_path, host=host, port=port, blocking=True)

    except ImportError:
        print("❌ FastAPI server not available.")
        print("\nTo use the local UI, install with server support:")
        print("  pip install 'meerkat-ai[server]'")
        print("\nOr install dependencies manually:")
        print("  pip install fastapi uvicorn")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\n\n✓ Server stopped")
    except Exception as e:
        print(f"❌ Error starting server: {e}")
        sys.exit(1)


def cmd_list() -> None:
    """List recent traces."""
    try:
        from meerkat.local.backend import LocalBackend

        db_path = Path.home() / ".meerkat" / "meerkat.db"

        if not db_path.exists():
            print("No traces found. Database does not exist.")
            print(f"Expected location: {db_path}")
            return

        backend = LocalBackend()
        traces = backend.list_traces(limit=10)

        if not traces:
            print("No traces found.")
            return

        print(f"\n🦊 Recent Traces ({len(traces)}):\n")
        print(f"{'ID':<40} {'Name':<30} {'Created':<20} {'Status':<10}")
        print("-" * 110)

        for trace in traces:
            trace_id = trace["id"][:36]
            name = trace["name"][:28]
            created = trace["created_at"][:19]
            status = "error" if trace.get("error") else "success"

            print(f"{trace_id:<40} {name:<30} {created:<20} {status:<10}")

        backend.close()

    except Exception as e:
        print(f"Error listing traces: {e}")
        sys.exit(1)


def cmd_show() -> None:
    """Show trace details."""
    if len(sys.argv) < 3:
        print("Usage: meerkat show <trace-id>")
        sys.exit(1)

    trace_id = sys.argv[2]

    try:
        from meerkat.local.backend import LocalBackend

        backend = LocalBackend()
        trace = backend.get_trace(trace_id)

        print("\n🦊 Trace Details:\n")
        print(f"ID:         {trace['id']}")
        print(f"Name:       {trace['name']}")
        print(f"Project:    {trace['project_id']}")
        print(f"Created:    {trace['created_at']}")
        print(f"Updated:    {trace['updated_at']}")
        print(f"Duration:   {trace.get('duration_ms', 'N/A')} ms")

        if trace.get("tags"):
            print(f"Tags:       {', '.join(trace['tags'])}")

        if trace.get("error"):
            print(f"\n❌ Error:    {trace['error']}")
        else:
            print("\n✅ Status:   Success")

        if trace.get("input_data"):
            print(f"\nInput:      {trace['input_data']}")

        if trace.get("output_data"):
            print(f"Output:     {trace['output_data']}")

        if trace.get("spans"):
            print(f"\nSpans ({len(trace['spans'])}):")
            for span in trace["spans"]:
                print(f"  - {span['span_type']}: {span['name']}")

        backend.close()

    except ValueError as e:
        print(f"Error: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"Error showing trace: {e}")
        sys.exit(1)


def cmd_stats() -> None:
    """Get database statistics."""
    try:
        from meerkat.local.backend import LocalBackend

        db_path = Path.home() / ".meerkat" / "meerkat.db"

        if not db_path.exists():
            print("No database found.")
            return

        backend = LocalBackend()

        # Get counts

        cursor = backend.conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM traces")
        trace_count = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM spans")
        span_count = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(DISTINCT project_id) FROM traces")
        project_count = cursor.fetchone()[0]

        # Database size
        db_size_mb = db_path.stat().st_size / (1024 * 1024)

        print("\n🦊 Meerkat Statistics:\n")
        print(f"Database:   {db_path}")
        print(f"Size:       {db_size_mb:.2f} MB")
        print(f"Projects:   {project_count}")
        print(f"Traces:     {trace_count}")
        print(f"Spans:      {span_count}")

        backend.close()

    except Exception as e:
        print(f"Error getting stats: {e}")
        sys.exit(1)


def cmd_clean() -> None:
    """Clean old traces."""
    days = 30

    # Parse --days argument
    for i, arg in enumerate(sys.argv):
        if arg == "--days" and i + 1 < len(sys.argv):
            try:
                days = int(sys.argv[i + 1])
            except ValueError:
                print(f"Invalid days value: {sys.argv[i + 1]}")
                sys.exit(1)

    print(f"\n🦊 Cleaning traces older than {days} days...")
    print("\nℹ️  Clean command not yet fully implemented.")
    print(
        f"Manual cleanup: Delete rows from ~/.meerkat/meerkat.db where created_at < now() - {days} days"
    )


if __name__ == "__main__":
    main()
