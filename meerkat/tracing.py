"""
Meerkat Tracing - Decorators and context managers for tracing.
"""

import functools
import time
from collections.abc import Generator
from contextlib import contextmanager
from typing import Any, Callable, Dict, List, Optional, TypeVar, cast

F = TypeVar("F", bound=Callable[..., Any])


def trace(
    name: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None,
    tags: Optional[List[str]] = None,
) -> Callable[[F], F]:
    """
    Decorator to automatically trace a function execution.

    This decorator captures:
    - Function inputs (args, kwargs)
    - Function outputs (return value)
    - Execution time
    - Errors and stack traces

    Args:
        name: Optional custom name for the trace (defaults to function name).
        metadata: Optional metadata dictionary.
        tags: Optional list of tags.

    Returns:
        Decorated function.

    Examples:
        >>> import meerkat
        >>> meerkat.init()
        >>>
        >>> @meerkat.trace
        >>> def my_function(x, y):
        >>>     return x + y
        >>>
        >>> @meerkat.trace(name="custom-name", tags=["math"])
        >>> def add(a, b):
        >>>     return a + b
    """

    def decorator(func: F) -> F:
        @functools.wraps(func)
        def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
            # Import here to avoid circular imports
            from meerkat import get_client

            try:
                client = get_client()
            except RuntimeError:
                # Not initialized, just run function normally
                return func(*args, **kwargs)

            # Prepare trace data
            trace_name = name or func.__name__
            input_data = {"args": args, "kwargs": kwargs}

            # Create trace
            trace_id = client.trace(
                name=trace_name,
                input_data=input_data,
                metadata=metadata,
                tags=tags,
            )

            start_time = time.time()
            error_occurred = False

            try:
                # Execute function
                result = func(*args, **kwargs)

                # Update trace with output
                elapsed_ms = (time.time() - start_time) * 1000
                client.update_trace(
                    trace_id=trace_id,
                    output_data=result,
                    metadata={"duration_ms": elapsed_ms},
                )

                return result

            except Exception as e:
                # Capture error
                error_occurred = True
                elapsed_ms = (time.time() - start_time) * 1000
                client.update_trace(
                    trace_id=trace_id,
                    error=str(e),
                    metadata={"duration_ms": elapsed_ms, "error_type": type(e).__name__},
                )
                raise

        @functools.wraps(func)
        async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
            # Import here to avoid circular imports
            from meerkat import get_client

            try:
                client = get_client()
            except RuntimeError:
                # Not initialized, just run function normally
                return await func(*args, **kwargs)  # type: ignore

            # Prepare trace data
            trace_name = name or func.__name__
            input_data = {"args": args, "kwargs": kwargs}

            # Create trace
            trace_id = client.trace(
                name=trace_name,
                input_data=input_data,
                metadata=metadata,
                tags=tags,
            )

            start_time = time.time()

            try:
                # Execute async function
                result = await func(*args, **kwargs)  # type: ignore

                # Update trace with output
                elapsed_ms = (time.time() - start_time) * 1000
                client.update_trace(
                    trace_id=trace_id,
                    output_data=result,
                    metadata={"duration_ms": elapsed_ms},
                )

                return result

            except Exception as e:
                # Capture error
                elapsed_ms = (time.time() - start_time) * 1000
                client.update_trace(
                    trace_id=trace_id,
                    error=str(e),
                    metadata={"duration_ms": elapsed_ms, "error_type": type(e).__name__},
                )
                raise

        # Return appropriate wrapper based on function type
        import inspect

        if inspect.iscoroutinefunction(func):
            return cast(F, async_wrapper)
        else:
            return cast(F, sync_wrapper)

    return decorator


@contextmanager
def trace_context(
    name: str,
    metadata: Optional[Dict[str, Any]] = None,
    tags: Optional[List[str]] = None,
) -> Generator[str, None, None]:
    """
    Context manager for tracing a block of code.

    Args:
        name: Name for the trace.
        metadata: Optional metadata dictionary.
        tags: Optional list of tags.

    Yields:
        Trace ID.

    Examples:
        >>> import meerkat
        >>> meerkat.init()
        >>>
        >>> with meerkat.trace_context("my-operation") as trace_id:
        >>>     # Your code here
        >>>     result = some_function()
        >>>     print(f"Trace ID: {trace_id}")
    """
    from meerkat import get_client

    try:
        client = get_client()
    except RuntimeError:
        # Not initialized, just yield None
        yield ""
        return

    # Create trace
    trace_id = client.trace(name=name, metadata=metadata, tags=tags)

    start_time = time.time()

    try:
        yield trace_id

        # Success - update trace
        elapsed_ms = (time.time() - start_time) * 1000
        client.update_trace(
            trace_id=trace_id,
            metadata={"duration_ms": elapsed_ms},
        )

    except Exception as e:
        # Error - capture it
        elapsed_ms = (time.time() - start_time) * 1000
        client.update_trace(
            trace_id=trace_id,
            error=str(e),
            metadata={"duration_ms": elapsed_ms, "error_type": type(e).__name__},
        )
        raise
