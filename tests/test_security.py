"""
Security tests for Meerkat SDK.

Tests security fixes from security audit including CORS configuration,
path traversal prevention, network exposure validation, and error message sanitization.
"""

import pytest
import sys
import tempfile
from pathlib import Path
from typing import TYPE_CHECKING, Any, Generator
from unittest.mock import patch

# Conditionally import FastAPI dependencies
try:
    from fastapi.testclient import TestClient
    FASTAPI_AVAILABLE = True
except ImportError:
    FASTAPI_AVAILABLE = False
    if TYPE_CHECKING:
        from fastapi.testclient import TestClient
    else:
        TestClient = Any

from meerkat.local.server import LocalServer


pytestmark = pytest.mark.skipif(
    not FASTAPI_AVAILABLE,
    reason="FastAPI not installed - skipping security tests"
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
def server(temp_db: str) -> Generator[LocalServer, None, None]:
    """Create a LocalServer instance for testing."""
    server = LocalServer(db_path=temp_db, host="127.0.0.1", port=3333)
    yield server
    server.stop()


@pytest.fixture
def client(server: LocalServer) -> TestClient:
    """Create a test client for the FastAPI app."""
    return TestClient(server.app)


class TestCORSSecurity:
    """Test CORS configuration security (SEC-001)."""

    def test_cors_allows_localhost(self, client: TestClient) -> None:
        """Test that CORS allows localhost origins."""
        # Test with localhost:3000
        response = client.get(
            "/api/health",
            headers={"Origin": "http://localhost:3000"}
        )

        assert response.status_code == 200
        # Should allow this origin
        allow_origin = response.headers.get("access-control-allow-origin", "")
        assert allow_origin == "http://localhost:3000"

    def test_cors_allows_127_0_0_1(self, client: TestClient) -> None:
        """Test that CORS allows 127.0.0.1 origins."""
        # Test with 127.0.0.1:5173
        response = client.get(
            "/api/health",
            headers={"Origin": "http://127.0.0.1:5173"}
        )

        assert response.status_code == 200
        # Should allow this origin
        allow_origin = response.headers.get("access-control-allow-origin", "")
        assert allow_origin == "http://127.0.0.1:5173"

    def test_cors_rejects_external_origin(self, client: TestClient) -> None:
        """Test that CORS rejects requests from external origins."""
        response = client.get(
            "/api/traces",
            headers={"Origin": "https://evil-site.com"}
        )

        # Request should succeed (200) but CORS headers should restrict access
        assert response.status_code == 200

        # The 'access-control-allow-origin' header should NOT be the evil site or wildcard
        allow_origin = response.headers.get("access-control-allow-origin", "")
        assert allow_origin != "https://evil-site.com", "External origin should not be allowed"
        assert allow_origin != "*", "Wildcard origin should not be allowed"

        # It should either be empty or one of our localhost origins
        if allow_origin:
            assert "localhost" in allow_origin or "127.0.0.1" in allow_origin


class TestPathTraversalSecurity:
    """Test path traversal prevention (SEC-003)."""

    def test_reject_path_with_dotdot(self, capsys: pytest.CaptureFixture[str]) -> None:
        """Test that paths with '..' sequences are rejected."""
        from meerkat.cli import _validate_db_path

        with pytest.raises(SystemExit) as exc_info:
            _validate_db_path("/tmp/../etc/passwd")

        assert exc_info.value.code == 1
        captured = capsys.readouterr()
        assert "Path traversal detected" in captured.out

    def test_reject_relative_path_traversal(self, capsys: pytest.CaptureFixture[str]) -> None:
        """Test that relative paths with traversal are rejected."""
        from meerkat.cli import _validate_db_path

        with pytest.raises(SystemExit) as exc_info:
            _validate_db_path("../../etc/passwd")

        assert exc_info.value.code == 1
        captured = capsys.readouterr()
        assert "Path traversal detected" in captured.out

    def test_reject_path_outside_home_and_cwd(
        self, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Test that paths outside home, CWD, and /tmp are rejected."""
        from meerkat.cli import _validate_db_path

        # Use a forbidden path that's not in home, cwd, or /tmp
        # /root is typically not accessible and is not in any allowed dirs
        forbidden_path = "/root/forbidden/database.db"

        # Mock Path.home() and Path.cwd() to ensure they're different from /root
        with tempfile.TemporaryDirectory() as temp_home, \
             tempfile.TemporaryDirectory() as temp_cwd:

            home_path = Path(temp_home)
            cwd_path = Path(temp_cwd)

            monkeypatch.setattr(Path, "home", lambda: home_path)
            monkeypatch.setattr(Path, "cwd", lambda: cwd_path)

            with pytest.raises(SystemExit) as exc_info:
                _validate_db_path(forbidden_path)

            assert exc_info.value.code == 1
            captured = capsys.readouterr()
            assert "must be within your home directory, current directory, or /tmp" in captured.out

    def test_accept_valid_path_in_home(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test that valid paths within home directory are accepted."""
        from meerkat.cli import _validate_db_path

        with tempfile.TemporaryDirectory() as temp_home:
            home_path = Path(temp_home)
            db_path = home_path / "meerkat" / "test.db"

            # Create directory
            db_path.parent.mkdir(parents=True, exist_ok=True)

            monkeypatch.setattr(Path, "home", lambda: home_path)

            result = _validate_db_path(str(db_path))
            assert result == str(db_path.resolve())

    def test_accept_valid_path_in_cwd(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test that valid paths within CWD are accepted."""
        from meerkat.cli import _validate_db_path

        with tempfile.TemporaryDirectory() as temp_cwd:
            cwd_path = Path(temp_cwd)
            db_path = cwd_path / "data" / "test.db"

            # Create directory
            db_path.parent.mkdir(parents=True, exist_ok=True)

            monkeypatch.setattr(Path, "cwd", lambda: cwd_path)

            result = _validate_db_path(str(db_path))
            assert result == str(db_path.resolve())

    def test_accept_valid_path_in_tmp(self) -> None:
        """Test that valid paths within /tmp are accepted (for testing)."""
        from meerkat.cli import _validate_db_path

        # Use actual temp file
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as temp_db:
            db_path = temp_db.name

        try:
            result = _validate_db_path(db_path)
            assert result == str(Path(db_path).resolve())
            assert result.startswith("/tmp")
        finally:
            # Cleanup
            Path(db_path).unlink(missing_ok=True)


class TestNetworkExposureSecurity:
    """Test network exposure validation (SEC-002)."""

    def test_reject_nonlocalhost_without_flag(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """Test that non-localhost host requires --expose-to-network flag."""
        from meerkat.cli import cmd_ui

        with pytest.raises(SystemExit) as exc_info:
            sys.argv = ["meerkat", "ui", "--host=0.0.0.0"]
            cmd_ui()

        assert exc_info.value.code == 1
        captured = capsys.readouterr()
        assert "Cannot bind to non-localhost address without explicit flag" in captured.out
        assert "--expose-to-network" in captured.out

    def test_allow_nonlocalhost_with_flag(
        self, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Test that non-localhost host works with --expose-to-network flag."""
        from meerkat.local import server as server_module

        # Mock uvicorn.run to prevent actual server start
        mock_run_called = []
        def mock_run(*args: Any, **kwargs: Any) -> None:
            mock_run_called.append((args, kwargs))

        mock_uvicorn = type("uvicorn", (), {"run": mock_run})()
        monkeypatch.setattr(server_module, "uvicorn", mock_uvicorn)

        from meerkat.cli import cmd_ui

        with tempfile.NamedTemporaryFile(suffix=".db") as temp_db:
            sys.argv = [
                "meerkat", "ui",
                f"--db={temp_db.name}",
                "--host=0.0.0.0",
                "--expose-to-network"
            ]
            cmd_ui()

        # Should show security warning
        captured = capsys.readouterr()
        assert "SECURITY WARNING" in captured.out
        assert "Server Exposed to Network" in captured.out

        # Server should have been started
        assert len(mock_run_called) == 1

    def test_allow_localhost_without_flag(
        self, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Test that localhost works without --expose-to-network flag."""
        from meerkat.local import server as server_module

        # Mock uvicorn.run
        mock_run_called = []
        def mock_run(*args: Any, **kwargs: Any) -> None:
            mock_run_called.append((args, kwargs))

        mock_uvicorn = type("uvicorn", (), {"run": mock_run})()
        monkeypatch.setattr(server_module, "uvicorn", mock_uvicorn)

        from meerkat.cli import cmd_ui

        with tempfile.NamedTemporaryFile(suffix=".db") as temp_db:
            sys.argv = ["meerkat", "ui", f"--db={temp_db.name}", "--host=127.0.0.1"]
            cmd_ui()

        # Should NOT show security warning
        captured = capsys.readouterr()
        assert "SECURITY WARNING" not in captured.out

        # Server should have been started
        assert len(mock_run_called) == 1


class TestErrorMessageSanitization:
    """Test error message sanitization (QL-001)."""

    def test_list_traces_generic_error_message(
        self, temp_db: str, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Test /api/traces returns generic error message on exception."""
        server = LocalServer(db_path=temp_db)
        client = TestClient(server.app)

        # Mock list_traces to raise exception with sensitive info
        def mock_list_traces(*args: Any, **kwargs: Any) -> None:
            raise RuntimeError("Database at /secret/path/db.sqlite failed")

        monkeypatch.setattr(server.backend, "list_traces", mock_list_traces)

        response = client.get("/api/traces")

        assert response.status_code == 500
        error_detail = response.json()["detail"]

        # Should NOT leak sensitive path information
        assert "/secret/path" not in error_detail
        assert "db.sqlite" not in error_detail

        # Should return generic message
        assert error_detail == "Internal server error"

        server.stop()

    def test_get_trace_generic_error_message(
        self, temp_db: str, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Test /api/traces/{id} returns generic error message on exception."""
        server = LocalServer(db_path=temp_db)
        client = TestClient(server.app)

        # Mock get_trace to raise exception with sensitive info
        def mock_get_trace(*args: Any, **kwargs: Any) -> None:
            raise RuntimeError("SQL: SELECT * FROM traces WHERE id='abc'")

        monkeypatch.setattr(server.backend, "get_trace", mock_get_trace)

        response = client.get("/api/traces/test-id")

        assert response.status_code == 500
        error_detail = response.json()["detail"]

        # Should NOT leak SQL query
        assert "SELECT" not in error_detail
        assert "SQL:" not in error_detail

        # Should return generic message
        assert error_detail == "Internal server error"

        server.stop()

    def test_get_trace_not_found_sanitized(
        self, temp_db: str, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Test /api/traces/{id} returns sanitized 404 message."""
        server = LocalServer(db_path=temp_db)
        client = TestClient(server.app)

        # Mock get_trace to raise ValueError with internal details
        def mock_get_trace(*args: Any, **kwargs: Any) -> None:
            raise ValueError(f"Trace ID abc-123 not found in table traces at row 456")

        monkeypatch.setattr(server.backend, "get_trace", mock_get_trace)

        response = client.get("/api/traces/abc-123")

        assert response.status_code == 404
        error_detail = response.json()["detail"]

        # Should NOT leak internal details
        assert "table traces" not in error_detail
        assert "row 456" not in error_detail

        # Should return generic message
        assert error_detail == "Trace not found"

        server.stop()

    def test_stats_generic_error_message(
        self, temp_db: str, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Test /api/stats returns generic error message on exception."""
        server = LocalServer(db_path=temp_db)
        client = TestClient(server.app)

        # Mock _handle_stats to raise exception with sensitive info
        def mock_handle_stats() -> None:
            raise RuntimeError("Database connection string: postgresql://user:pass@host/db")

        monkeypatch.setattr(server, "_handle_stats", mock_handle_stats)

        response = client.get("/api/stats")

        assert response.status_code == 500
        error_detail = response.json()["detail"]

        # Should NOT leak connection string
        assert "postgresql://" not in error_detail
        assert "user:pass" not in error_detail

        # Should return generic message
        assert error_detail == "Internal server error"

        server.stop()


class TestSecurityLogging:
    """Test that security events are properly logged (TD-001)."""

    def test_path_traversal_logged(
        self, capsys: pytest.CaptureFixture[str], caplog: pytest.LogCaptureFixture
    ) -> None:
        """Test that path traversal attempts are logged."""
        from meerkat.cli import _validate_db_path
        import logging

        caplog.set_level(logging.ERROR)

        with pytest.raises(SystemExit):
            _validate_db_path("../../../etc/passwd")

        # Check that error was logged
        assert any("Path traversal attempt detected" in record.message
                   for record in caplog.records)

    def test_network_exposure_logged(
        self, capsys: pytest.CaptureFixture[str],
        caplog: pytest.LogCaptureFixture,
        monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Test that network exposure attempts are logged."""
        from meerkat.local import server as server_module
        import logging

        caplog.set_level(logging.WARNING)

        # Mock uvicorn.run
        mock_uvicorn = type("uvicorn", (), {"run": lambda *a, **k: None})()
        monkeypatch.setattr(server_module, "uvicorn", mock_uvicorn)

        from meerkat.cli import cmd_ui

        with tempfile.NamedTemporaryFile(suffix=".db") as temp_db:
            sys.argv = [
                "meerkat", "ui",
                f"--db={temp_db.name}",
                "--host=0.0.0.0",
                "--expose-to-network"
            ]
            cmd_ui()

        # Check that warning was logged
        assert any("Server exposed to network" in record.message
                   for record in caplog.records)
