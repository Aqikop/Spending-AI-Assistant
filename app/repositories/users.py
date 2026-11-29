"""UserRepo: the session's profile, a copy of the demo user with editable income."""

from __future__ import annotations

from pathlib import Path

from app.domain.models import ProfileOut
from app.repositories.db import get_conn


class UserRepo:
    def __init__(self, db_path: Path | None = None) -> None:
        self._db = db_path

    def get_profile(self, session_id: str) -> ProfileOut:
        with get_conn(self._db) as conn:
            row = conn.execute(
                "SELECT display_name, monthly_income FROM profiles WHERE session_id = ?",
                (session_id,),
            ).fetchone()
        if row is None:
            raise KeyError(f"no profile for session {session_id!r}")
        return ProfileOut(display_name=row["display_name"], monthly_income=row["monthly_income"])

    def set_monthly_income(self, session_id: str, monthly_income: int) -> ProfileOut:
        with get_conn(self._db) as conn:
            conn.execute(
                "UPDATE profiles SET monthly_income = ? WHERE session_id = ?",
                (monthly_income, session_id),
            )
        return self.get_profile(session_id)  # raises KeyError for an unknown session

    def delete_session(self, session_id: str) -> None:
        with get_conn(self._db) as conn:
            conn.execute("DELETE FROM profiles WHERE session_id = ?", (session_id,))
