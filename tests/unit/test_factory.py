"""build_engine, build_gateway, build_advice_generator: the one place RUN_MODE is read."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

from app.advice.generator import LiveAdviceGenerator, ReplayAdviceGenerator, build_advice_generator
from app.config import Settings, get_settings
from app.domain.errors import AIRequiredError
from app.engines.factory import build_engine, build_gateway, shared_gateway
from app.engines.live import LiveEngine
from app.engines.replay import ReplayEngine


@pytest.fixture
def env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[pytest.MonkeyPatch]:
    monkeypatch.setenv("RECORDED_DIR", str(tmp_path))
    get_settings.cache_clear()
    shared_gateway.cache_clear()
    yield monkeypatch
    get_settings.cache_clear()
    shared_gateway.cache_clear()


def go_live(env: pytest.MonkeyPatch) -> None:
    env.setenv("RUN_MODE", "live")
    env.setenv("LLM_PROVIDER_ORDER", "gemini")
    env.setenv("GEMINI_MODEL", "some-model")
    env.setenv("GEMINI_API_KEY", "fake-key")


def test_replay_builds_replay_objects_on_the_recorded_dir(env: pytest.MonkeyPatch) -> None:
    assert isinstance(build_engine("replay"), ReplayEngine)
    assert isinstance(build_advice_generator("replay"), ReplayAdviceGenerator)


def test_replay_with_nothing_recorded_asks_for_ai(env: pytest.MonkeyPatch) -> None:
    # Empty RECORDED_DIR: the replay objects exist, but they never guess.
    with pytest.raises(AIRequiredError):
        build_advice_generator("replay").generate(None, [])  # type: ignore[arg-type]


def test_live_builds_live_objects(env: pytest.MonkeyPatch) -> None:
    go_live(env)
    assert isinstance(build_engine("live"), LiveEngine)
    assert isinstance(build_advice_generator("live"), LiveAdviceGenerator)


def test_gateway_has_one_gemini_provider(env: pytest.MonkeyPatch) -> None:
    go_live(env)
    gw = build_gateway(get_settings())
    assert [p.name for p in gw._providers] == ["gemini"]


def test_live_without_a_gemini_key_fails_loudly(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    s = Settings(_env_file=None, RUN_MODE="live", LLM_PROVIDER_ORDER="gemini",  # type: ignore[call-arg]
                 GEMINI_MODEL="some-model")
    with pytest.raises(RuntimeError, match="GEMINI_API_KEY"):
        build_gateway(s)