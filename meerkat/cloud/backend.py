"""
Cloud Backend - HTTP client for Meerkat cloud API.
"""

import asyncio
import json
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import httpx
from httpx import ConnectError, HTTPError, HTTPStatusError, RequestError, TimeoutException


class CloudBackend:
    """
    Cloud backend using HTTP API for remote storage.

    Sends traces and spans to Meerkat cloud API for storage and processing.
    """

    def __init__(
        self,
        api_key: str,
        project_id: str = "default",
        base_url: str = "https://api.meerkat.dev",
        timeout: float = 30.0,
        max_retries: int = 3,
        **kwargs: Any,
    ):
        """
        Initialize cloud backend.

        Args:
            api_key: Meerkat API key.
            project_id: Project identifier.
            base_url: API base URL.
            timeout: Request timeout in seconds (default: 30s).
            max_retries: Maximum number of retries on failure (default: 3).
            **kwargs: Additional HTTP client options.
        """
        self.api_key = api_key
        self.project_id = project_id
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.max_retries = max_retries

        # HTTP client configuration
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "User-Agent": "meerkat-python-sdk/0.1.0",
        }

        # Transport with retry logic
        transport = httpx.HTTPTransport(retries=max_retries)

        # Synchronous client
        self.client = httpx.Client(
            base_url=self.base_url,
            headers=headers,
            timeout=timeout,
            transport=transport,
            **kwargs,
        )

        # Async client
        async_transport = httpx.AsyncHTTPTransport(retries=max_retries)
        self.async_client = httpx.AsyncClient(
            base_url=self.base_url,
            headers=headers,
            timeout=timeout,
            transport=async_transport,
            **kwargs,
        )

    def _handle_http_error(self, error: Exception, operation: str) -> None:
        """Handle HTTP errors with informative messages."""
        if isinstance(error, HTTPStatusError):
            status_code = error.response.status_code
            if status_code == 401:
                raise ValueError(
                    f"Authentication failed: Invalid API key for {operation}. "
                    "Check your MEERKAT_API_KEY."
                ) from error
            elif status_code == 403:
                raise ValueError(
                    f"Permission denied: You don't have access to {operation}. "
                    "Check your project permissions."
                ) from error
            elif status_code == 404:
                raise ValueError(
                    f"Not found: Resource for {operation} not found."
                ) from error
            elif status_code >= 500:
                raise ConnectionError(
                    f"Meerkat API server error ({status_code}) during {operation}. "
                    "Please try again later."
                ) from error
            else:
                raise ConnectionError(
                    f"HTTP {status_code} error during {operation}: {error}"
                ) from error
        elif isinstance(error, TimeoutException):
            raise TimeoutError(
                f"Request timeout ({self.timeout}s) during {operation}. "
                "Check your network connection or increase timeout."
            ) from error
        elif isinstance(error, ConnectError):
            raise ConnectionError(
                f"Cannot connect to Meerkat API at {self.base_url} for {operation}. "
                "Check your network connection and base_url."
            ) from error
        elif isinstance(error, RequestError):
            raise ConnectionError(
                f"Request error during {operation}: {error}"
            ) from error
        else:
            raise ConnectionError(
                f"Unexpected error during {operation}: {error}"
            ) from error

    def create_trace(
        self,
        name: str,
        input_data: Any = None,
        metadata: Optional[Dict[str, Any]] = None,
        tags: Optional[List[str]] = None,
    ) -> str:
        """
        Create a new trace via API.

        Args:
            name: Trace name/identifier.
            input_data: Input data for the trace.
            metadata: Optional metadata dictionary.
            tags: Optional list of tags.

        Returns:
            Trace ID.

        Raises:
            ValueError: If authentication fails or invalid parameters.
            ConnectionError: If network error or server error.
            TimeoutError: If request times out.
        """
        payload = {
            "project_id": self.project_id,
            "name": name,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }

        if input_data is not None:
            payload["input_data"] = input_data
        if metadata is not None:
            payload["metadata"] = metadata
        if tags is not None:
            payload["tags"] = tags

        try:
            response = self.client.post("/v1/traces", json=payload)
            response.raise_for_status()
            return response.json()["id"]
        except Exception as e:
            self._handle_http_error(e, "create_trace")

    def update_trace(
        self,
        trace_id: str,
        output_data: Any = None,
        error: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """
        Update an existing trace via API.

        Args:
            trace_id: Trace ID to update.
            output_data: Output data from the trace.
            error: Error message if the trace failed.
            metadata: Additional metadata to merge.

        Raises:
            ValueError: If authentication fails or trace not found.
            ConnectionError: If network error or server error.
            TimeoutError: If request times out.
        """
        payload = {
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }

        if output_data is not None:
            payload["output_data"] = output_data
        if error is not None:
            payload["error"] = error
        if metadata is not None:
            payload["metadata"] = metadata

        try:
            response = self.client.patch(f"/v1/traces/{trace_id}", json=payload)
            response.raise_for_status()
        except Exception as e:
            self._handle_http_error(e, "update_trace")

    def add_span(
        self,
        trace_id: str,
        name: str,
        span_type: str,
        input_data: Any = None,
        output_data: Any = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        Add a span to a trace via API.

        Args:
            trace_id: Parent trace ID.
            name: Span name.
            span_type: Type of span (e.g., "llm", "tool", "agent").
            input_data: Span input.
            output_data: Span output.
            metadata: Optional metadata.

        Returns:
            Span ID.

        Raises:
            ValueError: If authentication fails or trace not found.
            ConnectionError: If network error or server error.
            TimeoutError: If request times out.
        """
        payload = {
            "trace_id": trace_id,
            "name": name,
            "span_type": span_type,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }

        if input_data is not None:
            payload["input_data"] = input_data
        if output_data is not None:
            payload["output_data"] = output_data
        if metadata is not None:
            payload["metadata"] = metadata

        try:
            response = self.client.post(f"/v1/traces/{trace_id}/spans", json=payload)
            response.raise_for_status()
            return response.json()["id"]
        except Exception as e:
            self._handle_http_error(e, "add_span")

    def update_span(
        self,
        span_id: str,
        output_data: Any = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """
        Update an existing span via API.

        Args:
            span_id: Span ID to update.
            output_data: Span output data.
            metadata: Optional metadata to merge with existing.

        Raises:
            ValueError: If authentication fails or span not found.
            ConnectionError: If network error or server error.
            TimeoutError: If request times out.
        """
        payload = {}

        if output_data is not None:
            payload["output_data"] = output_data
        if metadata is not None:
            payload["metadata"] = metadata

        if not payload:
            return

        try:
            response = self.client.patch(f"/v1/spans/{span_id}", json=payload)
            response.raise_for_status()
        except Exception as e:
            self._handle_http_error(e, "update_span")

    def get_trace(self, trace_id: str) -> Dict[str, Any]:
        """
        Retrieve a trace by ID via API.

        Args:
            trace_id: Trace ID to retrieve.

        Returns:
            Trace data dictionary.

        Raises:
            ValueError: If authentication fails or trace not found.
            ConnectionError: If network error or server error.
            TimeoutError: If request times out.
        """
        try:
            response = self.client.get(f"/v1/traces/{trace_id}")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            self._handle_http_error(e, "get_trace")

    def list_traces(
        self,
        limit: int = 50,
        offset: int = 0,
        filters: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        """
        List traces with optional filters via API.

        Args:
            limit: Maximum number of traces to return (default 50).
            offset: Number of traces to skip for pagination (default 0).
            filters: Optional filter criteria.

        Returns:
            List of trace dictionaries.

        Raises:
            ValueError: If authentication fails.
            ConnectionError: If network error or server error.
            TimeoutError: If request times out.
        """
        params = {
            "project_id": self.project_id,
            "limit": limit,
            "offset": offset,
        }

        if filters:
            # Encode filters as JSON in query param
            params["filters"] = json.dumps(filters)

        try:
            response = self.client.get("/v1/traces", params=params)
            response.raise_for_status()
            return response.json()["traces"]
        except Exception as e:
            self._handle_http_error(e, "list_traces")

    def flush(self) -> None:
        """
        Flush any pending buffered traces.

        Note: Cloud backend sends traces immediately, so flush is a no-op.
        This method exists for API compatibility with LocalBackend.
        """
        pass

    def close(self) -> None:
        """Close HTTP clients and clean up resources."""
        self.client.close()
        # Async client needs to be closed in async context
        # Users should call await backend.async_client.aclose() if using async

    # ========== Async Methods ==========

    async def create_trace_async(
        self,
        name: str,
        input_data: Any = None,
        metadata: Optional[Dict[str, Any]] = None,
        tags: Optional[List[str]] = None,
    ) -> str:
        """
        Create a new trace via API asynchronously.

        Args:
            name: Trace name/identifier.
            input_data: Input data for the trace.
            metadata: Optional metadata dictionary.
            tags: Optional list of tags.

        Returns:
            Trace ID.
        """
        payload = {
            "project_id": self.project_id,
            "name": name,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }

        if input_data is not None:
            payload["input_data"] = input_data
        if metadata is not None:
            payload["metadata"] = metadata
        if tags is not None:
            payload["tags"] = tags

        try:
            response = await self.async_client.post("/v1/traces", json=payload)
            response.raise_for_status()
            return response.json()["id"]
        except Exception as e:
            self._handle_http_error(e, "create_trace_async")

    async def update_trace_async(
        self,
        trace_id: str,
        output_data: Any = None,
        error: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Update an existing trace via API asynchronously."""
        payload = {
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }

        if output_data is not None:
            payload["output_data"] = output_data
        if error is not None:
            payload["error"] = error
        if metadata is not None:
            payload["metadata"] = metadata

        try:
            response = await self.async_client.patch(f"/v1/traces/{trace_id}", json=payload)
            response.raise_for_status()
        except Exception as e:
            self._handle_http_error(e, "update_trace_async")

    async def add_span_async(
        self,
        trace_id: str,
        name: str,
        span_type: str,
        input_data: Any = None,
        output_data: Any = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Add a span to a trace via API asynchronously."""
        payload = {
            "trace_id": trace_id,
            "name": name,
            "span_type": span_type,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }

        if input_data is not None:
            payload["input_data"] = input_data
        if output_data is not None:
            payload["output_data"] = output_data
        if metadata is not None:
            payload["metadata"] = metadata

        try:
            response = await self.async_client.post(f"/v1/traces/{trace_id}/spans", json=payload)
            response.raise_for_status()
            return response.json()["id"]
        except Exception as e:
            self._handle_http_error(e, "add_span_async")

    async def update_span_async(
        self,
        span_id: str,
        output_data: Any = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Update an existing span via API asynchronously."""
        payload = {}

        if output_data is not None:
            payload["output_data"] = output_data
        if metadata is not None:
            payload["metadata"] = metadata

        if not payload:
            return

        try:
            response = await self.async_client.patch(f"/v1/spans/{span_id}", json=payload)
            response.raise_for_status()
        except Exception as e:
            self._handle_http_error(e, "update_span_async")

    async def get_trace_async(self, trace_id: str) -> Dict[str, Any]:
        """Retrieve a trace by ID via API asynchronously."""
        try:
            response = await self.async_client.get(f"/v1/traces/{trace_id}")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            self._handle_http_error(e, "get_trace_async")

    async def list_traces_async(
        self,
        limit: int = 50,
        offset: int = 0,
        filters: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        """List traces with optional filters via API asynchronously."""
        params = {
            "project_id": self.project_id,
            "limit": limit,
            "offset": offset,
        }

        if filters:
            params["filters"] = json.dumps(filters)

        try:
            response = await self.async_client.get("/v1/traces", params=params)
            response.raise_for_status()
            return response.json()["traces"]
        except Exception as e:
            self._handle_http_error(e, "list_traces_async")

    async def flush_async(self) -> None:
        """Flush any pending buffered traces asynchronously (no-op for cloud)."""
        pass
