"""LLMGateway: cache -> daily cap -> provider chain -> AIUnavailableError. Fake providers, no SDK."""

from __future__ import annotations

from typing import Any

import pytest

from app.domain.errors import AIUnavailableError
from app.llm.gateway import MAX_OUTPUT_TOKENS, LLMGateway, ToolRequest

TOOLS = [{"name": "get_receiver_fingerprint", "description": "x",
          "parameters": {"type": "object", "properties": {}}}]
SCHEMA = {"type": "object"}


class FakeCache:
    def __init__(self) -> None:
        self.data: dict[str, dict[str, Any]] = {}

    def get(self, key: str) -> dict[str, dict[str, Any]] | None:
        return self.data.get(key)

    def put(self, key: str, value: dict[str, dict[str, Any]]) -> None:
        self.data[key] = value


class FakeBudget:
    def __init__(self, units: int = 100) -> None:
        self.left = units

    def try_consume(self) -> bool:
        if self.left <= 0:
            return False
        self.left -= 1
        return True


class FakeProvider:
    def __init__(self, name: str = "p", *, json_out: dict[str, Any] | None = None,
                 step_out: str | ToolRequest = "text", fail: bool = False) -> None:
        self.name = name
        self._json, self._step, self._fail = json_out or {"ok": True}, step_out, fail
        self.json_calls: list[tuple[str, dict[str, Any], int]] = []
        self.step_calls: list[tuple[str, list[dict[str, Any]], int]] = []

    def generate_json(self, prompt: str, schema: dict[str, Any], max_output_tokens: int) -> dict[str, Any]:
        self.json_calls.append((prompt, schema, max_output_tokens))
        if self._fail:
            raise RuntimeError("boom")
        return self._json

    def generate_step(self, prompt: str, tools: list[dict[str, Any]], 
                      max_output_tokens: int) -> str | ToolRequest:
        self.step_calls.append((prompt, tools, max_output_tokens))
        if self._fail:
            raise RuntimeError("boom")
        return self._step


def make(providers: list[FakeProvider], cache: FakeCache | None = None,
         budget: FakeBudget | None = None) -> LLMGateway:
    return LLMGateway(providers, cache or FakeCache(), budget or FakeBudget())  # type: ignore[arg-type]


def test_json_cache_hit_skips_provider_and_budget() -> None:
    cache, budget, p = FakeCache(), FakeBudget(1), FakeProvider()
    gw = make([p], cache, budget)
    assert gw.generate_json("a", SCHEMA, "k") == {"ok": True}
    assert gw.generate_json("a", SCHEMA, "k") == {"ok": True}
    assert len(p.json_calls) == 1
    assert budget.left == 0  # one unit for two calls


def test_step_text_is_returned_as_str_and_cached() -> None:
    p = FakeProvider(step_out='{"category": null}')
    gw = make([p])
    assert gw.generate_step("a", TOOLS, "k") == '{"category": null}'
    assert gw.generate_step("a", TOOLS, "k") == '{"category": null}'
    assert len(p.step_calls) == 1


def test_tool_request_survives_the_cache() -> None:
    cache = FakeCache()
    first = make([FakeProvider(step_out=ToolRequest("get_receiver_fingerprint"))], cache)
    assert first.generate_step("a", TOOLS, "k") == ToolRequest("get_receiver_fingerprint")
    second = make([FakeProvider(fail=True)], cache)  # would fail if it reached the provider
    assert second.generate_step("a", TOOLS, "k") == ToolRequest("get_receiver_fingerprint")


def test_json_and_step_with_same_key_do_not_collide() -> None:
    cache, p = FakeCache(), FakeProvider(json_out={"j": 1}, step_out="s")
    gw = make([p], cache)
    assert gw.generate_json("a", SCHEMA, "k") == {"j": 1}
    assert gw.generate_step("a", TOOLS, "k") == "s"
    assert set(cache.data) == {"json:k", "step:k"}


def test_second_provider_answers_when_first_fails() -> None:
    bad, good = FakeProvider("gemini", fail=True), FakeProvider("bedrock", json_out={"from": "b"})
    assert make([bad, good]).generate_json("a", SCHEMA, "k") == {"from": "b"}
    assert len(bad.json_calls) == 1 and len(good.json_calls) == 1


def test_failover_costs_one_budget_unit() -> None:
    budget = FakeBudget(5)
    make([FakeProvider(fail=True), FakeProvider()], budget=budget).generate_json("a", SCHEMA, "k")
    assert budget.left == 4


def test_all_providers_fail_raises_and_caches_nothing() -> None:
    cache = FakeCache()
    gw = make([FakeProvider("a", fail=True), FakeProvider("b", fail=True)], cache)
    with pytest.raises(AIUnavailableError):
        gw.generate_json("a", SCHEMA, "k")
    with pytest.raises(AIUnavailableError):
        gw.generate_step("a", TOOLS, "k")
    assert cache.data == {}


def test_no_providers_raises() -> None:
    with pytest.raises(AIUnavailableError):
        make([]).generate_json("a", SCHEMA, "k")


def test_daily_cap_blocks_provider_call() -> None:
    p = FakeProvider()
    gw = make([p], budget=FakeBudget(0))
    with pytest.raises(AIUnavailableError, match="cap"):
        gw.generate_json("a", SCHEMA, "k")
    assert p.json_calls == []


def test_cap_still_serves_cached_answers() -> None:
    cache, p = FakeCache(), FakeProvider()
    make([p], cache, FakeBudget(1)).generate_json("a", SCHEMA, "k")
    capped = make([p], cache, FakeBudget(0))
    assert capped.generate_json("a", SCHEMA, "k") == {"ok": True}


def test_provider_gets_prompt_schema_tools_and_token_cap() -> None:
    p = FakeProvider()
    gw = make([p])
    gw.generate_json("prompt-1", SCHEMA, "k1")
    gw.generate_step("prompt-2", TOOLS, "k2")
    assert p.json_calls == [("prompt-1", SCHEMA, MAX_OUTPUT_TOKENS)]
    assert p.step_calls == [("prompt-2", TOOLS, MAX_OUTPUT_TOKENS)]