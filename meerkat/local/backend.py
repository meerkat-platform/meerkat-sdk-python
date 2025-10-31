"""
Local Backend - SQLite-based storage for local mode.
"""

import json
import sqlite3
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional


class LocalBackend:
    """
    Local backend using SQLite for storage.

    Stores all traces, spans, and metadata in a local SQLite database
    at ~/.meerkat/meerkat.db
    """

    def __init__(self, project_id: str = "default", db_path: Optional[str] = None):
        """
        Initialize local backend.

        Args:
            project_id: Project identifier for organizing traces.
            db_path: Optional custom database path (defaults to ~/.meerkat/meerkat.db).
        """
        self.project_id = project_id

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
        self._init_schema()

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
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_spans_trace ON spans (trace_id)")

        self.conn.commit()

    def create_trace(
        self,
        name: str,
        input_data: Any = None,
        metadata: Optional[Dict[str, Any]] = None,
        tags: Optional[List[str]] = None,
    ) -> str:
        """Create a new trace."""
        trace_id = str(uuid.uuid4())
        now = datetime.utcnow().isoformat()

        cursor = self.conn.cursor()
        cursor.execute(
            """
            INSERT INTO traces (id, project_id, name, input_data, metadata, tags, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
            (
                trace_id,
                self.project_id,
                name,
                json.dumps(input_data) if input_data else None,
                json.dumps(metadata) if metadata else None,
                json.dumps(tags) if tags else None,
                now,
                now,
            ),
        )
        self.conn.commit()

        return trace_id

    def update_trace(
        self,
        trace_id: str,
        output_data: Any = None,
        error: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Update an existing trace."""
        now = datetime.utcnow().isoformat()

        updates: List[str] = []
        values: List[Any] = []

        if output_data is not None:
            updates.append("output_data = ?")
            values.append(json.dumps(output_data))

        if error is not None:
            updates.append("error = ?")
            values.append(error)

        if metadata is not None:
            # Get existing metadata and merge
            cursor = self.conn.cursor()
            cursor.execute("SELECT metadata FROM traces WHERE id = ?", (trace_id,))
            row = cursor.fetchone()
            if row and row["metadata"]:
                existing_metadata = json.loads(row["metadata"])
                existing_metadata.update(metadata)
                updates.append("metadata = ?")
                values.append(json.dumps(existing_metadata))
            else:
                updates.append("metadata = ?")
                values.append(json.dumps(metadata))

        updates.append("updated_at = ?")
        values.append(now)

        values.append(trace_id)

        cursor = self.conn.cursor()
        cursor.execute(
            f"UPDATE traces SET {', '.join(updates)} WHERE id = ?",
            values,
        )
        self.conn.commit()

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
        now = datetime.utcnow().isoformat()

        cursor = self.conn.cursor()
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
                json.dumps(input_data) if input_data else None,
                json.dumps(output_data) if output_data else None,
                json.dumps(metadata) if metadata else None,
                now,
            ),
        )
        self.conn.commit()

        return span_id

    def update_span(
        self,
        span_id: str,
        output_data: Any = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Update an existing span."""
        updates: List[str] = []
        values: List[Any] = []

        if output_data is not None:
            updates.append("output_data = ?")
            values.append(json.dumps(output_data))

        if metadata is not None:
            # Get existing metadata and merge
            cursor = self.conn.cursor()
            cursor.execute("SELECT metadata FROM spans WHERE id = ?", (span_id,))
            row = cursor.fetchone()
            if row and row["metadata"]:
                existing_metadata = json.loads(row["metadata"])
                existing_metadata.update(metadata)
                updates.append("metadata = ?")
                values.append(json.dumps(existing_metadata))
            else:
                updates.append("metadata = ?")
                values.append(json.dumps(metadata))

        if not updates:
            return

        values.append(span_id)

        cursor = self.conn.cursor()
        cursor.execute(
            f"UPDATE spans SET {', '.join(updates)} WHERE id = ?",
            values,
        )
        self.conn.commit()

    def get_trace(self, trace_id: str) -> Dict[str, Any]:
        """Retrieve a trace by ID."""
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
        """List traces with optional filters."""
        cursor = self.conn.cursor()

        # Build query
        query = "SELECT * FROM traces WHERE project_id = ?"
        params: List[Any] = [self.project_id]

        # TODO: Add filter support (name, tags, date range, etc.)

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

    def flush(self) -> None:
        """Flush pending changes to disk."""
        self.conn.commit()

    def close(self) -> None:
        """Close database connection."""
        self.conn.close()
