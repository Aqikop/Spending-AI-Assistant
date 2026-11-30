"""CrowdRepo (seed aggregates plus session overlay).
 
Seed rows describe OTHER senders. Each overlay row is one promoted tap: one extra sender with
one label. Shares are count / distinct_senders, so unlabeled senders lower every share.
"""
 
from __future__ import annotations
 
import json
from collections import Counter
from pathlib import Path
 
from app.domain.categories import Category
from app.domain.models import CrowdStats
from app.repositories.db import get_conn
 
 
class CrowdRepo:
    def __init__(self, path: Path | None = None) -> None:
        self._path = path
 
    def get_stats(self, session_id: str, receiver_id: str) -> CrowdStats | None:
        """Seed data plus this session's overlay. None when neither has this receiver."""
        with get_conn(self._path) as conn:
            base = conn.execute(
                "SELECT * FROM crowd_aggregates WHERE receiver_id = ?", (receiver_id,)
            ).fetchone()
            overlay = conn.execute(
                "SELECT category FROM crowd_overlay WHERE session_id = ? AND receiver_id = ?",
                (session_id, receiver_id),
            ).fetchall()
        if base is None and not overlay:
            return None
 
        counts: Counter[Category] = Counter()
        senders = len(overlay)
        if base is not None:
            senders += base["distinct_senders"]
            counts.update({Category(k): v for k, v in json.loads(base["label_counts"]).items()})
        counts.update(Category(r["category"]) for r in overlay)
 
        return CrowdStats(
            distinct_senders=senders,
            label_distribution={c: round(n / senders, 4) for c, n in counts.most_common()},
            typical_amount_range=(
                (base["typical_amount_min"], base["typical_amount_max"]) if base else None
            ),
            peak_hours=json.loads(base["peak_hours"]) if base else [],
            message_keywords=json.loads(base["message_keywords"]) if base else {},
        )
 
    def add_tap(self, session_id: str, receiver_id: str, sender_id: str, category: Category) -> None:
        """Call only after the promotion rule passed. One sender counts once; a re-tap replaces."""
        with get_conn(self._path) as conn:
            conn.execute(
                "INSERT INTO crowd_overlay (session_id, receiver_id, sender_id, category) "
                "VALUES (?, ?, ?, ?) ON CONFLICT (session_id, receiver_id, sender_id) "
                "DO UPDATE SET category = excluded.category",
                (session_id, receiver_id, sender_id, category.value),
            )
 
    def delete_session(self, session_id: str) -> None:
        with get_conn(self._path) as conn:
            conn.execute("DELETE FROM crowd_overlay WHERE session_id = ?", (session_id,))
