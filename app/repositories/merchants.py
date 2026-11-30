"""MerchantRepo (read-only seed tables)."""
from __future__ import annotations
 
from pathlib import Path
 
from app.domain.categories import Category
from app.domain.models import MccOut, MerchantOut
from app.repositories.db import get_conn
 
 
class MerchantRepo:
    def __init__(self, path: Path | None = None) -> None:
        self._path = path

    def lookup_merchant(self, merchant_id: str) -> Category | None:
        return self._one("SELECT category FROM merchants WHERE merchant_id = ?", merchant_id)

    def lookup_mcc(self, mcc: str) -> Category | None:
        return self._one("SELECT category FROM mcc_codes WHERE mcc = ?", mcc)

    def list_merchants(self) -> list[MerchantOut]:
        """Return all seeded MoMo merchants ordered alphabetically by name."""
        with get_conn(self._path) as conn:
            rows = conn.execute(
                "SELECT merchant_id, name, category FROM merchants ORDER BY name, merchant_id"
            ).fetchall()
        return [
            MerchantOut(
                merchant_id=row["merchant_id"],
                name=row["name"],
                category=Category(row["category"]),
            )
            for row in rows
        ]

    def list_mcc(self) -> list[MccOut]:
        """Return all seeded MCC business types ordered by MCC code."""
        with get_conn(self._path) as conn:
            rows = conn.execute(
                "SELECT mcc, description, category FROM mcc_codes ORDER BY mcc"
            ).fetchall()
        return [
            MccOut(
                mcc=row["mcc"],
                description=row["description"],
                category=Category(row["category"]),
            )
            for row in rows
        ]

    def _one(self, sql: str, key: str) -> Category | None:
        with get_conn(self._path) as conn:
            row = conn.execute(sql, (key,)).fetchone()
        return Category(row["category"]) if row else None
