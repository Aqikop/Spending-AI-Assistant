"""Settings: defaults, env override, fail-fast validation."""
 
from __future__ import annotations
 
import pytest
from pydantic import ValidationError
 
from app.config import Settings, get_settings
 
 
def test_defaults_match_tech_stack_section_9() -> None:
    s = Settings(_env_file=None)  # type: ignore[call-arg]
    assert s.RUN_MODE == "replay"
    assert (s.SCORE_HIGH, s.SCORE_MEDIUM) == (0.80, 0.50)
    assert (s.MIN_SENDERS_HIGH, s.MIN_AGREEMENT_HIGH) == (15, 0.60)
    assert s.ADVICE_MAX_VOUCHERS == 3
    assert s.provider_order == ["gemini", "bedrock"]
 
 
def test_env_overrides(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SCORE_HIGH", "0.9")
    monkeypatch.setenv("LLM_PROVIDER_ORDER", "bedrock")
    get_settings.cache_clear()
    try:
        s = get_settings()
        assert s.SCORE_HIGH == 0.9
        assert s.provider_order == ["bedrock"]
    finally:
        get_settings.cache_clear()
 
 
def test_score_cutoffs_must_be_ordered() -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, SCORE_HIGH=0.5, SCORE_MEDIUM=0.6)  # type: ignore[call-arg]
 
 
def test_unknown_provider_rejected() -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, LLM_PROVIDER_ORDER="gemini,openai")  # type: ignore[call-arg]
 
 
def test_live_mode_needs_model_ids() -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, RUN_MODE="live")  # type: ignore[call-arg]
    s = Settings(  # type: ignore[call-arg]
        _env_file=None, RUN_MODE="live", LLM_PROVIDER_ORDER="gemini", GEMINI_MODEL="some-model"
    )
    assert s.RUN_MODE == "live"
 
 
def test_replay_mode_needs_no_keys() -> None:
    s = Settings(_env_file=None)  # type: ignore[call-arg]
    assert s.GEMINI_API_KEY is None