"""Tests for LangGraph auto-instrumentation."""

import sys
from unittest.mock import MagicMock, Mock, patch

import pytest

pytestmark = pytest.mark.filterwarnings("ignore::DeprecationWarning")


class TestLangGraphAutoInstrumentation:
    """Tests for LangGraph auto-instrumentation setup."""

    def test_setup_with_langgraph_available(self, local_client):
        """Test that setup works when LangGraph is available."""
        # Create mock StateGraph class
        MockStateGraph = type("StateGraph", (), {"compile": Mock(return_value=Mock())})

        langgraph_mocks = {
            "langgraph": MagicMock(),
            "langgraph.graph": MagicMock(StateGraph=MockStateGraph),
        }

        # Clear cached module
        if "meerkat.auto.langgraph" in sys.modules:
            del sys.modules["meerkat.auto.langgraph"]

        with patch.dict(sys.modules, langgraph_mocks):
            from meerkat.auto import langgraph

            # Should not raise
            langgraph.setup(local_client)

    def test_setup_raises_on_missing_langgraph(self, local_client):
        """Test that setup raises ImportError if LangGraph not installed."""
        # Remove from cache
        if "meerkat.auto.langgraph" in sys.modules:
            del sys.modules["meerkat.auto.langgraph"]

        with patch.dict(sys.modules, {"langgraph": None, "langgraph.graph": None}):
            from meerkat.auto import langgraph

            with pytest.raises(ImportError, match="Failed to setup LangGraph"):
                langgraph.setup(local_client)


class TestStateGraphPatching:
    """Tests for StateGraph.compile monkey patching."""

    def test_compile_returns_patched_graph(self, local_client):
        """Test that compile returns a graph with patched invoke."""
        # Create mock compiled graph
        mock_compiled = Mock()
        mock_compiled.invoke = Mock(return_value={"state": "result"})
        mock_compiled.stream = Mock()

        # Create mock StateGraph class
        class MockStateGraph:
            def __init__(self):
                self.name = "test_graph"

            def compile(self, *args, **kwargs):
                return mock_compiled

        langgraph_mocks = {
            "langgraph": MagicMock(),
            "langgraph.graph": MagicMock(StateGraph=MockStateGraph),
        }

        if "meerkat.auto.langgraph" in sys.modules:
            del sys.modules["meerkat.auto.langgraph"]

        with patch.dict(sys.modules, langgraph_mocks):
            from meerkat.auto import langgraph

            langgraph.setup(local_client)

            # Create and compile graph
            graph = MockStateGraph()
            compiled = graph.compile()

            # Compiled graph should be returned (possibly modified)
            assert compiled is not None

    def test_invoke_creates_and_updates_trace(self, local_client):
        """Test that patched invoke creates and updates trace."""
        # Track what the client does
        trace_calls = []
        update_calls = []

        mock_client = Mock()
        mock_client.trace = Mock(
            side_effect=lambda **kwargs: trace_calls.append(kwargs) or "trace-123"
        )
        mock_client.update_trace = Mock(side_effect=lambda **kwargs: update_calls.append(kwargs))

        # Create mock compiled graph
        mock_compiled = Mock()
        original_invoke_result = {"state": "final"}
        mock_compiled.invoke = Mock(return_value=original_invoke_result)

        # Create mock StateGraph
        class MockStateGraph:
            def __init__(self):
                self.name = "test_graph"

            def compile(self, *args, **kwargs):
                return mock_compiled

        langgraph_mocks = {
            "langgraph": MagicMock(),
            "langgraph.graph": MagicMock(StateGraph=MockStateGraph),
        }

        if "meerkat.auto.langgraph" in sys.modules:
            del sys.modules["meerkat.auto.langgraph"]

        with patch.dict(sys.modules, langgraph_mocks):
            from meerkat.auto import langgraph

            langgraph.setup(mock_client)

            # Create, compile, and invoke
            graph = MockStateGraph()
            compiled = graph.compile()
            input_data = {"state": "initial"}
            result = compiled.invoke(input_data)

            # Verify trace was created
            assert len(trace_calls) == 1
            assert trace_calls[0]["name"] == "langgraph.test_graph"
            assert trace_calls[0]["input_data"] == input_data
            assert trace_calls[0]["metadata"]["framework"] == "langgraph"

            # Verify trace was updated with output
            assert len(update_calls) == 1
            assert update_calls[0]["trace_id"] == "trace-123"
            assert update_calls[0]["output_data"] == original_invoke_result

            # Result should be preserved
            assert result == original_invoke_result

    def test_invoke_captures_errors(self, local_client):
        """Test that patched invoke captures and re-raises errors."""
        update_calls = []

        mock_client = Mock()
        mock_client.trace = Mock(return_value="trace-123")
        mock_client.update_trace = Mock(side_effect=lambda **kwargs: update_calls.append(kwargs))

        # Create mock compiled graph that raises
        mock_compiled = Mock()
        test_error = ValueError("graph execution failed")
        mock_compiled.invoke = Mock(side_effect=test_error)

        class MockStateGraph:
            def __init__(self):
                self.name = "failing_graph"

            def compile(self, *args, **kwargs):
                return mock_compiled

        langgraph_mocks = {
            "langgraph": MagicMock(),
            "langgraph.graph": MagicMock(StateGraph=MockStateGraph),
        }

        if "meerkat.auto.langgraph" in sys.modules:
            del sys.modules["meerkat.auto.langgraph"]

        with patch.dict(sys.modules, langgraph_mocks):
            from meerkat.auto import langgraph

            langgraph.setup(mock_client)

            graph = MockStateGraph()
            compiled = graph.compile()

            # Invoke should raise the error
            with pytest.raises(ValueError, match="graph execution failed"):
                compiled.invoke({"state": "initial"})

            # Error should be captured in trace
            assert len(update_calls) == 1
            assert update_calls[0]["trace_id"] == "trace-123"
            assert "graph execution failed" in update_calls[0]["error"]

    def test_stream_creates_and_updates_trace(self, local_client):
        """Test that patched stream creates and updates trace."""
        trace_calls = []
        update_calls = []

        mock_client = Mock()
        mock_client.trace = Mock(
            side_effect=lambda **kwargs: trace_calls.append(kwargs) or "trace-456"
        )
        mock_client.update_trace = Mock(side_effect=lambda **kwargs: update_calls.append(kwargs))

        # Create mock compiled graph with stream
        def mock_stream_generator(input_data):
            yield {"chunk": 1}
            yield {"chunk": 2}
            yield {"chunk": 3, "final": True}

        mock_compiled = Mock()
        mock_compiled.stream = Mock(
            side_effect=lambda input_data, *args, **kwargs: mock_stream_generator(input_data)
        )
        mock_compiled.invoke = Mock()

        class MockStateGraph:
            def __init__(self):
                self.name = "streaming_graph"

            def compile(self, *args, **kwargs):
                return mock_compiled

        langgraph_mocks = {
            "langgraph": MagicMock(),
            "langgraph.graph": MagicMock(StateGraph=MockStateGraph),
        }

        if "meerkat.auto.langgraph" in sys.modules:
            del sys.modules["meerkat.auto.langgraph"]

        with patch.dict(sys.modules, langgraph_mocks):
            from meerkat.auto import langgraph

            langgraph.setup(mock_client)

            graph = MockStateGraph()
            compiled = graph.compile()
            input_data = {"state": "streaming"}

            # Consume stream
            chunks = list(compiled.stream(input_data))

            # Verify trace was created
            assert len(trace_calls) == 1
            assert trace_calls[0]["name"] == "langgraph.streaming_graph.stream"

            # Verify all chunks were yielded
            assert len(chunks) == 3
            assert chunks[0] == {"chunk": 1}
            assert chunks[-1] == {"chunk": 3, "final": True}

            # Verify trace was updated with final output
            assert len(update_calls) == 1
            assert update_calls[0]["output_data"] == {"chunk": 3, "final": True}

    def test_stream_captures_errors(self, local_client):
        """Test that patched stream captures errors during streaming."""
        update_calls = []

        mock_client = Mock()
        mock_client.trace = Mock(return_value="trace-789")
        mock_client.update_trace = Mock(side_effect=lambda **kwargs: update_calls.append(kwargs))

        # Create stream that raises error
        def mock_stream_generator(input_data):
            yield {"chunk": 1}
            raise RuntimeError("stream error")

        mock_compiled = Mock()
        mock_compiled.stream = Mock(
            side_effect=lambda input_data, *args, **kwargs: mock_stream_generator(input_data)
        )
        mock_compiled.invoke = Mock()

        class MockStateGraph:
            def __init__(self):
                self.name = "error_stream_graph"

            def compile(self, *args, **kwargs):
                return mock_compiled

        langgraph_mocks = {
            "langgraph": MagicMock(),
            "langgraph.graph": MagicMock(StateGraph=MockStateGraph),
        }

        if "meerkat.auto.langgraph" in sys.modules:
            del sys.modules["meerkat.auto.langgraph"]

        with patch.dict(sys.modules, langgraph_mocks):
            from meerkat.auto import langgraph

            langgraph.setup(mock_client)

            graph = MockStateGraph()
            compiled = graph.compile()

            # Stream should raise error
            with pytest.raises(RuntimeError, match="stream error"):
                list(compiled.stream({"state": "error"}))

            # Error should be captured
            assert len(update_calls) == 1
            assert "stream error" in update_calls[0]["error"]


class TestMessageGraphPatching:
    """Tests for MessageGraph.compile monkey patching."""

    def test_message_graph_patching(self, local_client):
        """Test that MessageGraph is also patched if available."""
        trace_calls = []

        mock_client = Mock()
        mock_client.trace = Mock(
            side_effect=lambda **kwargs: trace_calls.append(kwargs) or "trace-msg"
        )
        mock_client.update_trace = Mock()

        # Create mock MessageGraph
        mock_compiled = Mock()
        mock_compiled.invoke = Mock(return_value=["message1", "message2"])

        class MockMessageGraph:
            def __init__(self):
                self.name = "message_graph"

            def compile(self, *args, **kwargs):
                return mock_compiled

        langgraph_mocks = {
            "langgraph": MagicMock(),
            "langgraph.graph": MagicMock(
                StateGraph=type("StateGraph", (), {"compile": Mock()}),
                MessageGraph=MockMessageGraph,
            ),
        }

        if "meerkat.auto.langgraph" in sys.modules:
            del sys.modules["meerkat.auto.langgraph"]

        with patch.dict(sys.modules, langgraph_mocks):
            from meerkat.auto import langgraph

            langgraph.setup(mock_client)

            # Create and use MessageGraph
            graph = MockMessageGraph()
            compiled = graph.compile()
            result = compiled.invoke(["input_message"])

            # Verify trace was created
            assert len(trace_calls) == 1
            assert trace_calls[0]["name"] == "langgraph.message_graph"
            assert trace_calls[0]["metadata"]["type"] == "message_graph"

    def test_message_graph_optional(self, local_client):
        """Test that setup works even if MessageGraph not available."""
        # StateGraph exists but MessageGraph doesn't
        langgraph_mocks = {
            "langgraph": MagicMock(),
            "langgraph.graph": MagicMock(
                StateGraph=type("StateGraph", (), {"compile": Mock()}),
                spec=["StateGraph"],  # MessageGraph not in spec
            ),
        }

        if "meerkat.auto.langgraph" in sys.modules:
            del sys.modules["meerkat.auto.langgraph"]

        with patch.dict(sys.modules, langgraph_mocks):
            # Remove MessageGraph attribute to simulate it not existing
            delattr(langgraph_mocks["langgraph.graph"], "MessageGraph")

            from meerkat.auto import langgraph

            # Should not raise even though MessageGraph is missing
            langgraph.setup(local_client)
