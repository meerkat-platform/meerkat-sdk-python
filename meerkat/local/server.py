"""
Meerkat Local Server - Embedded FastAPI server for local UI.

Serves both:
1. REST API endpoints (/api/*)
2. Static React UI (/)
"""

import json
import webbrowser
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    from fastapi import FastAPI, HTTPException
    from fastapi.middleware.cors import CORSMiddleware
    from fastapi.responses import FileResponse, JSONResponse
    from fastapi.staticfiles import StaticFiles
    import uvicorn
except ImportError:
    raise ImportError(
        "FastAPI and uvicorn are required to run the UI server.\n"
        "Install with: pip install 'meerkat-ai[server]'"
    )

from meerkat.local.backend import LocalBackend


# Initialize FastAPI app
app = FastAPI(
    title="Meerkat Local API",
    description="Local observability server for AI agents",
    version="0.1.0",
)

# CORS middleware for development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],  # Vite dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- API Routes ---


@app.get("/api/health")
async def health_check() -> Dict[str, str]:
    """Health check endpoint."""
    return {"status": "ok", "message": "Meerkat local server is running"}


@app.get("/api/traces")
async def list_traces(
    limit: int = 100,
    offset: int = 0,
    filters: Optional[str] = None,
) -> JSONResponse:
    """
    List traces with optional filters.

    Query params:
    - limit: Max number of traces to return (default: 100)
    - offset: Offset for pagination (default: 0)
    - filters: JSON string with filter conditions
    """
    try:
        backend = LocalBackend()

        # Parse filters
        filter_dict = {}
        if filters:
            try:
                filter_dict = json.loads(filters)
            except json.JSONDecodeError:
                raise HTTPException(status_code=400, detail="Invalid filters JSON")

        traces = backend.list_traces(limit=limit, offset=offset, filters=filter_dict)
        total_count = backend.count_traces(filters=filter_dict)

        backend.close()

        return JSONResponse(
            content={
                "traces": traces,
                "count": total_count,
                "limit": limit,
                "offset": offset,
            }
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list traces: {str(e)}")


@app.get("/api/traces/{trace_id}")
async def get_trace(trace_id: str) -> JSONResponse:
    """Get a single trace by ID with all spans."""
    try:
        backend = LocalBackend()
        trace = backend.get_trace(trace_id)
        backend.close()

        return JSONResponse(content=trace)

    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get trace: {str(e)}")


@app.get("/api/stats")
async def get_stats() -> JSONResponse:
    """Get database statistics."""
    try:
        backend = LocalBackend()
        db_path = Path.home() / ".meerkat" / "meerkat.db"

        cursor = backend.conn.cursor()

        # Get counts
        cursor.execute("SELECT COUNT(*) FROM traces")
        trace_count = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM spans")
        span_count = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(DISTINCT project_id) FROM traces")
        project_count = cursor.fetchone()[0]

        backend.close()

        return JSONResponse(
            content={
                "total_traces": trace_count,
                "total_spans": span_count,
                "total_projects": project_count,
                "database_path": str(db_path),
            }
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get stats: {str(e)}")


# --- Static File Serving ---

# Get path to UI dist directory
UI_DIST_PATH = Path(__file__).parent / "ui" / "dist"

if UI_DIST_PATH.exists():
    # Mount static assets (/assets/*)
    app.mount(
        "/assets",
        StaticFiles(directory=str(UI_DIST_PATH / "assets")),
        name="assets",
    )

    @app.get("/")
    async def serve_root():
        """Serve index.html for root route."""
        index_path = UI_DIST_PATH / "index.html"
        if not index_path.exists():
            raise HTTPException(status_code=404, detail="UI not built")
        return FileResponse(str(index_path))

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        """
        Serve SPA - return index.html for all non-API routes.
        This enables client-side routing.
        """
        # If path is an API route, FastAPI will handle it above
        # For all other routes, serve index.html (SPA)
        index_path = UI_DIST_PATH / "index.html"
        if not index_path.exists():
            raise HTTPException(status_code=404, detail="UI not built")
        return FileResponse(str(index_path))


# --- Server Startup ---


def start_server(
    host: str = "127.0.0.1",
    port: int = 3333,
    open_browser: bool = True,
) -> None:
    """
    Start the Meerkat local server.

    Args:
        host: Host to bind to (default: 127.0.0.1)
        port: Port to listen on (default: 3333)
        open_browser: Whether to open browser automatically (default: True)
    """
    if not UI_DIST_PATH.exists():
        print("⚠️  Warning: UI not built.")
        print(f"Expected UI at: {UI_DIST_PATH}")
        print("\nTo build the UI:")
        print("  cd frontend")
        print("  npm install")
        print("  npm run build")
        print("\nStarting API server only...\n")

    print("🦊 Meerkat Local Server")
    print(f"   API:  http://{host}:{port}/api")
    print(f"   UI:   http://{host}:{port}/")
    print("\nPress CTRL+C to stop\n")

    # Open browser after a short delay
    if open_browser and UI_DIST_PATH.exists():
        import threading

        def open_browser_delayed():
            import time

            time.sleep(1.5)  # Wait for server to start
            webbrowser.open(f"http://{host}:{port}")

        threading.Thread(target=open_browser_delayed, daemon=True).start()

    # Start uvicorn server
    uvicorn.run(
        app,
        host=host,
        port=port,
        log_level="info",
    )


if __name__ == "__main__":
    start_server()
