"""Shared fixtures: a freshly seeded database file per test."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

from app.config import get_settings
from scripts.seed import seed_database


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
