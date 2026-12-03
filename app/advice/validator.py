"""Checks on the AI advice: categories, vouchers, numbers."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.config import Settings
    from app.domain.models import AdviceDraft, AdviceSummary, VoucherOut

_PERCENT = re.compile(r"(\d+(?:[.,]\d+)?)\s*%")
_AMOUNT = re.compile(r"\d{1,3}(?:[.,]\d{3})+")  # 2,100,000 or 2.100.000


def _number_problems(text: str, summary: AdviceSummary) -> list[str]:
    # shortcut: only percentages and thousand-grouped amounts are checked; "2.1M" or a bare
    # 2100000 pass unchecked. Upgrade if the AI starts writing numbers that way.
    rows = summary.categories
    percents = [
        abs(r.change_vs_last_month) * 100 for r in rows if r.change_vs_last_month is not None
    ]
    percents += [r.share_of_income * 100 for r in rows] + [summary.unclassified_share * 100]
    if summary.total_spent:
        percents += [r.total / summary.total_spent * 100 for r in rows]
    if summary.monthly_income:
        percents.append(summary.total_spent / summary.monthly_income * 100)
    amounts = {summary.monthly_income, summary.total_spent, *(r.total for r in rows)}

    problems: list[str] = []
    for m in _PERCENT.finditer(text):
        p = float(m.group(1).replace(",", "."))
        if not any(abs(p - v) < 1 for v in percents):
            problems.append(f"percentage {m.group(0)} is not in the summary")
    for m in _AMOUNT.finditer(text):
        if int(re.sub(r"[.,]", "", m.group(0))) not in amounts:
            problems.append(f"amount {m.group(0)} is not in the summary")
    return problems


def validate_advice(
    draft: AdviceDraft, summary: AdviceSummary, vouchers: list[VoucherOut], settings: Settings
) -> list[str]:
    """Problems found in the draft. An empty list means it passed."""
    cuttable = {r.category for r in summary.categories if r.cuttable}
    voucher_ids = {v.voucher_id for v in vouchers}
    problems = [
        f"{c.value} is not a cuttable category in the summary"
        for c in draft.cut_categories if c not in cuttable
    ]
    problems += [
        f"voucher {p.voucher_id} is not on the list"
        for p in draft.vouchers if p.voucher_id not in voucher_ids
    ]
    if len(draft.vouchers) > settings.ADVICE_MAX_VOUCHERS:
        problems.append(f"more than {settings.ADVICE_MAX_VOUCHERS} vouchers")
    return problems + _number_problems(draft.advice, summary)
