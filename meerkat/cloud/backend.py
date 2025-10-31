"""
Cloud Backend - HTTP client for Meerkat cloud API.
"""

from typing import Any, Dict, List, Optional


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
        **kwargs: Any,
    ):
        """
        Initialize cloud backend.

        Args:
            api_key: Meerkat API key.
            project_id: Project identifier.
            base_url: API base URL.
            **kwargs: Additional HTTP client options.
        """
        self.api_key = api_key
        self.project_id = project_id
        self.base_url = base_url.rstrip("/")

        # TODO: Initialize httpx client with retry logic and buffering
        # import httpx
        # self.client = httpx.Client(
        #     base_url=self.base_url,
        #     headers={
        #         "Authorization": f"Bearer {self.api_key}",
        #         "Content-Type": "application/json",
        #     },
        #     timeout=30.0,
        # )

    def create_trace(
        self,
        name: str,
        input_data: Any = None,
        metadata: Optional[Dict[str, Any]] = None,
        tags: Optional[List[str]] = None,
    ) -> str:
        """Create a new trace via API."""
        # TODO: Implement HTTP POST to /v1/traces
        # response = self.client.post(
        #     "/v1/traces",
        #     json={
        #         "project_id": self.project_id,
        #         "name": name,
        #         "input_data": input_data,
        #         "metadata": metadata,
        #         "tags": tags,
        #     },
        # )
        # return response.json()["id"]
        raise NotImplementedError("Cloud backend not yet implemented")

    def update_trace(
        self,
        trace_id: str,
        output_data: Any = None,
        error: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Update an existing trace via API."""
        # TODO: Implement HTTP PATCH to /v1/traces/{trace_id}
        raise NotImplementedError("Cloud backend not yet implemented")

    def add_span(
        self,
        trace_id: str,
        name: str,
        span_type: str,
        input_data: Any = None,
        output_data: Any = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Add a span to a trace via API."""
        # TODO: Implement HTTP POST to /v1/traces/{trace_id}/spans
        raise NotImplementedError("Cloud backend not yet implemented")

    def update_span(
        self,
        span_id: str,
        output_data: Any = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Update an existing span via API."""
        # TODO: Implement HTTP PATCH to /v1/spans/{span_id}
        raise NotImplementedError("Cloud backend not yet implemented")

    def get_trace(self, trace_id: str) -> Dict[str, Any]:
        """Retrieve a trace by ID via API."""
        # TODO: Implement HTTP GET to /v1/traces/{trace_id}
        raise NotImplementedError("Cloud backend not yet implemented")

    def list_traces(
        self,
        limit: int = 50,
        offset: int = 0,
        filters: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        """List traces with optional filters via API."""
        # TODO: Implement HTTP GET to /v1/traces with query params
        raise NotImplementedError("Cloud backend not yet implemented")

    def flush(self) -> None:
        """Flush any pending buffered traces."""
        # TODO: Send any buffered traces
        pass

    def close(self) -> None:
        """Close HTTP client."""
        # TODO: Close httpx client
        # self.client.close()
        pass
