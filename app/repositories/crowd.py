"""CrowdRepo: seed crowd aggregates plus this session's promoted taps."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from app.domain.categories import Category
from app.domain.models import CrowdStats
from app.repositories.db import get_conn


class CrowdRepo:
    def __init__(self, db_path: Path | None = None) -> None:
        self._db = db_path

    def get_stats(self, session_id: str, receiver_id: str) -> CrowdStats | None:
        """Seed counts plus this session's taps (one sender, one label each).
        Shares are counts over ALL distinct senders, so the unlabeled share is implied.
        None when nobody has paid this receiver."""
        with get_conn(self._db) as conn:
            base = conn.execute(
                "SELECT * FROM crowd_aggregates WHERE receiver_id = ?", (receiver_id,)
            ).fetchone()
            taps = conn.execute(
                "SELECT category, COUNT(*) AS n FROM crowd_overlay "
                "WHERE session_id = ? AND receiver_id = ? GROUP BY category",
                (session_id, receiver_id),
            ).fetchall()
        counts: Counter[str] = Counter(json.loads(base["label_counts"])) if base else Counter()
        counts.update({r["category"]: r["n"] for r in taps})
        senders = (base["distinct_senders"] if base else 0) + sum(r["n"] for r in taps)
        if senders == 0:
            return None
        return CrowdStats(
            distinct_senders=senders,
            label_distribution={Category(k): n / senders for k, n in counts.items()},
            typical_amount_range=(
                (base["typical_amount_min"], base["typical_amount_max"]) if base else None
            ),
            peak_hours=json.loads(base["peak_hours"]) if base else [],
            message_keywords=json.loads(base["message_keywords"]) if base else {},
        )

    def add_tap(
        self, session_id: str, receiver_id: str, sender_id: str, category: Category
    ) -> None:
        """One sender has one label per receiver, so a second tap replaces the first."""
        with get_conn(self._db) as conn:
            conn.execute(
                "INSERT OR REPLACE INTO crowd_overlay "
                "(session_id, receiver_id, sender_id, category) VALUES (?, ?, ?, ?)",
                (session_id, receiver_id, sender_id, category.value),
            )

    def delete_session(self, session_id: str) -> None:
        with get_conn(self._db) as conn:
            conn.execute("DELETE FROM crowd_overlay WHERE session_id = ?", (session_id,))
