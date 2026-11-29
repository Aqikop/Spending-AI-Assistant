"""TransactionRepo: a session's labeled transactions. Every call takes a session_id."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

from app.domain.models import Decision, EvidenceBundle, LabeledTransaction, TransactionIn
from app.domain.states import Confidence, Source, State
from app.repositories.db import get_conn

# `list` is also a method name here, and mypy then reads `list[...]` inside the class as the
# method. Annotations use this alias instead.
Items = list[LabeledTransaction]

_COLS = (
    "session_id, transaction_id, timestamp, amount, channel, receiver_id, transaction_json, "
    "state, category, is_suggested, source, confidence, decision_json, bundle_json"
)


def _confidence(item: LabeledTransaction) -> str:
    """The column is NOT NULL but the model has no such field. Only an AI row carries a level."""
    if item.source is not Source.AI:
        return Confidence.HIGH.value
    decision = item.decision
    return (decision.confidence if decision and decision.confidence else Confidence.LOW).value


def _item(row: sqlite3.Row) -> LabeledTransaction:
    return LabeledTransaction(
        transaction=TransactionIn.model_validate_json(row["transaction_json"]),
        state=row["state"],
        category=row["category"],
        is_suggested=bool(row["is_suggested"]),
        source=row["source"],
        decision=(
            Decision.model_validate_json(row["decision_json"]) if row["decision_json"] else None
        ),
    )


class TransactionRepo:
    def __init__(self, db_path: Path | None = None) -> None:
        self._db = db_path

    def save(
        self, session_id: str, item: LabeledTransaction, bundle: EvidenceBundle | None = None
    ) -> None:
        """Insert or replace. The session row must exist (foreign key)."""
        t = item.transaction
        values = (
            session_id,
            t.transaction_id,
            # shortcut: text order equals time order only for one UTC offset (+07:00), switch
            # to UTC here if a client ever sends another offset.
            t.timestamp.isoformat(),
            t.amount,
            t.channel,
            t.receiver.receiver_id,
            t.model_dump_json(),
            item.state.value,
            item.category.value if item.category else None,
            int(item.is_suggested),
            item.source.value,
            _confidence(item),
            item.decision.model_dump_json() if item.decision else None,
            bundle.model_dump_json() if bundle else None,
        )
        marks = ", ".join("?" * len(values))
        with get_conn(self._db) as conn:
            conn.execute(f"INSERT OR REPLACE INTO transactions ({_COLS}) VALUES ({marks})", values)

    def get(self, session_id: str, transaction_id: str) -> LabeledTransaction | None:
        found = self._fetch(session_id, "AND transaction_id = ?", transaction_id)
        return found[0] if found else None

    def get_bundle(self, session_id: str, transaction_id: str) -> EvidenceBundle | None:
        """None when no AI step ran for this transaction."""
        with get_conn(self._db) as conn:
            row = conn.execute(
                "SELECT bundle_json, receiver_id FROM transactions "
                "WHERE session_id = ? AND transaction_id = ?",
                (session_id, transaction_id),
            ).fetchone()
        if row is None or row["bundle_json"] is None:
            return None
        data = json.loads(row["bundle_json"])
        data["transaction"]["receiver_id"] = row["receiver_id"]  # excluded from the JSON by design
        return EvidenceBundle.model_validate(data)

    def list(self, session_id: str) -> Items:
        return self._fetch(session_id)

    def list_labeled(self, session_id: str) -> Items:
        return self._fetch(session_id, "AND state != ?", State.UNCLASSIFIED.value)

    def list_unclassified(self, session_id: str) -> Items:
        return self._fetch(session_id, "AND state = ?", State.UNCLASSIFIED.value)

    def delete_session(self, session_id: str) -> None:
        with get_conn(self._db) as conn:
            conn.execute("DELETE FROM transactions WHERE session_id = ?", (session_id,))

    def _fetch(self, session_id: str, where: str = "", *args: Any) -> Items:
        """Newest first, which is the feed order."""
        sql = (
            f"SELECT * FROM transactions WHERE session_id = ? {where} "
            "ORDER BY timestamp DESC, transaction_id DESC"
        )
        with get_conn(self._db) as conn:
            return [_item(r) for r in conn.execute(sql, (session_id, *args)).fetchall()]
