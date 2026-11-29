from __future__ import annotations

from pathlib import Path

import pytest

from scripts.seed import seed_database


@pytest.fixture
def seeded(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A seeded database with no sessions. DB_PATH points at it, so default repos use it too."""
    path = tmp_path / "t.db"
    seed_database(db_path=path)
    monkeypatch.setenv("DB_PATH", str(path))
    return path
