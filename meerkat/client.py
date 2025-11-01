"""
Meerkat Client - Main client for interacting with Meerkat.
"""

import os
from typing import Any, Dict, List, Optional, Union

from meerkat.cloud.backend import CloudBackend
from meerkat.local.backend import LocalBackend


class MeerkatClient:
    """
    Main Meerkat client for tracing and observability.

    The client automatically chooses between local (SQLite) and cloud (API)
    backends based on whether an API key is provided.

    Attributes:
        project_id: Current project identifier.
        is_local: Whether using local mode.
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        project_id: Optional[str] = None,
        base_url: Optional[str] = None,
        local: bool = False,
        **kwargs: Any,
    ):
        """
        Initialize Meerkat client.

        Args:
            api_key: API key for cloud mode (from env MEERKAT_API_KEY if not provided).
            project_id: Project ID (from env MEERKAT_PROJECT_ID if not provided).
            base_url: Custom API base URL (defaults to https://api.meerkat.dev).
            local: Force local mode.
            **kwargs: Additional backend-specific options:
                - db_path (str): Custom database path for local mode.
                - buffer_size (int): Buffer size for batching writes (default: 100).
                - flush_interval_ms (int): Auto-flush interval in milliseconds (default: 100ms).
        """
        # Try to get from environment if not provided
        self.api_key = api_key or os.environ.get("MEERKAT_API_KEY")
        self.project_id = project_id or os.environ.get("MEERKAT_PROJECT_ID", "default")
        self.base_url = base_url or os.environ.get("MEERKAT_BASE_URL", "https://api.meerkat.dev")

        # Determine mode: local if no API key OR if explicitly forced
        self.is_local = local or (self.api_key is None)

        # Initialize backend
        if self.is_local:
            self.backend: Union[LocalBackend, CloudBackend] = LocalBackend(
                project_id=self.project_id, **kwargs
            )
            print("🦊 Meerkat initialized in LOCAL mode (SQLite + embedded UI)")
            print(f"   Project: {self.project_id}")
            print("   Run 'meerkat ui' to open the web interface")
        else:
            self.backend = CloudBackend(
                api_key=self.api_key,  # type: ignore
                project_id=self.project_id,
                base_url=self.base_url,
                **kwargs,
            )
            print("🦊 Meerkat initialized in CLOUD mode")
            print(f"   Project: {self.project_id}")
            print(f"   API: {self.base_url}")

    def _setup_auto_instrumentation(self) -> None:
        """
        Automatically enable instrumentation for detected frameworks.

        This method is called by init() to set up monkey patching for
        LangChain, LangGraph, OpenAI, etc.
        """
        # Try to import and setup LangChain
        try:
            from meerkat.auto import langchain

            langchain.setup(self)
            print("   ✓ LangChain auto-instrumentation enabled")
        except ImportError:
            pass

        # Try to import and setup LangGraph
        try:
            from meerkat.auto import langgraph

            langgraph.setup(self)
            print("   ✓ LangGraph auto-instrumentation enabled")
        except ImportError:
            pass

        # Try to import and setup OpenAI
        try:
            from meerkat.auto import openai

            openai.setup(self)
            print("   ✓ OpenAI auto-instrumentation enabled")
        except ImportError:
            pass

        # Try to import and setup Anthropic
        try:
            from meerkat.auto import anthropic

            anthropic.setup(self)
            print("   ✓ Anthropic auto-instrumentation enabled")
        except ImportError:
            pass

        # Try to import and setup LlamaIndex
        try:
            from meerkat.auto import llamaindex

            llamaindex.setup(self)
            print("   ✓ LlamaIndex auto-instrumentation enabled")
        except ImportError:
            pass

    def trace(
        self,
        name: str,
        input_data: Any = None,
        metadata: Optional[Dict[str, Any]] = None,
        tags: Optional[List[str]] = None,
    ) -> str:
        """
        Create a new trace.

        Args:
            name: Trace name/identifier.
            input_data: Input data for the trace.
            metadata: Optional metadata dictionary.
            tags: Optional list of tags.

        Returns:
            Trace ID.
        """
        return self.backend.create_trace(
            name=name, input_data=input_data, metadata=metadata, tags=tags
        )

    def update_trace(
        self,
        trace_id: str,
        output_data: Any = None,
        error: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """
        Update an existing trace.

        Args:
            trace_id: Trace ID to update.
            output_data: Output data from the trace.
            error: Error message if the trace failed.
            metadata: Additional metadata to merge.
        """
        self.backend.update_trace(
            trace_id=trace_id, output_data=output_data, error=error, metadata=metadata
        )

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
        Add a span to a trace.

        Args:
            trace_id: Parent trace ID.
            name: Span name.
            span_type: Type of span (e.g., "llm", "tool", "agent").
            input_data: Span input.
            output_data: Span output.
            metadata: Optional metadata.

        Returns:
            Span ID.
        """
        return self.backend.add_span(
            trace_id=trace_id,
            name=name,
            span_type=span_type,
            input_data=input_data,
            output_data=output_data,
            metadata=metadata,
        )

    def update_span(
        self,
        span_id: str,
        output_data: Any = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """
        Update an existing span.

        Args:
            span_id: Span ID to update.
            output_data: Span output data.
            metadata: Optional metadata to merge with existing.
        """
        self.backend.update_span(
            span_id=span_id,
            output_data=output_data,
            metadata=metadata,
        )

    def get_trace(self, trace_id: str) -> Dict[str, Any]:
        """
        Retrieve a trace by ID.

        Args:
            trace_id: Trace ID to retrieve.

        Returns:
            Trace data dictionary.
        """
        return self.backend.get_trace(trace_id)

    def list_traces(
        self,
        limit: int = 50,
        offset: int = 0,
        filters: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        """
        List traces with optional filters.

        Args:
            limit: Maximum number of traces to return (default 50).
            offset: Number of traces to skip for pagination (default 0).
            filters: Optional filter criteria. Supported filters:
                - name: str or {"contains": str, "starts_with": str}
                - tags: list[str] or {"has_any": list[str], "has_all": list[str]}
                - has_error: bool (True = only errors, False = only successful)
                - created_at: {"gte": str, "lte": str, "gt": str, "lt": str}
                - duration_ms: {"gte": float, "lte": float, "gt": float, "lt": float}
                - metadata.<key>: str (filter by metadata field value)

        Returns:
            List of trace dictionaries containing id, name, input_data, output_data,
            error, metadata, tags, created_at, updated_at, and duration_ms.

        Examples:
            # List all traces
            traces = client.list_traces()

            # Filter by exact name
            traces = client.list_traces(filters={"name": "langchain.query"})

            # Filter by name contains
            traces = client.list_traces(filters={"name": {"contains": "llamaindex"}})

            # Filter by tags (has all)
            traces = client.list_traces(filters={"tags": ["production", "critical"]})

            # Filter by tags (has any)
            traces = client.list_traces(filters={"tags": {"has_any": ["staging", "dev"]}})

            # Filter only failed traces
            traces = client.list_traces(filters={"has_error": True})

            # Filter by date range
            traces = client.list_traces(filters={
                "created_at": {"gte": "2025-01-01", "lte": "2025-01-31"}
            })

            # Filter slow traces (duration > 1 second)
            traces = client.list_traces(filters={"duration_ms": {"gt": 1000}})

            # Filter by metadata
            traces = client.list_traces(filters={"metadata.framework": "langchain"})

            # Combine multiple filters
            traces = client.list_traces(filters={
                "name": {"contains": "query"},
                "has_error": True,
                "created_at": {"gte": "2025-01-01"},
                "duration_ms": {"gte": 500}
            })

            # Pagination
            page1 = client.list_traces(limit=20, offset=0)
            page2 = client.list_traces(limit=20, offset=20)
        """
        return self.backend.list_traces(limit=limit, offset=offset, filters=filters)

    def flush(self) -> None:
        """
        Flush any pending data to storage.

        In local mode, this commits the SQLite transaction.
        In cloud mode, this sends any buffered traces.
        """
        self.backend.flush()

    def close(self) -> None:
        """
        Close the client and clean up resources.
        """
        self.backend.close()

    def __enter__(self) -> "MeerkatClient":
        """Context manager support."""
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """Context manager cleanup."""
        self.close()

    # ========== Async Methods ==========

    async def trace_async(
        self,
        name: str,
        input_data: Any = None,
        metadata: Optional[Dict[str, Any]] = None,
        tags: Optional[List[str]] = None,
    ) -> str:
        """
        Create a new trace asynchronously.

        This is a non-blocking async version of trace(). Use this in async contexts
        to avoid blocking the event loop.

        Args:
            name: Trace name/identifier.
            input_data: Input data for the trace.
            metadata: Optional metadata dictionary.
            tags: Optional list of tags.

        Returns:
            Trace ID.

        Example:
            ```python
            import meerkat

            client = meerkat.init()

            async def my_async_function():
                trace_id = await client.trace_async("my-operation", input_data={"key": "value"})
                # ... do async work ...
                await client.update_trace_async(trace_id, output_data={"result": "success"})
            ```
        """
        return await self.backend.create_trace_async(
            name=name, input_data=input_data, metadata=metadata, tags=tags
        )

    async def update_trace_async(
        self,
        trace_id: str,
        output_data: Any = None,
        error: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """
        Update an existing trace asynchronously.

        This is a non-blocking async version of update_trace().

        Args:
            trace_id: Trace ID to update.
            output_data: Output data from the trace.
            error: Error message if the trace failed.
            metadata: Additional metadata to merge.
        """
        await self.backend.update_trace_async(
            trace_id=trace_id, output_data=output_data, error=error, metadata=metadata
        )

    async def add_span_async(
        self,
        trace_id: str,
        name: str,
        span_type: str,
        input_data: Any = None,
        output_data: Any = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        Add a span to a trace asynchronously.

        This is a non-blocking async version of add_span().

        Args:
            trace_id: Parent trace ID.
            name: Span name.
            span_type: Type of span (e.g., "llm", "tool", "agent").
            input_data: Span input.
            output_data: Span output.
            metadata: Optional metadata.

        Returns:
            Span ID.
        """
        return await self.backend.add_span_async(
            trace_id=trace_id,
            name=name,
            span_type=span_type,
            input_data=input_data,
            output_data=output_data,
            metadata=metadata,
        )

    async def update_span_async(
        self,
        span_id: str,
        output_data: Any = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """
        Update an existing span asynchronously.

        This is a non-blocking async version of update_span().

        Args:
            span_id: Span ID to update.
            output_data: Span output data.
            metadata: Optional metadata to merge with existing.
        """
        await self.backend.update_span_async(
            span_id=span_id,
            output_data=output_data,
            metadata=metadata,
        )

    async def get_trace_async(self, trace_id: str) -> Dict[str, Any]:
        """
        Retrieve a trace by ID asynchronously.

        This is a non-blocking async version of get_trace().

        Args:
            trace_id: Trace ID to retrieve.

        Returns:
            Trace data dictionary.
        """
        return await self.backend.get_trace_async(trace_id)

    async def list_traces_async(
        self,
        limit: int = 50,
        offset: int = 0,
        filters: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        """
        List traces with optional filters asynchronously.

        This is a non-blocking async version of list_traces().

        Args:
            limit: Maximum number of traces to return (default 50).
            offset: Number of traces to skip for pagination (default 0).
            filters: Optional filter criteria (same as list_traces).

        Returns:
            List of trace dictionaries.
        """
        return await self.backend.list_traces_async(limit=limit, offset=offset, filters=filters)

    async def flush_async(self) -> None:
        """
        Flush any pending data to storage asynchronously.

        This is a non-blocking async version of flush().
        """
        await self.backend.flush_async()

    async def __aenter__(self) -> "MeerkatClient":
        """Async context manager support."""
        return self

    async def __aexit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """Async context manager cleanup."""
        await self.flush_async()
        self.close()
