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
        backend = CloudBackend(api_key="test-key", project_id="test-project")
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
        backend = CloudBackend(api_key="test-key", project_id="test-project")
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


class TestCloudBackendCleanup:
    """Tests for CloudBackend cleanup."""

    def test_close_closes_client(self):
        """Test that close() closes the HTTP client."""
        backend = CloudBackend(api_key="test-key")

        with patch.object(backend.client, "close") as mock_close:
            backend.close()
            mock_close.assert_called_once()

    def test_flush_is_noop(self):
        """Test that flush() is a no-op for cloud backend."""
        backend = CloudBackend(api_key="test-key")

        # Should not raise any exception
        backend.flush()

        backend.close()
