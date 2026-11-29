"""VoucherRepo: the mock voucher list. Read-only shared seed table."""

from __future__ import annotations

from pathlib import Path

from app.domain.models import VoucherOut
from app.repositories.db import get_conn


class VoucherRepo:
    def __init__(self, db_path: Path | None = None) -> None:
        self._db = db_path

    def list_all(self) -> list[VoucherOut]:
        with get_conn(self._db) as conn:
            rows = conn.execute(
                "SELECT voucher_id, title, category FROM vouchers ORDER BY voucher_id"
            ).fetchall()
        return [VoucherOut(voucher_id=r["voucher_id"], title=r["title"], category=r["category"])
                for r in rows]
