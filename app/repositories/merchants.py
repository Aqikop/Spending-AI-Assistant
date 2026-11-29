"""MerchantRepo: merchant id and MCC lookup and listing. Read-only shared seed tables."""

from __future__ import annotations

from pathlib import Path

from app.domain.categories import Category
from app.domain.models import MccOut, MerchantOut
from app.repositories.db import get_conn


class MerchantRepo:
    def __init__(self, db_path: Path | None = None) -> None:
        self._db = db_path

    def lookup_merchant(self, merchant_id: str) -> Category | None:
        return self._category("merchants", "merchant_id", merchant_id)

    def lookup_mcc(self, mcc: str) -> Category | None:
        return self._category("mcc_codes", "mcc", mcc)

    def list_merchants(self) -> list[MerchantOut]:
        """Return all seeded MoMo merchants ordered alphabetically by name."""
        with get_conn(self._db) as conn:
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
        with get_conn(self._db) as conn:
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

    def _category(self, table: str, key: str, value: str) -> Category | None:
        with get_conn(self._db) as conn:
            row = conn.execute(f"SELECT category FROM {table} WHERE {key} = ?", (value,)).fetchone()
        return Category(row["category"]) if row else None
