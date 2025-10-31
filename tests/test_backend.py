import json
import sqlite3
import time
from pathlib import Path

import pytest

from meerkat.local.backend import LocalBackend


@pytest.fixture
def backend():
    """Fixture for an in-memory LocalBackend instance."""
    # Use in-memory SQLite database for testing
    backend = LocalBackend(db_path=":memory:")
    yield backend
    backend.close()


def test_create_and_get_trace(backend: LocalBackend):
    """Test creating a trace and retrieving it."""
    input_data = {"prompt": "Hello, world!"}
    metadata = {"framework": "test"}
    tags = ["test-run"]

    trace_id = backend.create_trace(
        name="test_trace",
        input_data=input_data,
        metadata=metadata,
        tags=tags,
    )
    backend.flush()

    trace = backend.get_trace(trace_id)

    assert trace["id"] == trace_id
    assert trace["name"] == "test_trace"
    assert trace["input_data"] == input_data
    assert trace["metadata"] == metadata
    assert trace["tags"] == tags
    assert trace["error"] is None
    assert trace["output_data"] is None


def test_update_trace(backend: LocalBackend):
    """Test updating a trace."""
    trace_id = backend.create_trace(name="test_update")
    backend.flush()

    output_data = {"response": "Hi there!"}
    error = "Something went wrong"

    backend.update_trace(trace_id, output_data=output_data, error=error)
    backend.flush()

    trace = backend.get_trace(trace_id)

    assert trace["output_data"] == output_data
    assert trace["error"] == error


def test_metadata_merge(backend: LocalBackend):
    """Test that metadata is merged, not overwritten."""
    trace_id = backend.create_trace(name="test_metadata", metadata={"a": 1})
    backend.flush()

    # First update
    backend.update_trace(trace_id, metadata={"b": 2})
    backend.flush()
    trace = backend.get_trace(trace_id)
    assert trace["metadata"] == {"a": 1, "b": 2}

    # Second update (overwrite existing key)
    backend.update_trace(trace_id, metadata={"a": 99, "c": 3})
    backend.flush()
    trace = backend.get_trace(trace_id)
    assert trace["metadata"] == {"a": 99, "b": 2, "c": 3}


def test_add_and_update_span(backend: LocalBackend):
    """Test adding and updating spans."""
    trace_id = backend.create_trace(name="test_spans")
    backend.flush()

    span_id = backend.add_span(
        trace_id=trace_id,
        name="test_span_1",
        span_type="llm",
        input_data={"prompt": "First prompt"},
        metadata={"a": 1},
    )
    backend.flush()

    trace = backend.get_trace(trace_id)
    assert len(trace["spans"]) == 1
    assert trace["spans"][0]["id"] == span_id
    assert trace["spans"][0]["input_data"] == {"prompt": "First prompt"}

    # Update the span
    backend.update_span(
        span_id,
        output_data={"response": "First response"},
        metadata={"b": 2},
    )
    backend.flush()

    trace = backend.get_trace(trace_id)
    span = trace["spans"][0]
    assert span["output_data"] == {"response": "First response"}
    assert span["metadata"] == {"a": 1, "b": 2}


def test_sql_injection_on_update_trace(backend: LocalBackend):
    """Test protection against SQL injection on trace updates."""
    trace_id = backend.create_trace(name="test_injection")
    backend.flush()

    # Malicious payload: attempt to update `name` which is not allowed
    malicious_updates = {
        "output_data": json.dumps({"a": 1}),
        "name": "hacked",
        "error = 'pwned', name": "ignored",
    }

    # Use the internal buffering mechanism to simulate the attack
    with backend._buffer_lock:
        backend._buffer.append(
            (
                "update_trace",
                (trace_id, malicious_updates),
            )
        )
        backend._flush_buffer()

    trace = backend.get_trace(trace_id)

    # Verify that only the allowed column was updated
    assert trace["output_data"] == {"a": 1}
    # Verify that disallowed columns were NOT updated
    assert trace["name"] == "test_injection"
    assert trace["error"] is None


def test_sql_injection_on_update_span(backend: LocalBackend):
    """Test protection against SQL injection on span updates."""
    trace_id = backend.create_trace(name="test_span_injection")
    span_id = backend.add_span(trace_id, "span_to_hack", "llm")
    backend.flush()

    # Malicious payload: attempt to update `name` and `trace_id`
    malicious_updates = {
        "output_data": json.dumps({"a": 1}),
        "name": "hacked_span",
        "trace_id": "another_trace",
    }

    with backend._buffer_lock:
        backend._buffer.append(
            (
                "update_span",
                (span_id, malicious_updates),
            )
        )
        backend._flush_buffer()

    trace = backend.get_trace(trace_id)
    span = trace["spans"][0]

    assert span["output_data"] == {"a": 1}
    assert span["name"] == "span_to_hack"
    assert span["trace_id"] == trace_id
