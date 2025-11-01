"""Tests for CloudBackend HTTP client."""

import json
from unittest.mock import MagicMock, patch

import httpx
import pytest

from meerkat.cloud.backend import CloudBackend


class TestCloudBackendInit:
    """Tests for CloudBackend initialization."""

    def test_init_creates_clients(self):
        """Test that __init__ creates both sync and async clients."""
        backend = CloudBackend(
            api_key="test-key",
            project_id="test-project",
            base_url="https://api.test.com",
        )

        assert backend.api_key == "test-key"
        assert backend.project_id == "test-project"
        assert backend.base_url == "https://api.test.com"
        assert isinstance(backend.client, httpx.Client)
        assert isinstance(backend.async_client, httpx.AsyncClient)

        backend.close()

    def test_init_strips_trailing_slash(self):
        """Test that base_url trailing slash is stripped."""
        backend = CloudBackend(
            api_key="test-key",
            base_url="https://api.test.com/",
        )

        assert backend.base_url == "https://api.test.com"
        backend.close()

    def test_init_with_custom_timeout(self):
        """Test initialization with custom timeout."""
        backend = CloudBackend(
            api_key="test-key",
            timeout=60.0,
            max_retries=5,
        )

        assert backend.timeout == 60.0
        assert backend.max_retries == 5
        backend.close()


class TestCloudBackendMethods:
    """Tests for CloudBackend CRUD methods."""

    @pytest.fixture
    def backend(self):
        """Create a CloudBackend instance for testing."""
        # Use buffer_size=1 to disable buffering for legacy tests
        backend = CloudBackend(api_key="test-key", project_id="test-project", buffer_size=1)
        yield backend
        backend.close()

    @pytest.fixture
    def mock_response(self):
        """Create a mock HTTP response."""
        mock = MagicMock(spec=httpx.Response)
        mock.status_code = 200
        mock.raise_for_status = MagicMock()
        return mock

    def test_create_trace(self, backend, mock_response):
        """Test creating a trace via API."""
        mock_response.json.return_value = {"id": "trace-123"}

        with patch.object(backend.client, "post", return_value=mock_response) as mock_post:
            trace_id = backend.create_trace(
                name="test-trace",
                input_data={"key": "value"},
                metadata={"meta": "data"},
                tags=["tag1", "tag2"],
            )

            assert trace_id == "trace-123"
            mock_post.assert_called_once()
            call_args = mock_post.call_args
            assert call_args[0][0] == "/v1/traces"
            payload = call_args[1]["json"]
            assert payload["project_id"] == "test-project"
            assert payload["name"] == "test-trace"
            assert payload["input_data"] == {"key": "value"}
            assert payload["metadata"] == {"meta": "data"}
            assert payload["tags"] == ["tag1", "tag2"]

    def test_update_trace(self, backend, mock_response):
        """Test updating a trace via API."""
        with patch.object(backend.client, "patch", return_value=mock_response) as mock_patch:
            backend.update_trace(
                trace_id="trace-123",
                output_data={"result": "success"},
                error="test error",
                metadata={"updated": True},
            )

            mock_patch.assert_called_once()
            call_args = mock_patch.call_args
            assert call_args[0][0] == "/v1/traces/trace-123"
            payload = call_args[1]["json"]
            assert payload["output_data"] == {"result": "success"}
            assert payload["error"] == "test error"
            assert payload["metadata"] == {"updated": True}

    def test_add_span(self, backend, mock_response):
        """Test adding a span via API."""
        mock_response.json.return_value = {"id": "span-456"}

        with patch.object(backend.client, "post", return_value=mock_response) as mock_post:
            span_id = backend.add_span(
                trace_id="trace-123",
                name="test-span",
                span_type="llm",
                input_data={"prompt": "test"},
                output_data={"completion": "done"},
                metadata={"tokens": 100},
            )

            assert span_id == "span-456"
            mock_post.assert_called_once()
            call_args = mock_post.call_args
            assert call_args[0][0] == "/v1/traces/trace-123/spans"
            payload = call_args[1]["json"]
            assert payload["trace_id"] == "trace-123"
            assert payload["name"] == "test-span"
            assert payload["span_type"] == "llm"

    def test_update_span(self, backend, mock_response):
        """Test updating a span via API."""
        with patch.object(backend.client, "patch", return_value=mock_response) as mock_patch:
            backend.update_span(
                span_id="span-456",
                output_data={"result": "ok"},
                metadata={"duration": 123},
            )

            mock_patch.assert_called_once()
            call_args = mock_patch.call_args
            assert call_args[0][0] == "/v1/spans/span-456"

    def test_update_span_no_op_on_empty(self, backend):
        """Test that update_span does nothing if no data provided."""
        with patch.object(backend.client, "patch") as mock_patch:
            backend.update_span(span_id="span-456")

            mock_patch.assert_not_called()

    def test_get_trace(self, backend, mock_response):
        """Test retrieving a trace via API."""
        trace_data = {
            "id": "trace-123",
            "name": "test-trace",
            "input_data": {"key": "value"},
            "output_data": {"result": "success"},
        }
        mock_response.json.return_value = trace_data

        with patch.object(backend.client, "get", return_value=mock_response) as mock_get:
            trace = backend.get_trace("trace-123")

            assert trace == trace_data
            mock_get.assert_called_once_with("/v1/traces/trace-123")

    def test_list_traces(self, backend, mock_response):
        """Test listing traces via API."""
        traces_data = {
            "traces": [
                {"id": "trace-1", "name": "trace-1"},
                {"id": "trace-2", "name": "trace-2"},
            ]
        }
        mock_response.json.return_value = traces_data

        with patch.object(backend.client, "get", return_value=mock_response) as mock_get:
            traces = backend.list_traces(limit=10, offset=5)

            assert len(traces) == 2
            assert traces[0]["id"] == "trace-1"
            mock_get.assert_called_once()
            call_args = mock_get.call_args
            params = call_args[1]["params"]
            assert params["limit"] == 10
            assert params["offset"] == 5
            assert params["project_id"] == "test-project"

    def test_list_traces_with_filters(self, backend, mock_response):
        """Test listing traces with filters."""
        mock_response.json.return_value = {"traces": []}

        with patch.object(backend.client, "get", return_value=mock_response) as mock_get:
            backend.list_traces(filters={"name": "test", "has_error": True})

            call_args = mock_get.call_args
            params = call_args[1]["params"]
            assert "filters" in params
            filters = json.loads(params["filters"])
            assert filters["name"] == "test"
            assert filters["has_error"] is True


class TestCloudBackendErrorHandling:
    """Tests for CloudBackend error handling."""

    @pytest.fixture
    def backend(self):
        """Create a CloudBackend instance for testing."""
        # Use buffer_size=1 to disable buffering for legacy tests
        backend = CloudBackend(api_key="test-key", project_id="test-project", buffer_size=1)
        yield backend
        backend.close()

    def test_401_unauthorized_error(self, backend):
        """Test handling of 401 authentication error."""
        mock_response = MagicMock(spec=httpx.Response)
        mock_response.status_code = 401
        error = httpx.HTTPStatusError("Unauthorized", request=MagicMock(), response=mock_response)

        with patch.object(backend.client, "post", side_effect=error):
            with pytest.raises(ValueError, match="Authentication failed"):
                backend.create_trace("test")

    def test_403_forbidden_error(self, backend):
        """Test handling of 403 permission error."""
        mock_response = MagicMock(spec=httpx.Response)
        mock_response.status_code = 403
        error = httpx.HTTPStatusError("Forbidden", request=MagicMock(), response=mock_response)

        with patch.object(backend.client, "post", side_effect=error):
            with pytest.raises(ValueError, match="Permission denied"):
                backend.create_trace("test")

    def test_404_not_found_error(self, backend):
        """Test handling of 404 not found error."""
        mock_response = MagicMock(spec=httpx.Response)
        mock_response.status_code = 404
        error = httpx.HTTPStatusError("Not Found", request=MagicMock(), response=mock_response)

        with patch.object(backend.client, "get", side_effect=error):
            with pytest.raises(ValueError, match="Not found"):
                backend.get_trace("nonexistent")

    def test_500_server_error(self, backend):
        """Test handling of 500 server error."""
        mock_response = MagicMock(spec=httpx.Response)
        mock_response.status_code = 500
        error = httpx.HTTPStatusError("Server Error", request=MagicMock(), response=mock_response)

        with patch.object(backend.client, "post", side_effect=error):
            with pytest.raises(ConnectionError, match="server error"):
                backend.create_trace("test")

    def test_timeout_error(self, backend):
        """Test handling of timeout error."""
        error = httpx.TimeoutException("Timeout")

        with patch.object(backend.client, "post", side_effect=error):
            with pytest.raises(TimeoutError, match="Request timeout"):
                backend.create_trace("test")

    def test_connect_error(self, backend):
        """Test handling of connection error."""
        error = httpx.ConnectError("Connection failed")

        with patch.object(backend.client, "post", side_effect=error):
            with pytest.raises(ConnectionError, match="Cannot connect"):
                backend.create_trace("test")

    def test_400_bad_request_error(self, backend):
        """Test handling of 400 bad request error."""
        mock_response = MagicMock(spec=httpx.Response)
        mock_response.status_code = 400
        error = httpx.HTTPStatusError("Bad Request", request=MagicMock(), response=mock_response)

        with patch.object(backend.client, "post", side_effect=error):
            with pytest.raises(ConnectionError, match="HTTP 400 error"):
                backend.create_trace("test")

    def test_429_rate_limit_error(self, backend):
        """Test handling of 429 rate limit error."""
        mock_response = MagicMock(spec=httpx.Response)
        mock_response.status_code = 429
        error = httpx.HTTPStatusError("Too Many Requests", request=MagicMock(), response=mock_response)

        with patch.object(backend.client, "get", side_effect=error):
            with pytest.raises(ConnectionError, match="HTTP 429 error"):
                backend.get_trace("trace-123")

    def test_request_error(self, backend):
        """Test handling of generic request error."""
        error = httpx.RequestError("Network error")

        with patch.object(backend.client, "post", side_effect=error):
            with pytest.raises(ConnectionError, match="Request error"):
                backend.create_trace("test")

    def test_generic_exception(self, backend):
        """Test handling of generic exception."""
        error = RuntimeError("Unexpected error")

        with patch.object(backend.client, "post", side_effect=error):
            with pytest.raises(ConnectionError, match="Unexpected error"):
                backend.create_trace("test")

    def test_update_trace_error_handling(self, backend):
        """Test error handling in update_trace."""
        mock_response = MagicMock(spec=httpx.Response)
        mock_response.status_code = 404
        error = httpx.HTTPStatusError("Not Found", request=MagicMock(), response=mock_response)

        with patch.object(backend.client, "patch", side_effect=error):
            with pytest.raises(ValueError, match="Not found"):
                backend.update_trace("nonexistent", output_data={"result": "test"})

    def test_add_span_error_handling(self, backend):
        """Test error handling in add_span."""
        mock_response = MagicMock(spec=httpx.Response)
        mock_response.status_code = 404
        error = httpx.HTTPStatusError("Not Found", request=MagicMock(), response=mock_response)

        with patch.object(backend.client, "post", side_effect=error):
            with pytest.raises(ValueError, match="Not found"):
                backend.add_span("nonexistent", "span", "llm")

    def test_update_span_error_handling(self, backend):
        """Test error handling in update_span."""
        mock_response = MagicMock(spec=httpx.Response)
        mock_response.status_code = 404
        error = httpx.HTTPStatusError("Not Found", request=MagicMock(), response=mock_response)

        with patch.object(backend.client, "patch", side_effect=error):
            with pytest.raises(ValueError, match="Not found"):
                backend.update_span("nonexistent", output_data={"result": "test"})

    def test_list_traces_error_handling(self, backend):
        """Test error handling in list_traces."""
        mock_response = MagicMock(spec=httpx.Response)
        mock_response.status_code = 500
        error = httpx.HTTPStatusError("Server Error", request=MagicMock(), response=mock_response)

        with patch.object(backend.client, "get", side_effect=error):
            with pytest.raises(ConnectionError, match="server error"):
                backend.list_traces()


@pytest.mark.asyncio
class TestCloudBackendAsync:
    """Tests for CloudBackend async methods."""

    @pytest.fixture
    async def backend(self):
        """Create a CloudBackend instance for async testing."""
        backend = CloudBackend(api_key="test-key", project_id="test-project")
        yield backend
        backend.close()
        await backend.async_client.aclose()

    @pytest.fixture
    def mock_async_response(self):
        """Create a mock async HTTP response."""
        mock = MagicMock(spec=httpx.Response)
        mock.status_code = 200
        mock.raise_for_status = MagicMock()
        return mock

    async def test_create_trace_async(self, backend, mock_async_response):
        """Test creating a trace asynchronously."""
        mock_async_response.json.return_value = {"id": "async-trace-123"}

        with patch.object(
            backend.async_client, "post", return_value=mock_async_response
        ) as mock_post:
            trace_id = await backend.create_trace_async(
                name="async-trace", input_data={"key": "value"}
            )

            assert trace_id == "async-trace-123"
            mock_post.assert_called_once()

    async def test_update_trace_async(self, backend, mock_async_response):
        """Test updating a trace asynchronously."""
        with patch.object(
            backend.async_client, "patch", return_value=mock_async_response
        ) as mock_patch:
            await backend.update_trace_async(
                trace_id="trace-123", output_data={"result": "async"}
            )

            mock_patch.assert_called_once()

    async def test_get_trace_async(self, backend, mock_async_response):
        """Test retrieving a trace asynchronously."""
        mock_async_response.json.return_value = {"id": "trace-123", "name": "test"}

        with patch.object(
            backend.async_client, "get", return_value=mock_async_response
        ) as mock_get:
            trace = await backend.get_trace_async("trace-123")

            assert trace["id"] == "trace-123"
            mock_get.assert_called_once()

    async def test_list_traces_async(self, backend, mock_async_response):
        """Test listing traces asynchronously."""
        mock_async_response.json.return_value = {
            "traces": [{"id": "t1"}, {"id": "t2"}]
        }

        with patch.object(
            backend.async_client, "get", return_value=mock_async_response
        ) as mock_get:
            traces = await backend.list_traces_async()

            assert len(traces) == 2
            mock_get.assert_called_once()

    async def test_add_span_async(self, backend, mock_async_response):
        """Test adding a span asynchronously."""
        mock_async_response.json.return_value = {"id": "async-span-789"}

        with patch.object(
            backend.async_client, "post", return_value=mock_async_response
        ) as mock_post:
            span_id = await backend.add_span_async(
                trace_id="trace-123",
                name="async-span",
                span_type="llm",
                input_data={"prompt": "test"},
                output_data={"completion": "done"},
                metadata={"tokens": 100},
            )

            assert span_id == "async-span-789"
            mock_post.assert_called_once()
            call_args = mock_post.call_args
            assert call_args[0][0] == "/v1/traces/trace-123/spans"
            payload = call_args[1]["json"]
            assert payload["trace_id"] == "trace-123"
            assert payload["name"] == "async-span"
            assert payload["span_type"] == "llm"
            assert payload["input_data"] == {"prompt": "test"}
            assert payload["output_data"] == {"completion": "done"}
            assert payload["metadata"] == {"tokens": 100}

    async def test_update_span_async(self, backend, mock_async_response):
        """Test updating a span asynchronously."""
        with patch.object(
            backend.async_client, "patch", return_value=mock_async_response
        ) as mock_patch:
            await backend.update_span_async(
                span_id="span-456",
                output_data={"result": "async_ok"},
                metadata={"duration": 456},
            )

            mock_patch.assert_called_once()
            call_args = mock_patch.call_args
            assert call_args[0][0] == "/v1/spans/span-456"
            payload = call_args[1]["json"]
            assert payload["output_data"] == {"result": "async_ok"}
            assert payload["metadata"] == {"duration": 456}

    async def test_update_span_async_no_op_on_empty(self, backend):
        """Test that update_span_async does nothing if no data provided."""
        with patch.object(backend.async_client, "patch") as mock_patch:
            await backend.update_span_async(span_id="span-456")
            mock_patch.assert_not_called()

    async def test_flush_async(self, backend):
        """Test flush_async is a no-op."""
        # Should not raise any exception
        await backend.flush_async()

    async def test_create_trace_async_error_handling(self, backend):
        """Test error handling in create_trace_async."""
        mock_response = MagicMock(spec=httpx.Response)
        mock_response.status_code = 401
        error = httpx.HTTPStatusError("Unauthorized", request=MagicMock(), response=mock_response)

        with patch.object(backend.async_client, "post", side_effect=error):
            with pytest.raises(ValueError, match="Authentication failed"):
                await backend.create_trace_async("test")

    async def test_update_trace_async_error_handling(self, backend):
        """Test error handling in update_trace_async."""
        mock_response = MagicMock(spec=httpx.Response)
        mock_response.status_code = 404
        error = httpx.HTTPStatusError("Not Found", request=MagicMock(), response=mock_response)

        with patch.object(backend.async_client, "patch", side_effect=error):
            with pytest.raises(ValueError, match="Not found"):
                await backend.update_trace_async("nonexistent", output_data={"result": "test"})

    async def test_add_span_async_error_handling(self, backend):
        """Test error handling in add_span_async."""
        mock_response = MagicMock(spec=httpx.Response)
        mock_response.status_code = 500
        error = httpx.HTTPStatusError("Server Error", request=MagicMock(), response=mock_response)

        with patch.object(backend.async_client, "post", side_effect=error):
            with pytest.raises(ConnectionError, match="server error"):
                await backend.add_span_async("trace-123", "span", "llm")

    async def test_update_span_async_error_handling(self, backend):
        """Test error handling in update_span_async."""
        mock_response = MagicMock(spec=httpx.Response)
        mock_response.status_code = 403
        error = httpx.HTTPStatusError("Forbidden", request=MagicMock(), response=mock_response)

        with patch.object(backend.async_client, "patch", side_effect=error):
            with pytest.raises(ValueError, match="Permission denied"):
                await backend.update_span_async("span-456", output_data={"result": "test"})

    async def test_get_trace_async_error_handling(self, backend):
        """Test error handling in get_trace_async."""
        error = httpx.TimeoutException("Timeout")

        with patch.object(backend.async_client, "get", side_effect=error):
            with pytest.raises(TimeoutError, match="Request timeout"):
                await backend.get_trace_async("trace-123")

    async def test_list_traces_async_error_handling(self, backend):
        """Test error handling in list_traces_async."""
        error = httpx.ConnectError("Connection failed")

        with patch.object(backend.async_client, "get", side_effect=error):
            with pytest.raises(ConnectionError, match="Cannot connect"):
                await backend.list_traces_async()


class TestCloudBackendCleanup:
    """Tests for CloudBackend cleanup."""

    def test_close_closes_client(self):
        """Test that close() closes the HTTP client."""
        backend = CloudBackend(api_key="test-key")

        with patch.object(backend.client, "close") as mock_close:
            backend.close()
            mock_close.assert_called_once()

    def test_flush_flushes_buffer(self):
        """Test that flush() flushes the buffer."""
        backend = CloudBackend(api_key="test-key", buffer_size=10)

        # Should not raise any exception
        backend.flush()

        backend.close()


class TestCloudBackendBuffering:
    """Tests for CloudBackend buffering and batching."""

    @pytest.fixture
    def buffered_backend(self):
        """Create a CloudBackend with buffering enabled."""
        backend = CloudBackend(
            api_key="test-key",
            project_id="test-project",
            buffer_size=5,
            flush_interval_ms=1000,  # 1 second
        )
        yield backend
        backend.close()

    @pytest.fixture
    def unbuffered_backend(self):
        """Create a CloudBackend with buffering disabled."""
        backend = CloudBackend(
            api_key="test-key",
            project_id="test-project",
            buffer_size=1,  # Buffering disabled
        )
        yield backend
        backend.close()

    def test_buffering_enabled_creates_worker(self, buffered_backend):
        """Test that buffering enabled creates background worker."""
        assert buffered_backend._flush_worker is not None
        assert buffered_backend._flush_worker.is_alive()

    def test_buffering_disabled_no_worker(self, unbuffered_backend):
        """Test that buffering disabled doesn't create worker."""
        assert unbuffered_backend._flush_worker is None

    def test_create_trace_buffers_operation(self, buffered_backend):
        """Test that create_trace buffers operation."""
        trace_id = buffered_backend.create_trace(name="test-trace")

        # Should have buffered the operation
        assert len(buffered_backend._buffer) == 1
        operation_type, data = buffered_backend._buffer[0]
        assert operation_type == "create_trace"
        assert data["name"] == "test-trace"
        assert data["id"] == trace_id

    def test_create_trace_immediate_when_unbuffered(self, unbuffered_backend):
        """Test that create_trace sends immediately when unbuffered."""
        mock_response = MagicMock(spec=httpx.Response)
        mock_response.status_code = 200
        mock_response.raise_for_status = MagicMock()

        with patch.object(unbuffered_backend.client, "post", return_value=mock_response) as mock_post:
            trace_id = unbuffered_backend.create_trace(name="test-trace")

            # Should have sent immediately
            mock_post.assert_called_once()
            assert len(unbuffered_backend._buffer) == 0

    def test_buffer_auto_flush_on_size(self, buffered_backend):
        """Test that buffer auto-flushes when size limit reached."""
        with patch.object(buffered_backend, "_batch_create_traces") as mock_batch:
            # Create 5 traces (buffer_size is 5)
            for i in range(5):
                buffered_backend.create_trace(name=f"trace-{i}")

            # Should have triggered auto-flush
            assert mock_batch.called
            assert len(buffered_backend._buffer) == 0

    def test_manual_flush(self, buffered_backend):
        """Test manual flush."""
        # Create some traces
        buffered_backend.create_trace(name="trace-1")
        buffered_backend.create_trace(name="trace-2")

        assert len(buffered_backend._buffer) == 2

        with patch.object(buffered_backend, "_batch_create_traces") as mock_batch:
            buffered_backend.flush()

            # Should have flushed
            mock_batch.assert_called_once()
            assert len(buffered_backend._buffer) == 0

    def test_flush_groups_operations_by_type(self, buffered_backend):
        """Test that flush groups operations by type."""
        # Create mixed operations
        trace_id = buffered_backend.create_trace(name="trace-1")
        buffered_backend.update_trace(trace_id, output_data={"result": "ok"})
        span_id = buffered_backend.add_span(trace_id, "span-1", "llm")
        buffered_backend.update_span(span_id, output_data={"done": True})

        assert len(buffered_backend._buffer) == 4

        with patch.object(buffered_backend, "_batch_create_traces") as mock_create_traces, \
             patch.object(buffered_backend, "_batch_update_traces") as mock_update_traces, \
             patch.object(buffered_backend, "_batch_create_spans") as mock_create_spans, \
             patch.object(buffered_backend, "_batch_update_spans") as mock_update_spans:

            buffered_backend.flush()

            # Each batch method should be called once
            mock_create_traces.assert_called_once()
            mock_update_traces.assert_called_once()
            mock_create_spans.assert_called_once()
            mock_update_spans.assert_called_once()

            # Buffer should be empty
            assert len(buffered_backend._buffer) == 0

    def test_batch_create_traces_endpoint(self, buffered_backend):
        """Test _batch_create_traces calls correct endpoint."""
        mock_response = MagicMock(spec=httpx.Response)
        mock_response.status_code = 200
        mock_response.raise_for_status = MagicMock()
        mock_response.json.return_value = {"ids": ["id1", "id2"]}

        traces = [
            {"id": "id1", "name": "trace-1"},
            {"id": "id2", "name": "trace-2"},
        ]

        with patch.object(buffered_backend.client, "post", return_value=mock_response) as mock_post:
            result = buffered_backend._batch_create_traces(traces)

            assert result == ["id1", "id2"]
            mock_post.assert_called_once_with("/v1/traces/batch", json={"traces": traces})

    def test_batch_update_traces_endpoint(self, buffered_backend):
        """Test _batch_update_traces calls correct endpoint."""
        mock_response = MagicMock(spec=httpx.Response)
        mock_response.status_code = 200
        mock_response.raise_for_status = MagicMock()

        traces = [
            {"id": "id1", "output_data": {"result": "ok"}},
            {"id": "id2", "error": "failed"},
        ]

        with patch.object(buffered_backend.client, "patch", return_value=mock_response) as mock_patch:
            buffered_backend._batch_update_traces(traces)

            mock_patch.assert_called_once_with("/v1/traces/batch", json={"traces": traces})

    def test_close_stops_worker_and_flushes(self, buffered_backend):
        """Test that close() stops worker and flushes buffer."""
        # Add some buffered operations
        buffered_backend.create_trace(name="trace-1")

        assert buffered_backend._flush_worker.is_alive()
        assert len(buffered_backend._buffer) == 1

        with patch.object(buffered_backend, "_batch_create_traces"):
            buffered_backend.close()

            # Worker should be stopped
            assert not buffered_backend._flush_worker.is_alive()
            # Buffer should be flushed
            assert len(buffered_backend._buffer) == 0

    def test_local_uuid_generation(self, buffered_backend):
        """Test that IDs are generated locally."""
        import uuid

        trace_id = buffered_backend.create_trace(name="test")
        span_id = buffered_backend.add_span(trace_id, "span", "llm")

        # Should be valid UUIDs
        assert uuid.UUID(trace_id)
        assert uuid.UUID(span_id)

        # Should be in buffer
        assert len(buffered_backend._buffer) == 2

    def test_background_worker_auto_flush(self, buffered_backend):
        """Test that background worker auto-flushes periodically."""
        import time

        # Set very short flush interval for testing
        buffered_backend.flush_interval = 0.1  # 100ms

        # Mock the HTTP client instead of the batch method to allow cleanup
        mock_response = MagicMock(spec=httpx.Response)
        mock_response.status_code = 200
        mock_response.raise_for_status = MagicMock()
        mock_response.json.return_value = {"ids": ["id1"]}

        with patch.object(buffered_backend.client, "post", return_value=mock_response) as mock_post:
            # Create a trace (this sets _last_flush_time to now)
            buffered_backend.create_trace(name="trace-1")
            assert len(buffered_backend._buffer) == 1

            # Now manipulate time to make it eligible for flush
            buffered_backend._last_flush_time = time.time() - 0.15  # 150ms ago

            # Wait for background worker to pick it up and flush
            time.sleep(0.25)

            # Should have called batch endpoint and cleared buffer
            assert mock_post.called
            # Give it a moment for cleanup
            time.sleep(0.05)
            assert len(buffered_backend._buffer) == 0

    def test_buffer_error_handling(self, buffered_backend):
        """Test that buffer errors don't crash."""
        buffered_backend.create_trace(name="trace-1")

        # Mock batch method to raise error
        with patch.object(buffered_backend, "_batch_create_traces", side_effect=Exception("API Error")):
            # Flush should not raise, just log error
            buffered_backend.flush()

            # Buffer should be cleared anyway (error is logged but not raised)
            # Actually, looking at the code, buffer is NOT cleared on error
            assert len(buffered_backend._buffer) == 1
