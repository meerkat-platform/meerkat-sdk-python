"""Tests for Anthropic auto-instrumentation."""

import sys
from unittest.mock import MagicMock, Mock, patch

import pytest

pytestmark = pytest.mark.filterwarnings("ignore::DeprecationWarning")


class TestAnthropicAutoInstrumentation:
    """Tests for Anthropic auto-instrumentation setup."""

    def test_setup_with_anthropic_available(self, local_client):
        """Test that setup works when Anthropic is available."""
        # Anthropic is already installed, so this should work
        from meerkat.auto import anthropic

        # Should not raise
        assert anthropic.setup is not None

    def test_setup_raises_on_missing_anthropic(self, local_client):
        """Test that setup raises ImportError if Anthropic not installed."""
        # Clear cache
        if "meerkat.auto.anthropic" in sys.modules:
            del sys.modules["meerkat.auto.anthropic"]

        with patch.dict(sys.modules, {"anthropic": None}):
            from meerkat.auto import anthropic

            with pytest.raises(ImportError, match="Failed to setup Anthropic"):
                anthropic.setup(local_client)


class TestAnthropicMessagesSync:
    """Tests for Anthropic messages.create (sync) patching."""

    def test_messages_create_trace(self):
        """Test that messages.create creates and updates trace."""
        trace_calls = []
        update_calls = []

        mock_client = Mock()
        mock_client.trace = Mock(
            side_effect=lambda **kwargs: trace_calls.append(kwargs) or "trace-123"
        )
        mock_client.update_trace = Mock(side_effect=lambda **kwargs: update_calls.append(kwargs))

        # Mock text content block
        mock_content_block = Mock()
        mock_content_block.text = "Hello! How can I help you?"

        # Mock usage
        mock_usage = Mock()
        mock_usage.input_tokens = 15
        mock_usage.output_tokens = 25

        # Mock response
        mock_response = Mock()
        mock_response.content = [mock_content_block]
        mock_response.stop_reason = "end_turn"
        mock_response.role = "assistant"
        mock_response.usage = mock_usage

        # Create a proper mock that will be patched
        original_create = Mock(return_value=mock_response)

        # Mock the Anthropic class with messages attribute
        class MockAnthropic:
            class messages:
                create = original_create

        mock_anthropic_module = MagicMock()
        mock_anthropic_module.Anthropic = MockAnthropic

        with patch.dict(sys.modules, {"anthropic": mock_anthropic_module}):
            if "meerkat.auto.anthropic" in sys.modules:
                del sys.modules["meerkat.auto.anthropic"]

            from meerkat.auto import anthropic

            anthropic.setup(mock_client)

            # Now the patched method is on the class
            # Call it directly
            result = MockAnthropic.messages.create(
                None,  # self parameter
                model="claude-3-sonnet-20240229",
                max_tokens=1024,
                messages=[{"role": "user", "content": "Hello"}],
                system="You are a helpful assistant",
            )

            # Verify trace was created
            assert len(trace_calls) == 1
            assert trace_calls[0]["name"] == "anthropic.messages.claude-3-sonnet-20240229"
            assert trace_calls[0]["input_data"]["model"] == "claude-3-sonnet-20240229"
            assert trace_calls[0]["input_data"]["system"] == "You are a helpful assistant"
            assert trace_calls[0]["metadata"]["framework"] == "anthropic"

            # Verify trace was updated
            assert len(update_calls) == 1
            assert update_calls[0]["trace_id"] == "trace-123"
            assert update_calls[0]["output_data"]["role"] == "assistant"
            assert update_calls[0]["output_data"]["stop_reason"] == "end_turn"
            assert "Hello! How can I help you?" in str(update_calls[0]["output_data"]["content"])

            # Verify tokens
            assert update_calls[0]["metadata"]["tokens"]["input"] == 15
            assert update_calls[0]["metadata"]["tokens"]["output"] == 25

            # Verify response is returned
            assert result == mock_response

    def test_messages_captures_tool_use(self):
        """Test that messages.create captures tool use content."""
        update_calls = []

        mock_client = Mock()
        mock_client.trace = Mock(return_value="trace-tool")
        mock_client.update_trace = Mock(side_effect=lambda **kwargs: update_calls.append(kwargs))

        # Mock tool use block - use spec to control hasattr
        mock_tool_block = Mock(spec=["model_dump"])
        mock_tool_block.model_dump = Mock(
            return_value={
                "type": "tool_use",
                "id": "tool_123",
                "name": "get_weather",
                "input": {"location": "Paris"},
            }
        )

        mock_response = Mock()
        mock_response.content = [mock_tool_block]
        mock_response.stop_reason = "tool_use"
        mock_response.role = "assistant"
        mock_response.usage = Mock(input_tokens=20, output_tokens=30)

        original_create = Mock(return_value=mock_response)

        class MockAnthropic:
            class messages:
                create = original_create

        mock_anthropic_module = MagicMock()
        mock_anthropic_module.Anthropic = MockAnthropic

        with patch.dict(sys.modules, {"anthropic": mock_anthropic_module}):
            if "meerkat.auto.anthropic" in sys.modules:
                del sys.modules["meerkat.auto.anthropic"]

            from meerkat.auto import anthropic

            anthropic.setup(mock_client)

            MockAnthropic.messages.create(
                None, model="claude-3-opus-20240229", max_tokens=1024, messages=[]
            )

            # Verify tool use was captured
            assert len(update_calls) == 1
            content = update_calls[0]["output_data"]["content"]
            assert "tool_use" in str(content)

    def test_messages_captures_error(self):
        """Test that messages.create captures errors."""
        update_calls = []

        mock_client = Mock()
        mock_client.trace = Mock(return_value="trace-error")
        mock_client.update_trace = Mock(side_effect=lambda **kwargs: update_calls.append(kwargs))

        test_error = ValueError("API error")
        original_create = Mock(side_effect=test_error)

        class MockAnthropic:
            class messages:
                create = original_create

        mock_anthropic_module = MagicMock()
        mock_anthropic_module.Anthropic = MockAnthropic

        with patch.dict(sys.modules, {"anthropic": mock_anthropic_module}):
            if "meerkat.auto.anthropic" in sys.modules:
                del sys.modules["meerkat.auto.anthropic"]

            from meerkat.auto import anthropic

            anthropic.setup(mock_client)

            with pytest.raises(ValueError, match="API error"):
                MockAnthropic.messages.create(
                    None, model="claude-3-haiku-20240307", max_tokens=100, messages=[]
                )

            # Error should be captured
            assert len(update_calls) == 1
            assert "API error" in update_calls[0]["error"]

    def test_messages_handles_no_usage(self):
        """Test that messages handles responses without usage data."""
        update_calls = []

        mock_client = Mock()
        mock_client.trace = Mock(return_value="trace-no-usage")
        mock_client.update_trace = Mock(side_effect=lambda **kwargs: update_calls.append(kwargs))

        # Use spec to control which attributes exist - no usage attribute
        mock_response = Mock(spec=["content", "stop_reason", "role"])
        mock_response.content = []
        mock_response.stop_reason = "max_tokens"
        mock_response.role = "assistant"

        original_create = Mock(return_value=mock_response)

        class MockAnthropic:
            class messages:
                create = original_create

        mock_anthropic_module = MagicMock()
        mock_anthropic_module.Anthropic = MockAnthropic

        with patch.dict(sys.modules, {"anthropic": mock_anthropic_module}):
            if "meerkat.auto.anthropic" in sys.modules:
                del sys.modules["meerkat.auto.anthropic"]

            from meerkat.auto import anthropic

            anthropic.setup(mock_client)

            MockAnthropic.messages.create(
                None, model="claude-3-sonnet", max_tokens=1024, messages=[]
            )

            # Should still update without tokens
            assert len(update_calls) == 1
            assert "tokens" not in update_calls[0].get("metadata", {})


class TestAnthropicMessagesAsync:
    """Tests for Anthropic AsyncAnthropic.messages.create patching."""

    @pytest.mark.asyncio
    async def test_async_messages_create_trace(self):
        """Test that async messages.create creates and updates trace."""
        trace_calls = []
        update_calls = []

        mock_client = Mock()
        mock_client.trace = Mock(
            side_effect=lambda **kwargs: trace_calls.append(kwargs) or "trace-async"
        )
        mock_client.update_trace = Mock(side_effect=lambda **kwargs: update_calls.append(kwargs))

        # Mock response
        mock_content_block = Mock()
        mock_content_block.text = "Async response"

        mock_response = Mock()
        mock_response.content = [mock_content_block]
        mock_response.stop_reason = "end_turn"
        mock_response.usage = Mock(input_tokens=10, output_tokens=20)

        # Original async method
        async def original_async_create(*args, **kwargs):
            return mock_response

        # Mock classes
        class MockAnthropic:
            class messages:
                create = Mock()

        class MockAsyncAnthropic:
            class messages:
                create = original_async_create

        mock_anthropic_module = MagicMock()
        mock_anthropic_module.Anthropic = MockAnthropic
        mock_anthropic_module.AsyncAnthropic = MockAsyncAnthropic

        with patch.dict(sys.modules, {"anthropic": mock_anthropic_module}):
            if "meerkat.auto.anthropic" in sys.modules:
                del sys.modules["meerkat.auto.anthropic"]

            from meerkat.auto import anthropic

            anthropic.setup(mock_client)

            # Call async method
            result = await MockAsyncAnthropic.messages.create(
                None,
                model="claude-3-haiku-20240307",
                max_tokens=512,
                messages=[{"role": "user", "content": "Test"}],
            )

            # Verify trace was created
            assert len(trace_calls) == 1
            assert trace_calls[0]["name"] == "anthropic.messages.claude-3-haiku-20240307"

            # Verify trace was updated
            assert len(update_calls) == 1
            assert "Async response" in str(update_calls[0]["output_data"]["content"])

            assert result == mock_response

    @pytest.mark.asyncio
    async def test_async_messages_captures_error(self):
        """Test that async messages.create captures errors."""
        update_calls = []

        mock_client = Mock()
        mock_client.trace = Mock(return_value="trace-async-error")
        mock_client.update_trace = Mock(side_effect=lambda **kwargs: update_calls.append(kwargs))

        async def original_async_error(*args, **kwargs):
            raise RuntimeError("Async API error")

        class MockAnthropic:
            class messages:
                create = Mock()

        class MockAsyncAnthropic:
            class messages:
                create = original_async_error

        mock_anthropic_module = MagicMock()
        mock_anthropic_module.Anthropic = MockAnthropic
        mock_anthropic_module.AsyncAnthropic = MockAsyncAnthropic

        with patch.dict(sys.modules, {"anthropic": mock_anthropic_module}):
            if "meerkat.auto.anthropic" in sys.modules:
                del sys.modules["meerkat.auto.anthropic"]

            from meerkat.auto import anthropic

            anthropic.setup(mock_client)

            with pytest.raises(RuntimeError, match="Async API error"):
                await MockAsyncAnthropic.messages.create(
                    None, model="claude-3-opus", max_tokens=100, messages=[]
                )

            # Error should be captured
            assert len(update_calls) == 1
            assert "Async API error" in update_calls[0]["error"]


class TestAnthropicCostCalculation:
    """Tests for cost calculation function."""

    def test_calculate_opus_cost(self):
        """Test cost calculation for Claude 3 Opus."""
        from meerkat.auto.anthropic import _calculate_anthropic_cost

        mock_usage = Mock()
        mock_usage.input_tokens = 1_000_000
        mock_usage.output_tokens = 500_000

        # Opus: $15 per 1M input, $75 per 1M output
        cost = _calculate_anthropic_cost("claude-3-opus-20240229", mock_usage)
        expected = (1_000_000 / 1_000_000) * 15.0 + (500_000 / 1_000_000) * 75.0
        assert abs(cost - expected) < 0.0001

    def test_calculate_sonnet_cost(self):
        """Test cost calculation for Claude 3 Sonnet."""
        from meerkat.auto.anthropic import _calculate_anthropic_cost

        mock_usage = Mock()
        mock_usage.input_tokens = 2_000_000
        mock_usage.output_tokens = 1_000_000

        # Sonnet: $3 per 1M input, $15 per 1M output
        cost = _calculate_anthropic_cost("claude-3-sonnet-20240229", mock_usage)
        expected = (2_000_000 / 1_000_000) * 3.0 + (1_000_000 / 1_000_000) * 15.0
        assert abs(cost - expected) < 0.0001

    def test_calculate_haiku_cost(self):
        """Test cost calculation for Claude 3 Haiku."""
        from meerkat.auto.anthropic import _calculate_anthropic_cost

        mock_usage = Mock()
        mock_usage.input_tokens = 5_000_000
        mock_usage.output_tokens = 2_000_000

        # Haiku: $0.25 per 1M input, $1.25 per 1M output
        cost = _calculate_anthropic_cost("claude-3-haiku-20240307", mock_usage)
        expected = (5_000_000 / 1_000_000) * 0.25 + (2_000_000 / 1_000_000) * 1.25
        assert abs(cost - expected) < 0.0001

    def test_calculate_unknown_model_cost(self):
        """Test cost calculation for unknown model returns 0."""
        from meerkat.auto.anthropic import _calculate_anthropic_cost

        mock_usage = Mock()
        mock_usage.input_tokens = 1_000_000
        mock_usage.output_tokens = 500_000

        cost = _calculate_anthropic_cost("unknown-model-xyz", mock_usage)
        assert cost == 0.0


class TestAnthropicAttributeError:
    """Test handling of different SDK versions with AttributeError."""

    def test_handles_missing_async_anthropic(self, local_client):
        """Test that setup handles SDK without AsyncAnthropic."""
        mock_anthropic_class = MagicMock()
        mock_anthropic_class.messages = Mock()

        mock_anthropic_module = MagicMock()
        mock_anthropic_module.Anthropic = mock_anthropic_class
        # No AsyncAnthropic attribute

        with patch.dict(sys.modules, {"anthropic": mock_anthropic_module}):
            if "meerkat.auto.anthropic" in sys.modules:
                del sys.modules["meerkat.auto.anthropic"]

            from meerkat.auto import anthropic

            # Should not raise, just skip async patching
            anthropic.setup(local_client)
