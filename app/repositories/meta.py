"""MetaRepo (read-only): facts about the seed itself, such as the demo clock."""

from __future__ import annotations

from datetime import date
from pathlib import Path

from app.repositories.db import get_conn


class MetaRepo:
    def __init__(self, db_path: Path | None = None) -> None:
        self._db = db_path

    def demo_today(self) -> date:
        """The fixed "now" of the demo (seed_meta). Anything that means today uses this, never
        the system clock."""
        with get_conn(self._db) as conn:
            row = conn.execute("SELECT value FROM seed_meta WHERE key = 'demo_today'").fetchone()
        if row is None:
            raise RuntimeError("no demo_today in the database: run `python -m scripts.seed`")
        return date.fromisoformat(row["value"])
