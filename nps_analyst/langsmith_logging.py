from __future__ import annotations

import os
from typing import Any

try:
    from langsmith import trace as langsmith_trace
except Exception:  # pragma: no cover
    langsmith_trace = None


def log_event(event_name: str, **payload: Any) -> dict[str, Any]:
    """Emit a LangSmith trace if configured, otherwise return payload silently."""
    if (os.getenv("LANGSMITH_TRACING", "false") or "false").lower() != "true":
        return payload

    if not os.getenv("LANGSMITH_API_KEY"):
        return payload

    if langsmith_trace is None:
        return payload

    try:
        with langsmith_trace(event_name):
            return payload
    except Exception:
        return payload
