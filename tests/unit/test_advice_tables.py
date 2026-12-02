"""Pure functions in advice/tables.py."""

from __future__ import annotations

from app.advice.tables import (
    build_advice_summary,
    build_category_table,
    has_enough_data,
    in_month,
    unclassified_share,
)
from app.config import get_settings
from app.domain.categories import Category
from app.domain.models import LabeledTransaction
from app.domain.states import Source, State
from tests.unit.factories import make_txn

NOV, OCT = "2026-11-10T12:00:00+07:00", "2026-10-10T12:00:00+07:00"


def item(
    category: Category | None, amount: int = 100_000, ts: str = NOV, n: int = 0
) -> LabeledTransaction:
    return LabeledTransaction(
        transaction=make_txn(f"T{n}", timestamp=ts, amount=amount),
        state=State.USER_LABELED if category else State.UNCLASSIFIED,
        category=category, source=Source.USER,
    )


def test_in_month_keeps_only_that_calendar_month() -> None:
    items = [item(Category.TRANSPORT, ts=NOV), item(Category.TRANSPORT, ts=OCT)]
    assert len(in_month(items, 2026, 11)) == 1


def test_enough_data_needs_min_labeled_and_a_low_unclassified_share() -> None:
    s = get_settings()  # 20 labeled, 0.30 unclassified at most
    labeled = [item(Category.FOOD_DRINK) for _ in range(s.ADVICE_MIN_LABELED)]
    assert has_enough_data(labeled, s)
    assert not has_enough_data(labeled[:-1], s)  # one short
    assert not has_enough_data([], s)


def test_unclassified_share_boundary_is_inclusive() -> None:
    s = get_settings()
    labeled = [item(Category.FOOD_DRINK) for _ in range(70)]
    assert has_enough_data(labeled + [item(None) for _ in range(30)], s)  # exactly 0.30
    assert not has_enough_data(labeled + [item(None) for _ in range(31)], s)


def test_unclassified_share_of_nothing_is_zero() -> None:
    assert unclassified_share([]) == 0.0


def test_table_counts_unclassified_as_other_and_flags_fixed_costs() -> None:
    rows = build_category_table(
        [item(Category.HOUSING_RENT, 2_000_000), item(Category.FOOD_DRINK, 1_000_000),
         item(None, 200_000)],
        [], 8_000_000)
    by_cat = {r.category: r for r in rows}
    assert rows[0].category is Category.HOUSING_RENT  # biggest first
    assert by_cat[Category.OTHER].total == 200_000
    assert not by_cat[Category.HOUSING_RENT].cuttable
    assert by_cat[Category.FOOD_DRINK].cuttable
    assert by_cat[Category.FOOD_DRINK].share_of_income == 0.125


def test_change_vs_last_month_and_none_when_last_month_had_no_spend() -> None:
    rows = build_category_table(
        [item(Category.FOOD_DRINK, 1_000_000), item(Category.SHOPPING, 50_000)],
        [item(Category.FOOD_DRINK, 800_000, OCT)], 8_000_000)
    by_cat = {r.category: r for r in rows}
    assert by_cat[Category.FOOD_DRINK].change_vs_last_month == 0.25
    assert by_cat[Category.SHOPPING].change_vs_last_month is None


def test_zero_income_gives_zero_share_not_a_crash() -> None:
    rows = build_category_table([item(Category.FOOD_DRINK)], [], 0)
    assert rows[0].share_of_income == 0.0


def test_summary_totals_the_table() -> None:
    rows = build_category_table(
        [item(Category.FOOD_DRINK, 300_000), item(Category.TRANSPORT, 200_000)], [], 1_000_000)
    summary = build_advice_summary(1_000_000, rows, 0.05)
    assert (summary.total_spent, summary.unclassified_share) == (500_000, 0.05)
