"""TransactionRepo: this session's labeled transactions (per session)."""
 
from __future__ import annotations
 
import builtins
import json
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
 
from app.domain.categories import Category
from app.domain.models import Decision, EvidenceBundle, LabeledTransaction, TransactionIn
from app.domain.states import Confidence, Source, State
from app.repositories.db import get_conn
 
# schema.sql: every timestamp column uses +07:00, so text order equals time order.
VN_TZ = timezone(timedelta(hours=7))
 
_UPSERT = """
INSERT INTO transactions (session_id, transaction_id, timestamp, amount, channel, receiver_id,
    transaction_json, state, category, is_suggested, source, confidence, decision_json, bundle_json)
VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
ON CONFLICT (session_id, transaction_id) DO UPDATE SET
    timestamp = excluded.timestamp, amount = excluded.amount, channel = excluded.channel,
    receiver_id = excluded.receiver_id, transaction_json = excluded.transaction_json,
    state = excluded.state, category = excluded.category, is_suggested = excluded.is_suggested,
    source = excluded.source, confidence = excluded.confidence,
    decision_json = excluded.decision_json,
    bundle_json = COALESCE(excluded.bundle_json, transactions.bundle_json)
"""
_SELECT = (
    "SELECT transaction_json, state, category, is_suggested, source, decision_json "
    "FROM transactions WHERE session_id = ?"
)
_ORDER = " ORDER BY timestamp DESC, transaction_id DESC"
 
 
def _vn_time(ts: datetime) -> str:
    """Column value only. transaction_json keeps the offset the input came with."""
    aware = ts if ts.tzinfo else ts.replace(tzinfo=VN_TZ)
    return aware.astimezone(VN_TZ).isoformat()
 
 
def _confidence(item: LabeledTransaction) -> Confidence:
    """Lookup, memory and user labels are certain. An AI label carries the guard's level."""
    if item.source is not Source.AI:
        return Confidence.HIGH
    if item.decision is None or item.decision.confidence is None:
        raise ValueError(f"{item.transaction.transaction_id}: AI label saved before the guard ran")
    return item.decision.confidence
 
 
def _bundle_json(bundle: EvidenceBundle) -> str:
    """receiver_id is excluded from model dumps (prompt privacy) but required to load again."""
    data = bundle.model_dump(mode="json")
    data["transaction"]["receiver_id"] = bundle.transaction.receiver_id
    return json.dumps(data, ensure_ascii=False)
 
 
def _row_to_item(row: sqlite3.Row) -> LabeledTransaction:
    return LabeledTransaction(
        transaction=TransactionIn.model_validate_json(row["transaction_json"]),
        state=State(row["state"]),
        category=Category(row["category"]) if row["category"] else None,
        is_suggested=bool(row["is_suggested"]),
        source=Source(row["source"]),
        decision=Decision.model_validate_json(row["decision_json"]) if row["decision_json"] else None,
    )
 
 
class TransactionRepo:
    # The method named `list` shadows the builtin inside this class, hence builtins.list below.
    def __init__(self, path: Path | None = None) -> None:
        self._path = path
 
    def save(
        self, session_id: str, item: LabeledTransaction, bundle: EvidenceBundle | None = None
    ) -> None:
        """Insert or replace by (session_id, transaction_id). A save without a bundle (a tap,
        aging) keeps the bundle stored earlier."""
        t = item.transaction
        params = (
            session_id, t.transaction_id, _vn_time(t.timestamp), t.amount, t.channel,
            t.receiver.receiver_id, t.model_dump_json(), item.state.value,
            item.category.value if item.category else None, int(item.is_suggested),
            item.source.value, _confidence(item).value,
            item.decision.model_dump_json() if item.decision else None,
            _bundle_json(bundle) if bundle else None,
        )
        with get_conn(self._path) as conn:
            conn.execute(_UPSERT, params)
 
    def get(self, session_id: str, transaction_id: str) -> LabeledTransaction | None:
        with get_conn(self._path) as conn:
            row = conn.execute(
                _SELECT + " AND transaction_id = ?", (session_id, transaction_id)
            ).fetchone()
        return _row_to_item(row) if row else None
 
    def get_bundle(self, session_id: str, transaction_id: str) -> EvidenceBundle | None:
        """The evidence bundle behind an AI label. None for lookup, memory and demo history."""
        with get_conn(self._path) as conn:
            row = conn.execute(
                "SELECT bundle_json FROM transactions WHERE session_id = ? AND transaction_id = ?",
                (session_id, transaction_id),
            ).fetchone()
        if row is None or row["bundle_json"] is None:
            return None
        return EvidenceBundle.model_validate_json(row["bundle_json"])
 
    def list(self, session_id: str) -> builtins.list[LabeledTransaction]:
        """Newest first."""
        return self._query(_SELECT + _ORDER, (session_id,))
 
    def list_labeled(self, session_id: str) -> builtins.list[LabeledTransaction]:
        """AUTO_LABELED (including suggested and aged) and USER_LABELED. Newest first."""
        sql = _SELECT + " AND state IN ('AUTO_LABELED', 'USER_LABELED')" + _ORDER
        return self._query(sql, (session_id,))
 
    def list_unclassified(self, session_id: str) -> builtins.list[LabeledTransaction]:
        """Oldest first, so aging and the tap batch see the longest-waiting items first."""
        sql = _SELECT + " AND state = 'UNCLASSIFIED' ORDER BY timestamp, transaction_id"
        return self._query(sql, (session_id,))
 
    def delete_session(self, session_id: str) -> None:
        with get_conn(self._path) as conn:
            conn.execute("DELETE FROM transactions WHERE session_id = ?", (session_id,))
 
    def _query(self, sql: str, params: tuple[str, ...]) -> builtins.list[LabeledTransaction]:
        with get_conn(self._path) as conn:
            return [_row_to_item(r) for r in conn.execute(sql, params).fetchall()]
