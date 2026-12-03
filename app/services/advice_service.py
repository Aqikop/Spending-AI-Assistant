"""Facade for Flow 2 (advice and vouchers)."""

from __future__ import annotations

from datetime import date, timedelta
from typing import TYPE_CHECKING

from app.advice.tables import (
    build_advice_summary,
    build_category_table,
    has_enough_data,
    in_month,
    unclassified_share,
)
from app.advice.validator import validate_advice
from app.domain.errors import AIUnavailableError
from app.domain.models import AdviceOut, ProfileIn, ProfileOut, VoucherOut

if TYPE_CHECKING:
    from app.advice.generator import AdviceGenerator
    from app.config import Settings
    from app.repositories.meta import MetaRepo
    from app.repositories.transactions import TransactionRepo
    from app.repositories.users import UserRepo
    from app.repositories.vouchers import VoucherRepo


class AdviceService:
    def __init__(
        self,
        transactions: TransactionRepo,
        users: UserRepo,
        vouchers: VoucherRepo,
        generator: AdviceGenerator,
        settings: Settings,
        meta: MetaRepo,
    ) -> None:
        self._transactions = transactions
        self._users = users
        self._vouchers = vouchers
        self._generator = generator
        self._settings = settings
        self._meta = meta

    def get_advice(self, session_id: str, month: str | None = None) -> AdviceOut:
        """Data check, build table and summary, generate, validate. If validation rejects,
        generate once more, then raise AIUnavailableError."""
        ref = self._meta.demo_today()
        if month is not None:
            year_s, mon_s = month.split("-", 1)
            ref = date(int(year_s), int(mon_s), 1)
        last = ref.replace(day=1) - timedelta(days=1)  # any day of last month
        items = self._transactions.list(session_id)
        this_month = in_month(items, ref.year, ref.month)
        if not has_enough_data(this_month, self._settings):
            return AdviceOut(status="not_enough_data")
        income = self._users.get_profile(session_id).monthly_income
        table = build_category_table(this_month, in_month(items, last.year, last.month), income)
        summary = build_advice_summary(income, table, unclassified_share(this_month))
        vouchers = self._vouchers.list_all()
        invalidate = getattr(self._generator, "invalidate", None)
        for _ in range(2):
            draft = self._generator.generate(summary, vouchers)
            if not validate_advice(draft, summary, vouchers, self._settings):
                why = {p.voucher_id: p.why for p in draft.vouchers}
                return AdviceOut(
                    status="ok",
                    table=table,
                    cut_categories=draft.cut_categories,
                    advice=draft.advice,
                    management_tips=draft.management_tips,
                    vouchers=[
                        v.model_copy(update={"why": why[v.voucher_id]})
                        for v in vouchers if v.voucher_id in why
                    ],
                )
            if callable(invalidate):
                invalidate(summary, vouchers)
        raise AIUnavailableError("advice failed validation twice")

    def list_vouchers(self) -> list[VoucherOut]:
        return self._vouchers.list_all()

    def get_profile(self, session_id: str) -> ProfileOut:
        return self._users.get_profile(session_id)

    def update_profile(self, session_id: str, profile: ProfileIn) -> ProfileOut:
        return self._users.set_monthly_income(session_id, profile.monthly_income)
