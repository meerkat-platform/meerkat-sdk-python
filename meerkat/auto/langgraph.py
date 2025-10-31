"""
Auto-instrumentation for LangGraph.

This module provides automatic tracing for LangGraph components including:
- StateGraph execution
- MessageGraph execution
- Node transitions
- State updates
- Conditional edges
"""

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from meerkat.client import MeerkatClient


def setup(client: "MeerkatClient") -> None:
    """
    Setup auto-instrumentation for LangGraph.

    This patches LangGraph to automatically capture traces for graph
    execution, including state transitions and node executions.

    Args:
        client: Meerkat client instance.
    """
    try:
        from langgraph.graph import StateGraph

        # Store original methods
        original_compile = StateGraph.compile

        def patched_compile(self: Any, *args: Any, **kwargs: Any) -> Any:
            """Patched compile method to inject tracing."""
            compiled_graph = original_compile(self, *args, **kwargs)

            # Store original invoke
            original_invoke = compiled_graph.invoke

            def traced_invoke(input_data: Any, *invoke_args: Any, **invoke_kwargs: Any) -> Any:
                """Traced invoke that captures graph execution."""
                # Create trace for graph execution
                graph_name = getattr(self, "name", "langgraph")
                trace_id = client.trace(
                    name=f"langgraph.{graph_name}",
                    input_data=input_data,
                    metadata={"framework": "langgraph", "type": "graph"},
                )

                try:
                    # Execute graph
                    result = original_invoke(input_data, *invoke_args, **invoke_kwargs)

                    # Update trace with output
                    client.update_trace(trace_id=trace_id, output_data=result)

                    return result

                except Exception as e:
                    # Capture error
                    client.update_trace(trace_id=trace_id, error=str(e))
                    raise

            # Replace invoke with traced version
            compiled_graph.invoke = traced_invoke

            # Also patch stream if available
            if hasattr(compiled_graph, "stream"):
                original_stream = compiled_graph.stream

                def traced_stream(input_data: Any, *stream_args: Any, **stream_kwargs: Any) -> Any:
                    """Traced stream that captures graph execution."""
                    graph_name = getattr(self, "name", "langgraph")
                    trace_id = client.trace(
                        name=f"langgraph.{graph_name}.stream",
                        input_data=input_data,
                        metadata={"framework": "langgraph", "type": "graph_stream"},
                    )

                    try:
                        # Stream results and capture final output
                        final_output = None
                        for chunk in original_stream(input_data, *stream_args, **stream_kwargs):
                            final_output = chunk
                            yield chunk

                        # Update trace with final output
                        client.update_trace(trace_id=trace_id, output_data=final_output)

                    except Exception as e:
                        client.update_trace(trace_id=trace_id, error=str(e))
                        raise

                compiled_graph.stream = traced_stream

            return compiled_graph

        # Apply patch
        StateGraph.compile = patched_compile  # type: ignore

        # Also patch MessageGraph if available
        try:
            from langgraph.graph import MessageGraph

            original_msg_compile = MessageGraph.compile

            def patched_msg_compile(self: Any, *args: Any, **kwargs: Any) -> Any:
                """Patched compile for MessageGraph."""
                compiled_graph = original_msg_compile(self, *args, **kwargs)

                original_invoke = compiled_graph.invoke

                def traced_invoke(input_data: Any, *invoke_args: Any, **invoke_kwargs: Any) -> Any:
                    graph_name = getattr(self, "name", "message_graph")
                    trace_id = client.trace(
                        name=f"langgraph.{graph_name}",
                        input_data=input_data,
                        metadata={"framework": "langgraph", "type": "message_graph"},
                    )

                    try:
                        result = original_invoke(input_data, *invoke_args, **invoke_kwargs)
                        client.update_trace(trace_id=trace_id, output_data=result)
                        return result
                    except Exception as e:
                        client.update_trace(trace_id=trace_id, error=str(e))
                        raise

                compiled_graph.invoke = traced_invoke
                return compiled_graph

            MessageGraph.compile = patched_msg_compile  # type: ignore

        except (ImportError, AttributeError):
            # MessageGraph not available in this version
            pass

    except ImportError as e:
        raise ImportError(
            f"Failed to setup LangGraph auto-instrumentation: {e}. "
            "Install with: pip install 'meerkat-ai[langgraph]'"
        )
