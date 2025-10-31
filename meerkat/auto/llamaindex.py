"""
Auto-instrumentation for LlamaIndex.

This module provides automatic tracing for LlamaIndex components including:
- Query engines
- Retrievers
- Agents
- LLM calls
- Embeddings
"""

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from meerkat.client import MeerkatClient


def setup(client: "MeerkatClient") -> None:
    """
    Setup auto-instrumentation for LlamaIndex.

    This patches LlamaIndex components to automatically capture traces for
    queries, retrievals, agent runs, and LLM calls.

    Args:
        client: Meerkat client instance.
    """
    try:
        # Try importing llama-index-core (v0.10+)
        try:
            from llama_index.core.callbacks import (
                CallbackManager,
                CBEventType,
                EventPayload,
            )
            from llama_index.core.callbacks.base_handler import BaseCallbackHandler
        except ImportError:
            # Fallback for older versions
            from llama_index.callbacks import (
                CallbackManager,
                CBEventType,
                EventPayload,
            )
            from llama_index.callbacks.base_handler import BaseCallbackHandler

        class MeerkatCallbackHandler(BaseCallbackHandler):
            """Callback handler for capturing LlamaIndex events."""

            def __init__(self, meerkat_client: "MeerkatClient"):
                super().__init__(
                    event_starts_to_ignore=[],
                    event_ends_to_ignore=[],
                )
                self.client = meerkat_client
                self.trace_stack: list[str] = []
                self.span_stack: list[str] = []
                self.event_map: dict[str, str] = {}  # event_id -> span_id

            def on_event_start(
                self,
                event_type: CBEventType,
                payload: dict[str, Any] | None = None,
                event_id: str = "",
                parent_id: str = "",
                **kwargs: Any,
            ) -> str:
                """Called when an event starts."""
                payload = payload or {}

                # Handle different event types
                if event_type == CBEventType.QUERY:
                    # Top-level query - create trace
                    query_str = payload.get(EventPayload.QUERY_STR, "")
                    trace_id = self.client.trace(
                        name="llamaindex.query",
                        input_data={"query": query_str},
                        metadata={"framework": "llamaindex", "type": "query"},
                    )
                    self.trace_stack.append(trace_id)
                    self.event_map[event_id] = trace_id

                elif event_type == CBEventType.RETRIEVE:
                    # Retrieval - create span
                    if self.trace_stack:
                        parent_trace = self.trace_stack[-1]
                        query_str = payload.get(EventPayload.QUERY_STR, "")
                        span_id = self.client.add_span(
                            trace_id=parent_trace,
                            name="retrieval",
                            span_type="retrieval",
                            input_data={"query": query_str},
                        )
                        self.span_stack.append(span_id)
                        self.event_map[event_id] = span_id

                elif event_type == CBEventType.LLM:
                    # LLM call - create span
                    if self.trace_stack:
                        parent_trace = self.trace_stack[-1]
                        messages = payload.get(EventPayload.MESSAGES, [])
                        prompt = payload.get(EventPayload.PROMPT, "")
                        span_id = self.client.add_span(
                            trace_id=parent_trace,
                            name="llm_call",
                            span_type="llm",
                            input_data={"messages": messages, "prompt": prompt},
                            metadata={"serialized": payload.get(EventPayload.SERIALIZED, {})},
                        )
                        self.span_stack.append(span_id)
                        self.event_map[event_id] = span_id

                elif event_type == CBEventType.EMBEDDING:
                    # Embedding - create span
                    if self.trace_stack:
                        parent_trace = self.trace_stack[-1]
                        chunks = payload.get(EventPayload.CHUNKS, [])
                        span_id = self.client.add_span(
                            trace_id=parent_trace,
                            name="embedding",
                            span_type="embedding",
                            input_data={"chunks_count": len(chunks) if chunks else 0},
                        )
                        self.span_stack.append(span_id)
                        self.event_map[event_id] = span_id

                elif event_type == CBEventType.AGENT_STEP:
                    # Agent step - create span
                    if self.trace_stack:
                        parent_trace = self.trace_stack[-1]
                        span_id = self.client.add_span(
                            trace_id=parent_trace,
                            name="agent_step",
                            span_type="agent",
                            input_data=payload,
                        )
                        self.span_stack.append(span_id)
                        self.event_map[event_id] = span_id

                return event_id

            def on_event_end(
                self,
                event_type: CBEventType,
                payload: dict[str, Any] | None = None,
                event_id: str = "",
                **kwargs: Any,
            ) -> None:
                """Called when an event ends."""
                payload = payload or {}

                # Get the corresponding trace/span ID
                item_id = self.event_map.pop(event_id, None)
                if not item_id:
                    return

                # Handle different event types
                if event_type == CBEventType.QUERY:
                    # End query trace
                    if self.trace_stack and self.trace_stack[-1] == item_id:
                        response = payload.get(EventPayload.RESPONSE, None)
                        output_data = {}
                        if response:
                            if hasattr(response, "response"):
                                output_data["response"] = str(response.response)
                            if hasattr(response, "source_nodes"):
                                output_data["source_nodes_count"] = len(response.source_nodes)

                        self.client.update_trace(
                            trace_id=item_id,
                            output_data=output_data,
                        )
                        self.trace_stack.pop()

                elif event_type == CBEventType.RETRIEVE:
                    # End retrieval span
                    if self.span_stack and self.span_stack[-1] == item_id:
                        nodes = payload.get(EventPayload.NODES, [])
                        output_data = {
                            "nodes_count": len(nodes) if nodes else 0,
                            "nodes": [
                                {
                                    "score": getattr(node, "score", None),
                                    "text": node.get_content()[:200]
                                    if hasattr(node, "get_content")
                                    else None,
                                }
                                for node in (nodes[:5] if nodes else [])
                            ],
                        }
                        self.client.update_span(
                            span_id=item_id,
                            output_data=output_data,
                        )
                        self.span_stack.pop()

                elif event_type == CBEventType.LLM:
                    # End LLM span
                    if self.span_stack and self.span_stack[-1] == item_id:
                        response = payload.get(EventPayload.RESPONSE, None)
                        output_data = {}
                        metadata = {}

                        if response:
                            if hasattr(response, "message"):
                                output_data["message"] = str(response.message)
                            elif hasattr(response, "text"):
                                output_data["text"] = str(response.text)

                            # Extract token usage
                            if hasattr(response, "raw") and response.raw:
                                if hasattr(response.raw, "usage"):
                                    usage = response.raw.usage
                                    metadata["tokens"] = {
                                        "prompt": getattr(usage, "prompt_tokens", 0),
                                        "completion": getattr(usage, "completion_tokens", 0),
                                        "total": getattr(usage, "total_tokens", 0),
                                    }

                        self.client.update_span(
                            span_id=item_id,
                            output_data=output_data,
                            metadata=metadata if metadata else None,
                        )
                        self.span_stack.pop()

                elif event_type == CBEventType.EMBEDDING:
                    # End embedding span
                    if self.span_stack and self.span_stack[-1] == item_id:
                        embeddings = payload.get(EventPayload.EMBEDDINGS, [])
                        output_data = {
                            "embeddings_count": len(embeddings) if embeddings else 0,
                        }
                        self.client.update_span(
                            span_id=item_id,
                            output_data=output_data,
                        )
                        self.span_stack.pop()

                elif event_type == CBEventType.AGENT_STEP:
                    # End agent step span
                    if self.span_stack and self.span_stack[-1] == item_id:
                        response = payload.get(EventPayload.RESPONSE, None)
                        output_data = {}
                        if response:
                            output_data["response"] = str(response)

                        self.client.update_span(
                            span_id=item_id,
                            output_data=output_data,
                        )
                        self.span_stack.pop()

            def start_trace(self, trace_id: str | None = None) -> None:
                """Start a trace."""
                pass

            def end_trace(
                self,
                trace_id: str | None = None,
                trace_map: dict[str, list[str]] | None = None,
            ) -> None:
                """End a trace."""
                pass

        # Create global callback handler
        _callback_handler = MeerkatCallbackHandler(client)

        # Inject callback into Settings (global config)
        try:
            # Try llama-index-core (v0.10+)
            try:
                from llama_index.core import Settings

                if Settings.callback_manager is None:
                    Settings.callback_manager = CallbackManager([_callback_handler])
                else:
                    Settings.callback_manager.add_handler(_callback_handler)
            except ImportError:
                # Fallback for older versions
                # For older versions, users need to manually pass callback_manager
                # We'll store it globally for manual injection
                pass

        except (ImportError, AttributeError):
            # Older LlamaIndex version or different structure
            pass

    except ImportError as e:
        raise ImportError(
            f"Failed to setup LlamaIndex auto-instrumentation: {e}. "
            "Install with: pip install 'meerkat-ai[llamaindex]'"
        ) from e
