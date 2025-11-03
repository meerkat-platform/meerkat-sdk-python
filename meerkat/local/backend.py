"""
Local Backend - SQLite-based storage for local mode.
"""

import asyncio
import atexit
import json
import sqlite3
import threading
import time
import uuid
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from meerkat.utils.serialization import make_serializable


class LocalBackend:
    """
    Local backend using SQLite for storage.

    Stores all traces, spans, and metadata in a local SQLite database
    at ~/.meerkat/meerkat.db
    """

    _ALLOWED_TRACE_UPDATE_COLUMNS = {
        "output_data",
        "error",
        "updated_at",
        "duration_ms",
    }
    _ALLOWED_SPAN_UPDATE_COLUMNS = {"output_data"}

    def __init__(
        self,
        project_id: str = "default",
        db_path: Optional[str] = None,
        buffer_size: int = 100,
        flush_interval_ms: int = 100,
    ):
        """
        Initialize local backend.

        Args:
            project_id: Project identifier for organizing traces.
            db_path: Optional custom database path (defaults to ~/.meerkat/meerkat.db).
            buffer_size: Maximum number of operations to buffer before auto-flush (default: 100).
            flush_interval_ms: Maximum time in milliseconds between flushes (default: 100ms).
        """
        self.project_id = project_id
        self.buffer_size = buffer_size
        self.flush_interval = flush_interval_ms / 1000.0  # Convert to seconds

        # Determine database path
        if db_path:
            self.db_path = Path(db_path)
        else:
            meerkat_dir = Path.home() / ".meerkat"
            meerkat_dir.mkdir(exist_ok=True)
            self.db_path = meerkat_dir / "meerkat.db"

        # Initialize database
        self.conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self.conn.row_factory = sqlite3.Row

        # Enable WAL mode for better concurrent write performance
        self.conn.execute("PRAGMA journal_mode=WAL")

        self._init_schema()

        # Buffering infrastructure
        self._buffer: deque = deque()  # Queue of (operation_type, args) tuples
        self._buffer_lock = threading.Lock()
        self._last_flush_time = time.time()
        self._flush_thread: Optional[threading.Thread] = None
        self._shutdown = False

        # Thread pool for async operations
        self._executor = ThreadPoolExecutor(max_workers=4, thread_name_prefix="meerkat-async")

        # Start background flush thread
        self._start_flush_thread()

        # Register cleanup on exit
        atexit.register(self._cleanup)

    def _init_schema(self) -> None:
        """Create database tables if they don't exist."""
        cursor = self.conn.cursor()

        # Traces table
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS traces (
                id TEXT PRIMARY KEY,
                project_id TEXT NOT NULL,
                name TEXT NOT NULL,
                input_data TEXT,
                output_data TEXT,
                error TEXT,
                metadata TEXT,
                tags TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                duration_ms REAL
            )
        """
        )

        # Spans table
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS spans (
                id TEXT PRIMARY KEY,
                trace_id TEXT NOT NULL,
                name TEXT NOT NULL,
                span_type TEXT NOT NULL,
                input_data TEXT,
                output_data TEXT,
                metadata TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY (trace_id) REFERENCES traces (id)
            )
        """
        )

        # Create indexes
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_traces_project ON traces (project_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_traces_created ON traces (created_at DESC)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_traces_name ON traces (name)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_traces_error ON traces (error)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_traces_duration ON traces (duration_ms)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_spans_trace ON spans (trace_id)")

        self.conn.commit()

    @staticmethod
    def _safe_json_dumps(obj: Any) -> Optional[str]:
        """
        Safely convert an object to JSON string.

        Handles LangChain messages and other non-serializable objects.

        Args:
            obj: Object to serialize

        Returns:
            JSON string or None if obj is None
        """
        if obj is None:
            return None

        # Make object serializable first (handles LangChain messages, etc.)
        serializable_obj = make_serializable(obj)

        # Convert to JSON
        return json.dumps(serializable_obj)

    def _start_flush_thread(self) -> None:
        """Start background thread for periodic flushing."""
        self._flush_thread = threading.Thread(target=self._flush_worker, daemon=True)
        self._flush_thread.start()

    def _flush_worker(self) -> None:
        """Background worker that flushes buffer periodically."""
        while not self._shutdown:
            time.sleep(self.flush_interval)
            with self._buffer_lock:
                if self._buffer and (time.time() - self._last_flush_time) >= self.flush_interval:
                    self._flush_buffer()

    def _should_flush(self) -> bool:
        """Check if buffer should be flushed based on size or time."""
        return (
            len(self._buffer) >= self.buffer_size
            or (time.time() - self._last_flush_time) >= self.flush_interval
        )

    def _flush_buffer(self) -> None:
        """
        Flush all buffered operations to database.

        Must be called with _buffer_lock held.
        """
        if not self._buffer:
            return

        cursor = self.conn.cursor()

        try:
            # Process all buffered operations in a single transaction
            for operation_type, args in self._buffer:
                if operation_type == "create_trace":
                    trace_id, name, input_data, metadata, tags, created_at = args
                    cursor.execute(
                        """
                        INSERT INTO traces (id, project_id, name, input_data, metadata, tags, created_at, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            trace_id,
                            self.project_id,
                            name,
                            self._safe_json_dumps(input_data),
                            self._safe_json_dumps(metadata),
                            self._safe_json_dumps(tags),
                            created_at,
                            created_at,
                        ),
                    )
                elif operation_type == "update_trace":
                    trace_id, updates_dict = args
                    updates = []
                    values = []

                    # Handle metadata separately for merging
                    metadata_update = updates_dict.pop("metadata", None)

                    # Sanitize columns and build query
                    for key, value in updates_dict.items():
                        if key in self._ALLOWED_TRACE_UPDATE_COLUMNS:
                            updates.append(f"{key} = ?")
                            values.append(value)

                    if updates:
                        values.append(trace_id)
                        cursor.execute(
                            f"UPDATE traces SET {', '.join(updates)} WHERE id = ?",
                            values,
                        )

                    # Merge and update metadata
                    if metadata_update:
                        cursor.execute("SELECT metadata FROM traces WHERE id = ?", (trace_id,))
                        row = cursor.fetchone()
                        existing_metadata = json.loads(row[0]) if row and row[0] else {}
                        new_metadata = json.loads(metadata_update)
                        existing_metadata.update(new_metadata)
                        cursor.execute(
                            "UPDATE traces SET metadata = ? WHERE id = ?",
                            (self._safe_json_dumps(existing_metadata), trace_id),
                        )

                elif operation_type == "add_span":
                    span_id, trace_id, name, span_type, input_data, output_data, metadata, created_at = args
                    cursor.execute(
                        """
                        INSERT INTO spans (id, trace_id, name, span_type, input_data, output_data, metadata, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            span_id,
                            trace_id,
                            name,
                            span_type,
                            self._safe_json_dumps(input_data),
                            self._safe_json_dumps(output_data),
                            self._safe_json_dumps(metadata),
                            created_at,
                        ),
                    )
                elif operation_type == "update_span":
                    span_id, updates_dict = args
                    updates = []
                    values = []

                    # Handle metadata separately for merging
                    metadata_update = updates_dict.pop("metadata", None)

                    # Sanitize columns and build query
                    for key, value in updates_dict.items():
                        if key in self._ALLOWED_SPAN_UPDATE_COLUMNS:
                            updates.append(f"{key} = ?")
                            values.append(value)

                    if updates:
                        values.append(span_id)
                        cursor.execute(
                            f"UPDATE spans SET {', '.join(updates)} WHERE id = ?",
                            values,
                        )

                    # Merge and update metadata
                    if metadata_update:
                        cursor.execute("SELECT metadata FROM spans WHERE id = ?", (span_id,))
                        row = cursor.fetchone()
                        existing_metadata = json.loads(row[0]) if row and row[0] else {}
                        new_metadata = json.loads(metadata_update)
                        existing_metadata.update(new_metadata)
                        cursor.execute(
                            "UPDATE spans SET metadata = ? WHERE id = ?",
                            (self._safe_json_dumps(existing_metadata), span_id),
                        )

            # Commit all operations at once
            self.conn.commit()

            # Clear buffer and update flush time
            self._buffer.clear()
            self._last_flush_time = time.time()

        except Exception as e:
            # Rollback on error
            self.conn.rollback()
            raise e

    def _cleanup(self) -> None:
        """Cleanup on shutdown - flush buffer and close connection."""
        self._shutdown = True

        # Wait for flush thread to finish
        if self._flush_thread and self._flush_thread.is_alive():
            self._flush_thread.join(timeout=1.0)

        # Final flush
        with self._buffer_lock:
            if self._buffer:
                self._flush_buffer()

        # Shutdown executor
        self._executor.shutdown(wait=True, cancel_futures=False)

        self.conn.close()

    def create_trace(
        self,
        name: str,
        input_data: Any = None,
        metadata: Optional[Dict[str, Any]] = None,
        tags: Optional[List[str]] = None,
    ) -> str:
        """Create a new trace."""
        trace_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()

        # Add to buffer
        with self._buffer_lock:
            self._buffer.append(
                (
                    "create_trace",
                    (trace_id, name, input_data, metadata, tags, now),
                )
            )

            # Flush if buffer is full or time interval elapsed
            if self._should_flush():
                self._flush_buffer()

        return trace_id

    def update_trace(
        self,
        trace_id: str,
        output_data: Any = None,
        error: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Update an existing trace."""
        now = datetime.now(timezone.utc).isoformat()

        # Build updates dictionary
        updates_dict: Dict[str, Any] = {}

        if output_data is not None:
            updates_dict["output_data"] = self._safe_json_dumps(output_data)

        if error is not None:
            updates_dict["error"] = error

        # Extract duration_ms from metadata if present
        if metadata is not None:
            # Make a copy to avoid modifying the original
            metadata_copy = metadata.copy()

            # Extract duration_ms to dedicated column
            if "duration_ms" in metadata_copy:
                updates_dict["duration_ms"] = metadata_copy.pop("duration_ms")

            # Store remaining metadata in JSON blob
            updates_dict["metadata"] = self._safe_json_dumps(metadata_copy)

        updates_dict["updated_at"] = now

        # Add to buffer
        with self._buffer_lock:
            self._buffer.append(
                (
                    "update_trace",
                    (trace_id, updates_dict),
                )
            )

            # Flush if buffer is full or time interval elapsed
            if self._should_flush():
                self._flush_buffer()

    def add_span(
        self,
        trace_id: str,
        name: str,
        span_type: str,
        input_data: Any = None,
        output_data: Any = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Add a span to a trace."""
        span_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()

        # Add to buffer
        with self._buffer_lock:
            self._buffer.append(
                (
                    "add_span",
                    (span_id, trace_id, name, span_type, input_data, output_data, metadata, now),
                )
            )

            # Flush if buffer is full or time interval elapsed
            if self._should_flush():
                self._flush_buffer()

        return span_id

    def update_span(
        self,
        span_id: str,
        output_data: Any = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Update an existing span."""
        # Build updates dictionary
        updates_dict: Dict[str, Any] = {}

        if output_data is not None:
            updates_dict["output_data"] = self._safe_json_dumps(output_data)

        if metadata is not None:
            updates_dict["metadata"] = self._safe_json_dumps(metadata)

        if not updates_dict:
            return

        # Add to buffer
        with self._buffer_lock:
            self._buffer.append(
                (
                    "update_span",
                    (span_id, updates_dict),
                )
            )

            # Flush if buffer is full or time interval elapsed
            if self._should_flush():
                self._flush_buffer()

    def get_trace(self, trace_id: str) -> Dict[str, Any]:
        """Retrieve a trace by ID."""
        # Flush buffer to ensure we read the latest data
        with self._buffer_lock:
            if self._buffer:
                self._flush_buffer()

        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM traces WHERE id = ?", (trace_id,))
        row = cursor.fetchone()

        if not row:
            raise ValueError(f"Trace {trace_id} not found")

        # Get spans for this trace
        cursor.execute("SELECT * FROM spans WHERE trace_id = ?", (trace_id,))
        span_rows = cursor.fetchall()

        return {
            "id": row["id"],
            "project_id": row["project_id"],
            "name": row["name"],
            "input_data": json.loads(row["input_data"]) if row["input_data"] else None,
            "output_data": json.loads(row["output_data"]) if row["output_data"] else None,
            "error": row["error"],
            "metadata": json.loads(row["metadata"]) if row["metadata"] else {},
            "tags": json.loads(row["tags"]) if row["tags"] else [],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
            "duration_ms": row["duration_ms"],
            "spans": [
                {
                    "id": span["id"],
                    "trace_id": span["trace_id"],
                    "name": span["name"],
                    "span_type": span["span_type"],
                    "input_data": json.loads(span["input_data"]) if span["input_data"] else None,
                    "output_data": json.loads(span["output_data"]) if span["output_data"] else None,
                    "metadata": json.loads(span["metadata"]) if span["metadata"] else {},
                    "created_at": span["created_at"],
                }
                for span in span_rows
            ],
        }

    def list_traces(
        self,
        limit: int = 50,
        offset: int = 0,
        filters: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        """
        List traces with optional filters.

        Args:
            limit: Maximum number of traces to return.
            offset: Number of traces to skip.
            filters: Filter criteria. Supported filters:
                - name: str or {"contains": str}
                - tags: list[str] or {"has_any": list[str]}
                - has_error: bool
                - created_at: {"gte": str, "lte": str, "gt": str, "lt": str}
                - duration_ms: {"gte": float, "lte": float, "gt": float, "lt": float}
                - metadata.<key>: str (e.g., "metadata.framework": "langchain")

        Returns:
            List of trace dictionaries.

        Examples:
            # Filter by name
            list_traces(filters={"name": "langchain.query"})

            # Filter by tags
            list_traces(filters={"tags": ["production"]})

            # Filter errors in date range
            list_traces(filters={
                "has_error": True,
                "created_at": {"gte": "2025-01-01", "lte": "2025-01-31"}
            })
        """
        # Flush buffer to ensure we read the latest data
        with self._buffer_lock:
            if self._buffer:
                self._flush_buffer()

        cursor = self.conn.cursor()
        filters = filters or {}

        # Build query
        query = "SELECT * FROM traces WHERE project_id = ?"
        params: List[Any] = [self.project_id]

        # Filter by name
        if "name" in filters:
            name_filter = filters["name"]
            if isinstance(name_filter, dict):
                if "contains" in name_filter:
                    query += " AND name LIKE ?"
                    params.append(f"%{name_filter['contains']}%")
                elif "starts_with" in name_filter:
                    query += " AND name LIKE ?"
                    params.append(f"{name_filter['starts_with']}%")
            else:
                query += " AND name = ?"
                params.append(name_filter)

        # Filter by tags
        if "tags" in filters:
            tags_filter = filters["tags"]
            if isinstance(tags_filter, dict):
                if "has_any" in tags_filter:
                    # OR logic: trace has any of the specified tags
                    tag_conditions = []
                    for tag in tags_filter["has_any"]:
                        tag_conditions.append("json_extract(tags, '$') LIKE ?")
                        params.append(f'%"{tag}"%')
                    query += f" AND ({' OR '.join(tag_conditions)})"
                elif "has_all" in tags_filter:
                    # AND logic: trace has all of the specified tags
                    for tag in tags_filter["has_all"]:
                        query += " AND json_extract(tags, '$') LIKE ?"
                        params.append(f'%"{tag}"%')
            elif isinstance(tags_filter, list):
                # Default: has all tags (AND logic)
                for tag in tags_filter:
                    query += " AND json_extract(tags, '$') LIKE ?"
                    params.append(f'%"{tag}"%')

        # Filter by error existence
        if "has_error" in filters:
            if filters["has_error"]:
                query += " AND error IS NOT NULL"
            else:
                query += " AND error IS NULL"

        # Filter by created_at
        if "created_at" in filters:
            created_filter = filters["created_at"]
            if isinstance(created_filter, dict):
                if "gte" in created_filter:
                    query += " AND created_at >= ?"
                    params.append(created_filter["gte"])
                if "lte" in created_filter:
                    query += " AND created_at <= ?"
                    params.append(created_filter["lte"])
                if "gt" in created_filter:
                    query += " AND created_at > ?"
                    params.append(created_filter["gt"])
                if "lt" in created_filter:
                    query += " AND created_at < ?"
                    params.append(created_filter["lt"])

        # Filter by duration_ms
        if "duration_ms" in filters:
            duration_filter = filters["duration_ms"]
            if isinstance(duration_filter, dict):
                if "gte" in duration_filter:
                    query += " AND duration_ms >= ?"
                    params.append(duration_filter["gte"])
                if "lte" in duration_filter:
                    query += " AND duration_ms <= ?"
                    params.append(duration_filter["lte"])
                if "gt" in duration_filter:
                    query += " AND duration_ms > ?"
                    params.append(duration_filter["gt"])
                if "lt" in duration_filter:
                    query += " AND duration_ms < ?"
                    params.append(duration_filter["lt"])

        # Filter by metadata fields
        for key, value in filters.items():
            if key.startswith("metadata."):
                metadata_key = key.split(".", 1)[1]
                query += " AND json_extract(metadata, ?) = ?"
                params.append(f"$.{metadata_key}")
                params.append(value)

        query += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        cursor.execute(query, params)
        rows = cursor.fetchall()

        return [
            {
                "id": row["id"],
                "project_id": row["project_id"],
                "name": row["name"],
                "input_data": json.loads(row["input_data"]) if row["input_data"] else None,
                "output_data": json.loads(row["output_data"]) if row["output_data"] else None,
                "error": row["error"],
                "metadata": json.loads(row["metadata"]) if row["metadata"] else {},
                "tags": json.loads(row["tags"]) if row["tags"] else [],
                "created_at": row["created_at"],
                "updated_at": row["updated_at"],
                "duration_ms": row["duration_ms"],
            }
            for row in rows
        ]

    def count_traces(
        self,
        filters: Optional[Dict[str, Any]] = None,
    ) -> int:
        """
        Count traces with optional filters.

        Args:
            filters: Filter criteria (same as list_traces).

        Returns:
            Number of traces matching the filters.
        """
        # Flush buffer to ensure we count the latest data
        with self._buffer_lock:
            if self._buffer:
                self._flush_buffer()

        cursor = self.conn.cursor()
        filters = filters or {}

        # Build query - same filter logic as list_traces but with COUNT
        query = "SELECT COUNT(*) FROM traces WHERE project_id = ?"
        params: List[Any] = [self.project_id]

        # Filter by name
        if "name" in filters:
            name_filter = filters["name"]
            if isinstance(name_filter, str):
                query += " AND name = ?"
                params.append(name_filter)
            elif isinstance(name_filter, dict) and "contains" in name_filter:
                query += " AND name LIKE ?"
                params.append(f"%{name_filter['contains']}%")

        # Filter by error presence
        if "has_error" in filters:
            if filters["has_error"]:
                query += " AND error IS NOT NULL"
            else:
                query += " AND error IS NULL"

        # Filter by error_exists (alternative name for has_error)
        if "error_exists" in filters:
            if filters["error_exists"]:
                query += " AND error IS NOT NULL"
            else:
                query += " AND error IS NULL"

        # Filter by error = null (for success)
        if "error" in filters and filters["error"] is None:
            query += " AND error IS NULL"

        # Filter by tags (has all tags)
        if "tags" in filters:
            tags_filter = filters["tags"]
            if isinstance(tags_filter, list):
                for tag in tags_filter:
                    query += " AND json_extract(tags, '$') LIKE ?"
                    params.append(f'%"{tag}"%')

        # Filter by created_at range
        if "created_at" in filters:
            created_at_filter = filters["created_at"]
            if isinstance(created_at_filter, dict):
                if "gte" in created_at_filter:
                    query += " AND created_at >= ?"
                    params.append(created_at_filter["gte"])
                if "lte" in created_at_filter:
                    query += " AND created_at <= ?"
                    params.append(created_at_filter["lte"])
                if "gt" in created_at_filter:
                    query += " AND created_at > ?"
                    params.append(created_at_filter["gt"])
                if "lt" in created_at_filter:
                    query += " AND created_at < ?"
                    params.append(created_at_filter["lt"])

        # Filter by duration_ms range
        if "duration_ms" in filters:
            duration_filter = filters["duration_ms"]
            if isinstance(duration_filter, dict):
                if "gte" in duration_filter:
                    query += " AND duration_ms >= ?"
                    params.append(duration_filter["gte"])
                if "lte" in duration_filter:
                    query += " AND duration_ms <= ?"
                    params.append(duration_filter["lte"])
                if "gt" in duration_filter:
                    query += " AND duration_ms > ?"
                    params.append(duration_filter["gt"])
                if "lt" in duration_filter:
                    query += " AND duration_ms < ?"
                    params.append(duration_filter["lt"])

        cursor.execute(query, params)
        count = cursor.fetchone()[0]
        return count

    def flush(self) -> None:
        """Flush pending changes to disk."""
        with self._buffer_lock:
            if self._buffer:
                self._flush_buffer()

    def close(self) -> None:
        """Close database connection."""
        self._cleanup()

    # ========== Async Methods ==========

    async def create_trace_async(
        self,
        name: str,
        input_data: Any = None,
        metadata: Optional[Dict[str, Any]] = None,
        tags: Optional[List[str]] = None,
    ) -> str:
        """
        Create a new trace asynchronously.

        This is a non-blocking async wrapper around create_trace().
        The operation is executed in a thread pool to avoid blocking the event loop.

        Args:
            name: Trace name/identifier.
            input_data: Input data for the trace.
            metadata: Optional metadata dictionary.
            tags: Optional list of tags.

        Returns:
            Trace ID.
        """
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            self._executor,
            self.create_trace,
            name,
            input_data,
            metadata,
            tags,
        )

    async def update_trace_async(
        self,
        trace_id: str,
        output_data: Any = None,
        error: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """
        Update an existing trace asynchronously.

        This is a non-blocking async wrapper around update_trace().

        Args:
            trace_id: Trace ID to update.
            output_data: Output data from the trace.
            error: Error message if the trace failed.
            metadata: Additional metadata to merge.
        """
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            self._executor,
            self.update_trace,
            trace_id,
            output_data,
            error,
            metadata,
        )

    async def add_span_async(
        self,
        trace_id: str,
        name: str,
        span_type: str,
        input_data: Any = None,
        output_data: Any = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        Add a span to a trace asynchronously.

        This is a non-blocking async wrapper around add_span().

        Args:
            trace_id: Parent trace ID.
            name: Span name.
            span_type: Type of span (e.g., "llm", "tool", "agent").
            input_data: Span input.
            output_data: Span output.
            metadata: Optional metadata.

        Returns:
            Span ID.
        """
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            self._executor,
            self.add_span,
            trace_id,
            name,
            span_type,
            input_data,
            output_data,
            metadata,
        )

    async def update_span_async(
        self,
        span_id: str,
        output_data: Any = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """
        Update an existing span asynchronously.

        This is a non-blocking async wrapper around update_span().

        Args:
            span_id: Span ID to update.
            output_data: Span output data.
            metadata: Optional metadata to merge with existing.
        """
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            self._executor,
            self.update_span,
            span_id,
            output_data,
            metadata,
        )

    async def get_trace_async(self, trace_id: str) -> Dict[str, Any]:
        """
        Retrieve a trace by ID asynchronously.

        This is a non-blocking async wrapper around get_trace().

        Args:
            trace_id: Trace ID to retrieve.

        Returns:
            Trace data dictionary.
        """
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            self._executor,
            self.get_trace,
            trace_id,
        )

    async def list_traces_async(
        self,
        limit: int = 50,
        offset: int = 0,
        filters: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        """
        List traces with optional filters asynchronously.

        This is a non-blocking async wrapper around list_traces().

        Args:
            limit: Maximum number of traces to return (default 50).
            offset: Number of traces to skip for pagination (default 0).
            filters: Optional filter criteria.

        Returns:
            List of trace dictionaries.
        """
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            self._executor,
            self.list_traces,
            limit,
            offset,
            filters,
        )

    async def flush_async(self) -> None:
        """
        Flush pending changes to disk asynchronously.

        This is a non-blocking async wrapper around flush().
        """
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            self._executor,
            self.flush,
        )
