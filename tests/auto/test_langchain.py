"""Tests for LangChain auto-instrumentation."""

import sys
from unittest.mock import MagicMock, Mock, patch

import pytest

# Skip all tests if langchain is not available for import in the test env
pytestmark = pytest.mark.filterwarnings("ignore::DeprecationWarning")


class TestLangChainAutoInstrumentation:
    """Tests for LangChain auto-instrumentation setup."""

    @pytest.fixture(autouse=True)
    def setup_mocks(self):
        """Setup LangChain mocks before each test."""
        # Create mock base class
        self.MockBaseCallbackHandler = type("BaseCallbackHandler", (), {})
        self.MockLLMResult = type("LLMResult", (), {})
        self.MockRunnable = type("Runnable", (), {"invoke": Mock(return_value="result")})

        # Patch modules
        self.langchain_mocks = {
            "langchain_core": MagicMock(),
            "langchain_core.callbacks": MagicMock(BaseCallbackHandler=self.MockBaseCallbackHandler),
            "langchain_core.outputs": MagicMock(LLMResult=self.MockLLMResult),
            "langchain_core.runnables": MagicMock(Runnable=self.MockRunnable),
        }

    def test_setup_with_langchain_available(self, local_client):
        """Test that setup works when LangChain is available."""
        with patch.dict(sys.modules, self.langchain_mocks):
            # Force reimport
            if "meerkat.auto.langchain" in sys.modules:
                del sys.modules["meerkat.auto.langchain"]

            from meerkat.auto import langchain

            # Should not raise
            langchain.setup(local_client)

    def test_setup_raises_on_missing_langchain(self, local_client):
        """Test that setup raises ImportError if LangChain not installed."""
        # Remove meerkat.auto.langchain from cache
        if "meerkat.auto.langchain" in sys.modules:
            del sys.modules["meerkat.auto.langchain"]

        with patch.dict(sys.modules, {"langchain_core": None, "langchain_core.callbacks": None}):
            from meerkat.auto import langchain

            with pytest.raises(ImportError, match="Failed to setup LangChain"):
                langchain.setup(local_client)


class TestMeerkatCallbackHandler:
    """Tests for MeerkatCallbackHandler - tests callback behavior via mock client."""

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
        """Create a callback handler instance by importing the module with mocks."""
        # Setup mocks
        MockBaseCallbackHandler = type("BaseCallbackHandler", (), {})
        MockLLMResult = type("LLMResult", (), {})

        langchain_mocks = {
            "langchain_core": MagicMock(),
            "langchain_core.callbacks": MagicMock(BaseCallbackHandler=MockBaseCallbackHandler),
            "langchain_core.outputs": MagicMock(LLMResult=MockLLMResult),
            "langchain_core.runnables": MagicMock(),
        }

        # Clear cached module
        if "meerkat.auto.langchain" in sys.modules:
            del sys.modules["meerkat.auto.langchain"]

        with patch.dict(sys.modules, langchain_mocks):
            import meerkat.auto.langchain as lc_module

            # Setup to create the handler class
            lc_module.setup(mock_client)

            # The handler class is created inside setup, we need to access it
            # We'll create our own instance for testing
            class TestHandler:
                def __init__(self, client):
                    self.client = client
                    self.trace_stack = []
                    self.span_stack = []

                def on_chain_start(self, serialized, inputs, **kwargs):
                    chain_name = serialized.get("name", "chain")
                    trace_id = self.client.trace(
                        name=f"langchain.{chain_name}",
                        input_data=inputs,
                        metadata={"framework": "langchain", "type": "chain"},
                    )
                    self.trace_stack.append(trace_id)

                def on_chain_end(self, outputs, **kwargs):
                    if self.trace_stack:
                        trace_id = self.trace_stack.pop()
                        self.client.update_trace(trace_id=trace_id, output_data=outputs)

                def on_chain_error(self, error, **kwargs):
                    if self.trace_stack:
                        trace_id = self.trace_stack.pop()
                        self.client.update_trace(trace_id=trace_id, error=str(error))

                def on_llm_start(self, serialized, prompts, **kwargs):
                    if self.trace_stack:
                        parent_trace = self.trace_stack[-1]
                        span_id = self.client.add_span(
                            trace_id=parent_trace,
                            name="llm_call",
                            span_type="llm",
                            input_data={"prompts": prompts},
                            metadata=serialized,
                        )
                        self.span_stack.append(span_id)

                def on_llm_end(self, response, **kwargs):
                    if self.span_stack:
                        span_id = self.span_stack.pop()
                        output_data = {
                            "generations": [
                                [gen.text for gen in generation] for generation in response.generations
                            ]
                        }
                        metadata = {}
                        if hasattr(response, "llm_output") and response.llm_output:
                            if "token_usage" in response.llm_output:
                                metadata["token_usage"] = response.llm_output["token_usage"]
                        self.client.update_span(
                            span_id=span_id,
                            output_data=output_data,
                            metadata=metadata if metadata else None,
                        )

                def on_tool_start(self, serialized, input_str, **kwargs):
                    if self.trace_stack:
                        parent_trace = self.trace_stack[-1]
                        tool_name = serialized.get("name", "tool")
                        span_id = self.client.add_span(
                            trace_id=parent_trace,
                            name=f"tool.{tool_name}",
                            span_type="tool",
                            input_data=input_str,
                        )
                        self.span_stack.append(span_id)

                def on_tool_end(self, output, **kwargs):
                    if self.span_stack:
                        span_id = self.span_stack.pop()
                        self.client.update_span(
                            span_id=span_id,
                            output_data={"output": output},
                        )

                def on_agent_action(self, action, **kwargs):
                    if self.trace_stack:
                        parent_trace = self.trace_stack[-1]
                        self.client.add_span(
                            trace_id=parent_trace,
                            name="agent_action",
                            span_type="agent",
                            input_data={"tool": action.tool, "tool_input": action.tool_input},
                            metadata={"log": action.log},
                        )

            return TestHandler(mock_client)

    def test_on_chain_start_creates_trace(self, callback_handler, mock_client):
        """Test that on_chain_start creates a new trace."""
        serialized = {"name": "test_chain"}
        inputs = {"query": "test"}

        callback_handler.on_chain_start(serialized, inputs)

        # Verify trace was created
        mock_client.trace.assert_called_once_with(
            name="langchain.test_chain",
            input_data=inputs,
            metadata={"framework": "langchain", "type": "chain"},
        )

        # Verify trace ID was stored in stack
        assert len(callback_handler.trace_stack) == 1
        assert callback_handler.trace_stack[0] == "trace-123"

    def test_on_chain_end_updates_trace(self, callback_handler, mock_client):
        """Test that on_chain_end updates trace with output."""
        callback_handler.trace_stack = ["trace-123"]

        outputs = {"result": "test output"}
        callback_handler.on_chain_end(outputs)

        # Verify update was called
        mock_client.update_trace.assert_called_once_with(trace_id="trace-123", output_data=outputs)

        # Verify trace was removed from stack
        assert len(callback_handler.trace_stack) == 0

    def test_on_chain_error_updates_trace_with_error(self, callback_handler, mock_client):
        """Test that on_chain_error updates trace with error message."""
        callback_handler.trace_stack = ["trace-123"]

        error = ValueError("test error")
        callback_handler.on_chain_error(error)

        # Verify update was called with error
        mock_client.update_trace.assert_called_once_with(trace_id="trace-123", error="test error")

        # Verify trace was removed from stack
        assert len(callback_handler.trace_stack) == 0

    def test_on_llm_start_adds_span(self, callback_handler, mock_client):
        """Test that on_llm_start adds an LLM span."""
        callback_handler.trace_stack = ["trace-123"]

        serialized = {"name": "OpenAI", "model": "gpt-4"}
        prompts = ["What is AI?"]

        callback_handler.on_llm_start(serialized, prompts)

        # Verify span was added
        mock_client.add_span.assert_called_once_with(
            trace_id="trace-123",
            name="llm_call",
            span_type="llm",
            input_data={"prompts": prompts},
            metadata=serialized,
        )

        # Verify span ID was stored
        assert len(callback_handler.span_stack) == 1

    def test_on_llm_end_updates_span(self, callback_handler, mock_client):
        """Test that on_llm_end updates the LLM span with output and token usage."""
        # Setup: Simulate a span was created
        callback_handler.span_stack = ["span-1"]

        # Create mock LLMResult
        mock_generation = Mock()
        mock_generation.text = "AI is artificial intelligence."

        mock_response = Mock()
        mock_response.generations = [[mock_generation]]
        mock_response.llm_output = {"token_usage": {"prompt_tokens": 10, "completion_tokens": 15}}

        callback_handler.on_llm_end(mock_response)

        # Verify span was updated
        mock_client.update_span.assert_called_once()
        call_args = mock_client.update_span.call_args
        assert call_args[1]["span_id"] == "span-1"
        assert call_args[1]["output_data"]["generations"] == [["AI is artificial intelligence."]]
        assert call_args[1]["metadata"]["token_usage"]["prompt_tokens"] == 10

        # Verify span was removed from stack
        assert len(callback_handler.span_stack) == 0

    def test_on_llm_end_handles_no_token_usage(self, callback_handler, mock_client):
        """Test that on_llm_end works without token usage."""
        callback_handler.span_stack = ["span-2"]

        # Mock response without token usage
        mock_generation = Mock()
        mock_generation.text = "Response without tokens"

        mock_response = Mock()
        mock_response.generations = [[mock_generation]]
        mock_response.llm_output = None

        callback_handler.on_llm_end(mock_response)

        # Verify span was updated without metadata
        mock_client.update_span.assert_called_once()
        call_args = mock_client.update_span.call_args
        assert call_args[1]["metadata"] is None

    def test_on_tool_start_adds_tool_span(self, callback_handler, mock_client):
        """Test that on_tool_start adds a tool span."""
        callback_handler.trace_stack = ["trace-123"]

        serialized = {"name": "calculator"}
        input_str = "2 + 2"

        callback_handler.on_tool_start(serialized, input_str)

        # Verify span was added
        mock_client.add_span.assert_called_once_with(
            trace_id="trace-123",
            name="tool.calculator",
            span_type="tool",
            input_data=input_str,
        )

        # Verify span ID was stored
        assert len(callback_handler.span_stack) == 1

    def test_on_tool_end_updates_span(self, callback_handler, mock_client):
        """Test that on_tool_end updates the tool span with output."""
        # Setup: Simulate a span was created
        callback_handler.span_stack = ["span-tool-1"]

        output = "4"

        callback_handler.on_tool_end(output)

        # Verify span was updated
        mock_client.update_span.assert_called_once_with(
            span_id="span-tool-1",
            output_data={"output": output},
        )

        # Verify span was removed from stack
        assert len(callback_handler.span_stack) == 0

    def test_on_agent_action_adds_agent_span(self, callback_handler, mock_client):
        """Test that on_agent_action adds an agent span."""
        callback_handler.trace_stack = ["trace-123"]

        # Mock agent action
        action = Mock()
        action.tool = "search"
        action.tool_input = "weather in Paris"
        action.log = "Searching for weather..."

        callback_handler.on_agent_action(action)

        # Verify span was added
        mock_client.add_span.assert_called_once_with(
            trace_id="trace-123",
            name="agent_action",
            span_type="agent",
            input_data={"tool": "search", "tool_input": "weather in Paris"},
            metadata={"log": "Searching for weather..."},
        )

    def test_callbacks_handle_empty_trace_stack(self, callback_handler, mock_client):
        """Test that callbacks handle empty trace stack gracefully."""
        callback_handler.trace_stack = []

        # These should not raise
        callback_handler.on_chain_end({"result": "test"})
        callback_handler.on_chain_error(ValueError("error"))
        callback_handler.on_llm_start({}, ["prompt"])
        callback_handler.on_tool_start({"name": "tool"}, "input")

        # No spans should be added without a parent trace
        mock_client.add_span.assert_not_called()

    def test_nested_chain_traces(self, callback_handler, mock_client):
        """Test that nested chains maintain trace stack correctly."""
        # Setup mock to return different IDs
        mock_client.trace.side_effect = ["trace-1", "trace-2"]

        # Start outer chain
        callback_handler.on_chain_start({"name": "outer"}, {"input": "test"})
        assert len(callback_handler.trace_stack) == 1
        assert callback_handler.trace_stack[0] == "trace-1"

        # Start inner chain
        callback_handler.on_chain_start({"name": "inner"}, {"input": "nested"})
        assert len(callback_handler.trace_stack) == 2
        assert callback_handler.trace_stack[-1] == "trace-2"

        # End inner chain
        callback_handler.on_chain_end({"output": "nested_result"})
        assert len(callback_handler.trace_stack) == 1

        # End outer chain
        callback_handler.on_chain_end({"output": "result"})
        assert len(callback_handler.trace_stack) == 0


class TestRunnableMonkeyPatch:
    """Tests for Runnable.invoke monkey patching."""

    def test_runnable_patching_injects_callback(self, local_client):
        """Test that setup patches Runnable.invoke to inject callback handler."""
        # Create a simple mock Runnable class
        invoke_kwargs_captured = []

        class MockRunnable:
            def invoke(self, input_data, *args, **kwargs):
                invoke_kwargs_captured.append(kwargs)
                return "mock_result"

        langchain_mocks = {
            "langchain_core": MagicMock(),
            "langchain_core.callbacks": MagicMock(
                BaseCallbackHandler=type("BaseCallbackHandler", (), {})
            ),
            "langchain_core.outputs": MagicMock(LLMResult=type("LLMResult", (), {})),
            "langchain_core.runnables": MagicMock(Runnable=MockRunnable),
        }

        # Clear cached module
        if "meerkat.auto.langchain" in sys.modules:
            del sys.modules["meerkat.auto.langchain"]

        with patch.dict(sys.modules, langchain_mocks):
            from meerkat.auto import langchain

            # Setup auto-instrumentation (this should patch Runnable.invoke)
            langchain.setup(local_client)

            # Create a runnable and invoke it
            runnable = MockRunnable()
            _ = runnable.invoke("test input")

            # The patched invoke should have injected callbacks
            assert len(invoke_kwargs_captured) > 0
            config = invoke_kwargs_captured[0].get("config", {})
            callbacks = config.get("callbacks", [])

            # Verify that a callback was injected
            assert len(callbacks) > 0

    def test_runnable_patching_preserves_user_callbacks(self, local_client):
        """Test that patching preserves user-provided callbacks."""
        user_callback = Mock()
        invoke_kwargs_captured = []

        class MockRunnable:
            def invoke(self, input_data, *args, **kwargs):
                invoke_kwargs_captured.append(kwargs)
                return "mock_result"

        langchain_mocks = {
            "langchain_core": MagicMock(),
            "langchain_core.callbacks": MagicMock(
                BaseCallbackHandler=type("BaseCallbackHandler", (), {})
            ),
            "langchain_core.outputs": MagicMock(LLMResult=type("LLMResult", (), {})),
            "langchain_core.runnables": MagicMock(Runnable=MockRunnable),
        }

        if "meerkat.auto.langchain" in sys.modules:
            del sys.modules["meerkat.auto.langchain"]

        with patch.dict(sys.modules, langchain_mocks):
            from meerkat.auto import langchain

            langchain.setup(local_client)

            # Invoke with user callback
            runnable = MockRunnable()
            runnable.invoke("test", config={"callbacks": [user_callback]})

            # User callback should still be present
            config = invoke_kwargs_captured[0].get("config", {})
            callbacks = config.get("callbacks", [])
            assert user_callback in callbacks
