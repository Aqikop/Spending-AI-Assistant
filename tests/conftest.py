"""Shared fixtures: a freshly seeded database file per test."""

from __future__ import annotations

import os
from collections.abc import Iterator
from pathlib import Path

import pytest

from app.config import get_settings
from scripts.seed import seed_database

_SETTINGS_ENV_VARS = [
    "RUN_MODE", "DB_PATH", "RECORDED_DIR",
    "LLM_PROVIDER_ORDER", "GEMINI_API_KEY", "GEMINI_MODEL",
    "BEDROCK_MODEL_ID", "BEDROCK_REGION", "LLM_DAILY_CALL_CAP",
    "SCORE_HIGH", "SCORE_MEDIUM", "MIN_SENDERS_HIGH", "MIN_AGREEMENT_HIGH",
    "MIN_SENDERS_ASK", "CONFLICT_MARGIN",
    "PROMOTION_MIN_SENDERS", "PROMOTION_MIN_AGREEMENT",
    "UNCLASSIFIED_AGING_DAYS",
    "ADVICE_MIN_LABELED", "ADVICE_MAX_UNCLASSIFIED_SHARE", "ADVICE_MAX_VOUCHERS",
]

# Module-level Settings() in test files (e.g. test_guard.py) is built at import time,
# before any fixture runs. conftest.py is imported first, so clear the shell's overrides here.
for _name in _SETTINGS_ENV_VARS:
    os.environ.pop(_name, None)


@pytest.fixture(autouse=True)
def _clean_settings_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Tests assume Settings() defaults unless a test explicitly overrides one env var.
    Without this, whatever the shell has exported (RUN_MODE=live, GEMINI_API_KEY, etc.,
    set earlier to run scripts/smoke_live.py or prewarm.py) leaks into every test, because
    _env_file=None only disables the .env file, not real OS environment variables."""
    for name in _SETTINGS_ENV_VARS:
        monkeypatch.delenv(name, raising=False)
    get_settings.cache_clear()


@pytest.fixture
def db(tmp_path: Path) -> Path:
    path = tmp_path / "test.db"
    seed_database(db_path=path)
    return path


@pytest.fixture
def seeded(db: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    """`db`, plus DB_PATH pointing at it, for code that builds its repos with no path
    (routes, deps). The settings cache is cleared on both sides so no test sees another's path."""
    monkeypatch.setenv("DB_PATH", str(db))
    get_settings.cache_clear()
    yield db
    get_settings.cache_clear()
