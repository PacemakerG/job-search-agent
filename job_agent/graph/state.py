from __future__ import annotations

from typing import Any, TypedDict


class MasterGraphState(TypedDict, total=False):
    # LangGraph resolves TypedDict annotations at runtime, so keep live Python
    # objects typed as Any in the graph schema.
    researcher: Any
    planned_action: Any
    last_batch: Any
    failures: list[str]
    previous_count: int
    stalled_batches: int
    done: bool
    stop_reason: str
