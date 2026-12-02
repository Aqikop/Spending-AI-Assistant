"""Plain dict tool registry: get_receiver_fingerprint."""

from __future__ import annotations

from collections.abc import Callable
from functools import partial
from typing import Any, Protocol

from app.domain.models import CrowdStats

TOOL_NAME = "get_receiver_fingerprint"

# Sent to the provider on call 1. No arguments: the engine supplies session_id and
# receiver_id from the bundle, so the model cannot ask about another receiver.
TOOL_DEFS: list[dict[str, Any]] = [{
    "name": TOOL_NAME,
    "description": (
        "Return what other senders labeled this receiver: how many distinct senders, the share "
        "per category, typical amount range, peak hours and common message words. "
        "Takes no arguments. Call it at most once."
    ),
    "parameters": {"type": "object", "properties": {}},
}]

# (session_id, receiver_id) -> stats. None means no crowd data (cold start).
ToolFn = Callable[[str, str], CrowdStats | None]


class CrowdSource(Protocol):
    def get_stats(self, session_id: str, receiver_id: str) -> CrowdStats | None: ...


def get_receiver_fingerprint(crowd: CrowdSource, session_id: str, receiver_id: str) -> CrowdStats | None:
    return crowd.get_stats(session_id, receiver_id)


def build_tool_registry(crowd: CrowdSource) -> dict[str, ToolFn]:
    return {TOOL_NAME: partial(get_receiver_fingerprint, crowd)}


def summarize_result(stats: CrowdStats | None) -> str:
    """Text for ToolTraceEntry.result_summary, shown in the judge-facing side panel."""
    if stats is None:
        return "no crowd data"
    return f"{stats.distinct_senders} senders found"

