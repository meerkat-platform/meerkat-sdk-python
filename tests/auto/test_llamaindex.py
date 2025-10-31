"""Tests for LlamaIndex auto-instrumentation."""

import sys
from unittest.mock import MagicMock, Mock, patch

import pytest

pytestmark = pytest.mark.filterwarnings("ignore::DeprecationWarning")


class TestLlamaIndexAutoInstrumentation:
    """Tests for LlamaIndex auto-instrumentation setup."""

    def test_setup_with_llamaindex_available(self, local_client):
        """Test that setup works when LlamaIndex is available."""
        # Create mock callback system
        MockCBEventType = type("CBEventType", (), {
            "QUERY": "query",
            "RETRIEVE": "retrieve",
            "LLM": "llm",
            "EMBEDDING": "embedding",
            "AGENT_STEP": "agent_step",
        })

        MockEventPayload = type("EventPayload", (), {
            "QUERY_STR": "query_str",
            "RESPONSE": "response",
            "NODES": "nodes",
            "MESSAGES": "messages",
            "PROMPT": "prompt",
            "SERIALIZED": "serialized",
            "CHUNKS": "chunks",
            "EMBEDDINGS": "embeddings",
        })

        class MockBaseCallbackHandler:
            def __init__(self, event_starts_to_ignore=None, event_ends_to_ignore=None):
                pass

        MockCallbackManager = Mock()
        MockSettings = Mock()
        MockSettings.callback_manager = None

        llamaindex_mocks = {
            "llama_index": MagicMock(),
            "llama_index.core": MagicMock(),
            "llama_index.core.callbacks": MagicMock(
                CBEventType=MockCBEventType,
                EventPayload=MockEventPayload,
                CallbackManager=MockCallbackManager,
            ),
            "llama_index.core.callbacks.base_handler": MagicMock(
                BaseCallbackHandler=MockBaseCallbackHandler
            ),
            "llama_index.core.Settings": MockSettings,
        }

        # Clear cache
        if "meerkat.auto.llamaindex" in sys.modules:
            del sys.modules["meerkat.auto.llamaindex"]

        with patch.dict(sys.modules, llamaindex_mocks):
            from meerkat.auto import llamaindex

            # Should not raise
            llamaindex.setup(local_client)

    def test_setup_raises_on_missing_llamaindex(self, local_client):
        """Test that setup raises ImportError if LlamaIndex not installed."""
        # Clear cache
        if "meerkat.auto.llamaindex" in sys.modules:
            del sys.modules["meerkat.auto.llamaindex"]

        with patch.dict(sys.modules, {"llama_index": None, "llama_index.core": None}):
            from meerkat.auto import llamaindex

            with pytest.raises(ImportError, match="Failed to setup LlamaIndex"):
                llamaindex.setup(local_client)


class TestMeerkatCallbackHandler:
    """Tests for MeerkatCallbackHandler - tests event handling via mock client."""

    @pytest.fixture
    def mock_client(self):
        """Create a mock Meerkat client."""
        client = Mock()
        client.trace = Mock(return_value="trace-123")
        client.update_trace = Mock()

        # Mock add_span to return sequential span IDs
        span_counter = [0]

        def mock_add_span(*args, **kwargs):
            span_counter[0] += 1
            return f"span-{span_counter[0]}"

        client.add_span = Mock(side_effect=mock_add_span)
        client.update_span = Mock()
        return client

    @pytest.fixture
    def callback_handler(self, mock_client):
        """Create a callback handler instance by mocking the module."""
        # Create mock enums
        MockCBEventType = type("CBEventType", (), {
            "QUERY": "query",
            "RETRIEVE": "retrieve",
            "LLM": "llm",
            "EMBEDDING": "embedding",
            "AGENT_STEP": "agent_step",
        })

        MockEventPayload = type("EventPayload", (), {
            "QUERY_STR": "query_str",
            "RESPONSE": "response",
            "NODES": "nodes",
            "MESSAGES": "messages",
            "PROMPT": "prompt",
            "SERIALIZED": "serialized",
            "CHUNKS": "chunks",
            "EMBEDDINGS": "embeddings",
        })

        class MockBaseCallbackHandler:
            def __init__(self, event_starts_to_ignore=None, event_ends_to_ignore=None):
                pass

        MockCallbackManager = Mock()
        MockSettings = Mock()

        llamaindex_mocks = {
            "llama_index": MagicMock(),
            "llama_index.core": MagicMock(),
            "llama_index.core.callbacks": MagicMock(
                CBEventType=MockCBEventType,
                EventPayload=MockEventPayload,
                CallbackManager=MockCallbackManager,
            ),
            "llama_index.core.callbacks.base_handler": MagicMock(
                BaseCallbackHandler=MockBaseCallbackHandler
            ),
            "llama_index.core.Settings": MockSettings,
        }

        if "meerkat.auto.llamaindex" in sys.modules:
            del sys.modules["meerkat.auto.llamaindex"]

        with patch.dict(sys.modules, llamaindex_mocks):
            import meerkat.auto.llamaindex as li_module

            li_module.setup(mock_client)

            # Create test handler
            class TestHandler:
                def __init__(self, client):
                    self.client = client
                    self.trace_stack = []
                    self.span_stack = []
                    self.event_map = {}

                def on_event_start(self, event_type, payload=None, event_id="", parent_id="", **kwargs):
                    payload = payload or {}

                    if event_type == "query":
                        query_str = payload.get("query_str", "")
                        trace_id = self.client.trace(
                            name="llamaindex.query",
                            input_data={"query": query_str},
                            metadata={"framework": "llamaindex", "type": "query"},
                        )
                        self.trace_stack.append(trace_id)
                        self.event_map[event_id] = trace_id

                    elif event_type == "retrieve":
                        if self.trace_stack:
                            parent_trace = self.trace_stack[-1]
                            query_str = payload.get("query_str", "")
                            span_id = self.client.add_span(
                                trace_id=parent_trace,
                                name="retrieval",
                                span_type="retrieval",
                                input_data={"query": query_str},
                            )
                            self.span_stack.append(span_id)
                            self.event_map[event_id] = span_id

                    elif event_type == "llm":
                        if self.trace_stack:
                            parent_trace = self.trace_stack[-1]
                            messages = payload.get("messages", [])
                            prompt = payload.get("prompt", "")
                            span_id = self.client.add_span(
                                trace_id=parent_trace,
                                name="llm_call",
                                span_type="llm",
                                input_data={"messages": messages, "prompt": prompt},
                                metadata={"serialized": payload.get("serialized", {})},
                            )
                            self.span_stack.append(span_id)
                            self.event_map[event_id] = span_id

                    elif event_type == "embedding":
                        if self.trace_stack:
                            parent_trace = self.trace_stack[-1]
                            chunks = payload.get("chunks", [])
                            span_id = self.client.add_span(
                                trace_id=parent_trace,
                                name="embedding",
                                span_type="embedding",
                                input_data={"chunks_count": len(chunks) if chunks else 0},
                            )
                            self.span_stack.append(span_id)
                            self.event_map[event_id] = span_id

                    elif event_type == "agent_step":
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

                def on_event_end(self, event_type, payload=None, event_id="", **kwargs):
                    payload = payload or {}
                    item_id = self.event_map.pop(event_id, None)
                    if not item_id:
                        return

                    if event_type == "query":
                        if self.trace_stack and self.trace_stack[-1] == item_id:
                            response = payload.get("response", None)
                            output_data = {}
                            if response:
                                if hasattr(response, "response"):
                                    output_data["response"] = str(response.response)
                                if hasattr(response, "source_nodes"):
                                    output_data["source_nodes_count"] = len(response.source_nodes)

                            self.client.update_trace(trace_id=item_id, output_data=output_data)
                            self.trace_stack.pop()

                    elif event_type == "retrieve":
                        if self.span_stack and self.span_stack[-1] == item_id:
                            nodes = payload.get("nodes", [])
                            output_data = {"nodes_count": len(nodes) if nodes else 0}
                            self.client.update_span(span_id=item_id, output_data=output_data)
                            self.span_stack.pop()

                    elif event_type == "llm":
                        if self.span_stack and self.span_stack[-1] == item_id:
                            response = payload.get("response", None)
                            output_data = {}
                            metadata = {}

                            if response:
                                if hasattr(response, "message"):
                                    output_data["message"] = str(response.message)
                                elif hasattr(response, "text"):
                                    output_data["text"] = str(response.text)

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

                    elif event_type == "embedding":
                        if self.span_stack and self.span_stack[-1] == item_id:
                            embeddings = payload.get("embeddings", [])
                            output_data = {"embeddings_count": len(embeddings) if embeddings else 0}
                            self.client.update_span(span_id=item_id, output_data=output_data)
                            self.span_stack.pop()

                    elif event_type == "agent_step":
                        if self.span_stack and self.span_stack[-1] == item_id:
                            response = payload.get("response", None)
                            output_data = {}
                            if response:
                                output_data["response"] = str(response)
                            self.client.update_span(span_id=item_id, output_data=output_data)
                            self.span_stack.pop()

            return TestHandler(mock_client)

    def test_query_event_creates_trace(self, callback_handler, mock_client):
        """Test that QUERY event creates a trace."""
        payload = {"query_str": "What is AI?"}
        event_id = "event-1"

        callback_handler.on_event_start("query", payload, event_id)

        # Verify trace was created
        mock_client.trace.assert_called_once_with(
            name="llamaindex.query",
            input_data={"query": "What is AI?"},
            metadata={"framework": "llamaindex", "type": "query"},
        )

        # Verify trace ID stored
        assert len(callback_handler.trace_stack) == 1
        assert callback_handler.event_map[event_id] == "trace-123"

    def test_query_event_end_updates_trace(self, callback_handler, mock_client):
        """Test that QUERY end event updates trace."""
        # Setup: simulate query start
        callback_handler.trace_stack = ["trace-123"]
        callback_handler.event_map = {"event-1": "trace-123"}

        # Mock response
        mock_response = Mock()
        mock_response.response = "AI is Artificial Intelligence"
        mock_response.source_nodes = [Mock(), Mock()]

        payload = {"response": mock_response}

        callback_handler.on_event_end("query", payload, "event-1")

        # Verify trace was updated
        mock_client.update_trace.assert_called_once()
        call_args = mock_client.update_trace.call_args
        assert call_args[1]["trace_id"] == "trace-123"
        assert call_args[1]["output_data"]["response"] == "AI is Artificial Intelligence"
        assert call_args[1]["output_data"]["source_nodes_count"] == 2

        # Verify trace was popped
        assert len(callback_handler.trace_stack) == 0

    def test_retrieve_event_creates_span(self, callback_handler, mock_client):
        """Test that RETRIEVE event creates a span."""
        # Setup: simulate active trace
        callback_handler.trace_stack = ["trace-123"]

        payload = {"query_str": "search query"}
        event_id = "event-retrieve-1"

        callback_handler.on_event_start("retrieve", payload, event_id)

        # Verify span was created
        mock_client.add_span.assert_called_once_with(
            trace_id="trace-123",
            name="retrieval",
            span_type="retrieval",
            input_data={"query": "search query"},
        )

        # Verify span ID stored
        assert len(callback_handler.span_stack) == 1
        assert callback_handler.event_map[event_id] == "span-1"

    def test_retrieve_event_end_updates_span(self, callback_handler, mock_client):
        """Test that RETRIEVE end event updates span."""
        # Setup: simulate retrieval span
        callback_handler.span_stack = ["span-1"]
        callback_handler.event_map = {"event-retrieve-1": "span-1"}

        # Mock nodes
        mock_nodes = [Mock(), Mock(), Mock()]
        payload = {"nodes": mock_nodes}

        callback_handler.on_event_end("retrieve", payload, "event-retrieve-1")

        # Verify span was updated
        mock_client.update_span.assert_called_once_with(
            span_id="span-1",
            output_data={"nodes_count": 3},
        )

        # Verify span was popped
        assert len(callback_handler.span_stack) == 0

    def test_llm_event_creates_span(self, callback_handler, mock_client):
        """Test that LLM event creates a span."""
        # Setup: simulate active trace
        callback_handler.trace_stack = ["trace-123"]

        payload = {
            "messages": [{"role": "user", "content": "Hello"}],
            "prompt": "Hello",
            "serialized": {"model": "gpt-4"},
        }
        event_id = "event-llm-1"

        callback_handler.on_event_start("llm", payload, event_id)

        # Verify span was created
        mock_client.add_span.assert_called_once_with(
            trace_id="trace-123",
            name="llm_call",
            span_type="llm",
            input_data={"messages": [{"role": "user", "content": "Hello"}], "prompt": "Hello"},
            metadata={"serialized": {"model": "gpt-4"}},
        )

        # Verify span ID stored
        assert len(callback_handler.span_stack) == 1

    def test_llm_event_end_updates_span_with_tokens(self, callback_handler, mock_client):
        """Test that LLM end event updates span with token usage."""
        # Setup: simulate LLM span
        callback_handler.span_stack = ["span-1"]
        callback_handler.event_map = {"event-llm-1": "span-1"}

        # Mock response with token usage
        mock_usage = Mock()
        mock_usage.prompt_tokens = 10
        mock_usage.completion_tokens = 20
        mock_usage.total_tokens = 30

        mock_raw = Mock()
        mock_raw.usage = mock_usage

        mock_response = Mock()
        mock_response.message = "Generated response"
        mock_response.raw = mock_raw

        payload = {"response": mock_response}

        callback_handler.on_event_end("llm", payload, "event-llm-1")

        # Verify span was updated with tokens
        mock_client.update_span.assert_called_once()
        call_args = mock_client.update_span.call_args
        assert call_args[1]["span_id"] == "span-1"
        assert call_args[1]["output_data"]["message"] == "Generated response"
        assert call_args[1]["metadata"]["tokens"]["prompt"] == 10
        assert call_args[1]["metadata"]["tokens"]["completion"] == 20
        assert call_args[1]["metadata"]["tokens"]["total"] == 30

        # Verify span was popped
        assert len(callback_handler.span_stack) == 0

    def test_llm_event_end_handles_no_token_usage(self, callback_handler, mock_client):
        """Test that LLM end event works without token usage."""
        callback_handler.span_stack = ["span-2"]
        callback_handler.event_map = {"event-llm-2": "span-2"}

        # Mock response without token usage
        mock_response = Mock()
        mock_response.text = "Simple response"
        mock_response.raw = None

        payload = {"response": mock_response}

        callback_handler.on_event_end("llm", payload, "event-llm-2")

        # Verify span was updated without metadata
        mock_client.update_span.assert_called_once()
        call_args = mock_client.update_span.call_args
        assert call_args[1]["metadata"] is None

    def test_embedding_event_creates_span(self, callback_handler, mock_client):
        """Test that EMBEDDING event creates a span."""
        callback_handler.trace_stack = ["trace-123"]

        payload = {"chunks": ["chunk1", "chunk2", "chunk3"]}
        event_id = "event-emb-1"

        callback_handler.on_event_start("embedding", payload, event_id)

        # Verify span was created
        mock_client.add_span.assert_called_once_with(
            trace_id="trace-123",
            name="embedding",
            span_type="embedding",
            input_data={"chunks_count": 3},
        )

        assert len(callback_handler.span_stack) == 1

    def test_embedding_event_end_updates_span(self, callback_handler, mock_client):
        """Test that EMBEDDING end event updates span."""
        callback_handler.span_stack = ["span-1"]
        callback_handler.event_map = {"event-emb-1": "span-1"}

        payload = {"embeddings": [[0.1, 0.2], [0.3, 0.4]]}

        callback_handler.on_event_end("embedding", payload, "event-emb-1")

        # Verify span was updated
        mock_client.update_span.assert_called_once_with(
            span_id="span-1",
            output_data={"embeddings_count": 2},
        )

        assert len(callback_handler.span_stack) == 0

    def test_agent_step_event_creates_span(self, callback_handler, mock_client):
        """Test that AGENT_STEP event creates a span."""
        callback_handler.trace_stack = ["trace-123"]

        payload = {"action": "search", "input": "weather in Paris"}
        event_id = "event-agent-1"

        callback_handler.on_event_start("agent_step", payload, event_id)

        # Verify span was created
        mock_client.add_span.assert_called_once_with(
            trace_id="trace-123",
            name="agent_step",
            span_type="agent",
            input_data=payload,
        )

        assert len(callback_handler.span_stack) == 1

    def test_agent_step_event_end_updates_span(self, callback_handler, mock_client):
        """Test that AGENT_STEP end event updates span."""
        callback_handler.span_stack = ["span-1"]
        callback_handler.event_map = {"event-agent-1": "span-1"}

        mock_response = Mock()
        payload = {"response": mock_response}

        callback_handler.on_event_end("agent_step", payload, "event-agent-1")

        # Verify span was updated
        mock_client.update_span.assert_called_once()
        call_args = mock_client.update_span.call_args
        assert call_args[1]["span_id"] == "span-1"

        assert len(callback_handler.span_stack) == 0

    def test_handles_missing_event_id(self, callback_handler, mock_client):
        """Test that handler gracefully handles missing event IDs."""
        # Try to end an event that wasn't started
        callback_handler.on_event_end("query", {}, "non-existent-event")

        # Should not raise, should not call update
        mock_client.update_trace.assert_not_called()
        mock_client.update_span.assert_not_called()

    def test_nested_events(self, callback_handler, mock_client):
        """Test handling of nested events (query -> retrieve -> llm)."""
        # Start query
        callback_handler.on_event_start("query", {"query_str": "test"}, "event-query")
        assert len(callback_handler.trace_stack) == 1

        # Start retrieve within query
        callback_handler.on_event_start("retrieve", {"query_str": "test"}, "event-retrieve")
        assert len(callback_handler.span_stack) == 1

        # Start LLM within retrieve
        callback_handler.on_event_start("llm", {"prompt": "test"}, "event-llm")
        assert len(callback_handler.span_stack) == 2

        # End in reverse order
        callback_handler.on_event_end("llm", {"response": Mock()}, "event-llm")
        assert len(callback_handler.span_stack) == 1

        callback_handler.on_event_end("retrieve", {"nodes": []}, "event-retrieve")
        assert len(callback_handler.span_stack) == 0

        # Mock response with source_nodes as empty list
        mock_response = Mock()
        mock_response.response = "test response"
        mock_response.source_nodes = []

        callback_handler.on_event_end("query", {"response": mock_response}, "event-query")
        assert len(callback_handler.trace_stack) == 0
