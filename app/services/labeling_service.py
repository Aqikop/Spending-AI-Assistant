"""Facade for Flow 1. The only entry point for label routes."""

from __future__ import annotations

from typing import TYPE_CHECKING

from app.domain.models import (
    LabeledTransaction,
    LabelIn,
    PendingItemOut,
    CategoryTotalOut,
    ScenarioOut,
    TransactionDetailOut,
    TransactionIn,
)

if TYPE_CHECKING:
    from app.pipeline.chain import Handler
    from app.repositories.crowd import CrowdRepo
    from app.repositories.memory import MemoryRepo
    from app.repositories.transactions import TransactionRepo
    from app.repositories.users import UserRepo


class LabelingService:
    def __init__(
        self,
        handlers: list[Handler],
        transactions: TransactionRepo,
        memory: MemoryRepo,
        crowd: CrowdRepo,
        users: UserRepo,
    ) -> None: ...

    def list_scenarios(self) -> list[ScenarioOut]: ...
    def run_scenario(self, session_id: str, scenario_id: str) -> LabeledTransaction: ...
    def label_transaction(self, session_id: str, txn: TransactionIn) -> LabeledTransaction:
        """Run the chain. Raises AIUnavailableError or AIRequiredError, and saves nothing then."""
        ...
    def list_transactions(self, session_id: str) -> list[LabeledTransaction]: ...
    def get_transaction_detail(self, session_id: str, transaction_id: str) -> TransactionDetailOut: ...
    def list_pending(self, session_id: str) -> list[PendingItemOut]: ...
    def apply_user_label(self, session_id: str, label: LabelIn) -> LabeledTransaction: ...
    def spending_summary(self, session_id: str) -> list[CategoryTotalOut]: ...
    def age_unclassified(self, session_id: str, days: int) -> list[LabeledTransaction]: ...
    def reset_session(self, session_id: str) -> None: ...
