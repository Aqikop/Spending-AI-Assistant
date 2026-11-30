"""ScenarioRepo (read-only): the 4 seeded acceptance scenarios, for GET /scenarios and run."""
 
from __future__ import annotations
 
import sqlite3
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
