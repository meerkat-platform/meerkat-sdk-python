"""Tests for async client methods."""

import asyncio
import tempfile
from pathlib import Path

import pytest

from meerkat import MeerkatClient


class TestAsyncMethods:
    """Tests for async client methods."""

    @pytest.fixture
    def async_client(self):
        """Create a client for async testing."""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "async_test.db"
            client = MeerkatClient(local=True, db_path=str(db_path))
            yield client
            client.close()

    @pytest.mark.asyncio
    async def test_trace_async(self, async_client):
        """Test creating a trace asynchronously."""
        trace_id = await async_client.trace_async(
            name="async-trace", input_data={"key": "value"}, tags=["async", "test"]
        )

        assert trace_id is not None
        assert isinstance(trace_id, str)

        # Verify the trace was created
        trace = async_client.get_trace(trace_id)
        assert trace["name"] == "async-trace"
        assert trace["input_data"] == {"key": "value"}
        assert "async" in trace["tags"]

    @pytest.mark.asyncio
    async def test_update_trace_async(self, async_client):
        """Test updating a trace asynchronously."""
        # Create trace
        trace_id = await async_client.trace_async(name="test-trace")

        # Update trace asynchronously
        await async_client.update_trace_async(
            trace_id=trace_id, output_data={"result": "success"}, error=None
        )

        # Verify update
        trace = async_client.get_trace(trace_id)
        assert trace["output_data"] == {"result": "success"}
        assert trace["error"] is None

    @pytest.mark.asyncio
    async def test_add_span_async(self, async_client):
        """Test adding a span asynchronously."""
        # Create trace
        trace_id = await async_client.trace_async(name="test-trace")

        # Add span asynchronously
        span_id = await async_client.add_span_async(
            trace_id=trace_id,
            name="async-span",
            span_type="llm",
            input_data={"prompt": "test"},
        )

        assert span_id is not None
        assert isinstance(span_id, str)

        # Verify span was added
        trace = async_client.get_trace(trace_id)
        assert len(trace["spans"]) == 1
        assert trace["spans"][0]["name"] == "async-span"
        assert trace["spans"][0]["span_type"] == "llm"

    @pytest.mark.asyncio
    async def test_update_span_async(self, async_client):
        """Test updating a span asynchronously."""
        # Create trace and span
        trace_id = await async_client.trace_async(name="test-trace")
        span_id = await async_client.add_span_async(
            trace_id=trace_id, name="test-span", span_type="llm"
        )

        # Update span asynchronously
        await async_client.update_span_async(
            span_id=span_id, output_data={"completion": "done"}
        )

        # Verify update
        trace = async_client.get_trace(trace_id)
        assert trace["spans"][0]["output_data"] == {"completion": "done"}

    @pytest.mark.asyncio
    async def test_get_trace_async(self, async_client):
        """Test retrieving a trace asynchronously."""
        # Create trace
        trace_id = await async_client.trace_async(
            name="test-trace", input_data={"test": "data"}
        )

        # Get trace asynchronously
        trace = await async_client.get_trace_async(trace_id)

        assert trace["id"] == trace_id
        assert trace["name"] == "test-trace"
        assert trace["input_data"] == {"test": "data"}

    @pytest.mark.asyncio
    async def test_list_traces_async(self, async_client):
        """Test listing traces asynchronously."""
        # Create multiple traces
        trace_ids = []
        for i in range(3):
            trace_id = await async_client.trace_async(name=f"trace-{i}")
            trace_ids.append(trace_id)

        # List traces asynchronously
        traces = await async_client.list_traces_async(limit=10)

        assert len(traces) >= 3
        trace_names = {t["name"] for t in traces}
        assert "trace-0" in trace_names
        assert "trace-1" in trace_names
        assert "trace-2" in trace_names

    @pytest.mark.asyncio
    async def test_flush_async(self, async_client):
        """Test flushing asynchronously."""
        # Create trace
        trace_id = await async_client.trace_async(name="test-trace")

        # Flush asynchronously
        await async_client.flush_async()

        # Verify trace is accessible
        trace = async_client.get_trace(trace_id)
        assert trace["id"] == trace_id

    @pytest.mark.asyncio
    async def test_async_context_manager(self, async_client):
        """Test async context manager support."""
        async with async_client as client:
            trace_id = await client.trace_async(name="context-test")
            assert trace_id is not None

        # Client should auto-flush on exit
        # Note: client is closed after context exit, so we can't verify directly

    @pytest.mark.asyncio
    async def test_concurrent_async_operations(self, async_client):
        """Test concurrent async trace creation."""
        # Create multiple traces concurrently
        tasks = []
        for i in range(10):
            task = async_client.trace_async(name=f"concurrent-{i}", tags=["concurrent"])
            tasks.append(task)

        trace_ids = await asyncio.gather(*tasks)

        assert len(trace_ids) == 10
        assert len(set(trace_ids)) == 10  # All unique

        # Verify all traces were created
        traces = await async_client.list_traces_async(filters={"tags": ["concurrent"]})
        assert len(traces) == 10

    @pytest.mark.asyncio
    async def test_mixed_sync_async_operations(self, async_client):
        """Test mixing sync and async operations."""
        # Create trace asynchronously
        trace_id = await async_client.trace_async(name="mixed-test")

        # Update synchronously
        async_client.update_trace(trace_id=trace_id, output_data={"sync": "update"})

        # Add span asynchronously
        span_id = await async_client.add_span_async(
            trace_id=trace_id, name="async-span", span_type="test"
        )

        # Update span synchronously
        async_client.update_span(span_id=span_id, output_data={"sync": "span_update"})

        # Verify all operations succeeded
        trace = async_client.get_trace(trace_id)
        assert trace["output_data"] == {"sync": "update"}
        assert len(trace["spans"]) == 1
        assert trace["spans"][0]["output_data"] == {"sync": "span_update"}

    @pytest.mark.asyncio
    async def test_async_with_filters(self, async_client):
        """Test async list with filters."""
        # Create traces with different tags
        await async_client.trace_async(name="prod-1", tags=["production"])
        await async_client.trace_async(name="prod-2", tags=["production"])
        await async_client.trace_async(name="dev-1", tags=["development"])

        # List only production traces
        traces = await async_client.list_traces_async(filters={"tags": ["production"]})

        assert len(traces) == 2
        for trace in traces:
            assert "production" in trace["tags"]

    @pytest.mark.asyncio
    async def test_async_error_handling(self, async_client):
        """Test async methods handle errors properly."""
        # Try to get non-existent trace
        with pytest.raises(ValueError, match="not found"):
            await async_client.get_trace_async("non-existent-id")

    @pytest.mark.asyncio
    async def test_async_performance(self, async_client):
        """Test async operations don't block event loop."""
        import time

        # Create traces in parallel
        start = time.time()
        tasks = [async_client.trace_async(name=f"perf-{i}") for i in range(50)]
        await asyncio.gather(*tasks)
        elapsed = time.time() - start

        # Should be fast since operations run concurrently
        print(f"\nCreated 50 traces in {elapsed:.3f}s")
        assert elapsed < 1.0  # Should take less than 1 second

    @pytest.mark.asyncio
    async def test_async_full_workflow(self, async_client):
        """Test a complete async workflow."""
        # Create trace
        trace_id = await async_client.trace_async(
            name="workflow-test", input_data={"step": 1}, tags=["workflow"]
        )

        # Add multiple spans
        span1 = await async_client.add_span_async(
            trace_id=trace_id, name="step-1", span_type="llm", input_data={"prompt": "test"}
        )

        span2 = await async_client.add_span_async(
            trace_id=trace_id, name="step-2", span_type="tool", input_data={"tool": "search"}
        )

        # Update spans
        await async_client.update_span_async(span1, output_data={"response": "done"})
        await async_client.update_span_async(span2, output_data={"results": [1, 2, 3]})

        # Update trace
        await async_client.update_trace_async(
            trace_id=trace_id, output_data={"final": "complete"}, metadata={"duration": 123}
        )

        # Flush
        await async_client.flush_async()

        # Verify everything
        trace = await async_client.get_trace_async(trace_id)
        assert trace["name"] == "workflow-test"
        assert trace["output_data"] == {"final": "complete"}
        assert trace["metadata"]["duration"] == 123
        assert len(trace["spans"]) == 2
        assert trace["spans"][0]["output_data"] == {"response": "done"}
        assert trace["spans"][1]["output_data"] == {"results": [1, 2, 3]}
