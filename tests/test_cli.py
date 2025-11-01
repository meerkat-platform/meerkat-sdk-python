import sys
from unittest.mock import MagicMock, patch

import pytest
from meerkat import cli


def test_main_no_command():
    with patch.object(sys, "argv", ["meerkat"]), patch("meerkat.cli.show_help") as mock_show_help:
        with pytest.raises(SystemExit) as e:
            cli.main()
        assert e.type == SystemExit
        assert e.value.code == 0
        mock_show_help.assert_called_once()


@pytest.mark.parametrize(
    "command", ["ui", "list", "show", "stats", "clean", "help", "-h", "--help"]
)
def test_main_commands(command):
    with patch.object(sys, "argv", ["meerkat", command, "test_id"]), patch(
        f"meerkat.cli.cmd_{command.replace('-', '_')}",
        side_effect=lambda: None,
    ) if command not in ["help", "-h", "--help"] else patch(
        "meerkat.cli.show_help", side_effect=lambda: None
    ) as mock_cmd:
        try:
            cli.main()
        except SystemExit:
            # Avoid exit for simplicity
            pass


def test_main_unknown_command():
    with patch.object(sys, "argv", ["meerkat", "unknown"]), patch(
        "meerkat.cli.show_help"
    ) as mock_show_help:
        with pytest.raises(SystemExit) as e:
            cli.main()
        assert e.type == SystemExit
        assert e.value.code == 1
        mock_show_help.assert_called_once()


def test_show_help(capsys):
    cli.show_help()
    captured = capsys.readouterr()
    assert "Usage:" in captured.out


def test_cmd_ui(capsys):
    cli.cmd_ui()
    captured = capsys.readouterr()
    assert "Opening web UI" in captured.out


@patch("meerkat.cli.Path.home")
@patch("meerkat.local.backend.LocalBackend")
def test_cmd_list(mock_backend, mock_home, capsys):
    mock_home.return_value.__truediv__.return_value.__truediv__.return_value.exists.return_value = True
    mock_instance = MagicMock()
    mock_instance.list_traces.return_value = [
        {
            "id": "1",
            "name": "test",
            "created_at": "2023-01-01T00:00:00",
            "error": None,
        }
    ]
    mock_backend.return_value = mock_instance

    cli.cmd_list()
    captured = capsys.readouterr()
    assert "Recent Traces" in captured.out
    assert "test" in captured.out


@patch("meerkat.local.backend.LocalBackend")
def test_cmd_show(mock_backend, capsys):
    mock_instance = MagicMock()
    mock_instance.get_trace.return_value = {
        "id": "1",
        "name": "test",
        "project_id": "proj_1",
        "created_at": "2023-01-01T00:00:00",
        "updated_at": "2023-01-01T00:00:00",
        "duration_ms": 100,
        "tags": ["tag1"],
        "error": None,
        "input_data": "{}",
        "output_data": "{}",
        "spans": [],
    }
    mock_backend.return_value = mock_instance

    with patch.object(sys, "argv", ["meerkat", "show", "1"]):
        cli.cmd_show()
    captured = capsys.readouterr()
    assert "Trace Details" in captured.out
    assert "test" in captured.out


@patch("meerkat.cli.Path.home")
@patch("meerkat.local.backend.LocalBackend")
def test_cmd_stats(mock_backend, mock_home, capsys):
    mock_db_path = MagicMock()
    mock_db_path.exists.return_value = True
    mock_db_path.stat.return_value.st_size = 1024 * 1024
    mock_home.return_value.__truediv__.return_value.__truediv__.return_value = mock_db_path

    mock_cursor = MagicMock()
    mock_cursor.fetchone.side_effect = [(10,), (100,), (5,)]
    mock_conn = MagicMock()
    mock_conn.cursor.return_value = mock_cursor
    mock_instance = MagicMock()
    mock_instance.conn = mock_conn
    mock_backend.return_value = mock_instance

    cli.cmd_stats()
    captured = capsys.readouterr()
    assert "Meerkat Statistics" in captured.out
    assert "1.00 MB" in captured.out
    assert "Traces:     10" in captured.out


def test_cmd_clean(capsys):
    with patch.object(sys, "argv", ["meerkat", "clean", "--days", "15"]):
        cli.cmd_clean()
    captured = capsys.readouterr()
    assert "Cleaning traces older than 15 days" in captured.out
