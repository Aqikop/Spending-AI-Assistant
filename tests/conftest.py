"""Shared fixtures: a freshly seeded database file per test."""
 
from __future__ import annotations
 
from pathlib import Path
 
import pytest
 
from scripts.seed import seed_database
 
 
@pytest.fixture
def db(tmp_path: Path) -> Path:
    path = tmp_path / "test.db"
    seed_database(db_path=path)
    return path