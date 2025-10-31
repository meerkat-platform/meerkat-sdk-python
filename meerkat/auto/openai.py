"""
Auto-instrumentation for OpenAI SDK.

This module provides automatic tracing for OpenAI API calls including:
- Chat completions (gpt-4, gpt-3.5-turbo, etc.)
- Completions
- Embeddings
- Function calling
- Streaming responses
"""

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from meerkat.client import MeerkatClient


def setup(client: "MeerkatClient") -> None:
    """
    Setup auto-instrumentation for OpenAI SDK.

    This patches the OpenAI client to automatically capture traces for
    all API calls including completions, chat, embeddings, etc.

    Args:
        client: Meerkat client instance.
    """
    try:
        import openai

        # Patch chat completions
        try:
            original_create = openai.chat.completions.create

            def traced_create(*args: Any, **kwargs: Any) -> Any:
                """Traced wrapper for chat.completions.create."""
                # Extract key info from kwargs
                model = kwargs.get("model", "unknown")
                messages = kwargs.get("messages", [])

                # Create trace
                trace_id = client.trace(
                    name=f"openai.chat.{model}",
                    input_data={"messages": messages, "model": model},
                    metadata={
                        "framework": "openai",
                        "type": "chat_completion",
                        "model": model,
                    },
                )

                try:
                    # Call original method
                    response = original_create(*args, **kwargs)

                    # Extract response data
                    if hasattr(response, "choices"):
                        output_data = {
                            "message": (
                                response.choices[0].message.model_dump()
                                if response.choices
                                else None
                            ),
                            "finish_reason": (
                                response.choices[0].finish_reason if response.choices else None
                            ),
                        }

                        # Calculate token usage and cost
                        metadata = {}
                        if hasattr(response, "usage") and response.usage:
                            metadata["tokens"] = {
                                "prompt": response.usage.prompt_tokens,
                                "completion": response.usage.completion_tokens,
                                "total": response.usage.total_tokens,
                            }
                            # Simple cost calculation (can be improved)
                            metadata["estimated_cost"] = _calculate_openai_cost(
                                model, response.usage
                            )

                        client.update_trace(
                            trace_id=trace_id, output_data=output_data, metadata=metadata
                        )

                    return response

                except Exception as e:
                    client.update_trace(trace_id=trace_id, error=str(e))
                    raise

            openai.chat.completions.create = traced_create  # type: ignore

        except AttributeError:
            # Older OpenAI SDK version, different API
            pass

        # Patch completions (legacy)
        try:
            original_completion_create = openai.completions.create

            def traced_completion_create(*args: Any, **kwargs: Any) -> Any:
                """Traced wrapper for completions.create."""
                model = kwargs.get("model", "unknown")
                prompt = kwargs.get("prompt", "")

                trace_id = client.trace(
                    name=f"openai.completion.{model}",
                    input_data={"prompt": prompt, "model": model},
                    metadata={"framework": "openai", "type": "completion", "model": model},
                )

                try:
                    response = original_completion_create(*args, **kwargs)

                    if hasattr(response, "choices"):
                        output_data = {
                            "text": response.choices[0].text if response.choices else None,
                            "finish_reason": (
                                response.choices[0].finish_reason if response.choices else None
                            ),
                        }

                        metadata = {}
                        if hasattr(response, "usage") and response.usage:
                            metadata["tokens"] = {
                                "prompt": response.usage.prompt_tokens,
                                "completion": response.usage.completion_tokens,
                                "total": response.usage.total_tokens,
                            }

                        client.update_trace(
                            trace_id=trace_id, output_data=output_data, metadata=metadata
                        )

                    return response

                except Exception as e:
                    client.update_trace(trace_id=trace_id, error=str(e))
                    raise

            openai.completions.create = traced_completion_create  # type: ignore

        except AttributeError:
            pass

        # Patch embeddings
        try:
            original_embeddings_create = openai.embeddings.create

            def traced_embeddings_create(*args: Any, **kwargs: Any) -> Any:
                """Traced wrapper for embeddings.create."""
                model = kwargs.get("model", "text-embedding-ada-002")
                input_text = kwargs.get("input", "")

                trace_id = client.trace(
                    name=f"openai.embeddings.{model}",
                    input_data={"input": input_text, "model": model},
                    metadata={"framework": "openai", "type": "embeddings", "model": model},
                )

                try:
                    response = original_embeddings_create(*args, **kwargs)

                    metadata = {}
                    if hasattr(response, "usage") and response.usage:
                        metadata["tokens"] = {"total": response.usage.total_tokens}

                    output_data = {"embedding_count": len(response.data) if response.data else 0}

                    client.update_trace(
                        trace_id=trace_id, output_data=output_data, metadata=metadata
                    )

                    return response

                except Exception as e:
                    client.update_trace(trace_id=trace_id, error=str(e))
                    raise

            openai.embeddings.create = traced_embeddings_create  # type: ignore

        except AttributeError:
            pass

    except ImportError as e:
        raise ImportError(
            f"Failed to setup OpenAI auto-instrumentation: {e}. "
            "Install with: pip install 'meerkat-ai[openai]'"
        )


def _calculate_openai_cost(model: str, usage: Any) -> float:
    """
    Calculate estimated cost for OpenAI API call.

    Prices as of 2025 (USD per 1K tokens).
    """
    # Pricing table (simplified)
    pricing = {
        "gpt-4": {"prompt": 0.03, "completion": 0.06},
        "gpt-4-32k": {"prompt": 0.06, "completion": 0.12},
        "gpt-4-turbo": {"prompt": 0.01, "completion": 0.03},
        "gpt-3.5-turbo": {"prompt": 0.0005, "completion": 0.0015},
        "text-embedding-ada-002": {"prompt": 0.0001, "completion": 0.0},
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

    prompt_cost = (usage.prompt_tokens / 1000) * model_pricing["prompt"]
    completion_cost = (usage.completion_tokens / 1000) * model_pricing["completion"]

    return prompt_cost + completion_cost
