"""Facade for Flow 1. The only entry point for label routes."""

from __future__ import annotations

from collections import Counter
from datetime import timedelta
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
from app.domain.states import Source, State
from app.pipeline.chain import run_chain
from app.pipeline.guard import should_promote, stats_with_tap
from app.services.errors import NotFoundError

if TYPE_CHECKING:
    from app.config import Settings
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
        settings: Settings,
    ) -> None:
        self._handlers = handlers
        self._transactions = transactions
        self._memory = memory
        self._crowd = crowd
        self._users = users
        self._sessions = sessions
        self._scenarios = scenarios
        self._meta = meta
        self._settings = settings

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
        """Run the chain. Raises AIUnavailableError, AIRequiredError or ChainIncompleteError,
        and saves nothing then.

        Nothing is saved on error because the save comes after the chain returns.
        """
        ctx = PipelineContext(session_id=session_id, transaction=txn)
        result = run_chain(ctx, self._handlers)  # handlers fill ctx in place, so ctx.bundle is set
        self._transactions.save(session_id, result, ctx.bundle)
        return result

    def list_transactions(self, session_id: str) -> list[LabeledTransaction]:
        return self._transactions.list(session_id)

    def get_transaction_detail(self, session_id: str, transaction_id: str) -> TransactionDetailOut:
        item = self._transactions.get(session_id, transaction_id)
        if item is None:
            raise NotFoundError(f"unknown transaction {transaction_id!r}")
        bundle = self._transactions.get_bundle(session_id, transaction_id)
        return TransactionDetailOut(labeled=item, bundle=bundle)

    def list_pending(self, session_id: str) -> list[PendingItemOut]:
        """UNCLASSIFIED items, most distinct senders first (oldest first on ties)."""
        out: list[PendingItemOut] = []
        for item in self._transactions.list_unclassified(session_id):
            stats = self._crowd.get_stats(session_id, item.transaction.receiver.receiver_id)
            buttons = item.decision.suggested_buttons if item.decision else []
            out.append(PendingItemOut(
                labeled=item, suggested_buttons=buttons,
                receiver_sender_count=stats.distinct_senders if stats else 0))
        return sorted(out, key=lambda p: -p.receiver_sender_count)  # sorted() is stable

    def apply_user_label(self, session_id: str, label: LabelIn) -> LabeledTransaction:
        """A tap always goes to user memory. It reaches the crowd only if the receiver's crowd
        data, with this tap included, passes the promotion rule."""
        item = self._transactions.get(session_id, label.transaction_id)
        if item is None:
            raise NotFoundError(f"unknown transaction {label.transaction_id!r}")
        receiver_id = item.transaction.receiver.receiver_id
        updated = item.model_copy(update={
            "state": State.USER_LABELED, "category": label.category,
            "is_suggested": False, "source": Source.USER})
        self._transactions.save(session_id, updated)
        self._memory.set_label(session_id, receiver_id, label.category)
        stats = stats_with_tap(self._crowd.get_stats(session_id, receiver_id), label.category)
        if should_promote(stats, label.category, self._settings):
            self._crowd.add_tap(
                session_id, receiver_id, item.transaction.sender.user_id, label.category)
        return updated

    def spending_summary(self, session_id: str) -> list[CategoryTotalOut]:
        """Totals per category for the month of demo_today. An UNCLASSIFIED item has no category
        yet, so it is not counted until aging gives it Other."""
        today = self._meta.demo_today()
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
        """Fast-forward the demo clock by `days`. Items waiting at least UNCLASSIFIED_AGING_DAYS
        become AUTO_LABELED, Other, is_suggested, and leave the pending list. Returns them."""
        now = self._meta.demo_today() + timedelta(days=days)
        wait = timedelta(days=self._settings.UNCLASSIFIED_AGING_DAYS)
        aged: list[LabeledTransaction] = []
        for item in self._transactions.list_unclassified(session_id):
            if item.transaction.timestamp.date() + wait > now:
                continue
            item = item.model_copy(update={
                "state": State.AUTO_LABELED, "category": Category.OTHER, "is_suggested": True})
            self._transactions.save(session_id, item)
            aged.append(item)
        return aged

    def reset_session(self, session_id: str) -> None:
        self._sessions.delete(session_id)
        self._sessions.ensure(session_id)  # reset = delete, then reload the demo month
