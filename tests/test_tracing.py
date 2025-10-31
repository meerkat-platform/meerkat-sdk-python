"""
Tests for tracing decorators and context managers.
"""

import pytest

import meerkat
from meerkat.client import MeerkatClient


def test_trace_decorator_basic(local_client: MeerkatClient):
    """Test basic @trace decorator."""

    @meerkat.trace
    def add_numbers(a: int, b: int) -> int:
        return a + b

    result = add_numbers(2, 3)

    assert result == 5

    # Verify trace was created
    traces = local_client.list_traces()
    assert len(traces) == 1
    assert traces[0]["name"] == "add_numbers"
    assert traces[0]["input_data"]["args"] == (2, 3)
    assert traces[0]["output_data"] == 5


def test_trace_decorator_with_custom_name(local_client: MeerkatClient):
    """Test @trace decorator with custom name."""

    @meerkat.trace(name="custom_operation")
    def my_function():
        return "result"

    result = my_function()

    assert result == "result"

    traces = local_client.list_traces()
    assert len(traces) == 1
    assert traces[0]["name"] == "custom_operation"


def test_trace_decorator_with_tags(local_client: MeerkatClient):
    """Test @trace decorator with tags."""

    @meerkat.trace(tags=["math", "test"])
    def multiply(x: int, y: int) -> int:
        return x * y

    multiply(4, 5)

    traces = local_client.list_traces()
    assert len(traces) == 1
    assert "math" in traces[0]["tags"]
    assert "test" in traces[0]["tags"]


def test_trace_decorator_with_error(local_client: MeerkatClient):
    """Test @trace decorator captures errors."""

    @meerkat.trace
    def failing_function():
        raise ValueError("Test error")

    with pytest.raises(ValueError, match="Test error"):
        failing_function()

    # Verify trace captured error
    traces = local_client.list_traces()
    assert len(traces) == 1
    assert traces[0]["error"] == "Test error"
    assert traces[0]["metadata"]["error_type"] == "ValueError"


def test_trace_decorator_async(local_client: MeerkatClient):
    """Test @trace decorator with async function."""

    @meerkat.trace
    async def async_function(x: int) -> int:
        return x * 2

    import asyncio

    result = asyncio.run(async_function(5))

    assert result == 10

    traces = local_client.list_traces()
    assert len(traces) == 1
    assert traces[0]["name"] == "async_function"
    assert traces[0]["output_data"] == 10


def test_trace_context_manager(local_client: MeerkatClient):
    """Test trace_context context manager."""
    from meerkat.tracing import trace_context

    with trace_context("my_operation") as trace_id:
        assert trace_id is not None
        assert isinstance(trace_id, str)

    # Verify trace exists
    trace = local_client.get_trace(trace_id)
    assert trace["name"] == "my_operation"


def test_trace_context_manager_with_error(local_client: MeerkatClient):
    """Test trace_context captures errors."""
    from meerkat.tracing import trace_context

    with pytest.raises(RuntimeError, match="Test error"):
        with trace_context("failing_operation") as trace_id:
            raise RuntimeError("Test error")

    # Verify trace captured error
    trace = local_client.get_trace(trace_id)
    assert trace["error"] == "Test error"
    assert trace["metadata"]["error_type"] == "RuntimeError"


def test_trace_not_initialized():
    """Test trace works gracefully when not initialized."""
    import meerkat

    # Reset global client
    meerkat._client = None

    @meerkat.trace
    def my_function(x: int) -> int:
        return x * 2

    # Should not raise, just run normally
    result = my_function(5)
    assert result == 10


def test_trace_metadata(local_client: MeerkatClient):
    """Test trace captures metadata like duration."""

    @meerkat.trace
    def slow_function():
        import time

        time.sleep(0.01)  # 10ms
        return "done"

    slow_function()

    traces = local_client.list_traces()
    assert len(traces) == 1
    assert "duration_ms" in traces[0]["metadata"]
    # Should be at least 10ms
    assert traces[0]["metadata"]["duration_ms"] >= 10
