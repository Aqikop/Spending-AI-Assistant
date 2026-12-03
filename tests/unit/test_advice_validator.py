"""validate_advice: every bad draft is rejected, a good one passes."""

from __future__ import annotations

from app.advice.validator import validate_advice
from app.config import get_settings
from app.domain.categories import Category
from app.domain.models import AdviceDraft, AdviceSummary, CategoryRow, VoucherOut, VoucherPick

SUMMARY = AdviceSummary(
    monthly_income=8_000_000, total_spent=5_000_000, unclassified_share=0.05,
    categories=[
        CategoryRow(category=Category.FOOD_DRINK, total=1_000_000, share_of_income=0.125,
                    change_vs_last_month=0.2048, cuttable=True),
        CategoryRow(category=Category.HOUSING_RENT, total=2_000_000, share_of_income=0.25,
                    change_vs_last_month=0.0, cuttable=False),
    ])
VOUCHERS = [
    VoucherOut(voucher_id=f"V{n}", title="t", category=Category.FOOD_DRINK) for n in range(5)
]


def draft(
    cut: list[Category] | None = None, advice: str = "Food is up.", picks: list[str] | None = None
) -> AdviceDraft:
    return AdviceDraft(
        cut_categories=[Category.FOOD_DRINK] if cut is None else cut, advice=advice,
        vouchers=[VoucherPick(voucher_id=v, why="w") for v in (picks or ["V0"])])


def check(d: AdviceDraft) -> list[str]:
    return validate_advice(d, SUMMARY, VOUCHERS, get_settings())


def test_good_draft_passes() -> None:
    assert check(draft(advice="Food & Drink is up 20% to 1,000,000.")) == []


def test_rent_is_rejected_as_a_cut() -> None:
    assert check(draft(cut=[Category.HOUSING_RENT]))


def test_category_missing_from_the_table_is_rejected() -> None:
    assert check(draft(cut=[Category.SHOPPING]))


def test_invented_voucher_id_is_rejected() -> None:
    assert check(draft(picks=["V_FAKE"]))


def test_fourth_voucher_is_rejected_third_is_fine() -> None:
    assert check(draft(picks=["V0", "V1", "V2"])) == []
    assert check(draft(picks=["V0", "V1", "V2", "V3"]))


def test_wrong_percentage_is_rejected() -> None:
    assert check(draft(advice="Food & Drink is up 45%."))


def test_wrong_amount_is_rejected_both_separator_styles() -> None:
    assert check(draft(advice="You spent 2,500,000 on food."))
    assert check(draft(advice="You spent 2.500.000 on food."))
    assert check(draft(advice="You spent 1.000.000 on food.")) == []


def test_text_with_no_numbers_passes() -> None:
    assert check(draft(advice="Cook at home more often.", cut=[])) == []


def test_share_of_spending_percentage_passes() -> None:
    # Food & Drink is 1,000,000 out of 5,000,000 total_spent (20%), Housing is 40%
    assert check(draft(advice="Housing is 40% of your spending.")) == []
