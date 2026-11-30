"""MemoryRepo (user memory): the category this user chose for a receiver. Per session."""
 
from __future__ import annotations
 
from pathlib import Path
 
from app.domain.categories import Category
from app.repositories.db import get_conn
 
 
class MemoryRepo:
    def __init__(self, path: Path | None = None) -> None:
        self._path = path
 
    def get_label(self, session_id: str, receiver_id: str) -> Category | None:
        with get_conn(self._path) as conn:
            row = conn.execute(
                "SELECT category FROM user_memory WHERE session_id = ? AND receiver_id = ?",
                (session_id, receiver_id),
            ).fetchone()
        return Category(row["category"]) if row else None
 
    def set_label(self, session_id: str, receiver_id: str, category: Category) -> None:
        """The latest tap wins."""
        with get_conn(self._path) as conn:
            conn.execute(
                "INSERT INTO user_memory (session_id, receiver_id, category) VALUES (?, ?, ?) "
                "ON CONFLICT (session_id, receiver_id) DO UPDATE SET category = excluded.category",
                (session_id, receiver_id, category.value),
            )
 
    def delete_session(self, session_id: str) -> None:
        with get_conn(self._path) as conn:
            conn.execute("DELETE FROM user_memory WHERE session_id = ?", (session_id,))
