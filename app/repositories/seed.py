"""SeedRepo: the dataset a session starts from (demo history, scenarios, the demo clock)."""

from __future__ import annotations

import sqlite3
from datetime import date
from pathlib import Path

from app.domain.models import ScenarioOut, TransactionIn
from app.repositories.db import get_conn

_TXN_COLS = (
    "transaction_id, timestamp, amount, channel, receiver_id, transaction_json, state, "
    "category, is_suggested, source, confidence, decision_json, bundle_json"
)


def new_session(conn: sqlite3.Connection, session_id: str) -> bool:
    """Create the session with the demo history, profile and memory. False if it exists."""
    if not conn.execute(
        "INSERT OR IGNORE INTO sessions (session_id) VALUES (?)", (session_id,)
    ).rowcount:
        return False
    profile = conn.execute(
        "INSERT INTO profiles SELECT ?, user_id, display_name, monthly_income FROM demo_user",
        (session_id,),
    )
    if not profile.rowcount:  # raising rolls the session row back too
        raise RuntimeError("the database has no demo user: run `python -m scripts.seed` first")
    conn.execute(
        f"INSERT INTO transactions (session_id, {_TXN_COLS}) "
        f"SELECT ?, {_TXN_COLS} FROM demo_transactions",
        (session_id,),
    )
    conn.execute(  # the latest USER_LABELED row per receiver wins
        "INSERT OR REPLACE INTO user_memory SELECT ?, receiver_id, category FROM "
        "demo_transactions WHERE state = 'USER_LABELED' ORDER BY timestamp",
        (session_id,),
    )
    return True


class SeedRepo:
    def __init__(self, db_path: Path | None = None) -> None:
        self._db = db_path

    def ensure_session(self, session_id: str) -> None:
        """Idempotent. Safe when two first requests race: the INSERT OR IGNORE decides."""
        with get_conn(self._db) as conn:
            new_session(conn, session_id)

    def reset_session(self, session_id: str) -> None:
        """Delete everything the session owns (cascade), then reload the demo month. One
        transaction, so a failure leaves the old session untouched."""
        with get_conn(self._db) as conn:
            conn.execute("DELETE FROM sessions WHERE session_id = ?", (session_id,))
            new_session(conn, session_id)

    def list_scenarios(self) -> list[ScenarioOut]:
        with get_conn(self._db) as conn:
            rows = conn.execute(
                "SELECT scenario_id, title, description, transaction_json "
                "FROM scenarios ORDER BY position"
            ).fetchall()
        return [
            ScenarioOut(
                scenario_id=r["scenario_id"], title=r["title"], description=r["description"],
                transaction=TransactionIn.model_validate_json(r["transaction_json"]),
            )
            for r in rows
        ]

    def get_scenario(self, scenario_id: str) -> ScenarioOut | None:
        return next((s for s in self.list_scenarios() if s.scenario_id == scenario_id), None)

    def demo_today(self) -> date:
        """The fixed "now" of the demo. Everything that means today uses this, not the clock."""
        with get_conn(self._db) as conn:
            row = conn.execute("SELECT value FROM seed_meta WHERE key = 'demo_today'").fetchone()
        if row is None:
            raise RuntimeError("the database has no demo_today: run `python -m scripts.seed`")
        return date.fromisoformat(row["value"])
