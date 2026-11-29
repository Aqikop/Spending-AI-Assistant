"""ScenarioRepo (read-only seed facts): the 4 acceptance scenarios, and the demo clock."""
 
from __future__ import annotations
 
import sqlite3
from datetime import date
from pathlib import Path
 
from app.domain.models import ScenarioOut, TransactionIn
from app.repositories.db import get_conn
 
 
def _row(r: sqlite3.Row) -> ScenarioOut:
    return ScenarioOut(
        scenario_id=r["scenario_id"], title=r["title"], description=r["description"],
        transaction=TransactionIn.model_validate_json(r["transaction_json"]),
    )
 
 
class ScenarioRepo:
    def __init__(self, path: Path | None = None) -> None:
        self._path = path
 
    def list_all(self) -> list[ScenarioOut]:
        with get_conn(self._path) as conn:
            rows = conn.execute("SELECT * FROM scenarios ORDER BY position").fetchall()
        return [_row(r) for r in rows]
 
    def get(self, scenario_id: str) -> ScenarioOut | None:
        with get_conn(self._path) as conn:
            r = conn.execute(
                "SELECT * FROM scenarios WHERE scenario_id = ?", (scenario_id,)
            ).fetchone()
        return _row(r) if r else None

    def demo_today(self) -> date:
        """The fixed "now" of the demo (seed_meta). Anything that means today uses this, never
        the system clock."""
        with get_conn(self._path) as conn:
            row = conn.execute("SELECT value FROM seed_meta WHERE key = 'demo_today'").fetchone()
        if row is None:
            raise RuntimeError("no demo_today in the database: run `python -m scripts.seed`")
        return date.fromisoformat(row["value"])
