"""All thresholds and env vars. Keys listed in tech stack section 9.
 
Every key can be overridden by an env var of the same name (or a local .env file).
Defaults marked DRAFT are not final; the README must state the values we ship with.
"""
 
from __future__ import annotations
 
from functools import lru_cache
from pathlib import Path
from typing import Literal
 
from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
 
REPO_ROOT = Path(__file__).resolve().parents[1]
KNOWN_PROVIDERS = frozenset({"gemini", "bedrock"})
 
 
class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", frozen=True)
 
    # --- run mode and storage ---
    RUN_MODE: Literal["live", "replay"] = "replay"  # replay runs with zero keys (rule 13)
    DB_PATH: Path = REPO_ROOT / "data" / "app.db"
    RECORDED_DIR: Path = REPO_ROOT / "data" / "recorded"
 
    # --- LLM. Model ids are [Open] until the accounts are checked: no guessed defaults ---
    LLM_PROVIDER_ORDER: str = "gemini,bedrock"
    GEMINI_API_KEY: SecretStr | None = None
    GEMINI_MODEL: str = ""
    BEDROCK_MODEL_ID: str = ""
    BEDROCK_REGION: str = "ap-southeast-1"
    LLM_DAILY_CALL_CAP: int = Field(default=200, ge=1)  # DRAFT: set from the real free-tier limit
 
    # --- policy guard ---
    SCORE_HIGH: float = Field(default=0.80, ge=0, le=1)
    SCORE_MEDIUM: float = Field(default=0.50, ge=0, le=1)
    MIN_SENDERS_HIGH: int = Field(default=15, ge=0)
    MIN_AGREEMENT_HIGH: float = Field(default=0.60, ge=0, le=1)
    # Low-confidence caps (agreed A+C): fewer senders than MIN_SENDERS_ASK is always Low,
    # so the weak scenario is a code decision; top two shares closer than CONFLICT_MARGIN
    # count as conflicting.
    MIN_SENDERS_ASK: int = Field(default=10, ge=0)
    CONFLICT_MARGIN: float = Field(default=0.15, ge=0, le=1)
 
    # --- tap promotion into crowd data (DRAFT, lowered for the demo, see data/seed/README.md) ---
    PROMOTION_MIN_SENDERS: int = Field(default=6, ge=1)
    PROMOTION_MIN_AGREEMENT: float = Field(default=0.60, ge=0, le=1)
 
    # --- aging (DRAFT: the seed's aging demo assumes 7) ---
    UNCLASSIFIED_AGING_DAYS: int = Field(default=7, ge=1)
 
    # --- advice (DRAFT) ---
    ADVICE_MIN_LABELED: int = Field(default=20, ge=0)
    ADVICE_MAX_UNCLASSIFIED_SHARE: float = Field(default=0.30, ge=0, le=1)
    ADVICE_MAX_VOUCHERS: int = Field(default=3, ge=0)
 
    @property
    def provider_order(self) -> list[str]:
        return [p.strip() for p in self.LLM_PROVIDER_ORDER.split(",") if p.strip()]
 
    @model_validator(mode="after")
    def _check(self) -> Settings:
        if self.SCORE_MEDIUM >= self.SCORE_HIGH:
            raise ValueError("SCORE_MEDIUM must be below SCORE_HIGH")
        unknown = set(self.provider_order) - KNOWN_PROVIDERS
        if unknown:
            raise ValueError(f"unknown providers in LLM_PROVIDER_ORDER: {sorted(unknown)}")
        if self.RUN_MODE == "live":
            if not self.provider_order:
                raise ValueError("live mode needs at least one provider in LLM_PROVIDER_ORDER")
            missing = [p for p in self.provider_order if not self._model_for(p)]
            if missing:
                raise ValueError(f"live mode: no model id set for {missing}")
        return self
 
    def _model_for(self, provider: str) -> str:
        return self.GEMINI_MODEL if provider == "gemini" else self.BEDROCK_MODEL_ID
 
 
@lru_cache
def get_settings() -> Settings:
    """Read env vars and defaults once. Tests call get_settings.cache_clear() after changing env."""
    return Settings()