from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

from app.config import get_settings


@pytest.fixture
def seeded(db: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    """The seeded `db` from tests/conftest.py, made the default database too (DB_PATH), for
    code that builds its repositories without a path, such as the API dependencies."""
    monkeypatch.setenv("DB_PATH", str(db))
    get_settings.cache_clear()
    yield db
    get_settings.cache_clear()
