"""build_engine(RUN_MODE): the only place that reads the mode."""

from __future__ import annotations

from functools import lru_cache

from app.config import Settings, get_settings
from app.engines.base import DecisionEngine
from app.engines.replay import ReplayEngine
from app.engines.tools import build_tool_registry
from app.llm.budget import DailyBudget
from app.llm.cache import ResponseCache
from app.llm.gateway import LLMGateway, LLMProvider
from app.llm.providers.gemini import GeminiProvider
from app.repositories.crowd import CrowdRepo


def build_gateway(settings: Settings) -> LLMGateway:
    """shortcut: Gemini only. Add Bedrock here once providers/bedrock.py has a real class."""
    providers: list[LLMProvider] = []
    if "gemini" in settings.provider_order:
        if settings.GEMINI_API_KEY is None:
            raise RuntimeError("RUN_MODE=live needs GEMINI_API_KEY set")
        providers.append(GeminiProvider(settings.GEMINI_API_KEY.get_secret_value(), settings.GEMINI_MODEL))
    return LLMGateway(providers, ResponseCache(), DailyBudget(settings.LLM_DAILY_CALL_CAP))


@lru_cache(maxsize=1)
def shared_gateway() -> LLMGateway:
    """One cache and one daily budget for the whole process. A gateway per request resets both."""
    return build_gateway(get_settings())


def build_engine(run_mode: str) -> DecisionEngine:
    settings = get_settings()
    if run_mode == "replay":
        return ReplayEngine(settings.RECORDED_DIR / "decisions")
    from app.engines.live import LiveEngine  # local import: only live mode needs it
    tools = build_tool_registry(CrowdRepo())
    return LiveEngine(shared_gateway(), tools, model_id=settings.GEMINI_MODEL)