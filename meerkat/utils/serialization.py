"""
Serialization utilities for converting complex objects to JSON-serializable formats.

Handles special cases like LangChain messages, LangGraph states, and other
framework-specific objects that are not natively JSON serializable.
"""

import json
from typing import Any, Dict, List, Union


def make_serializable(obj: Any) -> Any:
    """
    Convert an object to a JSON-serializable format.

    Handles:
    - LangChain messages (HumanMessage, AIMessage, SystemMessage, etc.)
    - LangGraph states
    - Nested structures (lists, dicts)
    - Primitive types (pass through)

    Args:
        obj: Object to serialize

    Returns:
        JSON-serializable version of the object
    """
    # Handle None
    if obj is None:
        return None

    # Handle primitives (already serializable)
    if isinstance(obj, (str, int, float, bool)):
        return obj

    # Handle lists
    if isinstance(obj, (list, tuple)):
        return [make_serializable(item) for item in obj]

    # Handle dicts
    if isinstance(obj, dict):
        return {key: make_serializable(value) for key, value in obj.items()}

    # Try to detect LangChain BaseMessage
    if hasattr(obj, '__class__') and 'Message' in obj.__class__.__name__:
        return _serialize_langchain_message(obj)

    # Try to convert objects with dict() method
    if hasattr(obj, 'dict'):
        try:
            return make_serializable(obj.dict())
        except Exception:
            pass

    # Try to convert objects with model_dump() method (Pydantic v2)
    if hasattr(obj, 'model_dump'):
        try:
            return make_serializable(obj.model_dump())
        except Exception:
            pass

    # Try __dict__ for custom objects
    if hasattr(obj, '__dict__'):
        try:
            result = {
                '_type': obj.__class__.__name__,
                '_module': obj.__class__.__module__,
            }
            result.update(make_serializable(obj.__dict__))
            return result
        except Exception:
            pass

    # Fallback: convert to string
    try:
        return str(obj)
    except Exception:
        return f"<{obj.__class__.__name__} (not serializable)>"


def _serialize_langchain_message(msg: Any) -> Dict[str, Any]:
    """
    Serialize a LangChain message to a dict.

    Handles HumanMessage, AIMessage, SystemMessage, ToolMessage, etc.

    Args:
        msg: LangChain message object

    Returns:
        Serializable dict representation
    """
    result = {
        '_type': msg.__class__.__name__,
        '_module': msg.__class__.__module__,
    }

    # Get content
    if hasattr(msg, 'content'):
        result['content'] = msg.content

    # Get role (if available)
    if hasattr(msg, 'type'):
        result['role'] = msg.type

    # Handle tool calls (AIMessage specific)
    if hasattr(msg, 'tool_calls') and msg.tool_calls:
        result['tool_calls'] = make_serializable(msg.tool_calls)

    # Handle function call (deprecated but still used)
    if hasattr(msg, 'additional_kwargs'):
        additional = msg.additional_kwargs
        if additional:
            result['additional_kwargs'] = make_serializable(additional)

    # Handle tool call id (ToolMessage specific)
    if hasattr(msg, 'tool_call_id'):
        result['tool_call_id'] = msg.tool_call_id

    # Handle name (for system/named messages)
    if hasattr(msg, 'name') and msg.name:
        result['name'] = msg.name

    # Try to get any other attributes via dict() or model_dump()
    try:
        if hasattr(msg, 'dict'):
            msg_dict = msg.dict()
        elif hasattr(msg, 'model_dump'):
            msg_dict = msg.model_dump()
        else:
            msg_dict = {}

        # Add any fields we haven't captured yet
        for key, value in msg_dict.items():
            if key not in result and key not in ['type', 'lc_kwargs', 'lc_namespace']:
                result[key] = make_serializable(value)
    except Exception:
        pass

    return result


def safe_json_dumps(obj: Any, **kwargs: Any) -> str:
    """
    Safely serialize an object to JSON string.

    Automatically handles non-serializable objects by converting them first.

    Args:
        obj: Object to serialize
        **kwargs: Additional arguments to pass to json.dumps

    Returns:
        JSON string
    """
    serializable = make_serializable(obj)
    return json.dumps(serializable, **kwargs)


def safe_json_loads(json_str: str) -> Any:
    """
    Safely deserialize a JSON string.

    Args:
        json_str: JSON string to deserialize

    Returns:
        Deserialized object
    """
    return json.loads(json_str)
