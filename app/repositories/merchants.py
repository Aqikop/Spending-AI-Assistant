"""MerchantRepo: merchant id and MCC lookup. Read-only shared seed tables."""

from __future__ import annotations

from pathlib import Path

from app.domain.categories import Category
from app.repositories.db import get_conn


class MerchantRepo:
    def __init__(self, db_path: Path | None = None) -> None:
        self._db = db_path

    def lookup_merchant(self, merchant_id: str) -> Category | None:
        return self._category("merchants", "merchant_id", merchant_id)

    def lookup_mcc(self, mcc: str) -> Category | None:
        return self._category("mcc_codes", "mcc", mcc)

    def _category(self, table: str, key: str, value: str) -> Category | None:
        with get_conn(self._db) as conn:
            row = conn.execute(f"SELECT category FROM {table} WHERE {key} = ?", (value,)).fetchone()
        return Category(row["category"]) if row else None
