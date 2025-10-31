"""
Tests for MeerkatClient.
"""

import pytest

import meerkat
from meerkat.client import MeerkatClient


def test_init_local_mode(temp_db_path: str, clean_meerkat_env: None):
    """Test initialization in local mode."""
    client = meerkat.init(local=True, db_path=temp_db_path)

    assert client is not None
    assert isinstance(client, MeerkatClient)
    assert client.is_local is True
    assert client.project_id == "default"

    client.close()


def test_init_with_custom_project(temp_db_path: str, clean_meerkat_env: None):
    """Test initialization with custom project ID."""
    client = meerkat.init(local=True, db_path=temp_db_path, project_id="test-project")

    assert client.project_id == "test-project"

    client.close()


def test_get_client_not_initialized():
    """Test get_client raises error when not initialized."""
    import meerkat

    # Reset global client
    meerkat._client = None

    with pytest.raises(RuntimeError, match="Meerkat not initialized"):
        meerkat.get_client()


def test_get_client_returns_initialized_client(local_client: MeerkatClient):
    """Test get_client returns the initialized client."""
    client = meerkat.get_client()

    assert client is local_client
    assert isinstance(client, MeerkatClient)


def test_create_trace(local_client: MeerkatClient):
    """Test creating a trace."""
    trace_id = local_client.trace(
        name="test_trace",
        input_data={"query": "test"},
        tags=["test"],
    )

    assert trace_id is not None
    assert isinstance(trace_id, str)

    # Verify trace exists
    trace = local_client.get_trace(trace_id)
    assert trace["name"] == "test_trace"
    assert trace["input_data"] == {"query": "test"}
    assert "test" in trace["tags"]


def test_update_trace(local_client: MeerkatClient):
    """Test updating a trace."""
    trace_id = local_client.trace(name="test_trace")

    local_client.update_trace(
        trace_id=trace_id,
        output_data={"result": "success"},
        metadata={"duration_ms": 123.45},
    )

    # Verify update
    trace = local_client.get_trace(trace_id)
    assert trace["output_data"] == {"result": "success"}
    assert trace["metadata"]["duration_ms"] == 123.45


def test_add_span(local_client: MeerkatClient):
    """Test adding a span to a trace."""
    trace_id = local_client.trace(name="test_trace")

    span_id = local_client.add_span(
        trace_id=trace_id,
        name="llm_call",
        span_type="llm",
        input_data={"prompt": "Hello"},
        output_data={"response": "Hi there!"},
    )

    assert span_id is not None

    # Verify span is attached to trace
    trace = local_client.get_trace(trace_id)
    assert len(trace["spans"]) == 1
    assert trace["spans"][0]["name"] == "llm_call"
    assert trace["spans"][0]["span_type"] == "llm"


def test_list_traces(local_client: MeerkatClient):
    """Test listing traces."""
    # Create multiple traces
    for i in range(5):
        local_client.trace(name=f"test_trace_{i}")

    traces = local_client.list_traces(limit=10)

    assert len(traces) == 5
    assert all(trace["name"].startswith("test_trace_") for trace in traces)


def test_list_traces_with_limit(local_client: MeerkatClient):
    """Test listing traces with limit."""
    # Create multiple traces
    for i in range(10):
        local_client.trace(name=f"test_trace_{i}")

    traces = local_client.list_traces(limit=3)

    assert len(traces) == 3


def test_flush(local_client: MeerkatClient):
    """Test flush doesn't raise errors."""
    local_client.trace(name="test_trace")
    local_client.flush()  # Should not raise


def test_context_manager(temp_db_path: str, clean_meerkat_env: None):
    """Test client works as context manager."""
    with meerkat.init(local=True, db_path=temp_db_path) as client:
        trace_id = client.trace(name="test_trace")
        assert trace_id is not None

    # Client should be closed after exiting context
