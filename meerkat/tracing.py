"""
Meerkat Tracing - Decorators and context managers for tracing.
"""

import functools
import time
from collections.abc import Generator
from contextlib import contextmanager
from typing import Any, Callable, Dict, List, Optional, TypeVar, cast, Union

F = TypeVar("F", bound=Callable[..., Any])


def trace(
    func: Optional[F] = None,
    *,
    name: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None,
    tags: Optional[List[str]] = None,
) -> Union[F, Callable[[F], F]]:
    """
    Decorator to automatically trace a function execution.

    This decorator captures:
    - Function inputs (args, kwargs)
    - Function outputs (return value)
    - Execution time
    - Errors and stack traces

    Can be used with or without arguments:
    - `@meerkat.trace`
    - `@meerkat.trace(name="custom-name")`

    Args:
        func: The function to be decorated.
        name: Optional custom name for the trace (defaults to function name).
        metadata: Optional metadata dictionary.
        tags: Optional list of tags.

    Returns:
        Decorated function or a decorator factory.
    """

    def decorator(fn: F) -> F:
        @functools.wraps(fn)
        def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
            from meerkat import get_client

            try:
                client = get_client()
            except RuntimeError:
                return fn(*args, **kwargs)

            trace_name = name or fn.__name__
            input_data = {"args": tuple(args), "kwargs": kwargs}

            trace_id = client.trace(
                name=trace_name, input_data=input_data, metadata=metadata, tags=tags
            )
            start_time = time.time()
            try:
                result = fn(*args, **kwargs)
                elapsed_ms = (time.time() - start_time) * 1000
                client.update_trace(
                    trace_id=trace_id,
                    output_data=result,
                    metadata={"duration_ms": elapsed_ms},
                )
                return result
            except Exception as e:
                elapsed_ms = (time.time() - start_time) * 1000
                client.update_trace(
                    trace_id=trace_id,
                    error=str(e),
                    metadata={"duration_ms": elapsed_ms, "error_type": type(e).__name__},
                )
                raise

        @functools.wraps(fn)
        async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
            from meerkat import get_client

            try:
                client = get_client()
            except RuntimeError:
                return await fn(*args, **kwargs)

            trace_name = name or fn.__name__
            input_data = {"args": args, "kwargs": kwargs}

            trace_id = client.trace(
                name=trace_name, input_data=input_data, metadata=metadata, tags=tags
            )
            start_time = time.time()
            try:
                result = await fn(*args, **kwargs)
                elapsed_ms = (time.time() - start_time) * 1000
                client.update_trace(
                    trace_id=trace_id,
                    output_data=result,
                    metadata={"duration_ms": elapsed_ms},
                )
                return result
            except Exception as e:
                elapsed_ms = (time.time() - start_time) * 1000
                client.update_trace(
                    trace_id=trace_id,
                    error=str(e),
                    metadata={"duration_ms": elapsed_ms, "error_type": type(e).__name__},
                )
                raise

        import inspect

        if inspect.iscoroutinefunction(fn):
            return cast(F, async_wrapper)
        return cast(F, sync_wrapper)

    if func is None:
        # Called with arguments, e.g., @trace(name="...")
        return decorator
    # Called without arguments, e.g., @trace
    return decorator(func)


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
