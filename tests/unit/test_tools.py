from __future__ import annotations

from app.domain.categories import Category
from app.domain.models import CrowdStats
from app.engines.tools import (
    TOOL_DEFS,
    TOOL_NAME,
    build_tool_registry,
    get_receiver_fingerprint,
    summarize_result,
)

STATS = CrowdStats(distinct_senders=38, label_distribution={Category.FOOD_DRINK: 0.71})


class FakeCrowd:
    def __init__(self, result: CrowdStats | None = STATS) -> None:
        self.result = result
        self.calls: list[tuple[str, str]] = []

    def get_stats(self, session_id: str, receiver_id: str) -> CrowdStats | None:
        self.calls.append((session_id, receiver_id))
        return self.result


def test_tool_def_has_one_tool_and_no_arguments() -> None:
    assert [d["name"] for d in TOOL_DEFS] == [TOOL_NAME]
    assert TOOL_DEFS[0]["parameters"] == {"type": "object", "properties": {}}


def test_registry_has_exactly_the_one_tool() -> None:
    assert set(build_tool_registry(FakeCrowd())) == {TOOL_NAME}


def test_registry_tool_passes_session_and_receiver_to_the_repo() -> None:
    crowd = FakeCrowd()
    out = build_tool_registry(crowd)[TOOL_NAME]("sess-1", "R1")
    assert out is STATS and crowd.calls == [("sess-1", "R1")]


def test_cold_start_returns_none() -> None:
    assert get_receiver_fingerprint(FakeCrowd(result=None), "s", "R1") is None


def test_summaries() -> None:
    assert summarize_result(STATS) == "38 senders found"
    assert summarize_result(None) == "no crowd data"