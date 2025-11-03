"""
Auto-instrumentation for LangGraph.

This module provides automatic tracing for LangGraph components including:
- StateGraph execution
- MessageGraph execution
- Node transitions
- State updates
- Conditional edges
"""

import time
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

                # Create span for graph execution
                span_id = client.add_span(
                    trace_id=trace_id,
                    name="graph.execution",
                    span_type="agent",
                    input_data=input_data,
                    metadata={"graph_name": graph_name, "graph_type": "state_graph"},
                )

                # Start timing
                start_time = time.time()

                try:
                    # Execute graph
                    result = original_invoke(input_data, *invoke_args, **invoke_kwargs)

                    # Calculate duration
                    elapsed_ms = (time.time() - start_time) * 1000

                    # Update span with output and duration
                    client.update_span(
                        span_id=span_id,
                        output_data=result,
                        metadata={"duration_ms": elapsed_ms}
                    )

                    # Update trace with output and duration
                    client.update_trace(
                        trace_id=trace_id,
                        output_data=result,
                        metadata={"duration_ms": elapsed_ms}
                    )

                    return result

                except Exception as e:
                    # Calculate duration even on error
                    elapsed_ms = (time.time() - start_time) * 1000

                    # Update span with error
                    client.update_span(
                        span_id=span_id,
                        metadata={"duration_ms": elapsed_ms, "error": str(e)}
                    )

                    # Capture error with duration
                    client.update_trace(
                        trace_id=trace_id,
                        error=str(e),
                        metadata={"duration_ms": elapsed_ms}
                    )
                    raise

            # Replace invoke with traced version
            compiled_graph.invoke = traced_invoke

            # Also patch stream if available
            if hasattr(compiled_graph, "stream"):
                original_stream = compiled_graph.stream

                def traced_stream(input_data: Any, *stream_args: Any, **stream_kwargs: Any) -> Any:
                    """Traced stream that captures graph execution and individual nodes."""
                    graph_name = getattr(self, "name", "langgraph")
                    trace_id = client.trace(
                        name=f"langgraph.{graph_name}.stream",
                        input_data=input_data,
                        metadata={"framework": "langgraph", "type": "graph_stream"},
                    )

                    # Create main span for graph execution
                    main_span_id = client.add_span(
                        trace_id=trace_id,
                        name="graph.stream",
                        span_type="agent",
                        input_data=input_data,
                        metadata={"graph_name": graph_name, "graph_type": "state_graph"},
                    )

                    # Start timing
                    start_time = time.time()
                    active_node_span = None  # (span_id, start_time, node_name)
                    node_count = 0

                    try:
                        # Stream results and capture final output
                        final_output = None
                        for chunk in original_stream(input_data, *stream_args, **stream_kwargs):
                            # Try to detect node execution from chunk
                            node_name = None

                            # Pattern 1: Dict with __node__ key
                            if isinstance(chunk, dict) and "__node__" in chunk:
                                node_name = chunk["__node__"]

                            # Pattern 2: Tuple (node_name, state)
                            elif isinstance(chunk, tuple) and len(chunk) >= 2:
                                if isinstance(chunk[0], str):
                                    node_name = chunk[0]

                            # If we detected a node execution
                            if node_name:
                                # Close previous node span if exists
                                if active_node_span:
                                    prev_span_id, prev_start, prev_node = active_node_span
                                    node_duration = (time.time() - prev_start) * 1000
                                    client.update_span(
                                        span_id=prev_span_id,
                                        output_data=final_output,
                                        metadata={"duration_ms": node_duration}
                                    )

                                # Create new node span
                                node_start = time.time()
                                node_span_id = client.add_span(
                                    trace_id=trace_id,
                                    name=f"node.{node_name}",
                                    span_type="node",
                                    input_data=chunk,
                                    metadata={
                                        "node_name": node_name,
                                        "node_index": node_count,
                                        "graph_name": graph_name
                                    }
                                )
                                active_node_span = (node_span_id, node_start, node_name)
                                node_count += 1

                            final_output = chunk
                            yield chunk

                        # Close final node span if exists
                        if active_node_span:
                            prev_span_id, prev_start, prev_node = active_node_span
                            node_duration = (time.time() - prev_start) * 1000
                            client.update_span(
                                span_id=prev_span_id,
                                output_data=final_output,
                                metadata={"duration_ms": node_duration}
                            )

                        # Calculate total duration
                        elapsed_ms = (time.time() - start_time) * 1000

                        # Update main span with duration and node count
                        client.update_span(
                            span_id=main_span_id,
                            output_data=final_output,
                            metadata={
                                "duration_ms": elapsed_ms,
                                "nodes_executed": node_count
                            }
                        )

                        # Update trace with final output and duration
                        client.update_trace(
                            trace_id=trace_id,
                            output_data=final_output,
                            metadata={
                                "duration_ms": elapsed_ms,
                                "nodes_executed": node_count
                            }
                        )

                    except Exception as e:
                        # Calculate duration even on error
                        elapsed_ms = (time.time() - start_time) * 1000

                        # Close active node span with error if exists
                        if active_node_span:
                            prev_span_id, prev_start, prev_node = active_node_span
                            node_duration = (time.time() - prev_start) * 1000
                            client.update_span(
                                span_id=prev_span_id,
                                metadata={"duration_ms": node_duration, "error": str(e)}
                            )

                        # Update main span with error
                        client.update_span(
                            span_id=main_span_id,
                            metadata={
                                "duration_ms": elapsed_ms,
                                "error": str(e),
                                "nodes_executed": node_count
                            }
                        )

                        client.update_trace(
                            trace_id=trace_id,
                            error=str(e),
                            metadata={
                                "duration_ms": elapsed_ms,
                                "nodes_executed": node_count
                            }
                        )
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

                    # Create span for graph execution
                    span_id = client.add_span(
                        trace_id=trace_id,
                        name="graph.execution",
                        span_type="agent",
                        input_data=input_data,
                        metadata={"graph_name": graph_name, "graph_type": "message_graph"},
                    )

                    # Start timing
                    start_time = time.time()

                    try:
                        result = original_invoke(input_data, *invoke_args, **invoke_kwargs)

                        # Calculate duration
                        elapsed_ms = (time.time() - start_time) * 1000

                        # Update span with output and duration
                        client.update_span(
                            span_id=span_id,
                            output_data=result,
                            metadata={"duration_ms": elapsed_ms}
                        )

                        # Update trace with output and duration
                        client.update_trace(
                            trace_id=trace_id,
                            output_data=result,
                            metadata={"duration_ms": elapsed_ms}
                        )
                        return result
                    except Exception as e:
                        # Calculate duration even on error
                        elapsed_ms = (time.time() - start_time) * 1000

                        # Update span with error
                        client.update_span(
                            span_id=span_id,
                            metadata={"duration_ms": elapsed_ms, "error": str(e)}
                        )

                        client.update_trace(
                            trace_id=trace_id,
                            error=str(e),
                            metadata={"duration_ms": elapsed_ms}
                        )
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
