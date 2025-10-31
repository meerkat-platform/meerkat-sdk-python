"""Tests for OpenAI auto-instrumentation."""

import sys
from unittest.mock import MagicMock, Mock, patch

import pytest

pytestmark = pytest.mark.filterwarnings("ignore::DeprecationWarning")


class TestOpenAIAutoInstrumentation:
    """Tests for OpenAI auto-instrumentation setup."""

    def test_setup_with_openai_available(self, local_client):
        """Test that setup works when OpenAI is available."""
        # OpenAI is already installed, so this should work
        from meerkat.auto import openai

        # Should not raise (setup already called in fixture)
        # Just verify the module can be imported
        assert openai.setup is not None

    def test_setup_raises_on_missing_openai(self, local_client):
        """Test that setup raises ImportError if OpenAI not installed."""
        # Clear cache
        if "meerkat.auto.openai" in sys.modules:
            del sys.modules["meerkat.auto.openai"]

        with patch.dict(sys.modules, {"openai": None}):
            from meerkat.auto import openai

            with pytest.raises(ImportError, match="Failed to setup OpenAI"):
                openai.setup(local_client)


class TestOpenAIChatCompletions:
    """Tests for OpenAI chat.completions.create patching."""

    def test_chat_completion_creates_trace(self):
        """Test that chat completion creates and updates trace."""
        trace_calls = []
        update_calls = []

        mock_client = Mock()
        mock_client.trace = Mock(
            side_effect=lambda **kwargs: trace_calls.append(kwargs) or "trace-123"
        )
        mock_client.update_trace = Mock(side_effect=lambda **kwargs: update_calls.append(kwargs))

        # Create mock response
        mock_message = Mock()
        mock_message.model_dump = Mock(return_value={"role": "assistant", "content": "Hello!"})
        mock_choice = Mock()
        mock_choice.message = mock_message
        mock_choice.finish_reason = "stop"

        mock_usage = Mock()
        mock_usage.prompt_tokens = 10
        mock_usage.completion_tokens = 20
        mock_usage.total_tokens = 30

        mock_response = Mock()
        mock_response.choices = [mock_choice]
        mock_response.usage = mock_usage

        # Mock openai module
        mock_openai = MagicMock()
        original_create = Mock(return_value=mock_response)
        mock_openai.chat.completions.create = original_create

        with patch.dict(sys.modules, {"openai": mock_openai}):
            # Clear cache
            if "meerkat.auto.openai" in sys.modules:
                del sys.modules["meerkat.auto.openai"]

            from meerkat.auto import openai

            openai.setup(mock_client)

            # Call the patched method
            result = mock_openai.chat.completions.create(
                model="gpt-4",
                messages=[{"role": "user", "content": "Hello"}],
            )

            # Verify trace was created
            assert len(trace_calls) == 1
            assert trace_calls[0]["name"] == "openai.chat.gpt-4"
            assert trace_calls[0]["input_data"]["model"] == "gpt-4"
            assert trace_calls[0]["metadata"]["framework"] == "openai"

            # Verify trace was updated with output
            assert len(update_calls) == 1
            assert update_calls[0]["trace_id"] == "trace-123"
            assert update_calls[0]["output_data"]["finish_reason"] == "stop"
            assert update_calls[0]["metadata"]["tokens"]["total"] == 30

            # Verify response is returned
            assert result == mock_response

    def test_chat_completion_captures_error(self):
        """Test that chat completion captures errors."""
        update_calls = []

        mock_client = Mock()
        mock_client.trace = Mock(return_value="trace-error")
        mock_client.update_trace = Mock(side_effect=lambda **kwargs: update_calls.append(kwargs))

        # Mock that raises error
        mock_openai = MagicMock()
        test_error = ValueError("API error")
        mock_openai.chat.completions.create = Mock(side_effect=test_error)

        with patch.dict(sys.modules, {"openai": mock_openai}):
            if "meerkat.auto.openai" in sys.modules:
                del sys.modules["meerkat.auto.openai"]

            from meerkat.auto import openai

            openai.setup(mock_client)

            # Should raise the error
            with pytest.raises(ValueError, match="API error"):
                mock_openai.chat.completions.create(model="gpt-4", messages=[])

            # Error should be captured
            assert len(update_calls) == 1
            assert "API error" in update_calls[0]["error"]

    def test_chat_completion_handles_no_usage(self):
        """Test that chat completion handles responses without usage data."""
        update_calls = []

        mock_client = Mock()
        mock_client.trace = Mock(return_value="trace-no-usage")
        mock_client.update_trace = Mock(side_effect=lambda **kwargs: update_calls.append(kwargs))

        # Response without usage
        mock_response = Mock()
        mock_response.choices = []
        mock_response.usage = None

        mock_openai = MagicMock()
        mock_openai.chat.completions.create = Mock(return_value=mock_response)

        with patch.dict(sys.modules, {"openai": mock_openai}):
            if "meerkat.auto.openai" in sys.modules:
                del sys.modules["meerkat.auto.openai"]

            from meerkat.auto import openai

            openai.setup(mock_client)
            mock_openai.chat.completions.create(model="gpt-4", messages=[])

            # Should still update trace without tokens
            assert len(update_calls) == 1
            assert "tokens" not in update_calls[0].get("metadata", {})


class TestOpenAICompletions:
    """Tests for OpenAI completions.create patching (legacy)."""

    def test_completion_creates_trace(self):
        """Test that legacy completion creates trace."""
        trace_calls = []

        mock_client = Mock()
        mock_client.trace = Mock(
            side_effect=lambda **kwargs: trace_calls.append(kwargs) or "trace-comp"
        )
        mock_client.update_trace = Mock()

        # Mock response
        mock_choice = Mock()
        mock_choice.text = "Completed text"
        mock_choice.finish_reason = "length"

        mock_response = Mock()
        mock_response.choices = [mock_choice]
        mock_response.usage = None

        mock_openai = MagicMock()
        mock_openai.completions.create = Mock(return_value=mock_response)

        with patch.dict(sys.modules, {"openai": mock_openai}):
            if "meerkat.auto.openai" in sys.modules:
                del sys.modules["meerkat.auto.openai"]

            from meerkat.auto import openai

            openai.setup(mock_client)
            mock_openai.completions.create(model="text-davinci-003", prompt="Test")

            # Verify trace was created
            assert len(trace_calls) == 1
            assert trace_calls[0]["name"] == "openai.completion.text-davinci-003"
            assert trace_calls[0]["metadata"]["type"] == "completion"


class TestOpenAIEmbeddings:
    """Tests for OpenAI embeddings.create patching."""

    def test_embeddings_creates_trace(self):
        """Test that embeddings creates trace."""
        trace_calls = []
        update_calls = []

        mock_client = Mock()
        mock_client.trace = Mock(
            side_effect=lambda **kwargs: trace_calls.append(kwargs) or "trace-emb"
        )
        mock_client.update_trace = Mock(side_effect=lambda **kwargs: update_calls.append(kwargs))

        # Mock embedding response
        mock_data = [Mock(embedding=[0.1, 0.2, 0.3]), Mock(embedding=[0.4, 0.5, 0.6])]

        mock_usage = Mock()
        mock_usage.total_tokens = 100

        mock_response = Mock()
        mock_response.data = mock_data
        mock_response.usage = mock_usage

        mock_openai = MagicMock()
        mock_openai.embeddings.create = Mock(return_value=mock_response)

        with patch.dict(sys.modules, {"openai": mock_openai}):
            if "meerkat.auto.openai" in sys.modules:
                del sys.modules["meerkat.auto.openai"]

            from meerkat.auto import openai

            openai.setup(mock_client)
            result = mock_openai.embeddings.create(
                model="text-embedding-ada-002",
                input="Test text",
            )

            # Verify trace
            assert len(trace_calls) == 1
            assert trace_calls[0]["name"] == "openai.embeddings.text-embedding-ada-002"
            assert trace_calls[0]["metadata"]["type"] == "embeddings"

            # Verify update with embedding count
            assert len(update_calls) == 1
            assert update_calls[0]["output_data"]["embedding_count"] == 2
            assert update_calls[0]["metadata"]["tokens"]["total"] == 100

            assert result == mock_response


class TestOpenAICostCalculation:
    """Tests for cost calculation function."""

    def test_calculate_gpt4_cost(self):
        """Test cost calculation for GPT-4."""
        from meerkat.auto.openai import _calculate_openai_cost

        mock_usage = Mock()
        mock_usage.prompt_tokens = 1000
        mock_usage.completion_tokens = 500

        # GPT-4: $0.03 per 1K prompt, $0.06 per 1K completion
        cost = _calculate_openai_cost("gpt-4", mock_usage)
        expected = (1000 / 1000) * 0.03 + (500 / 1000) * 0.06
        assert abs(cost - expected) < 0.0001

    def test_calculate_gpt35_cost(self):
        """Test cost calculation for GPT-3.5."""
        from meerkat.auto.openai import _calculate_openai_cost

        mock_usage = Mock()
        mock_usage.prompt_tokens = 2000
        mock_usage.completion_tokens = 1000

        # GPT-3.5: $0.0005 per 1K prompt, $0.0015 per 1K completion
        cost = _calculate_openai_cost("gpt-3.5-turbo", mock_usage)
        expected = (2000 / 1000) * 0.0005 + (1000 / 1000) * 0.0015
        assert abs(cost - expected) < 0.0001

    def test_calculate_unknown_model_cost(self):
        """Test cost calculation for unknown model returns 0."""
        from meerkat.auto.openai import _calculate_openai_cost

        mock_usage = Mock()
        mock_usage.prompt_tokens = 1000
        mock_usage.completion_tokens = 500

        cost = _calculate_openai_cost("unknown-model-xyz", mock_usage)
        assert cost == 0.0


class TestOpenAIAttributeError:
    """Test handling of different SDK versions with AttributeError."""

    def test_handles_missing_chat_completions(self, local_client):
        """Test that setup handles SDK without chat.completions."""
        mock_openai = MagicMock()
        # Remove chat.completions to simulate old SDK
        delattr(mock_openai, "chat")

        with patch.dict(sys.modules, {"openai": mock_openai}):
            if "meerkat.auto.openai" in sys.modules:
                del sys.modules["meerkat.auto.openai"]

            from meerkat.auto import openai

            # Should not raise, just skip patching
            openai.setup(local_client)
