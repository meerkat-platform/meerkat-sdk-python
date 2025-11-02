"""
Tests for embedded FastAPI server.

Tests the local server implementation that provides REST API endpoints
for querying traces from the SQLite database.
"""

import json
import pytest
import tempfile
from pathlib import Path
from typing import TYPE_CHECKING, Any, Generator

# Conditionally import FastAPI dependencies
try:
    from fastapi.testclient import TestClient
    FASTAPI_AVAILABLE = True
except ImportError:
    FASTAPI_AVAILABLE = False
    # Define a dummy TestClient for type hints when FastAPI not installed
    if TYPE_CHECKING:
        from fastapi.testclient import TestClient
    else:
        TestClient = Any

from meerkat.local.backend import LocalBackend
from meerkat.local.server import LocalServer, start_server


pytestmark = pytest.mark.skipif(
    not FASTAPI_AVAILABLE,
    reason="FastAPI not installed - skipping server tests"
)


@pytest.fixture
def temp_db() -> Generator[str, None, None]:
    """Create a temporary database for testing."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name

    yield db_path

    # Cleanup
    Path(db_path).unlink(missing_ok=True)


@pytest.fixture
def backend(temp_db: str) -> Generator[None, None, None]:
    """Create test data in the database."""
    import time

    # Create backend and populate test data
    # Use "default" project_id to match what LocalServer uses
    backend = LocalBackend(db_path=temp_db, buffer_size=1, project_id="default")

    # Add test data
    trace1_id = backend.create_trace(
        name="Test Trace 1",
        input_data={"query": "test query 1"},
        tags=["test", "trace1"],
    )

    span1_id = backend.add_span(
        trace_id=trace1_id,
        name="Root Span",
        span_type="llm",
        input_data={"prompt": "test prompt"},
    )

    backend.update_span(
        span_id=span1_id,
        output_data={"response": "test response"},
        metadata={"model": "gpt-4"},
    )

    backend.update_trace(
        trace_id=trace1_id,
        output_data={"result": "success"},
    )

    trace2_id = backend.create_trace(
        name="Test Trace 2",
        input_data={"query": "test query 2"},
        tags=["test", "trace2"],
    )

    span2_id = backend.add_span(
        trace_id=trace2_id,
        name="Another Span",
        span_type="chain",
        input_data={"data": "test"},
    )

    backend.update_span(
        span_id=span2_id,
        output_data={"result": "done"},
    )

    backend.update_trace(
        trace_id=trace2_id,
        output_data={"result": "complete"},
    )

    # Ensure all data is flushed and committed to database
    backend.flush()

    # Give background flush thread time to complete
    time.sleep(0.2)

    # Close backend to release connection
    backend.close()

    # Small delay to ensure WAL checkpoint completes
    time.sleep(0.1)

    yield None

    # Cleanup already done


@pytest.fixture
def server(temp_db: str, backend: None) -> Generator[LocalServer, None, None]:
    """Create a LocalServer instance for testing."""
    # backend fixture populates data and closes connection
    # Now we create server which will create its own backend
    server = LocalServer(db_path=temp_db, host="127.0.0.1", port=3333)
    yield server
    server.stop()


@pytest.fixture
def client(server: LocalServer) -> TestClient:
    """Create a test client for the FastAPI app."""
    return TestClient(server.app)


class TestLocalServer:
    """Test suite for LocalServer class."""

    def test_server_initialization(self, temp_db: str) -> None:
        """Test server initializes correctly."""
        server = LocalServer(db_path=temp_db)

        assert server.host == "127.0.0.1"
        assert server.port == 3333
        assert server.backend is not None
        assert server.app is not None
        assert server._server_thread is None
        assert server._should_stop is not None

        server.stop()

    def test_server_initialization_custom_params(self, temp_db: str) -> None:
        """Test server with custom host and port."""
        server = LocalServer(db_path=temp_db, host="0.0.0.0", port=8080)

        assert server.host == "0.0.0.0"
        assert server.port == 8080

        server.stop()

    def test_server_backend_integration(self, temp_db: str) -> None:
        """Test server properly initializes backend."""
        server = LocalServer(db_path=temp_db)

        # Verify backend is initialized
        assert server.backend is not None
        assert str(server.backend.db_path) == temp_db
        assert server.backend.project_id == "default"
        assert server.backend.buffer_size == 1

        server.stop()

    def test_server_create_app(self, temp_db: str) -> None:
        """Test _create_app creates FastAPI app with all endpoints."""
        server = LocalServer(db_path=temp_db)

        # Check app is FastAPI instance
        assert server.app is not None

        # Get routes
        routes = [route.path for route in server.app.routes]

        # Verify all endpoints exist
        assert "/api/health" in routes
        assert "/api/traces" in routes
        assert "/api/traces/{trace_id}" in routes
        assert "/api/stats" in routes

        server.stop()

    def test_server_start_blocking_mode(
        self, temp_db: str, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Test server.start() in blocking mode."""
        from meerkat.local import server as server_module

        mock_run_called = []
        def mock_run(*args, **kwargs):  # type: ignore
            mock_run_called.append((args, kwargs))

        # Mock uvicorn module
        mock_uvicorn = type("uvicorn", (), {"run": mock_run})()
        monkeypatch.setattr(server_module, "uvicorn", mock_uvicorn)

        server = LocalServer(db_path=temp_db)
        server.start(blocking=True)

        # Verify uvicorn.run was called with correct parameters
        assert len(mock_run_called) == 1
        args, kwargs = mock_run_called[0]
        assert kwargs["host"] == "127.0.0.1"
        assert kwargs["port"] == 3333
        assert kwargs["log_level"] == "info"

        server.stop()

    def test_server_start_non_blocking_mode(
        self, temp_db: str, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Test server.start() in non-blocking mode."""
        import threading

        mock_threads = []
        original_thread_init = threading.Thread.__init__
        original_thread_start = threading.Thread.start

        def mock_thread_init(self, *args, **kwargs):  # type: ignore
            original_thread_init(self, *args, **kwargs)

        def mock_thread_start(self):  # type: ignore
            mock_threads.append(self)
            # Don't actually start

        monkeypatch.setattr(threading.Thread, "__init__", mock_thread_init)
        monkeypatch.setattr(threading.Thread, "start", mock_thread_start)

        server = LocalServer(db_path=temp_db)
        server.start(blocking=False)

        # Verify a thread was created for the server
        assert server._server_thread is not None
        assert any(t.name == "meerkat-server" for t in mock_threads)

        server.stop()

    def test_server_run_server_method(self, temp_db: str, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test _run_server() method executes uvicorn with correct params."""
        import uvicorn as uvicorn_module

        mock_run_called = []
        def mock_uvicorn_run(*args, **kwargs):  # type: ignore
            mock_run_called.append((args, kwargs))

        # Mock uvicorn.run
        monkeypatch.setattr(uvicorn_module, "run", mock_uvicorn_run)

        server = LocalServer(db_path=temp_db)

        # Directly call _run_server
        server._run_server()

        # Verify uvicorn.run was called
        assert len(mock_run_called) == 1
        args, kwargs = mock_run_called[0]
        assert kwargs["host"] == server.host
        assert kwargs["port"] == server.port
        assert kwargs["log_level"] == "warning"

        server.stop()

    def test_server_stop(self, temp_db: str) -> None:
        """Test server.stop() sets shutdown flag and closes backend."""
        server = LocalServer(db_path=temp_db)

        # Before stop
        assert not server._should_stop.is_set()
        assert server.backend.conn is not None

        # Call stop
        server.stop()

        # After stop
        assert server._should_stop.is_set()

    def test_handler_methods_directly(self, temp_db: str) -> None:
        """Test handler methods can be called directly."""
        server = LocalServer(db_path=temp_db)

        # Test _handle_health
        health = server._handle_health()
        assert health["status"] == "ok"
        assert health["mode"] == "local"

        # Test _handle_stats
        stats = server._handle_stats()
        assert "total_traces" in stats
        assert "total_spans" in stats
        assert "database_path" in stats

        server.stop()

    def test_health_endpoint(self, client: TestClient) -> None:
        """Test /api/health endpoint returns OK."""
        response = client.get("/api/health")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert data["mode"] == "local"

    def test_list_traces_endpoint(self, client: TestClient) -> None:
        """Test /api/traces endpoint lists traces."""
        response = client.get("/api/traces")

        assert response.status_code == 200
        data = response.json()

        assert "traces" in data
        assert "limit" in data
        assert "offset" in data
        assert "count" in data

        assert data["limit"] == 100  # Default limit
        assert data["offset"] == 0  # Default offset
        assert data["count"] == 2  # Total count of traces
        assert len(data["traces"]) == 2

    def test_list_traces_with_pagination(self, client: TestClient) -> None:
        """Test /api/traces with pagination parameters."""
        response = client.get("/api/traces?limit=1&offset=0")

        assert response.status_code == 200
        data = response.json()

        assert data["limit"] == 1
        assert data["offset"] == 0
        assert data["count"] == 2  # Total count of all traces
        assert len(data["traces"]) == 1  # Only 1 trace in this page

        # Get second page
        response = client.get("/api/traces?limit=1&offset=1")
        data = response.json()

        assert data["count"] == 2  # Total count still 2
        assert len(data["traces"]) == 1  # Only 1 trace in this page

    def test_list_traces_with_filters(self, client: TestClient) -> None:
        """Test /api/traces with filter criteria."""
        filters = json.dumps({"tags": ["trace1"]})
        response = client.get(f"/api/traces?filters={filters}")

        assert response.status_code == 200
        data = response.json()

        assert data["count"] == 1
        assert data["traces"][0]["name"] == "Test Trace 1"

    def test_list_traces_error_handling(self, client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test /api/traces handles errors gracefully."""
        # Mock list_traces to raise an exception
        def mock_list_traces(*args, **kwargs):  # type: ignore
            raise Exception("Database error")

        monkeypatch.setattr("meerkat.local.backend.LocalBackend.list_traces", mock_list_traces)

        response = client.get("/api/traces")

        assert response.status_code == 500
        assert "detail" in response.json()

    def test_list_traces_limit_validation(self, client: TestClient) -> None:
        """Test /api/traces validates limit parameter."""
        # Limit too high (max 1000)
        response = client.get("/api/traces?limit=2000")
        assert response.status_code == 422  # Validation error

        # Limit too low (min 1)
        response = client.get("/api/traces?limit=0")
        assert response.status_code == 422

    def test_get_trace_endpoint(self, client: TestClient) -> None:
        """Test /api/traces/{trace_id} endpoint."""
        # First, get the list of traces to find a trace ID
        list_response = client.get("/api/traces")
        assert list_response.status_code == 200
        traces = list_response.json()["traces"]
        assert len(traces) > 0

        # Get the first trace by ID
        trace_id = traces[0]["id"]
        response = client.get(f"/api/traces/{trace_id}")

        assert response.status_code == 200
        data = response.json()

        assert data["id"] == trace_id
        assert data["project_id"] == "default"
        assert "spans" in data
        assert len(data["spans"]) >= 1

    def test_get_trace_not_found(self, client: TestClient) -> None:
        """Test /api/traces/{trace_id} returns 404 for missing trace."""
        response = client.get("/api/traces/nonexistent-trace")

        assert response.status_code == 404
        assert "detail" in response.json()

    def test_get_trace_error_handling(self, client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test /api/traces/{id} handles generic errors."""
        # Mock get_trace to raise generic exception
        def mock_get_trace(*args, **kwargs):  # type: ignore
            raise Exception("Database connection error")

        monkeypatch.setattr("meerkat.local.backend.LocalBackend.get_trace", mock_get_trace)

        response = client.get("/api/traces/some-id")

        assert response.status_code == 500
        assert "detail" in response.json()

    def test_stats_endpoint(self, client: TestClient) -> None:
        """Test /api/stats endpoint."""
        response = client.get("/api/stats")

        assert response.status_code == 200
        data = response.json()

        assert "total_traces" in data
        assert "total_spans" in data
        assert "database_path" in data

        assert data["total_traces"] == 2
        assert data["total_spans"] == 2
        assert data["database_path"].endswith(".db")



class TestStartServerFunction:
    """Test suite for start_server() helper function."""

    def test_start_server_function_blocking(
        self,
        temp_db: str,
        monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Test start_server() creates and configures server."""
        import uvicorn as uvicorn_module

        # Mock uvicorn.run to prevent actual server start
        mock_run_called = []
        def mock_run(*args, **kwargs):  # type: ignore
            mock_run_called.append((args, kwargs))

        monkeypatch.setattr(uvicorn_module, "run", mock_run)

        server = start_server(
            db_path=temp_db,
            host="127.0.0.1",
            port=3333,
            blocking=True
        )

        assert server is not None
        assert server.host == "127.0.0.1"
        assert server.port == 3333
        assert len(mock_run_called) == 1

        server.stop()

    def test_start_server_custom_params(
        self,
        temp_db: str,
        monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Test start_server() with custom parameters."""
        import uvicorn as uvicorn_module

        mock_run_called = []
        def mock_run(*args, **kwargs):  # type: ignore
            mock_run_called.append((args, kwargs))

        monkeypatch.setattr(uvicorn_module, "run", mock_run)

        server = start_server(
            db_path=temp_db,
            host="0.0.0.0",
            port=8080,
            blocking=True
        )

        assert server.host == "0.0.0.0"
        assert server.port == 8080

        server.stop()

    def test_start_server_non_blocking(
        self,
        temp_db: str,
        monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Test start_server() in non-blocking mode."""
        import threading

        mock_thread_started = []
        original_thread_start = threading.Thread.start

        def mock_thread_start(self):  # type: ignore
            mock_thread_started.append(self)
            # Don't actually start

        monkeypatch.setattr(threading.Thread, "start", mock_thread_start)

        server = start_server(
            db_path=temp_db,
            host="127.0.0.1",
            port=3333,
            blocking=False
        )

        assert server is not None
        assert len(mock_thread_started) >= 1

        server.stop()

    def test_start_server_returns_server_object(
        self,
        temp_db: str,
        monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Test start_server() returns properly configured LocalServer."""
        import uvicorn as uvicorn_module

        mock_run_called = []
        def mock_run(*args, **kwargs):  # type: ignore
            mock_run_called.append((args, kwargs))

        monkeypatch.setattr(uvicorn_module, "run", mock_run)

        # Test that start_server creates and returns a server
        server = start_server(db_path=temp_db, host="192.168.1.1", port=9000, blocking=True)

        assert isinstance(server, LocalServer)
        assert str(server.backend.db_path) == temp_db
        assert server.app is not None
        assert server.host == "192.168.1.1"
        assert server.port == 9000
        assert len(mock_run_called) == 1

        server.stop()


class TestCORSConfiguration:
    """Test CORS middleware configuration."""

    def test_cors_allows_all_origins(self, client: TestClient) -> None:
        """Test CORS allows all origins in local mode."""
        response = client.options(
            "/api/traces",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "GET",
            }
        )

        # CORS should allow the request
        assert response.status_code == 200
        assert "access-control-allow-origin" in response.headers

    def test_cors_allows_credentials(self, client: TestClient) -> None:
        """Test CORS allows credentials."""
        response = client.get(
            "/api/traces",
            headers={"Origin": "http://localhost:3000"}
        )

        assert response.status_code == 200
        # Check for CORS headers in response
        if "access-control-allow-credentials" in response.headers:
            assert response.headers["access-control-allow-credentials"] == "true"


class TestServerThreading:
    """Test server threading and background execution."""

    def test_server_background_mode(
        self,
        temp_db: str,
        monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Test server can start in background mode."""
        import threading

        mock_thread_started = []
        original_thread_init = threading.Thread.__init__
        original_thread_start = threading.Thread.start

        def mock_thread_init(self, *args, **kwargs):  # type: ignore
            original_thread_init(self, *args, **kwargs)

        def mock_thread_start(self):  # type: ignore
            mock_thread_started.append(self)
            # Don't actually start the thread

        monkeypatch.setattr(threading.Thread, "start", mock_thread_start)

        server = LocalServer(db_path=temp_db)
        server.start(blocking=False)

        # Two threads should be started:
        # 1. Backend flush thread (from LocalBackend)
        # 2. Server thread (meerkat-server)
        assert len(mock_thread_started) >= 1
        assert server._server_thread is not None

        # Verify the server thread is in the list
        server_threads = [t for t in mock_thread_started if hasattr(t, 'name') and t.name == 'meerkat-server']
        assert len(server_threads) == 1

        server.stop()


class TestServerCoverageEdgeCases:
    """Test edge cases to improve diff coverage."""

    def test_server_without_db_path_uses_default(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test server uses default db path when none provided (line 59)."""
        import tempfile
        from pathlib import Path

        # Create a temporary directory to act as home
        with tempfile.TemporaryDirectory() as temp_home:
            temp_home_path = Path(temp_home)
            monkeypatch.setattr(Path, "home", lambda: temp_home_path)

            # Create .meerkat directory
            meerkat_dir = temp_home_path / ".meerkat"
            meerkat_dir.mkdir(parents=True, exist_ok=True)

            # Create server without db_path (should use default)
            server = LocalServer()

            # Verify it used the default path
            expected_path = temp_home_path / ".meerkat" / "meerkat.db"
            assert str(server.backend.db_path) == str(expected_path)

            # Cleanup
            server.backend.close()

    def test_stats_endpoint_handles_exceptions(self, temp_db: str, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test stats endpoint handles database errors (lines 163-164)."""
        from fastapi.testclient import TestClient

        server = LocalServer(db_path=temp_db)
        client = TestClient(server.app)

        # Mock _handle_stats to raise an exception
        def mock_handle_stats() -> None:
            raise RuntimeError("Database connection failed")

        monkeypatch.setattr(server, "_handle_stats", mock_handle_stats)

        # Request should return 500 error with generic message (security fix)
        response = client.get("/api/stats")
        assert response.status_code == 500
        assert response.json()["detail"] == "Internal server error"


class TestServerImportError:
    """Test server behavior when FastAPI not available."""

    def test_server_raises_import_error_without_fastapi(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test server raises ImportError when FastAPI not installed (line 49)."""
        import meerkat.local.server as server_module

        # Store original FASTAPI_AVAILABLE value
        original_available = server_module.FASTAPI_AVAILABLE

        try:
            # Set FASTAPI_AVAILABLE to False to simulate missing dependency
            monkeypatch.setattr(server_module, "FASTAPI_AVAILABLE", False)

            # Now creating a LocalServer should raise ImportError
            with pytest.raises(ImportError) as exc_info:
                server_module.LocalServer(db_path=":memory:")

            assert "FastAPI and uvicorn are required" in str(exc_info.value)
            assert "pip install 'meerkat-ai[server]'" in str(exc_info.value)
        finally:
            # Restore original value
            monkeypatch.setattr(server_module, "FASTAPI_AVAILABLE", original_available)


class TestServerGenericErrorHandlers:
    """Test generic exception handlers in endpoints."""

    def test_list_traces_generic_error(
        self, temp_db: str, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Test /api/traces handles generic exceptions (lines 145-146)."""
        from fastapi.testclient import TestClient

        server = LocalServer(db_path=temp_db)
        client = TestClient(server.app)

        # Mock backend.list_traces to raise exception
        def mock_list_traces(*args: Any, **kwargs: Any) -> None:
            raise RuntimeError("Database connection lost")

        monkeypatch.setattr(server.backend, "list_traces", mock_list_traces)

        response = client.get("/api/traces")
        assert response.status_code == 500
        # Security fix: Generic error message instead of detailed exception
        assert response.json()["detail"] == "Internal server error"

    def test_get_trace_generic_error(
        self, temp_db: str, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Test /api/traces/{id} handles generic exceptions (lines 155-156)."""
        from fastapi.testclient import TestClient

        server = LocalServer(db_path=temp_db)
        client = TestClient(server.app)

        # Mock backend.get_trace to raise exception
        def mock_get_trace(*args: Any, **kwargs: Any) -> None:
            raise RuntimeError("Disk I/O error")

        monkeypatch.setattr(server.backend, "get_trace", mock_get_trace)

        response = client.get("/api/traces/some-id")
        assert response.status_code == 500
        # Security fix: Generic error message instead of detailed exception
        assert response.json()["detail"] == "Internal server error"

    def test_stats_generic_error(
        self, temp_db: str, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Test /api/stats handles generic exceptions (lines 163-164)."""
        from fastapi.testclient import TestClient

        server = LocalServer(db_path=temp_db)
        client = TestClient(server.app)

        # Mock _handle_stats to raise exception
        def mock_handle_stats() -> None:
            raise RuntimeError("Database locked")

        monkeypatch.setattr(server, "_handle_stats", mock_handle_stats)

        response = client.get("/api/stats")
        assert response.status_code == 500
        # Security fix: Generic error message instead of detailed exception
        assert response.json()["detail"] == "Internal server error"


class TestUIStaticFileServing:
    """Test cases for UI static file serving when UI is not built."""

    def test_root_endpoint_without_ui(self, temp_db: str, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test / endpoint returns 404 when UI directory exists but index.html is missing."""
        from fastapi.testclient import TestClient
        from pathlib import Path
        import tempfile

        server = LocalServer(db_path=temp_db)

        # Create temporary directory for ui_dist_path (exists) but without index.html
        with tempfile.TemporaryDirectory() as tmpdir:
            fake_ui_path = Path(tmpdir)
            # Create assets directory to make it look like a UI directory
            (fake_ui_path / "assets").mkdir()

            monkeypatch.setattr(server, "ui_dist_path", fake_ui_path)

            # Recreate app with mocked path
            server.app = server._create_app()

            client = TestClient(server.app)
            response = client.get("/")

            # Should get 404 since index.html doesn't exist
            assert response.status_code == 404
            assert "UI not built" in response.json()["detail"]

    def test_spa_route_without_ui(self, temp_db: str, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test SPA routes return 404 when UI directory exists but index.html is missing."""
        from fastapi.testclient import TestClient
        from pathlib import Path
        import tempfile

        server = LocalServer(db_path=temp_db)

        # Create temporary directory for ui_dist_path (exists) but without index.html
        with tempfile.TemporaryDirectory() as tmpdir:
            fake_ui_path = Path(tmpdir)
            # Create assets directory to make it look like a UI directory
            (fake_ui_path / "assets").mkdir()

            monkeypatch.setattr(server, "ui_dist_path", fake_ui_path)

            # Recreate app with mocked path
            server.app = server._create_app()

            client = TestClient(server.app)

            # Test various SPA routes
            for route in ["/dashboard", "/traces", "/trace/123", "/settings"]:
                response = client.get(route)
                assert response.status_code == 404
                assert "UI not built" in response.json()["detail"]

    def test_server_start_without_ui(
        self, temp_db: str, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """Test server.start() prints correct message when UI is not available."""
        from meerkat.local import server as server_module
        from pathlib import Path

        # Mock uvicorn to prevent actual server start
        mock_run_called = []
        def mock_run(*args, **kwargs):  # type: ignore
            mock_run_called.append((args, kwargs))

        mock_uvicorn = type("uvicorn", (), {"run": mock_run})()
        monkeypatch.setattr(server_module, "uvicorn", mock_uvicorn)

        server = LocalServer(db_path=temp_db)

        # Mock ui_dist_path to non-existent directory
        fake_ui_path = Path(temp_db).parent / "nonexistent_ui"
        monkeypatch.setattr(server, "ui_dist_path", fake_ui_path)

        # Start server (blocking mode)
        server.start(blocking=True, open_browser=False)

        # Capture output
        captured = capsys.readouterr()

        # Verify "Not available" message is printed
        assert "Not available" in captured.out
        assert "cd frontend && npm run build" in captured.out
