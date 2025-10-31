"""
Meerkat SDK - Observability for LLM applications and AI agents.

Always watching your agents. >Š
"""

from typing import Any, Callable, Optional

from meerkat.client import MeerkatClient
from meerkat.tracing import trace

__version__ = "0.1.0"
__all__ = ["init", "trace", "get_client", "flush", "__version__"]

# Global client instance
_client: Optional[MeerkatClient] = None


def init(
    api_key: Optional[str] = None,
    project_id: Optional[str] = None,
    base_url: Optional[str] = None,
    local: bool = False,
    **kwargs: Any,
) -> MeerkatClient:
    """
    Initialize Meerkat SDK.

    This is the main entry point for using Meerkat. Call this once at the start
    of your application.

    Args:
        api_key: Optional API key for cloud mode. If not provided, uses local mode.
        project_id: Optional project ID for organizing traces.
        base_url: Optional custom API base URL (defaults to https://api.meerkat.dev).
        local: Force local mode even if API key is set.
        **kwargs: Additional configuration options.

    Returns:
        Configured MeerkatClient instance.

    Examples:
        # Local mode (automatic, no config needed)
        >>> import meerkat
        >>> meerkat.init()

        # Cloud mode (with API key)
        >>> meerkat.init(api_key="mk_...")

        # Custom project
        >>> meerkat.init(api_key="mk_...", project_id="my-project")
    """
    global _client

    if _client is not None:
        # Already initialized, return existing client
        return _client

    _client = MeerkatClient(
        api_key=api_key,
        project_id=project_id,
        base_url=base_url,
        local=local,
        **kwargs,
    )

    # Auto-enable instrumentation if available
    _client._setup_auto_instrumentation()

    return _client


def get_client() -> MeerkatClient:
    """
    Get the global Meerkat client instance.

    Raises:
        RuntimeError: If init() has not been called yet.

    Returns:
        The global MeerkatClient instance.

    Examples:
        >>> import meerkat
        >>> meerkat.init()
        >>> client = meerkat.get_client()
    """
    if _client is None:
        raise RuntimeError(
            "Meerkat not initialized. Call meerkat.init() first. "
            "Example: meerkat.init() for local mode."
        )
    return _client


def flush() -> None:
    """
    Flush any pending traces to storage.

    This is useful when you want to ensure all data is persisted before
    your application exits.

    Examples:
        >>> import meerkat
        >>> meerkat.init()
        >>> # ... your code ...
        >>> meerkat.flush()  # Ensure all traces are saved
    """
    if _client is not None:
        _client.flush()


# Re-export trace decorator at module level
__all__.append("trace")
