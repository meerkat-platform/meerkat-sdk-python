"""
Auto-instrumentation for LangChain.

This module provides automatic tracing for LangChain components including:
- LCEL chains
- Agents
- Tools
- Retrievers
- LLMs and Chat Models
"""

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from meerkat.client import MeerkatClient


def setup(client: "MeerkatClient") -> None:
    """
    Setup auto-instrumentation for LangChain.

    This patches LangChain to automatically capture traces for all
    chain invocations, agent runs, and tool calls.

    Args:
        client: Meerkat client instance.
    """
    try:
        from langchain_core.callbacks import BaseCallbackHandler
        from langchain_core.outputs import LLMResult

        class MeerkatCallbackHandler(BaseCallbackHandler):
            """Callback handler for capturing LangChain events."""

            def __init__(self, meerkat_client: "MeerkatClient"):
                self.client = meerkat_client
                self.trace_stack: list[str] = []
                self.span_stack: list[str] = []

            def on_chain_start(
                self, serialized: dict[str, Any], inputs: dict[str, Any], **kwargs: Any
            ) -> None:
                """Called when a chain starts."""
                chain_name = serialized.get("name", "chain")
                trace_id = self.client.trace(
                    name=f"langchain.{chain_name}",
                    input_data=inputs,
                    metadata={"framework": "langchain", "type": "chain"},
                )
                self.trace_stack.append(trace_id)

            def on_chain_end(self, outputs: dict[str, Any], **kwargs: Any) -> None:
                """Called when a chain ends."""
                if self.trace_stack:
                    trace_id = self.trace_stack.pop()
                    self.client.update_trace(trace_id=trace_id, output_data=outputs)

            def on_chain_error(self, error: Exception, **kwargs: Any) -> None:
                """Called when a chain errors."""
                if self.trace_stack:
                    trace_id = self.trace_stack.pop()
                    self.client.update_trace(trace_id=trace_id, error=str(error))

            def on_llm_start(
                self, serialized: dict[str, Any], prompts: list[str], **kwargs: Any
            ) -> None:
                """Called when LLM starts."""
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

            def on_llm_end(self, response: LLMResult, **kwargs: Any) -> None:
                """Called when LLM ends."""
                if self.span_stack:
                    span_id = self.span_stack.pop()

                    # Extract response text from generations
                    output_data = {
                        "generations": [
                            [gen.text for gen in generation]
                            for generation in response.generations
                        ]
                    }

                    # Extract token usage if available
                    metadata = {}
                    if hasattr(response, "llm_output") and response.llm_output:
                        if "token_usage" in response.llm_output:
                            metadata["token_usage"] = response.llm_output["token_usage"]

                    self.client.update_span(
                        span_id=span_id,
                        output_data=output_data,
                        metadata=metadata if metadata else None,
                    )

            def on_tool_start(
                self, serialized: dict[str, Any], input_str: str, **kwargs: Any
            ) -> None:
                """Called when a tool starts."""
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

            def on_tool_end(self, output: str, **kwargs: Any) -> None:
                """Called when a tool ends."""
                if self.span_stack:
                    span_id = self.span_stack.pop()
                    self.client.update_span(
                        span_id=span_id,
                        output_data={"output": output},
                    )

            def on_agent_action(self, action: Any, **kwargs: Any) -> None:
                """Called when agent takes an action."""
                if self.trace_stack:
                    parent_trace = self.trace_stack[-1]
                    self.client.add_span(
                        trace_id=parent_trace,
                        name="agent_action",
                        span_type="agent",
                        input_data={"tool": action.tool, "tool_input": action.tool_input},
                        metadata={"log": action.log},
                    )

        # Store callback handler globally
        _callback_handler = MeerkatCallbackHandler(client)

        # Monkey patch to inject callback into all chains
        try:
            from langchain_core.runnables import Runnable

            original_invoke = Runnable.invoke

            def patched_invoke(self: Any, *args: Any, **kwargs: Any) -> Any:
                # Inject callback if not already present
                callbacks = kwargs.get("config", {}).get("callbacks", [])
                if not any(isinstance(cb, MeerkatCallbackHandler) for cb in callbacks):
                    if "config" not in kwargs:
                        kwargs["config"] = {}
                    if "callbacks" not in kwargs["config"]:
                        kwargs["config"]["callbacks"] = []
                    kwargs["config"]["callbacks"].append(_callback_handler)

                return original_invoke(self, *args, **kwargs)

            Runnable.invoke = patched_invoke  # type: ignore

        except ImportError:
            # Fallback for older LangChain versions
            pass

    except ImportError as e:
        # LangChain not installed or incompatible version
        raise ImportError(
            f"Failed to setup LangChain auto-instrumentation: {e}. "
            "Install with: pip install 'meerkat-ai[langchain]'"
        ) from e
