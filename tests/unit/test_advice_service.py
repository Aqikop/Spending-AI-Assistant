"""AdviceService.get_advice on the seeded demo month, with a fake generator."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.config import Settings, get_settings
from app.domain.categories import Category
from app.domain.errors import AIRequiredError, AIUnavailableError
from app.domain.models import AdviceDraft, AdviceSummary, VoucherOut, VoucherPick
from app.repositories.meta import MetaRepo
from app.repositories.sessions import SessionRepo
from app.repositories.transactions import TransactionRepo
from app.repositories.users import UserRepo
from app.repositories.vouchers import VoucherRepo
from app.services.advice_service import AdviceService

GOOD = AdviceDraft(
    cut_categories=[Category.FOOD_DRINK], advice="Food & Drink is up 20% this month.",
    management_tips=["Set a weekly limit"],
    vouchers=[VoucherPick(voucher_id="VCH_FOOD_01", why="Cheaper lunches")])
BAD = GOOD.model_copy(update={"cut_categories": [Category.HOUSING_RENT]})


class FakeGenerator:
    def __init__(self, *drafts: AdviceDraft | Exception) -> None:
        self.drafts, self.calls = list(drafts), 0

    def generate(self, summary: AdviceSummary, vouchers: list[VoucherOut]) -> AdviceDraft:
        self.calls += 1
        out = self.drafts.pop(0)
        if isinstance(out, Exception):
            raise out
        return out


def service(db: Path, gen: FakeGenerator, settings: Settings | None = None) -> AdviceService:
    SessionRepo(db).ensure("a")
    return AdviceService(
        TransactionRepo(db), UserRepo(db), VoucherRepo(db), gen,
        settings or get_settings(), MetaRepo(db))


def test_good_draft_gives_ok_with_table_and_why_filled(db: Path) -> None:
    out = service(db, FakeGenerator(GOOD)).get_advice("a")
    assert out.status == "ok" and out.cut_categories == [Category.FOOD_DRINK]
    assert [(v.voucher_id, v.why) for v in out.vouchers] == [("VCH_FOOD_01", "Cheaper lunches")]
    by_cat = {r.category: r for r in out.table}
    assert sum(r.total for r in out.table) == 5_635_000  # unclassified counted under Other
    assert by_cat[Category.OTHER].total == 225_000
    assert by_cat[Category.FOOD_DRINK].change_vs_last_month == 0.2048
    assert by_cat[Category.OTHER].change_vs_last_month is None
    assert not by_cat[Category.HOUSING_RENT].cuttable


def test_a_rejected_draft_is_retried_once(db: Path) -> None:
    gen = FakeGenerator(BAD, GOOD)
    assert service(db, gen).get_advice("a").status == "ok"
    assert gen.calls == 2


def test_two_rejected_drafts_raise_ai_unavailable(db: Path) -> None:
    gen = FakeGenerator(BAD, BAD)
    with pytest.raises(AIUnavailableError):
        service(db, gen).get_advice("a")
    assert gen.calls == 2


def test_too_little_data_skips_the_generator(db: Path) -> None:
    gen = FakeGenerator()
    few = get_settings().model_copy(update={"ADVICE_MIN_LABELED": 99})
    out = service(db, gen, few).get_advice("a")
    assert out.status == "not_enough_data" and out.advice is None and gen.calls == 0


def test_generator_errors_pass_through(db: Path) -> None:
    with pytest.raises(AIRequiredError):
        service(db, FakeGenerator(AIRequiredError("no advice.json"))).get_advice("a")
