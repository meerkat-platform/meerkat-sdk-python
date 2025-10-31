"""Tests for buffering and performance features."""

import sqlite3
import tempfile
import time
from pathlib import Path

import pytest

from meerkat import MeerkatClient


class TestBuffering:
    """Tests for buffer functionality in LocalBackend."""

    @pytest.fixture
    def buffered_client(self):
        """Create a client with small buffer for testing."""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            client = MeerkatClient(
                local=True, db_path=str(db_path), buffer_size=3, flush_interval_ms=50
            )
            yield client
            client.close()

    def test_buffer_size_flush(self, buffered_client):
        """Test that buffer flushes when it reaches max size."""
        # Create traces one by one - should buffer until size limit
        trace_ids = []
        for i in range(5):
            trace_id = buffered_client.trace(name=f"trace-{i}")
            trace_ids.append(trace_id)

        # Give a moment for background flush
        time.sleep(0.1)

        # All traces should be retrievable
        for trace_id in trace_ids:
            trace = buffered_client.get_trace(trace_id)
            assert trace["id"] == trace_id

    def test_time_based_flush(self, buffered_client):
        """Test that buffer flushes based on time interval."""
        # Create a single trace
        trace_id = buffered_client.trace(name="test-trace")

        # Wait for time-based flush (50ms configured)
        time.sleep(0.15)

        # Trace should be retrievable
        trace = buffered_client.get_trace(trace_id)
        assert trace["id"] == trace_id
        assert trace["name"] == "test-trace"

    def test_explicit_flush(self, buffered_client):
        """Test explicit flush() call."""
        # Create traces
        trace_ids = []
        for i in range(2):
            trace_id = buffered_client.trace(name=f"trace-{i}")
            trace_ids.append(trace_id)

        # Explicitly flush
        buffered_client.flush()

        # All traces should be immediately available
        for trace_id in trace_ids:
            trace = buffered_client.get_trace(trace_id)
            assert trace["id"] == trace_id

    def test_buffer_with_updates(self, buffered_client):
        """Test buffering with trace updates."""
        # Create trace
        trace_id = buffered_client.trace(name="test", input_data={"input": "data"})

        # Update trace
        buffered_client.update_trace(
            trace_id=trace_id, output_data={"output": "result"}, error="test error"
        )

        # Flush to ensure consistency
        buffered_client.flush()

        # Verify updates
        trace = buffered_client.get_trace(trace_id)
        assert trace["input_data"] == {"input": "data"}
        assert trace["output_data"] == {"output": "result"}
        assert trace["error"] == "test error"

    def test_buffer_with_spans(self, buffered_client):
        """Test buffering with spans."""
        # Create trace
        trace_id = buffered_client.trace(name="test-trace")

        # Add spans
        span_ids = []
        for i in range(3):
            span_id = buffered_client.add_span(
                trace_id=trace_id,
                name=f"span-{i}",
                span_type="test",
                input_data={"step": i},
            )
            span_ids.append(span_id)

        # Flush
        buffered_client.flush()

        # Verify trace has all spans
        trace = buffered_client.get_trace(trace_id)
        assert len(trace["spans"]) == 3
        for i, span in enumerate(trace["spans"]):
            assert span["name"] == f"span-{i}"
            assert span["input_data"] == {"step": i}

    def test_read_triggers_flush(self, buffered_client):
        """Test that read operations trigger flush for consistency."""
        # Create trace (buffered)
        trace_id = buffered_client.trace(name="test")

        # Immediately try to read - should auto-flush before reading
        trace = buffered_client.get_trace(trace_id)
        assert trace["id"] == trace_id
        assert trace["name"] == "test"

    def test_list_triggers_flush(self, buffered_client):
        """Test that list_traces triggers flush."""
        # Create multiple traces
        for i in range(3):
            buffered_client.trace(name=f"trace-{i}")

        # List traces - should auto-flush first
        traces = buffered_client.list_traces()
        assert len(traces) >= 3

        # Verify all traces are in results
        trace_names = {t["name"] for t in traces}
        assert "trace-0" in trace_names
        assert "trace-1" in trace_names
        assert "trace-2" in trace_names

    def test_cleanup_on_close(self, buffered_client):
        """Test that close() flushes remaining buffer."""
        # Get database path before closing
        db_path = buffered_client.backend.db_path

        # Create traces (buffered)
        trace_ids = []
        for i in range(2):
            trace_id = buffered_client.trace(name=f"trace-{i}")
            trace_ids.append(trace_id)

        # Close client (should flush)
        buffered_client.close()

        # Open database directly to verify data was flushed
        conn = sqlite3.connect(str(db_path))
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM traces")
        count = cursor.fetchone()[0]
        conn.close()

        assert count >= 2

    def test_wal_mode_enabled(self, buffered_client):
        """Test that WAL mode is enabled for better concurrency."""
        cursor = buffered_client.backend.conn.cursor()
        cursor.execute("PRAGMA journal_mode")
        mode = cursor.fetchone()[0]
        assert mode.lower() == "wal"

    def test_background_flush_thread(self, buffered_client):
        """Test that background flush thread is running."""
        # Verify thread exists and is alive
        assert buffered_client.backend._flush_thread is not None
        assert buffered_client.backend._flush_thread.is_alive()
        assert buffered_client.backend._flush_thread.daemon  # Should be daemon thread


class TestPerformance:
    """Performance tests for buffering."""

    @pytest.fixture
    def perf_client(self):
        """Create client optimized for performance testing."""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "perf.db"
            client = MeerkatClient(
                local=True, db_path=str(db_path), buffer_size=100, flush_interval_ms=100
            )
            yield client
            client.close()

    def test_bulk_trace_creation(self, perf_client):
        """Test creating many traces with buffering."""
        num_traces = 200

        start_time = time.time()
        trace_ids = []
        for i in range(num_traces):
            trace_id = perf_client.trace(name=f"trace-{i}", tags=[f"batch-{i // 10}"])
            trace_ids.append(trace_id)
        elapsed = time.time() - start_time

        # Flush to ensure all written
        perf_client.flush()

        # Verify all traces created
        traces = perf_client.list_traces(limit=num_traces)
        assert len(traces) == num_traces

        # Performance check: should be fast with buffering
        # With buffering: ~200 traces should take < 1 second
        # Without buffering: would take 2-5 seconds (10-25ms per commit)
        print(f"\nCreated {num_traces} traces in {elapsed:.3f}s ({num_traces/elapsed:.1f} traces/sec)")
        assert elapsed < 2.0  # Should be much faster with buffering

    def test_mixed_operations_performance(self, perf_client):
        """Test mixed create/update operations."""
        num_traces = 50

        start_time = time.time()

        # Create traces
        trace_ids = []
        for i in range(num_traces):
            trace_id = perf_client.trace(name=f"trace-{i}")
            trace_ids.append(trace_id)

        # Update traces
        for trace_id in trace_ids:
            perf_client.update_trace(
                trace_id=trace_id, output_data={"result": "success"}
            )

        # Add spans
        for trace_id in trace_ids:
            perf_client.add_span(
                trace_id=trace_id, name="span-1", span_type="test"
            )

        elapsed = time.time() - start_time
        perf_client.flush()

        # 150 total operations (50 creates + 50 updates + 50 spans)
        operations = num_traces * 3
        print(f"\n{operations} operations in {elapsed:.3f}s ({operations/elapsed:.1f} ops/sec)")
        assert elapsed < 2.0  # Should handle 150 ops in < 2 seconds

    def test_no_blocking_on_writes(self, perf_client):
        """Test that writes don't block significantly."""
        # Create 10 traces rapidly
        trace_ids = []
        for i in range(10):
            start = time.time()
            trace_id = perf_client.trace(name=f"fast-trace-{i}")
            elapsed = time.time() - start
            trace_ids.append(trace_id)

            # Each individual write should be very fast (< 5ms)
            # since it just appends to buffer
            assert elapsed < 0.005  # 5ms

        perf_client.flush()


class TestBackwardCompatibility:
    """Test backward compatibility with non-buffered usage."""

    @pytest.fixture
    def unbuffered_client(self):
        """Create client with immediate flushing (buffer_size=1)."""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "unbuffered.db"
            # buffer_size=1 means flush after every operation
            client = MeerkatClient(
                local=True, db_path=str(db_path), buffer_size=1, flush_interval_ms=10
            )
            yield client
            client.close()

    def test_immediate_flush_mode(self, unbuffered_client):
        """Test that buffer_size=1 flushes immediately."""
        # Create trace
        trace_id = unbuffered_client.trace(name="immediate")

        # Should be immediately readable without explicit flush
        trace = unbuffered_client.get_trace(trace_id)
        assert trace["id"] == trace_id

    def test_existing_api_unchanged(self, unbuffered_client):
        """Test that existing API behavior is unchanged."""
        # All existing methods should work identically
        trace_id = unbuffered_client.trace(
            name="test", input_data={"key": "value"}, tags=["test"]
        )

        unbuffered_client.update_trace(
            trace_id=trace_id, output_data={"result": "ok"}
        )

        span_id = unbuffered_client.add_span(
            trace_id=trace_id, name="span", span_type="test"
        )

        unbuffered_client.update_span(
            span_id=span_id, output_data={"span_result": "done"}
        )

        trace = unbuffered_client.get_trace(trace_id)
        assert trace["name"] == "test"
        assert trace["input_data"] == {"key": "value"}
        assert trace["output_data"] == {"result": "ok"}
        assert len(trace["spans"]) == 1
        assert trace["spans"][0]["output_data"] == {"span_result": "done"}
