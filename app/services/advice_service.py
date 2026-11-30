"""Facade for Flow 2 (advice and vouchers)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from app.domain.models import AdviceOut, ProfileIn, ProfileOut, VoucherOut

if TYPE_CHECKING:
    from app.advice.generator import AdviceGenerator
    from app.config import Settings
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
    ) -> None: ...

    def get_advice(self, session_id: str) -> AdviceOut:
        """Data check, build table and summary, generate, validate. If validation rejects,
        generate once more, then raise AIUnavailableError."""
        ...

    def list_vouchers(self) -> list[VoucherOut]: ...

    def get_profile(self, session_id: str) -> ProfileOut: ...

    def update_profile(self, session_id: str, profile: ProfileIn) -> ProfileOut: ...
