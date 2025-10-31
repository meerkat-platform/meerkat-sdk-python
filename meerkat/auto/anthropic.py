"""
Auto-instrumentation for Anthropic SDK.

This module provides automatic tracing for Anthropic (Claude) API calls including:
- Messages API (claude-3-opus, claude-3-sonnet, claude-3-haiku, etc.)
- Streaming responses
- Tool use (function calling)
- Vision (image inputs)
"""

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from meerkat.client import MeerkatClient


def setup(client: "MeerkatClient") -> None:
    """
    Setup auto-instrumentation for Anthropic SDK.

    This patches the Anthropic client to automatically capture traces for
    all API calls including messages, streaming, tool use, etc.

    Args:
        client: Meerkat client instance.
    """
    try:
        import anthropic

        # Patch messages.create
        try:
            original_create = anthropic.Anthropic.messages.create

            def traced_create(self: Any, *args: Any, **kwargs: Any) -> Any:
                """Traced wrapper for messages.create."""
                # Extract key info
                model = kwargs.get("model", "unknown")
                messages = kwargs.get("messages", [])
                system = kwargs.get("system", None)

                # Create trace
                trace_id = client.trace(
                    name=f"anthropic.messages.{model}",
                    input_data={
                        "model": model,
                        "messages": messages,
                        "system": system,
                        "max_tokens": kwargs.get("max_tokens"),
                    },
                    metadata={
                        "framework": "anthropic",
                        "type": "messages",
                        "model": model,
                    },
                )

                try:
                    # Call original method
                    response = original_create(self, *args, **kwargs)

                    # Extract response data
                    output_data = {
                        "content": (
                            [
                                (
                                    block.text
                                    if hasattr(block, "text")
                                    else (
                                        block.model_dump()
                                        if hasattr(block, "model_dump")
                                        else block
                                    )
                                )
                                for block in response.content
                            ]
                            if hasattr(response, "content")
                            else None
                        ),
                        "stop_reason": (
                            response.stop_reason if hasattr(response, "stop_reason") else None
                        ),
                        "role": response.role if hasattr(response, "role") else None,
                    }

                    # Calculate token usage and cost
                    metadata = {}
                    if hasattr(response, "usage"):
                        metadata["tokens"] = {
                            "input": response.usage.input_tokens,
                            "output": response.usage.output_tokens,
                        }
                        metadata["estimated_cost"] = _calculate_anthropic_cost(
                            model, response.usage
                        )

                    client.update_trace(
                        trace_id=trace_id, output_data=output_data, metadata=metadata
                    )

                    return response

                except Exception as e:
                    client.update_trace(trace_id=trace_id, error=str(e))
                    raise

            anthropic.Anthropic.messages.create = traced_create  # type: ignore

            # Also patch AsyncAnthropic if available
            if hasattr(anthropic, "AsyncAnthropic"):
                original_async_create = anthropic.AsyncAnthropic.messages.create

                async def traced_async_create(self: Any, *args: Any, **kwargs: Any) -> Any:
                    """Traced async wrapper for messages.create."""
                    model = kwargs.get("model", "unknown")
                    messages = kwargs.get("messages", [])

                    trace_id = client.trace(
                        name=f"anthropic.messages.{model}",
                        input_data={"model": model, "messages": messages},
                        metadata={"framework": "anthropic", "type": "messages", "model": model},
                    )

                    try:
                        response = await original_async_create(self, *args, **kwargs)

                        output_data = {
                            "content": (
                                [
                                    (
                                        block.text
                                        if hasattr(block, "text")
                                        else (
                                            block.model_dump()
                                            if hasattr(block, "model_dump")
                                            else block
                                        )
                                    )
                                    for block in response.content
                                ]
                                if hasattr(response, "content")
                                else None
                            ),
                            "stop_reason": (
                                response.stop_reason if hasattr(response, "stop_reason") else None
                            ),
                        }

                        metadata = {}
                        if hasattr(response, "usage"):
                            metadata["tokens"] = {
                                "input": response.usage.input_tokens,
                                "output": response.usage.output_tokens,
                            }

                        client.update_trace(
                            trace_id=trace_id, output_data=output_data, metadata=metadata
                        )

                        return response

                    except Exception as e:
                        client.update_trace(trace_id=trace_id, error=str(e))
                        raise

                anthropic.AsyncAnthropic.messages.create = traced_async_create  # type: ignore

        except AttributeError:
            # Different SDK version
            pass

    except ImportError as e:
        raise ImportError(
            f"Failed to setup Anthropic auto-instrumentation: {e}. "
            "Install with: pip install 'meerkat-ai[anthropic]'"
        )


def _calculate_anthropic_cost(model: str, usage: Any) -> float:
    """
    Calculate estimated cost for Anthropic API call.

    Prices as of 2025 (USD per 1M tokens).
    """
    # Pricing table
    pricing = {
        "claude-3-opus": {"input": 15.0, "output": 75.0},
        "claude-3-5-sonnet": {"input": 3.0, "output": 15.0},
        "claude-3-sonnet": {"input": 3.0, "output": 15.0},
        "claude-3-haiku": {"input": 0.25, "output": 1.25},
        "claude-2.1": {"input": 8.0, "output": 24.0},
        "claude-2.0": {"input": 8.0, "output": 24.0},
    }

    # Find matching model
    model_lower = model.lower()
    model_pricing = None

    for key in pricing:
        if key in model_lower:
            model_pricing = pricing[key]
            break

    if not model_pricing:
        return 0.0

    input_cost = (usage.input_tokens / 1_000_000) * model_pricing["input"]
    output_cost = (usage.output_tokens / 1_000_000) * model_pricing["output"]

    return input_cost + output_cost
