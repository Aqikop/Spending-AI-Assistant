"""UserRepo (demo user, monthly income). Per session."""
 
from __future__ import annotations
 
from pathlib import Path
 
from app.domain.models import ProfileOut
from app.repositories.db import get_conn
 
 
class UserRepo:
    def __init__(self, path: Path | None = None) -> None:
        self._path = path
 
    def get_profile(self, session_id: str) -> ProfileOut:
        """Raises LookupError if the session was never created (SessionRepo.ensure)."""
        with get_conn(self._path) as conn:
            row = conn.execute(
                "SELECT display_name, monthly_income FROM profiles WHERE session_id = ?",
                (session_id,),
            ).fetchone()
        if row is None:
            raise LookupError(f"no profile for session {session_id}")
        return ProfileOut(display_name=row["display_name"], monthly_income=row["monthly_income"])
 
    def set_monthly_income(self, session_id: str, monthly_income: int) -> ProfileOut:
        with get_conn(self._path) as conn:
            cur = conn.execute(
                "UPDATE profiles SET monthly_income = ? WHERE session_id = ?",
                (monthly_income, session_id),
            )
        if cur.rowcount == 0:
            raise LookupError(f"no profile for session {session_id}")
        return self.get_profile(session_id)
 
    def delete_session(self, session_id: str) -> None:
        with get_conn(self._path) as conn:
            conn.execute("DELETE FROM profiles WHERE session_id = ?", (session_id,))
