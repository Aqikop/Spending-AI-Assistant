"""VoucherRepo (read-only mock vouchers)."""
 
from __future__ import annotations
 
from pathlib import Path
 
from app.domain.categories import Category
from app.domain.models import VoucherOut
from app.repositories.db import get_conn
 
 
class VoucherRepo:
    def __init__(self, path: Path | None = None) -> None:
        self._path = path
 
    def list_all(self) -> list[VoucherOut]:
        """`why` stays empty here; the advice flow fills it from the AI pick."""
        # TODO(conflict #5): add merchant_name, description, valid_until once VoucherOut has them.
        with get_conn(self._path) as conn:
            rows = conn.execute(
                "SELECT voucher_id, title, category FROM vouchers ORDER BY voucher_id"
            ).fetchall()
        return [
            VoucherOut(voucher_id=r["voucher_id"], title=r["title"], category=Category(r["category"]))
            for r in rows
        ]
