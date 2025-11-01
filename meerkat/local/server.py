"""
Embedded FastAPI server for local UI.

Provides REST API endpoints to query traces from local SQLite database.
"""

import os
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    from fastapi import FastAPI, HTTPException, Query
    from fastapi.middleware.cors import CORSMiddleware
    from fastapi.responses import JSONResponse
    import uvicorn
    FASTAPI_AVAILABLE = True
except ImportError:
    FASTAPI_AVAILABLE = False

from meerkat.local.backend import LocalBackend


class LocalServer:
    """
    Embedded FastAPI server for local Meerkat UI.

    Serves REST API endpoints to query traces from local SQLite database.
    """

    def __init__(
        self,
        db_path: Optional[str] = None,
        host: str = "127.0.0.1",
        port: int = 3333,
    ):
        """
        Initialize local server.

        Args:
            db_path: Path to SQLite database (default: ~/.meerkat/meerkat.db).
            host: Server host (default: 127.0.0.1).
            port: Server port (default: 3333).

        Raises:
            ImportError: If FastAPI/uvicorn not installed.
        """
        if not FASTAPI_AVAILABLE:
            raise ImportError(
                "FastAPI and uvicorn are required for the local server. "
                "Install with: pip install 'meerkat-ai[server]'"
            )

        self.host = host
        self.port = port

        # Initialize backend
        if db_path is None:
            db_path = str(Path.home() / ".meerkat" / "meerkat.db")
        self.backend = LocalBackend(db_path=db_path, buffer_size=1)  # No buffering for reads

        # Create FastAPI app
        self.app = self._create_app()
        self._server_thread: Optional[threading.Thread] = None
        self._should_stop = threading.Event()

    def _create_app(self) -> "FastAPI":
        """Create and configure FastAPI application."""
        app = FastAPI(
            title="Meerkat Local API",
            description="REST API for querying local trace data",
            version="0.1.0",
        )

        # Enable CORS for development
        app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],  # Allow all origins in local mode
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

        # Health check endpoint
        @app.get("/health")
        async def health_check() -> Dict[str, str]:
            """Health check endpoint."""
            return {"status": "ok", "mode": "local"}

        # Get all traces
        @app.get("/api/traces")
        async def list_traces(
            limit: int = Query(50, ge=1, le=1000),
            offset: int = Query(0, ge=0),
            filters: Optional[str] = None,
        ) -> Dict[str, Any]:
            """
            List traces with pagination.

            Args:
                limit: Maximum number of traces to return (1-1000).
                offset: Number of traces to skip.
                filters: JSON-encoded filter criteria (optional).

            Returns:
                Dictionary with traces list and metadata.
            """
            try:
                import json
                filter_dict = json.loads(filters) if filters else None

                traces = self.backend.list_traces(
                    limit=limit,
                    offset=offset,
                    filters=filter_dict,
                )

                return {
                    "traces": traces,
                    "limit": limit,
                    "offset": offset,
                    "count": len(traces),
                }
            except Exception as e:
                raise HTTPException(status_code=500, detail=str(e))

        # Get single trace by ID
        @app.get("/api/traces/{trace_id}")
        async def get_trace(trace_id: str) -> Dict[str, Any]:
            """
            Get a single trace by ID.

            Args:
                trace_id: Trace ID to retrieve.

            Returns:
                Trace data with spans.

            Raises:
                HTTPException: If trace not found.
            """
            try:
                trace = self.backend.get_trace(trace_id)
                return trace
            except ValueError as e:
                raise HTTPException(status_code=404, detail=str(e))
            except Exception as e:
                raise HTTPException(status_code=500, detail=str(e))

        # Get server stats
        @app.get("/api/stats")
        async def get_stats() -> Dict[str, Any]:
            """Get database statistics."""
            try:
                # Count traces and spans directly from database
                cursor = self.backend.conn.cursor()

                cursor.execute(
                    "SELECT COUNT(*) FROM traces WHERE project_id = ?",
                    (self.backend.project_id,)
                )
                total_traces = cursor.fetchone()[0]

                cursor.execute("SELECT COUNT(*) FROM spans")
                total_spans = cursor.fetchone()[0]

                return {
                    "total_traces": total_traces,
                    "total_spans": total_spans,
                    "database_path": str(self.backend.db_path),
                }
            except Exception as e:
                raise HTTPException(status_code=500, detail=str(e))

        return app

    def start(self, blocking: bool = True) -> None:
        """
        Start the server.

        Args:
            blocking: If True, blocks until server stops. If False, runs in background thread.
        """
        if blocking:
            print(f"🦊 Meerkat local server starting on http://{self.host}:{self.port}")
            print(f"   Database: {self.backend.db_path}")
            print(f"   Press Ctrl+C to stop")
            uvicorn.run(self.app, host=self.host, port=self.port, log_level="info")
        else:
            self._server_thread = threading.Thread(
                target=self._run_server,
                daemon=True,
                name="meerkat-server"
            )
            self._server_thread.start()
            print(f"🦊 Meerkat local server started on http://{self.host}:{self.port}")

    def _run_server(self) -> None:
        """Run server in background thread."""
        uvicorn.run(
            self.app,
            host=self.host,
            port=self.port,
            log_level="warning",  # Less verbose for background mode
        )

    def stop(self) -> None:
        """Stop the server and cleanup resources."""
        self._should_stop.set()
        self.backend.close()
        print("Server stopped")


def start_server(
    db_path: Optional[str] = None,
    host: str = "127.0.0.1",
    port: int = 3333,
    blocking: bool = True,
) -> LocalServer:
    """
    Start the local Meerkat server.

    Args:
        db_path: Path to SQLite database.
        host: Server host.
        port: Server port.
        blocking: If True, blocks until Ctrl+C. If False, runs in background.

    Returns:
        LocalServer instance.

    Example:
        >>> from meerkat.local.server import start_server
        >>> server = start_server()  # Starts on http://localhost:3333
    """
    server = LocalServer(db_path=db_path, host=host, port=port)
    server.start(blocking=blocking)
    return server
