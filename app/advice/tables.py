"""Category table and summary builder (pure, no I/O)."""

from __future__ import annotations

from collections import Counter
from typing import TYPE_CHECKING

from app.domain.categories import Category, is_cuttable
from app.domain.models import AdviceSummary, CategoryRow, LabeledTransaction
from app.domain.states import State

if TYPE_CHECKING:
    from app.config import Settings


def in_month(
    items: list[LabeledTransaction], year: int, month: int
) -> list[LabeledTransaction]:
    """Same calendar month rule as LabelingService.spending_summary."""
    return [
        i for i in items
        if (i.transaction.timestamp.year, i.transaction.timestamp.month) == (year, month)
    ]


def unclassified_share(items: list[LabeledTransaction]) -> float:
    """Share of items (by count) still waiting for a category."""
    if not items:
        return 0.0
    return round(sum(i.state is State.UNCLASSIFIED for i in items) / len(items), 4)


def has_enough_data(items: list[LabeledTransaction], settings: Settings) -> bool:
    """`items` are this month's. Enough labeled ones, and not too many still unclassified."""
    labeled = sum(i.state is not State.UNCLASSIFIED for i in items)
    return (
        labeled >= settings.ADVICE_MIN_LABELED
        and unclassified_share(items) <= settings.ADVICE_MAX_UNCLASSIFIED_SHARE
    )


def _totals(items: list[LabeledTransaction]) -> Counter[Category]:
    totals: Counter[Category] = Counter()
    for i in items:
        totals[i.category or Category.OTHER] += i.transaction.amount  # unclassified counts as Other
    return totals


def build_category_table(
    this_month: list[LabeledTransaction], last_month: list[LabeledTransaction], income: int
) -> list[CategoryRow]:
    """One row per category with spend this month, biggest first."""
    now, before = _totals(this_month), _totals(last_month)
    return [
        CategoryRow(
            category=c,
            total=t,
            share_of_income=round(t / income, 4) if income else 0.0,
            change_vs_last_month=round(t / before[c] - 1, 4) if before[c] else None,
            cuttable=is_cuttable(c),
        )
        for c, t in now.most_common()
    ]


def build_advice_summary(
    income: int, table: list[CategoryRow], unclassified: float
) -> AdviceSummary:
    return AdviceSummary(
        monthly_income=income,
        total_spent=sum(r.total for r in table),
        categories=table,
        unclassified_share=unclassified,
    )
