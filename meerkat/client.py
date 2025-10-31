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
            **kwargs: Additional backend-specific options.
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
            limit: Maximum number of traces to return.
            offset: Offset for pagination.
            filters: Optional filters dictionary.

        Returns:
            List of trace dictionaries.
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
