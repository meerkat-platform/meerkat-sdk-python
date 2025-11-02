"""
Embedded FastAPI server for local UI.

Provides REST API endpoints to query traces from local SQLite database and serves
the React UI for visualization.
"""

import logging
import os
import threading
import webbrowser
from pathlib import Path
from typing import Any, Dict, List, Optional

# Configure logging
logger = logging.getLogger(__name__)

try:
    from fastapi import FastAPI, HTTPException, Query
    from fastapi.middleware.cors import CORSMiddleware
    from fastapi.responses import FileResponse, JSONResponse
    from fastapi.staticfiles import StaticFiles
    import uvicorn
    FASTAPI_AVAILABLE = True
except ImportError:
    FASTAPI_AVAILABLE = False

from meerkat.local.backend import LocalBackend


class LocalServer:
    """
    Embedded FastAPI server for local Meerkat UI.

    Serves REST API endpoints to query traces from local SQLite database and
    serves the React UI for visualization.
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

        # UI dist path (needed by _create_app)
        self.ui_dist_path = Path(__file__).parent / "ui" / "dist"

        # Create FastAPI app
        self.app = self._create_app()
        self._server_thread: Optional[threading.Thread] = None
        self._should_stop = threading.Event()

    def _handle_health(self) -> Dict[str, str]:
        """Handle health check endpoint."""
        return {"status": "ok", "mode": "local"}

    def _handle_list_traces(
        self, limit: int, offset: int, filters: Optional[str]
    ) -> Dict[str, Any]:
        """Handle list traces endpoint."""
        import json
        filter_dict = json.loads(filters) if filters else None

        traces = self.backend.list_traces(
            limit=limit,
            offset=offset,
            filters=filter_dict,
        )

        # Get total count for pagination
        total_count = self.backend.count_traces(filters=filter_dict)

        return {
            "traces": traces,
            "limit": limit,
            "offset": offset,
            "count": total_count,
        }

    def _handle_get_trace(self, trace_id: str) -> Dict[str, Any]:
        """Handle get trace by ID endpoint."""
        return self.backend.get_trace(trace_id)

    def _handle_stats(self) -> Dict[str, Any]:
        """Handle stats endpoint."""
        cursor = self.backend.conn.cursor()

        cursor.execute(
            "SELECT COUNT(*) FROM traces WHERE project_id = ?",
            (self.backend.project_id,)
        )
        total_traces = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM spans")
        total_spans = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(DISTINCT project_id) FROM traces")
        total_projects = cursor.fetchone()[0]

        return {
            "total_traces": total_traces,
            "total_spans": total_spans,
            "total_projects": total_projects,
            "database_path": str(self.backend.db_path),
        }

    def _create_app(self) -> "FastAPI":
        """Create and configure FastAPI application."""
        app = FastAPI(
            title="Meerkat Local API",
            description="REST API for querying local trace data",
            version="0.1.0",
        )

        # Enable CORS for development (localhost only for security)
        app.add_middleware(
            CORSMiddleware,
            allow_origins=[
                "http://localhost:5173",
                "http://localhost:3000",
                "http://127.0.0.1:5173",
                "http://127.0.0.1:3000",
            ],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

        # API endpoints
        @app.get("/api/health")
        async def health_check() -> Dict[str, str]:
            return self._handle_health()

        @app.get("/api/traces")
        async def list_traces(
            limit: int = Query(100, ge=1, le=1000),
            offset: int = Query(0, ge=0),
            filters: Optional[str] = None,
        ) -> Dict[str, Any]:
            try:
                return self._handle_list_traces(limit, offset, filters)
            except Exception as e:
                logger.error(f"Error listing traces: {e}", exc_info=True)
                raise HTTPException(status_code=500, detail="Internal server error")

        @app.get("/api/traces/{trace_id}")
        async def get_trace(trace_id: str) -> Dict[str, Any]:
            try:
                return self._handle_get_trace(trace_id)
            except ValueError as e:
                logger.warning(f"Trace not found: {trace_id}")
                raise HTTPException(status_code=404, detail="Trace not found")
            except Exception as e:
                logger.error(f"Error getting trace {trace_id}: {e}", exc_info=True)
                raise HTTPException(status_code=500, detail="Internal server error")

        @app.get("/api/stats")
        async def get_stats() -> Dict[str, Any]:
            try:
                return self._handle_stats()
            except Exception as e:
                logger.error(f"Error getting stats: {e}", exc_info=True)
                raise HTTPException(status_code=500, detail="Internal server error")

        # Static file serving for React UI
        if self.ui_dist_path.exists():
            # Mount assets directory
            app.mount(
                "/assets",
                StaticFiles(directory=str(self.ui_dist_path / "assets")),
                name="assets",
            )

            # Serve index.html for root and all non-API routes (SPA routing)
            @app.get("/")
            async def serve_root():
                """Serve index.html for root route."""
                index_path = self.ui_dist_path / "index.html"
                if not index_path.exists():
                    raise HTTPException(status_code=404, detail="UI not built")
                return FileResponse(str(index_path))

            @app.get("/{full_path:path}")
            async def serve_spa(full_path: str):
                """Serve SPA - return index.html for all non-API routes."""
                # API routes are handled above, this catches everything else
                index_path = self.ui_dist_path / "index.html"
                if not index_path.exists():
                    raise HTTPException(status_code=404, detail="UI not built")
                return FileResponse(str(index_path))

        return app

    def start(self, blocking: bool = True, open_browser: bool = True) -> None:
        """
        Start the server.

        Args:
            blocking: If True, blocks until server stops. If False, runs in background thread.
            open_browser: If True, automatically opens browser (only in blocking mode).
        """
        ui_available = self.ui_dist_path.exists()

        logger.info("Starting Meerkat Local Server")
        logger.info(f"API endpoint: http://{self.host}:{self.port}/api")
        if ui_available:
            logger.info(f"UI available at: http://{self.host}:{self.port}/")
        else:
            logger.warning("UI not available - run 'cd frontend && npm run build' to build")
        logger.info(f"Database: {self.backend.db_path}")

        # Still print user-facing message to console
        print(f"🦊 Meerkat Local Server")
        print(f"   API:  http://{self.host}:{self.port}/api")
        if ui_available:
            print(f"   UI:   http://{self.host}:{self.port}/")
        else:
            print(f"   UI:   Not available (run 'cd frontend && npm run build')")
        print(f"   DB:   {self.backend.db_path}")
        print(f"\nPress Ctrl+C to stop\n")

        if blocking:
            # Open browser after short delay in blocking mode
            if open_browser and ui_available:
                def open_browser_delayed():
                    import time
                    time.sleep(1.5)
                    webbrowser.open(f"http://{self.host}:{self.port}")

                threading.Thread(target=open_browser_delayed, daemon=True).start()

            uvicorn.run(self.app, host=self.host, port=self.port, log_level="info")
        else:
            self._server_thread = threading.Thread(
                target=self._run_server,
                daemon=True,
                name="meerkat-server"
            )
            self._server_thread.start()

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
        logger.info("Server stopped")
        print("Server stopped")


def start_server(
    db_path: Optional[str] = None,
    host: str = "127.0.0.1",
    port: int = 3333,
    blocking: bool = True,
    open_browser: bool = True,
) -> LocalServer:
    """
    Start the local Meerkat server.

    Args:
        db_path: Path to SQLite database.
        host: Server host.
        port: Server port.
        blocking: If True, blocks until Ctrl+C. If False, runs in background.
        open_browser: If True, automatically opens browser (only in blocking mode).

    Returns:
        LocalServer instance.

    Example:
        >>> from meerkat.local.server import start_server
        >>> server = start_server()  # Starts on http://localhost:3333
    """
    server = LocalServer(db_path=db_path, host=host, port=port)
    server.start(blocking=blocking, open_browser=open_browser)
    return server
