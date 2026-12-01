"""Facade for Flow 1. The only entry point for label routes."""

from __future__ import annotations

from collections import Counter
from typing import TYPE_CHECKING
from uuid import uuid4

from app.domain.categories import Category
from app.domain.models import (
    CategoryTotalOut,
    LabeledTransaction,
    LabelIn,
    PendingItemOut,
    PipelineContext,
    ScenarioOut,
    TransactionDetailOut,
    TransactionIn,
)
from app.pipeline.chain import run_chain
from app.services.errors import NotFoundError

if TYPE_CHECKING:
    from app.pipeline.chain import Handler
    from app.repositories.crowd import CrowdRepo
    from app.repositories.memory import MemoryRepo
    from app.repositories.meta import MetaRepo
    from app.repositories.scenarios import ScenarioRepo
    from app.repositories.sessions import SessionRepo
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
        sessions: SessionRepo,
        scenarios: ScenarioRepo,
        meta: MetaRepo,
    ) -> None:
        self._handlers = handlers
        self._transactions = transactions
        self._memory = memory
        self._crowd = crowd
        self._users = users
        self._sessions = sessions
        self._scenarios = scenarios
        self._meta = meta

    def list_scenarios(self) -> list[ScenarioOut]:
        return self._scenarios.list_all()

    def run_scenario(self, session_id: str, scenario_id: str) -> LabeledTransaction:
        scenario = self._scenarios.get(scenario_id)
        if scenario is None:
            raise NotFoundError(f"unknown scenario {scenario_id!r}")
        txn = scenario.transaction  # fresh id each run, so the button can be pressed again
        fresh_id = f"{txn.transaction_id}_{uuid4().hex[:8]}"
        txn = txn.model_copy(update={"transaction_id": fresh_id})
        return self.label_transaction(session_id, txn)

    def label_transaction(self, session_id: str, txn: TransactionIn) -> LabeledTransaction:
        """Run the chain. Raises AIUnavailableError or AIRequiredError, and saves nothing then."""
    def list_transactions(self, session_id: str) -> list[LabeledTransaction]: ...
    def get_transaction_detail(self, session_id: str, transaction_id: str) -> TransactionDetailOut: ...
    def list_pending(self, session_id: str) -> list[PendingItemOut]: ...
    def apply_user_label(self, session_id: str, label: LabelIn) -> LabeledTransaction: ...
    def spending_summary(self, session_id: str) -> list[CategoryTotalOut]: ...
    def age_unclassified(self, session_id: str, days: int) -> list[LabeledTransaction]: ...
    def reset_session(self, session_id: str) -> None: ...
