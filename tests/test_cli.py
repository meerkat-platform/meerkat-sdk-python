"""
Tests for CLI commands.

Tests the command-line interface functionality.
"""

import sys
from pathlib import Path
from typing import Generator
from unittest.mock import MagicMock, patch

import pytest
import tempfile


@pytest.fixture
def temp_db() -> Generator[str, None, None]:
    """Create a temporary database for testing."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name

    yield db_path

    # Cleanup
    Path(db_path).unlink(missing_ok=True)


class TestCLIHelp:
    """Test CLI help and argument parsing."""

    def test_show_help_no_args(self, capsys: pytest.CaptureFixture) -> None:
        """Test help is shown when no arguments provided."""
        from meerkat.cli import main

        with pytest.raises(SystemExit) as exc_info:
            sys.argv = ["meerkat"]
            main()

        assert exc_info.value.code == 0
        captured = capsys.readouterr()
        assert "Meerkat CLI" in captured.out
        assert "Usage:" in captured.out

    def test_show_help_explicit(self, capsys: pytest.CaptureFixture) -> None:
        """Test explicit help command."""
        from meerkat.cli import main

        sys.argv = ["meerkat", "help"]
        main()

        captured = capsys.readouterr()
        assert "Meerkat CLI" in captured.out
        assert "Commands:" in captured.out

    def test_show_help_flag(self, capsys: pytest.CaptureFixture) -> None:
        """Test help flag."""
        from meerkat.cli import main

        sys.argv = ["meerkat", "--help"]
        main()

        captured = capsys.readouterr()
        assert "Meerkat CLI" in captured.out

    def test_unknown_command(self, capsys: pytest.CaptureFixture) -> None:
        """Test unknown command shows help and exits."""
        from meerkat.cli import main

        with pytest.raises(SystemExit) as exc_info:
            sys.argv = ["meerkat", "invalid-command"]
            main()

        assert exc_info.value.code == 1
        captured = capsys.readouterr()
        assert "Unknown command: invalid-command" in captured.out


class TestCLIList:
    """Test 'meerkat list' command."""

    def test_list_no_database(self, capsys: pytest.CaptureFixture) -> None:
        """Test list command when database doesn't exist."""
        from meerkat.cli import main

        sys.argv = ["meerkat", "list"]
        main()

        captured = capsys.readouterr()
        assert "No traces found" in captured.out

    def test_list_with_data(
        self, temp_db: str, capsys: pytest.CaptureFixture
    ) -> None:
        """Test list command with actual data."""
        from meerkat.local.backend import LocalBackend
        from meerkat.cli import main

        # Create test data
        backend = LocalBackend(db_path=temp_db)
        backend.create_trace(name="Test Trace", input_data={"test": "data"})
        backend.flush()
        backend.close()

        # Mock Path.home to return temp directory
        with patch("meerkat.cli.Path.home") as mock_home:
            mock_home.return_value = Path(temp_db).parent
            # Rename temp db to expected name
            expected_db = Path(temp_db).parent / ".meerkat" / "meerkat.db"
            expected_db.parent.mkdir(exist_ok=True)
            Path(temp_db).rename(expected_db)

            try:
                sys.argv = ["meerkat", "list"]
                main()

                captured = capsys.readouterr()
                assert "Recent Traces" in captured.out
                assert "Test Trace" in captured.out
            finally:
                # Cleanup
                expected_db.unlink(missing_ok=True)


class TestCLIShow:
    """Test 'meerkat show' command."""

    def test_show_no_trace_id(self, capsys: pytest.CaptureFixture) -> None:
        """Test show command without trace ID."""
        from meerkat.cli import main

        with pytest.raises(SystemExit) as exc_info:
            sys.argv = ["meerkat", "show"]
            main()

        assert exc_info.value.code == 1
        captured = capsys.readouterr()
        assert "Usage:" in captured.out

    def test_show_nonexistent_trace(self, capsys: pytest.CaptureFixture) -> None:
        """Test show command with nonexistent trace."""
        from meerkat.cli import main

        with pytest.raises(SystemExit) as exc_info:
            sys.argv = ["meerkat", "show", "nonexistent-id"]
            main()

        assert exc_info.value.code == 1

    def test_show_existing_trace(
        self, temp_db: str, capsys: pytest.CaptureFixture
    ) -> None:
        """Test show command displays trace details successfully."""
        from meerkat.local.backend import LocalBackend
        from meerkat.cli import main

        # Create test trace with full details
        backend = LocalBackend(db_path=temp_db)
        trace_id = backend.create_trace(
            name="Test Trace",
            input_data={"query": "test"},
            tags=["test", "example"]
        )
        span_id = backend.add_span(
            trace_id=trace_id,
            span_type="llm",
            name="OpenAI Call"
        )
        backend.update_trace(
            trace_id=trace_id,
            output_data={"result": "success"}
        )
        backend.flush()
        backend.close()

        # Mock Path.home to return temp directory
        with patch("meerkat.cli.Path.home") as mock_home:
            mock_home.return_value = Path(temp_db).parent
            # Rename temp db to expected name
            expected_db = Path(temp_db).parent / ".meerkat" / "meerkat.db"
            expected_db.parent.mkdir(exist_ok=True)
            Path(temp_db).rename(expected_db)

            try:
                sys.argv = ["meerkat", "show", trace_id]
                main()

                captured = capsys.readouterr()
                assert "Trace Details" in captured.out
                assert "Test Trace" in captured.out
                assert trace_id in captured.out
                assert "Success" in captured.out
                assert "Spans" in captured.out
                assert "OpenAI Call" in captured.out
            finally:
                # Cleanup
                expected_db.unlink(missing_ok=True)


class TestCLIStats:
    """Test 'meerkat stats' command."""

    def test_stats_empty_database(self, capsys: pytest.CaptureFixture) -> None:
        """Test stats command with empty database."""
        from meerkat.cli import main

        sys.argv = ["meerkat", "stats"]
        main()

        captured = capsys.readouterr()
        assert "Meerkat Statistics" in captured.out
        assert "Traces:" in captured.out


class TestCLIClean:
    """Test 'meerkat clean' command."""

    def test_clean_default_days(self, capsys: pytest.CaptureFixture) -> None:
        """Test clean command with default days."""
        from meerkat.cli import main

        sys.argv = ["meerkat", "clean"]
        main()

        captured = capsys.readouterr()
        assert "Cleaning traces older than 30 days" in captured.out

    def test_clean_custom_days(self, capsys: pytest.CaptureFixture) -> None:
        """Test clean command with custom days."""
        from meerkat.cli import main

        sys.argv = ["meerkat", "clean", "--days", "60"]
        main()

        captured = capsys.readouterr()
        assert "Cleaning traces older than 60 days" in captured.out

    def test_clean_invalid_days(self, capsys: pytest.CaptureFixture) -> None:
        """Test clean command with invalid days value."""
        from meerkat.cli import main

        with pytest.raises(SystemExit) as exc_info:
            sys.argv = ["meerkat", "clean", "--days", "invalid"]
            main()

        assert exc_info.value.code == 1
        captured = capsys.readouterr()
        assert "Invalid days value" in captured.out


class TestCLIUI:
    """Test 'meerkat ui' command."""

    def test_ui_missing_fastapi(self, capsys: pytest.CaptureFixture) -> None:
        """Test ui command when FastAPI is not installed."""
        from meerkat.cli import main

        # Mock the import to simulate FastAPI not being available
        with patch.dict("sys.modules", {"meerkat.local.server": None}):
            with pytest.raises(SystemExit) as exc_info:
                sys.argv = ["meerkat", "ui"]
                try:
                    main()
                except (ImportError, AttributeError):
                    # Expected when mocking fails
                    pass

    def test_ui_keyboard_interrupt(self, capsys: pytest.CaptureFixture) -> None:
        """Test ui command handles keyboard interrupt."""
        from meerkat.cli import main

        # Mock start_server to raise KeyboardInterrupt
        mock_start_server = MagicMock(side_effect=KeyboardInterrupt())

        with patch("meerkat.local.server.start_server", mock_start_server):
            sys.argv = ["meerkat", "ui"]
            main()

            captured = capsys.readouterr()
            assert "Server stopped" in captured.out

    def test_ui_generic_error(self, capsys: pytest.CaptureFixture) -> None:
        """Test ui command handles generic errors."""
        from meerkat.cli import main

        # Mock start_server to raise generic exception
        mock_start_server = MagicMock(side_effect=Exception("Test error"))

        with patch("meerkat.local.server.start_server", mock_start_server):
            with pytest.raises(SystemExit) as exc_info:
                sys.argv = ["meerkat", "ui"]
                main()

            assert exc_info.value.code == 1
            captured = capsys.readouterr()
            assert "Error starting server" in captured.out

    def test_ui_with_custom_args(self) -> None:
        """Test ui command with custom arguments."""
        from meerkat.cli import main

        mock_start_server = MagicMock(side_effect=KeyboardInterrupt())

        with patch("meerkat.local.server.start_server", mock_start_server):
            sys.argv = ["meerkat", "ui", "--host=0.0.0.0", "--port=8080", "--db=/tmp/test.db"]
            main()

            # Verify start_server was called with correct arguments
            mock_start_server.assert_called_once()
            call_kwargs = mock_start_server.call_args.kwargs
            assert call_kwargs["host"] == "0.0.0.0"
            assert call_kwargs["port"] == 8080
            assert call_kwargs["db_path"] == "/tmp/test.db"
            assert call_kwargs["blocking"] is True
