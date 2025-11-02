"""
Meerkat CLI - Command line interface for Meerkat.

Commands:
- meerkat ui       - Open web UI
- meerkat list     - List recent traces
- meerkat show     - Show trace details
- meerkat stats    - Get statistics
- meerkat clean    - Clean old data
"""

import logging
import sys
from pathlib import Path

# Configure logging
logger = logging.getLogger(__name__)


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


def _validate_db_path(db_path: str) -> str:
    """
    Validate database path to prevent path traversal attacks.

    Args:
        db_path: User-provided database path.

    Returns:
        Validated absolute path string.

    Raises:
        SystemExit: If path contains path traversal sequences or is outside allowed directories.
    """
    # Check for path traversal sequences
    if ".." in db_path:
        logger.error(f"Path traversal attempt detected: {db_path}")
        print("\n❌ ERROR: Path traversal detected in database path")
        print(f"   Invalid path: {db_path}")
        print("\nDatabase path cannot contain '..' sequences for security reasons.")
        sys.exit(1)

    # Resolve to absolute path
    try:
        resolved_path = Path(db_path).resolve()
    except Exception as e:
        logger.error(f"Invalid database path: {db_path}", exc_info=True)
        print(f"\n❌ ERROR: Invalid database path: {e}")
        sys.exit(1)

    # Verify it's within user's home directory, current working directory, or /tmp (for testing)
    home_dir = Path.home().resolve()
    cwd = Path.cwd().resolve()
    tmp_dir = Path("/tmp").resolve()

    path_str = str(resolved_path)
    # Allow /tmp for testing environments (used by tempfile.NamedTemporaryFile)
    allowed_dirs = [str(home_dir), str(cwd), str(tmp_dir)]

    if not any(path_str.startswith(allowed_dir) for allowed_dir in allowed_dirs):
        logger.error(f"Database path outside allowed directories: {resolved_path}")
        print("\n❌ ERROR: Database path must be within your home directory, current directory, or /tmp")
        print(f"   Requested: {resolved_path}")
        print(f"   Home: {home_dir}")
        print(f"   CWD: {cwd}")
        sys.exit(1)

    return str(resolved_path)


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
        expose_to_network = False

        for i, arg in enumerate(sys.argv[2:], start=2):
            if arg.startswith("--host="):
                host = arg.split("=", 1)[1]
            elif arg.startswith("--port="):
                port = int(arg.split("=", 1)[1])
            elif arg.startswith("--db="):
                db_path = arg.split("=", 1)[1]
            elif arg == "--expose-to-network":
                expose_to_network = True

        # Security: Validate database path to prevent path traversal
        if db_path:
            db_path = _validate_db_path(db_path)

        # Security: Validate host to prevent unintended network exposure
        if host not in ["127.0.0.1", "localhost"]:
            if not expose_to_network:
                logger.warning(f"Rejected attempt to bind to non-localhost address without --expose-to-network: {host}")
                print("\n❌ ERROR: Cannot bind to non-localhost address without explicit flag")
                print(f"   Requested host: {host}")
                print("\nFor security reasons, the server only binds to localhost by default.")
                print("To expose the server to your network, use:")
                print(f"  meerkat ui --host={host} --expose-to-network")
                print("\n⚠️  WARNING: This will allow anyone on your network to access your traces!")
                sys.exit(1)

            # Show security warning
            logger.warning(f"Server exposed to network: {host}:{port}")
            print("\n" + "=" * 70)
            print("⚠️  SECURITY WARNING: Server Exposed to Network")
            print("=" * 70)
            print(f"Server will be accessible from: {host}:{port}")
            print("Anyone on your network will be able to:")
            print("  • View all your traces and sensitive data")
            print("  • Query your local database")
            print("  • Access the web UI")
            print("\nOnly use this in trusted networks!")
            print("=" * 70 + "\n")

        # Start server (blocking)
        start_server(db_path=db_path, host=host, port=port, blocking=True)

    except ImportError:
        logger.error("FastAPI/uvicorn not available")
        print("❌ FastAPI server not available.")
        print("\nTo use the local UI, install with server support:")
        print("  pip install 'meerkat-ai[server]'")
        print("\nOr install dependencies manually:")
        print("  pip install fastapi uvicorn")
        sys.exit(1)
    except KeyboardInterrupt:
        logger.info("Server stopped by user (Ctrl+C)")
        print("\n\n✓ Server stopped")
    except Exception as e:
        logger.error(f"Error starting server: {e}", exc_info=True)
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
        logger.error(f"Error listing traces: {e}", exc_info=True)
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
        logger.warning(f"Trace not found: {trace_id}")
        print(f"Error: {e}")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Error showing trace {trace_id}: {e}", exc_info=True)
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
        logger.error(f"Error getting stats: {e}", exc_info=True)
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

    # Get database path
    db_path = Path.home() / ".meerkat" / "meerkat.db"

    if not db_path.exists():
        print("\n✅ No database found. Nothing to clean.")
        return

    # Connect and delete old traces
    import sqlite3

    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()

    try:
        # Get count before deletion
        cursor.execute(
            "SELECT COUNT(*) FROM traces WHERE created_at < datetime('now', ? || ' days')",
            (f"-{days}",),
        )
        traces_to_delete = cursor.fetchone()[0]

        cursor.execute(
            "SELECT COUNT(*) FROM spans WHERE trace_id IN "
            "(SELECT id FROM traces WHERE created_at < datetime('now', ? || ' days'))",
            (f"-{days}",),
        )
        spans_to_delete = cursor.fetchone()[0]

        if traces_to_delete == 0:
            print(f"\n✅ No traces older than {days} days found.")
            return

        # Delete spans first (foreign key constraint)
        cursor.execute(
            "DELETE FROM spans WHERE trace_id IN "
            "(SELECT id FROM traces WHERE created_at < datetime('now', ? || ' days'))",
            (f"-{days}",),
        )

        # Delete traces
        cursor.execute(
            "DELETE FROM traces WHERE created_at < datetime('now', ? || ' days')",
            (f"-{days}",),
        )

        conn.commit()

        print(f"\n✅ Deleted {traces_to_delete} traces and {spans_to_delete} spans")
        print(f"   Database: {db_path}")

    except Exception as e:
        conn.rollback()
        logger.error(f"Error cleaning database: {e}", exc_info=True)
        print(f"\n❌ Error cleaning database: {e}")
        sys.exit(1)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
