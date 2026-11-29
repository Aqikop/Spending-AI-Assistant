"""Facade for Flow 1. The only entry point for label routes."""

from __future__ import annotations

from collections import Counter
from typing import TYPE_CHECKING
from uuid import uuid4

from app.domain.categories import Category
from app.domain.errors import NotFoundError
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

if TYPE_CHECKING:
    from app.pipeline.chain import Handler
    from app.repositories.crowd import CrowdRepo
    from app.repositories.memory import MemoryRepo
    from app.repositories.seed import SeedRepo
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
        seed: SeedRepo,
    ) -> None:
        self._handlers = handlers
        self._transactions = transactions
        self._memory = memory
        self._crowd = crowd
        self._users = users
        self._seed = seed

    def list_scenarios(self) -> list[ScenarioOut]:
        return self._seed.list_scenarios()

    def run_scenario(self, session_id: str, scenario_id: str) -> LabeledTransaction:
        scenario = self._seed.get_scenario(scenario_id)
        if scenario is None:
            raise NotFoundError(f"unknown scenario {scenario_id!r}")
        txn = scenario.transaction  # fresh id each run, so the button can be pressed again
        fresh_id = f"{txn.transaction_id}_{uuid4().hex[:8]}"
        txn = txn.model_copy(update={"transaction_id": fresh_id})
        return self.label_transaction(session_id, txn)

    def label_transaction(self, session_id: str, txn: TransactionIn) -> LabeledTransaction:
        """Run the chain. Raises AIUnavailableError or AIRequiredError, and saves nothing then.

        Nothing is saved on error because the save comes after the chain returns.
        """
        ctx = run_chain(PipelineContext(session_id=session_id, transaction=txn), self._handlers)
        assert ctx.result is not None  # run_chain raises instead of returning without a result
        self._transactions.save(session_id, ctx.result, ctx.bundle)
        return ctx.result

    def list_transactions(self, session_id: str) -> list[LabeledTransaction]:
        return self._transactions.list(session_id)

    def get_transaction_detail(self, session_id: str, transaction_id: str) -> TransactionDetailOut:
        item = self._transactions.get(session_id, transaction_id)
        if item is None:
            raise NotFoundError(f"unknown transaction {transaction_id!r}")
        bundle = self._transactions.get_bundle(session_id, transaction_id)
        return TransactionDetailOut(labeled=item, bundle=bundle)

    def list_pending(self, session_id: str) -> list[PendingItemOut]:
        raise NotImplementedError("WP6")

    def apply_user_label(self, session_id: str, label: LabelIn) -> LabeledTransaction:
        raise NotImplementedError("WP6")

    def spending_summary(self, session_id: str) -> list[CategoryTotalOut]:
        """Totals per category for the month of demo_today. An UNCLASSIFIED item has no category
        yet, so it is not counted until aging gives it Other."""
        today = self._seed.demo_today()
        totals: Counter[Category] = Counter()
        counts: Counter[Category] = Counter()
        for item in self._transactions.list(session_id):
            ts = item.transaction.timestamp
            if item.category is None or (ts.year, ts.month) != (today.year, today.month):
                continue
            totals[item.category] += item.transaction.amount
            counts[item.category] += 1
        return [
            CategoryTotalOut(category=c, total=t, count=counts[c]) for c, t in totals.most_common()
        ]

    def age_unclassified(self, session_id: str, days: int) -> list[LabeledTransaction]:
        raise NotImplementedError("WP6")

    def reset_session(self, session_id: str) -> None:
        self._seed.reset_session(session_id)
