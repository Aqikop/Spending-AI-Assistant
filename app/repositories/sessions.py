"""SessionRepo: create a session's sandbox from the demo data, and delete it.
 
Not in the original stub list: no repo owned session creation, but every per-session table has
a foreign key to `sessions`, so nothing can be saved before this runs.
"""
 
from __future__ import annotations
 
from pathlib import Path
 
from app.repositories.db import get_conn
 
_TXN_COLS = (
    "transaction_id, timestamp, amount, channel, receiver_id, transaction_json, state, "
    "category, is_suggested, source, confidence, decision_json, bundle_json"
)
 
 
class SessionRepo:
    def __init__(self, path: Path | None = None) -> None:
        self._path = path
 
    def ensure(self, session_id: str) -> bool:
        """Create the session if new: profile, demo history, user memory, in one transaction.
        Returns True if it was created. Safe under concurrent first requests."""
        with get_conn(self._path) as conn:
            cur = conn.execute(
                "INSERT OR IGNORE INTO sessions (session_id) VALUES (?)", (session_id,)
            )
            if cur.rowcount == 0:
                return False
            conn.execute(
                "INSERT INTO profiles SELECT ?, user_id, display_name, monthly_income "
                "FROM demo_user",
                (session_id,),
            )
            conn.execute(
                f"INSERT INTO transactions (session_id, {_TXN_COLS}) "
                f"SELECT ?, {_TXN_COLS} FROM demo_transactions",
                (session_id,),
            )
            conn.execute(  # latest USER_LABELED row per receiver wins
                "INSERT OR REPLACE INTO user_memory SELECT ?, receiver_id, category "
                "FROM demo_transactions WHERE state = 'USER_LABELED' ORDER BY timestamp",
                (session_id,),
            )
            return True
 
    def delete(self, session_id: str) -> None:
        """Removes every per-session row (ON DELETE CASCADE). Reset = delete, then ensure."""
        with get_conn(self._path) as conn:
            conn.execute("DELETE FROM sessions WHERE session_id = ?", (session_id,))