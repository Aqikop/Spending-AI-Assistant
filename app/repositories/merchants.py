"""MerchantRepo (read-only seed tables)."""
 
from __future__ import annotations
 
from pathlib import Path
 
from app.domain.categories import Category
from app.repositories.db import get_conn
 
 
class MerchantRepo:
    def __init__(self, path: Path | None = None) -> None:
        self._path = path
 
    def lookup_merchant(self, merchant_id: str) -> Category | None:
        return self._one("SELECT category FROM merchants WHERE merchant_id = ?", merchant_id)
 
    def lookup_mcc(self, mcc: str) -> Category | None:
        return self._one("SELECT category FROM mcc_codes WHERE mcc = ?", mcc)
 
    def _one(self, sql: str, key: str) -> Category | None:
        with get_conn(self._path) as conn:
            row = conn.execute(sql, (key,)).fetchone()
        return Category(row["category"]) if row else None
