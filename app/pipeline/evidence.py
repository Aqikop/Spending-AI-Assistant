"""Evidence for the AI step: pure feature functions, the bundle builder, two chain handlers.

The first package carries no crowd data. That only reaches the AI through the tool.
"""

from __future__ import annotations

import re
import unicodedata
from collections import Counter
from datetime import datetime
from statistics import median
from typing import TYPE_CHECKING

from app.domain.categories import Category, allowed_categories
from app.domain.models import (
    AmountFeatures,
    EvidenceBundle,
    LabeledTransaction,
    PipelineContext,
    TimeFeatures,
    TransactionBlock,
    TransactionIn,
    UserContext,
)
from app.repositories.transactions import VN_TZ

if TYPE_CHECKING:
    from app.engines.base import DecisionEngine
    from app.repositories.transactions import TransactionRepo
    from app.repositories.users import UserRepo

_DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
# shortcut: fixed breakfast, lunch and dinner hours. Tune if the eval shows misses.
_MEAL_HOURS = (range(6, 9), range(11, 14), range(17, 20))

# "QUAN" (eatery) is left out on purpose: it is also a common given name.
_BUSINESS_WORDS = {
    "HKD": "household business", "CUA HANG": "shop", "TAP HOA": "grocery", "SIEU THI": "supermarket",
    "NHA HANG": "restaurant", "NHA THUOC": "pharmacy", "TRA SUA": "milk tea", "CAFE": "cafe",
    "COFFEE": "cafe", "SHOP": "shop", "TNHH": "company", "CONG TY": "company", "CTY": "company",
}


def _vn(ts: datetime) -> datetime:
    """Vietnam time. A naive timestamp counts as Vietnam time (astimezone would use the host's)."""
    return ts.astimezone(VN_TZ) if ts.tzinfo else ts.replace(tzinfo=VN_TZ)


def strip_sender_name(message: str, sender_name: str | None) -> str:
    """sender_name comes from the session profile. Removes it, then tidies the spaces."""
    if sender_name:
        message = re.sub(re.escape(sender_name), " ", message, flags=re.IGNORECASE)
    return " ".join(message.split())


def time_features(timestamp: datetime) -> TimeFeatures:
    t = _vn(timestamp)
    return TimeFeatures(
        hour=t.hour, weekday=_DAYS[t.weekday()],
        is_meal_window=any(t.hour in r for r in _MEAL_HOURS),
    )


def amount_features(amount: int, user_median: float | None) -> AmountFeatures:
    return AmountFeatures(vs_user_median=round(amount / user_median, 2) if user_median else None)


def _plain(name: str) -> str:
    """Upper case, no accents, only letters, digits and single spaces."""
    decomposed = unicodedata.normalize("NFD", name.replace("đ", "d").replace("Đ", "D"))
    letters = "".join(c for c in decomposed if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^A-Z0-9]+", " ", letters.upper()).split())


def name_clues(display_name: str) -> list[str]:
    padded = f" {_plain(display_name)} "  # whole words only: HKDAT is not HKD
    return [f"name has '{w}' ({meaning})" for w, meaning in _BUSINESS_WORDS.items() if f" {w} " in padded]


def _top_categories(history: list[LabeledTransaction], month: tuple[int, int], n: int = 3) -> list[Category]:
    spent: Counter[Category] = Counter()
    for item in history:
        t = _vn(item.transaction.timestamp)
        if item.category is not None and (t.year, t.month) == month:
            spent[item.category] += item.transaction.amount
    # Ties broken by name, so the same history always gives the same bundle (and cache key).
    return [c for c, _ in sorted(spent.items(), key=lambda kv: (-kv[1], kv[0]))[:n]]


class EvidenceBundleBuilder:
    def __init__(self, transactions: TransactionRepo, users: UserRepo) -> None:
        self._transactions = transactions
        self._users = users

    def build(self, session_id: str, txn: TransactionIn) -> EvidenceBundle:
        history = self._transactions.list(session_id)
        amounts = [i.transaction.amount for i in history]
        t = _vn(txn.timestamp)
        return EvidenceBundle(
            transaction=TransactionBlock(
                transaction_id=txn.transaction_id,
                amount=txn.amount,
                channel=txn.channel,
                receiver_display_name=txn.receiver.display_name,
                account_type_hint=txn.receiver.account_type_hint,
                transfer_message_clean=strip_sender_name(
                    txn.context.transfer_message, self._users.get_profile(session_id).display_name),
                receiver_id=txn.receiver.receiver_id,
            ),
            time_features=time_features(txn.timestamp),
            amount_features=amount_features(txn.amount, median(amounts) if amounts else None),
            name_clues=name_clues(txn.receiver.display_name),
            user_context=UserContext(top_categories_this_month=_top_categories(history, (t.year, t.month))),
            allowed_categories=allowed_categories(),
        )


class EvidenceHandler:
    def __init__(self, builder: EvidenceBundleBuilder) -> None:
        self._builder = builder

    def handle(self, ctx: PipelineContext) -> PipelineContext:
        ctx.bundle = self._builder.build(ctx.session_id, ctx.transaction)
        return ctx


class DecisionHandler:
    def __init__(self, engine: DecisionEngine) -> None:
        self._engine = engine

    def handle(self, ctx: PipelineContext) -> PipelineContext:
        if ctx.bundle is None:
            raise RuntimeError("DecisionHandler ran before EvidenceHandler")
        ctx.decision = self._engine.decide(ctx.session_id, ctx.bundle)
        return ctx