"""LLMProvider protocol and LLMGateway (cache, budget, provider chain)."""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Protocol

from app.domain.errors import AIUnavailableError

if TYPE_CHECKING:
    from app.llm.budget import DailyBudget
    from app.llm.cache import ResponseCache

log = logging.getLogger(__name__)

# Module constant, not a config key (section 9 has no such key). Gemini may count thinking
# tokens inside this cap, so keep it generous and check on the first live runs.
MAX_OUTPUT_TOKENS = 1024


@dataclass(frozen=True)
class ToolRequest:
    """The model asked to run a tool instead of answering. The AI sends no arguments."""
    name: str


class LLMProvider(Protocol):
    name: str

    def generate_json(self, prompt: str, schema: dict[str, Any], max_output_tokens: int) -> dict[str, Any]:
        """Schema mode, no tools. Used for call 2 and for advice."""
        ...

    def generate_step(self, prompt: str, tools: list[dict[str, Any]], max_output_tokens: int) -> str | ToolRequest:
        """Tools on, no schema. Returns plain text, or a ToolRequest. Used for call 1."""
        ...


class LLMGateway:
    def __init__(self, providers: list[LLMProvider], cache: ResponseCache, budget: DailyBudget) -> None:
        self._providers = providers
        self._cache = cache
        self._budget = budget

    def generate_json(self, prompt: str, schema: dict[str, Any], cache_key: str) -> dict[str, Any]:
        return self._run(
            "json:" + cache_key,
            lambda p: p.generate_json(prompt, schema, MAX_OUTPUT_TOKENS),
        )

    def invalidate_json(self, cache_key: str) -> None:
        self._cache.delete("json:" + cache_key)

    def generate_step(self, prompt: str, tools: list[dict[str, Any]], cache_key: str) -> str | ToolRequest:
        def call(p: LLMProvider) -> dict[str, Any]:
            out = p.generate_step(prompt, tools, MAX_OUTPUT_TOKENS)
            return {"tool": out.name} if isinstance(out, ToolRequest) else {"text": out}

        stored = self._run("step:" + cache_key, call)
        return ToolRequest(stored["tool"]) if "tool" in stored else stored["text"]

    def _run(self, key: str, call: Callable[[LLMProvider], dict[str, Any]]) -> dict[str, Any]:
        """cache -> daily cap -> provider chain -> AIUnavailableError."""
        hit = self._cache.get(key)
        if hit is not None:
            return hit
        if not self._budget.try_consume():
            raise AIUnavailableError("daily AI call cap reached")
        for provider in self._providers:
            try:
                value = call(provider)
            except Exception as exc:  # noqa: BLE001 — SDK error types differ per provider, catch at this boundary
                log.warning("provider %s failed: %s", provider.name, exc)
                continue
            self._cache.put(key, value)
            return value
        raise AIUnavailableError("every AI provider failed")